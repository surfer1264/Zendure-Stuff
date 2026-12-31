#!/usr/bin/env python3
"""build_suite.py - baut zendure_suite.zip fuer die Installation per Helfer.

Laeuft im Workflow "Build & Release Suite-Paket", geht aber auch lokal.
Nur Python-Standardbibliothek.

Aufruf (im Repo-Wurzelordner):
    python3 .github/scripts/build_suite.py <version> <ziel.zip>

Was das Script tut:
  1. Liest die Dateien aus dem Commit (git show HEAD:<pfad>), nicht aus dem
     Arbeitsordner. Lokale Dateien wie myconfig.js, testconfig.js oder
     *config.json mit eigenen Werten koennen so nie ins Paket geraten, und
     nicht committete Aenderungen auch nicht.
     Zeilenenden: .cmd immer CRLF (cmd.exe springt mit reinen LF-Zeilen
     nicht zuverlaessig zu Marken wie :fehler), alles andere wie im Repo.
     So ergibt derselbe Commit unter Windows und Linux dasselbe Paket.
  2. Stellt je Teil (configurator, dashboard, script_poller, stat,
     shelly_scripte, zen_konsole) die Dateien aus TEILE zusammen. Keine .md-Dateien.
     Teile mit "immer": True entpackt der Helfer (ab 3.4.2) bei jeder
     Installation mit, ohne Auswahl auf der Seite.
  3. Behaelt die Ordner wie im Repo unter shelly_script/ bei, damit die
     relativen Pfade der .cmd-Scripte (z. B. ..\\zendure_proxy.py)
     weiter stimmen.
  4. Legt suite.json an: Version, Commit, je Teil die Dateien mit Groesse
     und SHA-256. Daraus installiert der Helfer spaeter nur die gewaehlten
     Teile.
  5. Schreibt das ZIP reproduzierbar (feste Zeitstempel, feste Reihenfolge):
     gleicher Commit -> gleicher Inhalt, gleiche SHA-256 je Datei. Das ZIP
     selbst ist nur mit derselben zlib byte-gleich (Python 3.14 unter
     Windows nutzt zlib-ng und komprimiert anders). Massgeblich ist das
     Paket aus dem Workflow und dessen .sha256.
  6. Meldet IP-Adressen in den Dateien als Warnung (::warning::), damit
     keine echten Heimnetz-Adressen unbemerkt ausgeliefert werden.

Abbruch (Exit 1, kein ZIP), wenn eine Datei aus TEILE nicht im Commit ist
oder eine .md-Datei dabei waere.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile

BASIS = "shelly_script/"

# Teil -> Dateien (Pfade unter shelly_script/). Neue Dateien hier eintragen.
TEILE = {
    "configurator": {
        "titel": "Multi-Configurator mit lokalem Helfer",
        "python": True,
        "dateien": [
            "Multiconfigurator/zendure-multi-configurator_multilang.html",
            "Multiconfigurator/local_helper/zendure_local_helper.py",
            "Multiconfigurator/local_helper/auto_update.py",
            "Multiconfigurator/local_helper/proxy_start.cmd",
        ],
    },
    "dashboard": {
        "titel": "Dashboard-Proxy mit Zeitplan, Cloud-Upload, Berichtsstatistik und Speicherkonsole",
        "python": True,
        "dateien": [
            "zendash_watch_API_ZenSDK/zendure_proxy.py",
            "zendash_watch_API_ZenSDK/zeitplan.py",
            "zendash_watch_API_ZenSDK/preise.py",
            "zendash_watch_API_ZenSDK/ts_bridge.py",
            "zendash_watch_API_ZenSDK/statistik.py",
            # Speicherkonsole (ab 9.4.0); zen_konsole.py steht auch im Teil "zen_konsole"
            "zendash_watch_API_ZenSDK/konsole.py",
            "zen_konsole/zen_konsole.py",
            "zendash_watch_API_ZenSDK/zendure-dashboard-neu.html",
            "zendash_watch_API_ZenSDK/local_helper/proxy.cmd",
            # Log-Auswertung fuer die Berichtsstatistik (ab 8.10.0); dieselben
            # Dateien wie im Teil "stat", der Proxy findet sie unter stat/auswertung
            "stat/auswertung/analyse.py",
            "stat/auswertung/bericht.py",
            "stat/auswertung/zendure_fonts.css",
            "stat/auswertung/analyse_config.json",
        ],
    },
    "script_poller": {
        "titel": "Script Poller (Log-Mitschnitt, Speicher/CPU)",
        "python": True,
        "dateien": [
            "Script_poller/shelly_log_grabber.py",
            "Script_poller/Shelly_Script_Status_poller.py",
            "Script_poller/config_log_grabber.json",
            "Script_poller/config_status_poller.json",
            "Script_poller/logger.cmd",
            "Script_poller/monitor.cmd",
        ],
    },
    "stat": {
        "titel": "Statistik-Auswertung (Logs auswerten, Bericht)",
        "python": True,
        "dateien": [
            "stat/auswertung/analyse.py",
            "stat/auswertung/bericht.py",
            "stat/auswertung/analyse.cmd",
            "stat/auswertung/zendure_fonts.css",
            "stat/auswertung/analyse_config.json",
        ],
    },
    "shelly_scripte": {
        "titel": "Shelly-Scripte minifiziert, Vorlage ohne eigene Konfiguration",
        "python": False,
        "immer": True,
        "dateien": [
            "Controller/zerooutput_multi_kvs_mini.js",
            "zendash_watch_API_ZenSDK/zendash_watch_mini.js",
        ],
    },
    "zen_konsole": {
        # Nur lesende Abfrage der lokalen zenSDK-Konsole. Eigene IPs stehen in
        # zen_konsole/config_local.py (nicht im Repo, nie im Paket);
        # config.py ist nur die Vorlage mit Platzhaltern.
        "titel": "zen_konsole (lokale Konsole der Speicher nur lesend abfragen)",
        "python": True,
        "immer": True,
        "dateien": [
            "zen_konsole/zen_konsole.py",
            "zen_konsole/zen_konsole.cmd",
            "zen_konsole/config.py",
        ],
    },
}

ZEIT = (2020, 1, 1, 0, 0, 0)          # fester Zeitstempel im ZIP
RE_IP = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
IP_OK = ("127.0.0.1", "0.0.0.0", "255.255.255.255")


def git(*args):
    return subprocess.run(["git"] + list(args), check=True, capture_output=True,
                          text=True).stdout


def lesen(pfad):
    """Datei so, wie sie im Commit steht; .cmd mit CRLF."""
    daten = subprocess.run(["git", "show", "HEAD:" + pfad], check=True,
                           capture_output=True).stdout
    if pfad.lower().endswith(".cmd"):
        daten = daten.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return daten


def ip_funde(daten):
    """Zeilennummern mit IP-artigen Werten (ohne die Werte selbst)."""
    zeilen = []
    for nr, zeile in enumerate(daten.decode("utf-8", "replace").splitlines(), 1):
        for m in RE_IP.finditer(zeile):
            if m.group(0) in IP_OK or not all(0 <= int(g) <= 255 for g in m.groups()):
                continue
            zeilen.append(nr)
            break
    return zeilen


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    version, ziel = sys.argv[1], sys.argv[2]
    bekannt = set(git("ls-tree", "-r", "--name-only", "HEAD", BASIS).splitlines())
    fehler, warnungen = [], []
    teile_out, inhalt = {}, {}

    for name, teil in TEILE.items():
        liste = []
        for rel in teil["dateien"]:
            pfad = BASIS + rel
            if rel.lower().endswith(".md"):
                fehler.append("%s: .md-Datei gehoert nicht ins Paket (%s)" % (name, rel))
                continue
            if pfad not in bekannt:
                fehler.append("%s: %s ist nicht im Commit" % (name, rel))
                continue
            daten = lesen(pfad)
            z = ip_funde(daten)
            if z:
                warnungen.append("%s: IP-Adresse in Zeile %s - Platzhalter pruefen" % (
                    rel, ", ".join(str(x) for x in z)))
            inhalt[rel] = daten
            liste.append({"pfad": rel, "groesse": len(daten),
                          "sha256": hashlib.sha256(daten).hexdigest()})
        teile_out[name] = {"titel": teil["titel"], "python": teil["python"], "dateien": liste}
        if teil.get("immer"):
            teile_out[name]["immer"] = True

    for w in warnungen:
        print("::warning::" + w)
    if fehler:
        for f in fehler:
            print("::error::" + f)
        print("%d Fehler - kein Paket gebaut." % len(fehler))
        return 1

    suite = {"format": 1, "version": version,
             "commit": git("rev-parse", "HEAD").strip(),
             "teile": teile_out}
    eintraege = [("suite.json", (json.dumps(suite, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))]
    eintraege += sorted(inhalt.items())

    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel, daten in eintraege:
            info = zipfile.ZipInfo(rel, date_time=ZEIT)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 3                # immer "Unix", sonst je nach Rechner anders
            zf.writestr(info, daten)

    print("%s: %d Dateien, %d Bytes, Version %s" % (
        ziel, len(eintraege), os.path.getsize(ziel), version))
    for name, t in teile_out.items():
        print("  %-14s %2d Dateien, %7d Bytes" % (
            name, len(t["dateien"]), sum(d["groesse"] for d in t["dateien"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
