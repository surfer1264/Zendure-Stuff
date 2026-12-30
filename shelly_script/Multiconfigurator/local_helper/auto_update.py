#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""auto_update.py - Shelly-Scripte ohne Browser aktualisieren.

Macht dasselbe wie der Update-Weg im Configurator, aber als Befehl, z. B.
fuer die Aufgabenplanung oder cron:
  1. Prueft den lokalen Helfer (zendure_local_helper.py). Laeuft keiner,
     startet es ihn aus demselben Ordner ohne Browser und beendet ihn am
     Ende wieder.
  2. Holt das neue Script: Standard ist das Versions-Manifest auf GitHub
     (dieselbe, an einen Commit gebundene Datei wie im Configurator),
     Pruefsumme wird geprueft. Mit --lokal die mini-Scripte aus der
     Installation (offline).
  3. Liest vom Shelly das installierte Script samt CONFIG-Block.
     Gleicher Code (ohne CONFIG) -> nichts zu tun.
     Anderes CONFIG_SCHEMA -> Abbruch, dann bitte den Configurator nehmen.
  4. Sichert den alten Code als Datei, setzt den alten CONFIG-Block
     unveraendert in das neue Script ein und laedt es ueber den Helfer hoch.
     Neue Einstellungen einer neuen Version gelten mit ihrem Standardwert;
     sichtbar und aenderbar werden sie im Configurator.
  5. Prueft, ob das Script laeuft und die neue Version meldet.

Mit --suite zuerst die Installation auf diesem Rechner (Python- und
HTML-Dateien aus zendure_suite.zip): installierte Version (install.json)
mit dem neuesten Release vergleichen und bei Bedarf dieselben Teile ueber
den Helfer neu installieren, wie "Auf diesem Rechner installieren".
Eigene .json-Dateien bleiben. Ein selbst gestarteter Helfer wird danach
neu gestartet, damit die Shellys schon mit dem neuen Helfer laufen.

Aufruf:
  python3 auto_update.py                 beide Shellys, IPs aus der Helfer-Config
  python3 auto_update.py --ctrl 192.168.1.50 --zdw 192.168.1.51
  python3 auto_update.py --nur ctrl --pruefen     nur anzeigen, nichts hochladen
  python3 auto_update.py --suite         erst Installation, dann Shellys
  python3 auto_update.py --nur suite     nur die Installation

Shelly-Passwort: Umgebungsvariable ZENDURE_SHELLY_PASSWORD, sonst Abfrage
im Terminal. Nie als Parameter (stuende sonst in der Prozessliste).

Exit-Code: 0 alles aktuell bzw. aktualisiert, 1 Fehler, 2 Eingriff noetig
(kein passendes Script, fremde Scripte, anderes Schema, Passwort fehlt).
Nur Python-Standardbibliothek, ab Python 3.7.
"""
import argparse
import datetime
import getpass
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.2.0"

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))      # Installations- bzw. shelly_script-Ordner
MANIFEST_URL = "https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/manifest/versions.json"
HELPER_DEFAULT = "http://127.0.0.1:8787"

# key -> (Script-Typ, Rolle in der Helfer-Config, Name auf dem Shelly, lokale Datei)
SCRIPTE = {
    "ctrl": ("zdmc-controller", "ctr_kvs", "ctrl", "Controller/zerooutput_multi_kvs_mini.js"),
    "zdw": ("zdmc-zendash-watch", "apidash_watch", "zd", "zendash_watch_API_ZenSDK/zendash_watch_mini.js"),
}
NAMEN = {"ctrl": "Controller", "zdw": "zenDash-API + Watchdog"}

RE_IP = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
RE_SCRIPT_TYPE = re.compile(r"""\bSCRIPT_TYPE\s*=\s*["']([^"']+)["']""")
RE_VERSION = re.compile(r"""\bVERSION\s*=\s*["']([^"']+)["']""")
RE_SCHEMA = re.compile(r"""\bCONFIG_SCHEMA\s*=\s*(\d+)""")
RE_CONFIG_START = re.compile(r"^let CONFIG\s*=\s*\{", re.MULTILINE)
CONFIG_PLACEHOLDER = "let CONFIG = __CONFIG__;"


class Abbruch(Exception):
    """Fehler mit Exit-Code (1 Fehler, 2 Eingriff noetig)."""

    def __init__(self, text, code=1):
        Exception.__init__(self, text)
        self.code = code


# ---------------------------------------------------------------
# Code-Vergleich - gleiche Logik wie zendure_local_helper.py und
# .github/scripts/build_manifest.py (Hash sha256-noconfig-v1)
# ---------------------------------------------------------------
def find_config_block(text):
    """(start, ende) des Blocks 'let CONFIG = {...};' oder None."""
    m = RE_CONFIG_START.search(text)
    if not m:
        return None
    i, depth, n = m.end() - 1, 0, len(text)
    while i < n:
        c = text[i]
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "\"'":
            i += 1
            while i < n and text[i] != c:
                if text[i] == "\\":
                    i += 1
                i += 1
            i += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                if end < n and text[end] == ";":
                    end += 1
                return m.start(), end
        i += 1
    return None


def normalize(text):
    if text.startswith("﻿"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n").rstrip()


def code_hash(text):
    t = normalize(text)
    rng = find_config_block(t)
    if rng is None:
        return None
    t = t[:rng[0]] + CONFIG_PLACEHOLDER + t[rng[1]:]
    return "sha256:" + hashlib.sha256(t.encode("utf-8")).hexdigest()


def kopf(code):
    """(typ, version, schema) aus dem Code."""
    m_t, m_v, m_s = RE_SCRIPT_TYPE.search(code), RE_VERSION.search(code), RE_SCHEMA.search(code)
    return (m_t.group(1) if m_t else None, m_v.group(1) if m_v else None,
            int(m_s.group(1)) if m_s else None)


# ---------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------
def http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "zendure-auto-update/" + VERSION,
                                               "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read()


class Helfer:
    def __init__(self, url):
        self.url = url.rstrip("/")

    def _call(self, path, data=None, timeout=60):
        if data is None:
            req = urllib.request.Request(self.url + path)
        else:
            req = urllib.request.Request(self.url + path, data=json.dumps(data).encode("utf-8"),
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            try:
                return json.loads(err.read().decode("utf-8"))
            except ValueError:
                raise Abbruch("Helfer: HTTP %s bei %s" % (err.code, path))

    def get(self, endpunkt, timeout=60, **params):
        return self._call(endpunkt + ("?" + urllib.parse.urlencode(params) if params else ""), timeout=timeout)

    def post(self, path, data, timeout=60):
        return self._call(path, data, timeout)

    def health(self):
        try:
            d = self.get("/api/health", timeout=3)
            return d if d.get("helper") == "zendure-local-helper" else None
        except (OSError, ValueError, Abbruch):
            return None


def helfer_starten(url):
    """Startet zendure_local_helper.py aus diesem Ordner ohne Browser.
    Liefert den Prozess oder None, wenn das nicht geht."""
    script = os.path.join(HIER, "zendure_local_helper.py")
    if not os.path.isfile(script):
        return None
    port = urllib.parse.urlsplit(url).port or 8787
    env = dict(os.environ, ZENDURE_HELPER_NO_BROWSER="1", ZENDURE_HELPER_PORT=str(port))
    flags = subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0
    proc = subprocess.Popen([sys.executable, script], cwd=HIER, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=flags)
    h = Helfer(url)
    for _ in range(30):
        time.sleep(0.5)
        if proc.poll() is not None:
            return None
        if h.health():
            return proc
    proc.terminate()
    return None


def helfer_stoppen(proc):
    proc.terminate()
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        proc.kill()


# ---------------------------------------------------------------
# Installation auf diesem Rechner (--suite)
# ---------------------------------------------------------------
def suite_aktualisieren(helfer, args, eigener_helfer=False):
    """Aktualisiert die Installation wie 'Auf diesem Rechner installieren'.
    Liefert True, wenn Dateien neu geschrieben wurden. eigener_helfer:
    der Helfer wurde von diesem Script gestartet (und wird neu gestartet)."""
    ziel = os.path.abspath(os.path.expanduser(args.ziel)) if args.ziel else WURZEL
    h = helfer.health() or {}
    if "install" not in (h.get("features") or []):
        raise Abbruch("Helfer %s kann nicht installieren (ab 3.4.0, nur auf diesem Rechner, "
                      "nicht in der Home-Assistant-App)" % h.get("version", "?"))
    if not args.ziel and not os.path.isfile(os.path.join(ziel, "install.json")):
        # nicht aus einer Installation gestartet (z. B. aus dem Repo): den vom
        # Helfer gemerkten Ordner nehmen (Helfer ab 3.4.4)
        vor = (helfer.get("/api/install/check", timeout=30, only="target") or {}).get("target") or {}
        if vor.get("state") == "ours" and vor.get("path"):
            ziel = vor["path"]
            print("Gemerkte Installation des Helfers")
    print("Installation in %s" % ziel)
    chk = helfer.get("/api/install/check", timeout=90, path=ziel)
    if not chk.get("ok"):
        raise Abbruch(chk.get("error") or "Pruefung fehlgeschlagen")
    tg = chk.get("target") or {}
    if tg.get("state") != "ours":
        raise Abbruch("keine Installation der Suite (install.json fehlt) - einmal im Configurator "
                      "'Auf diesem Rechner installieren' ausfuehren oder --ziel angeben", 2)
    teile = tg.get("parts") or []
    print("  installiert: %s (%s)" % (tg.get("version") or "?", ", ".join(teile) or "keine Teile"))
    if chk.get("release_error"):
        raise Abbruch("neuestes Release nicht abrufbar: %s" % chk["release_error"])
    tag = (chk.get("release") or {}).get("tag")
    print("  neuestes Release: %s" % tag)
    if not teile:
        raise Abbruch("in install.json stehen keine Teile - bitte im Configurator installieren", 2)
    if tg.get("version") == tag and not args.immer:
        print("  -> aktuell, nichts zu tun")
        return False
    if args.pruefen:
        print("  -> wuerde %s -> %s installieren (--pruefen: nichts geschrieben)" % (tg.get("version"), tag))
        return False

    r = helfer.post("/api/install", {"path": tg["path"], "parts": teile}, timeout=60)
    if not r.get("ok"):
        raise Abbruch(r.get("error") or "Installation nicht gestartet")
    tty, letzte, ende = sys.stdout.isatty(), None, time.time() + 600
    while True:
        time.sleep(0.5)
        st = helfer.get("/api/install/status", timeout=15, job=r["job"])
        if st.get("state") == "error":
            if tty and letzte:
                sys.stdout.write("\r%-46s\r" % "")
            raise Abbruch(st.get("error") or "Installation fehlgeschlagen")
        if st.get("state") == "done":
            break
        if time.time() > ende:
            raise Abbruch("Installation dauert zu lange - Stand im Configurator pruefen")
        if tty:
            text = ("entpacke %s/%s" % (st.get("done"), st.get("total")) if st.get("phase") == "extract"
                    else {"download": "lade Paket", "check": "pruefe Paket"}.get(st.get("phase")))
            if text and text != letzte:
                sys.stdout.write("\r    %-40s" % text)
                sys.stdout.flush()
                letzte = text
    if tty and letzte:
        sys.stdout.write("\r%-46s\r" % "")
    print("  -> %s -> %s: %d Dateien geschrieben, %d eigene Einstellungen behalten"
          % (tg.get("version"), st.get("version"), st.get("written", 0), len(st.get("kept") or [])))
    if "dashboard" in teile:
        print("  Hinweis: ein laufender Dashboard-Proxy nutzt die neuen Dateien erst nach dem "
              "Neustart (start_dashboard)")
    if "configurator" in teile and not eigener_helfer:
        print("  Hinweis: der laufende Helfer nutzt die neue Version erst nach dem Neustart")
    return True


# ---------------------------------------------------------------
# Ablauf
# ---------------------------------------------------------------
def neues_script(key, lokal, manifest_cache):
    """(code, quelle, hinweis) des neuen Scripts."""
    typ, _, _, datei = SCRIPTE[key]
    if lokal:
        pfad = os.path.join(WURZEL, *datei.split("/"))
        try:
            with open(pfad, encoding="utf-8") as fh:
                return fh.read(), pfad, None
        except OSError as err:
            raise Abbruch("%s nicht lesbar: %s" % (pfad, err))
    if "m" not in manifest_cache:
        try:
            manifest_cache["m"] = json.loads(http_get(MANIFEST_URL).decode("utf-8"))
        except (OSError, ValueError) as err:
            raise Abbruch("Versions-Manifest nicht abrufbar (%s) - offline? Dann --lokal" % err)
    eintrag = (manifest_cache["m"].get("scripts") or {}).get(typ)
    if not eintrag or not eintrag.get("url"):
        raise Abbruch("%s fehlt im Versions-Manifest" % typ)
    try:
        code = http_get(eintrag["url"], timeout=60).decode("utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise Abbruch("Script nicht abrufbar (%s)" % err)
    if eintrag.get("codeHash") and code_hash(code) != eintrag["codeHash"]:
        raise Abbruch("Pruefsumme des geladenen Scripts stimmt nicht - Download beschaedigt")
    return code, "Manifest, Version %s" % eintrag.get("version"), eintrag.get("notice")


def mit_passwort(helfer, ip, funktion):
    """Fuehrt funktion() aus; verlangt der Shelly ein Passwort, wird es
    einmal gesetzt (Umgebungsvariable oder Abfrage) und neu versucht."""
    d = funktion()
    if d.get("ok") or not d.get("auth_required"):
        return d
    pw = os.environ.get("ZENDURE_SHELLY_PASSWORD")
    # Nur fragen, wenn jemand davorsitzt. Windows meldet auch NUL (< nul,
    # Aufgabenplanung) als Terminal - deshalb zusaetzlich die Ausgabe pruefen.
    if not pw and sys.stdin.isatty() and sys.stdout.isatty():
        pw = getpass.getpass("Passwort fuer Shelly %s: " % ip)
    if not pw:
        raise Abbruch("Shelly %s verlangt ein Passwort - ZENDURE_SHELLY_PASSWORD setzen" % ip, 2)
    a = helfer.post("/api/auth", {"ip": ip, "password": pw})
    if not a.get("ok"):
        raise Abbruch("Passwort fuer %s abgelehnt" % ip, 2)
    return funktion()


def fortschritt_zeigen(helfer, pid, stopp):
    """Zeigt waehrend des Uploads die Phase an (nur im Terminal)."""
    letzte = None
    while not stopp.wait(0.5):
        try:
            st = helfer.get("/api/upload_status", timeout=3, id=pid)
        except (OSError, ValueError, Abbruch):
            continue
        ph = st.get("phase")
        if ph == "transfer" and st.get("blocks"):
            text = "uebertrage Block %s/%s" % (st.get("block"), st.get("blocks"))
        else:
            text = {"check": "pruefe Bestand", "stop": "stoppe Script", "delete": "loesche Script",
                    "create": "lege Script an", "start": "starte Script"}.get(ph)
        if text and text != letzte:
            sys.stdout.write("\r    %-40s" % text)
            sys.stdout.flush()
            letzte = text
    if letzte:
        sys.stdout.write("\r%-46s\r" % "")


def aktualisieren(helfer, key, ip, args, manifest_cache):
    typ, _, upload_name, _ = SCRIPTE[key]
    print("%s auf %s" % (NAMEN[key], ip))

    code_neu, quelle, hinweis = neues_script(key, args.lokal, manifest_cache)
    typ_neu, ver_neu, schema_neu = kopf(code_neu)
    if typ_neu != typ:
        raise Abbruch("neues Script hat Typ %s statt %s" % (typ_neu, typ))
    print("  neu:       %s (%s)" % (ver_neu, quelle))

    bestand = mit_passwort(helfer, ip, lambda: helfer.get("/api/inspect", timeout=60, ip=ip))
    if not bestand.get("ok"):
        raise Abbruch(bestand.get("error") or "Bestand nicht lesbar")
    scripts = bestand.get("scripts") or []
    eigene = [s for s in scripts if s.get("type") == typ]
    if len(eigene) != 1:
        raise Abbruch("auf dem Shelly liegt %s passendes Script - Erstinstallation bitte mit dem Configurator"
                      % ("kein" if not eigene else "mehr als ein"), 2)
    alt = eigene[0]

    cfg = helfer.get("/api/config", timeout=120, ip=ip, key=key)
    if not cfg.get("ok"):
        raise Abbruch(cfg.get("error") or "CONFIG-Block nicht lesbar")
    code_alt = cfg.get("code") or ""
    _, ver_alt, schema_alt = kopf(code_alt)
    print("  auf Shelly: %s (Script-ID %s, %s)" % (ver_alt or alt.get("version") or "?", alt.get("id"),
                                                  "laeuft" if alt.get("running") else "gestoppt"))

    if code_hash(code_alt) == code_hash(code_neu) and not args.immer:
        print("  -> aktuell, nichts zu tun")
        return "aktuell"
    if schema_alt != schema_neu:
        raise Abbruch("CONFIG_SCHEMA %s -> %s: die alte Config passt nicht mehr - bitte mit dem "
                      "Configurator aktualisieren" % (schema_alt, schema_neu), 2)
    if hinweis:
        print("  Hinweis zu %s: %s" % (ver_neu, hinweis))

    t = normalize(code_neu)
    rng = find_config_block(t)
    if rng is None:
        raise Abbruch("CONFIG-Block im neuen Script nicht gefunden")
    code = t[:rng[0]] + cfg["config"] + t[rng[1]:]
    if kopf(code)[:2] != (typ_neu, ver_neu) or find_config_block(code) is None:
        raise Abbruch("zusammengesetztes Script ist nicht plausibel - nichts hochgeladen")

    andere = [s for s in scripts if s is not alt]
    if andere and not args.fremde:
        raise Abbruch("weitere Scripte auf dem Shelly (IDs %s) - mit --fremde behalten oder "
                      "--fremde loeschen entscheiden" % ", ".join(str(s.get("id")) for s in andere), 2)

    if args.pruefen:
        print("  -> wuerde %s -> %s aktualisieren (--pruefen: nichts hochgeladen)" % (ver_alt, ver_neu))
        return "pruefen"

    os.makedirs(args.sicherung, exist_ok=True)
    stempel = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    sich = os.path.join(args.sicherung, "%s_%s_v%s_%s.js" % (
        key, ip.replace(".", "-"), re.sub(r"[^0-9A-Za-z._-]", "_", ver_alt or "unbekannt"), stempel))
    with open(sich, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(code_alt)
    print("  Sicherung: %s" % sich)

    pid = "auto-%s-%d" % (key, int(time.time() * 1000))
    nutzlast = {"ip": ip, "name": alt.get("name") or upload_name, "code": code, "key": key,
                "progress_id": pid}
    if andere:
        nutzlast.update(force=True, confirm_ids=sorted(s["id"] for s in scripts),
                        delete_others=args.fremde == "loeschen")
    stopp = threading.Event()
    zeiger = None
    if sys.stdout.isatty():
        zeiger = threading.Thread(target=fortschritt_zeigen, args=(helfer, pid, stopp), daemon=True)
        zeiger.start()
    try:
        erg = helfer.post("/api/upload", nutzlast, timeout=600)
    finally:
        stopp.set()
        if zeiger:
            zeiger.join(2)
    if erg.get("needs_confirm"):
        raise Abbruch("Bestand hat sich geaendert (%s) - nichts hochgeladen, bitte erneut starten"
                      % erg.get("reason"), 2)
    if not erg.get("ok"):
        if erg.get("error_code") == "incomplete":
            raise Abbruch("Upload abgebrochen, Script auf dem Shelly unvollstaendig: %s - erneut starten "
                          "oder Sicherung %s mit dem Configurator hochladen" % (erg.get("error"), sich))
        raise Abbruch(erg.get("error") or "Upload fehlgeschlagen")
    if not erg.get("running"):
        raise Abbruch("hochgeladen (%s), aber das Script laeuft nicht - Log im Configurator pruefen"
                      % erg.get("action"))

    nachher = helfer.get("/api/script", timeout=60, ip=ip, key=key)
    if not nachher.get("found") or nachher.get("version") != ver_neu:
        raise Abbruch("nach dem Upload meldet der Shelly Version %s statt %s"
                      % (nachher.get("version"), ver_neu))
    print("  -> %s -> %s aktualisiert (%s), laeuft" % (ver_alt, ver_neu, erg.get("action")))
    return "aktualisiert"


def main():
    ap = argparse.ArgumentParser(
        description="Shelly-Scripte (Controller, zenDash-API + Watchdog) ueber den lokalen Helfer "
                    "aktualisieren. Die Einstellungen (CONFIG-Block) auf dem Shelly bleiben erhalten.")
    ap.add_argument("--ctrl", metavar="IP", help="IP des Controller-Shellys (Standard: aus der Helfer-Config)")
    ap.add_argument("--zdw", metavar="IP", help="IP des Watchdog-Shellys (Standard: aus der Helfer-Config)")
    ap.add_argument("--nur", choices=("ctrl", "zdw", "suite"),
                    help="nur dieses Script bzw. nur die Installation auf diesem Rechner")
    ap.add_argument("--suite", action="store_true",
                    help="zuerst die Installation auf diesem Rechner aktualisieren (Python/HTML)")
    ap.add_argument("--ziel", metavar="ORDNER",
                    help="Installationsordner fuer --suite (Standard: die Installation dieses Scripts)")
    ap.add_argument("--lokal", action="store_true",
                    help="mini-Scripte aus der Installation statt aus dem Versions-Manifest (offline)")
    ap.add_argument("--pruefen", action="store_true", help="nur pruefen und anzeigen, nichts hochladen")
    ap.add_argument("--immer", action="store_true", help="auch hochladen, wenn der Code schon gleich ist")
    ap.add_argument("--fremde", choices=("behalten", "loeschen"),
                    help="weitere Scripte auf dem Shelly behalten oder loeschen (Standard: abbrechen)")
    ap.add_argument("--sicherung", metavar="ORDNER", default=os.path.join(HIER, "sicherung"),
                    help="Ordner fuer den alten Code (Standard: sicherung neben diesem Script)")
    ap.add_argument("--helfer", metavar="URL", default=HELPER_DEFAULT, help="Adresse des Helfers")
    ap.add_argument("--version", action="version", version="auto_update.py " + VERSION)
    args = ap.parse_args()

    mach_suite = args.suite or args.nur == "suite"
    mach_shellys = args.nur != "suite"
    helfer = Helfer(args.helfer)
    proc = None
    if not helfer.health():
        print("Helfer laeuft nicht - starte ihn ohne Browser ...")
        proc = helfer_starten(args.helfer)
        if not proc:
            print("Fehler: Helfer unter %s nicht erreichbar und nicht startbar. "
                  "Bitte zendure_local_helper.py bzw. Installer_smdc starten." % args.helfer)
            return 1
    code = 0
    try:
        if mach_suite:
            try:
                neu = suite_aktualisieren(helfer, args, eigener_helfer=bool(proc))
            except Abbruch as err:
                print("  -> %s: %s" % ("Eingriff noetig" if err.code == 2 else "Fehler", err))
                code, neu = err.code, False
            except (OSError, ValueError) as err:
                print("  -> Fehler: %s" % err)
                code, neu = 1, False
            if neu and proc and mach_shellys:
                # Selbst gestarteter Helfer: neu starten, damit die Shellys
                # schon mit dem gerade installierten Helfer laufen.
                print("Helfer wird mit der neuen Version neu gestartet ...")
                helfer_stoppen(proc)
                proc = helfer_starten(args.helfer)
                if not proc:
                    print("Fehler: neuer Helfer startet nicht - Shellys nicht aktualisiert")
                    return 1
            if not mach_shellys:
                return code

        einstellungen = helfer.get("/api/settings", timeout=10)
        ziele = []
        for key in ("ctrl", "zdw"):
            if args.nur and args.nur != key:
                continue
            ip = getattr(args, key) or einstellungen.get(SCRIPTE[key][1])
            if ip and RE_IP.match(ip.strip()):
                ziele.append((key, ip.strip()))
            elif getattr(args, key) or args.nur:
                print("Fehler: ungueltige oder fehlende IP fuer %s" % NAMEN[key])
                return 1
        if not ziele:
            print("Keine Shelly-IP bekannt - mit --ctrl / --zdw angeben oder einmal mit dem "
                  "Configurator hochladen (der Helfer merkt sich die IPs).")
            return 1

        manifest_cache = {}
        for key, ip in ziele:
            try:
                aktualisieren(helfer, key, ip, args, manifest_cache)
            except Abbruch as err:
                print("  -> %s: %s" % ("Eingriff noetig" if err.code == 2 else "Fehler", err))
                code = 1 if 1 in (code, err.code) else 2       # Fehler geht vor Eingriff
            except (OSError, ValueError) as err:
                print("  -> Fehler: %s" % err)
                code = 1
        return code
    finally:
        if proc:
            helfer_stoppen(proc)


if __name__ == "__main__":
    sys.exit(main())
