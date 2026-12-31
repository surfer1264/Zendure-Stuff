#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
zen_konsole.py - lesende Befehle der lokalen Konsole eines Zendure-Speichers

Neuere Speicher (Netzwerk-Firmware 3.x) beantworten neben dem zenSDK-Report
(GET /properties/report) auch Befehle ueber POST /rpc mit JSON im Text:

    {"id": 1, "method": "Sys.GetStatus", "params": {}}

Dieses Programm ruft NUR lesende Befehle auf (Name enthaelt ".Get" oder
".List"). Energy.ExportJson ist gesperrt: unklar, ob der Aufruf die noch
nicht in die Zendure-Cloud geladenen Daten als abgeholt markiert.

Seriennummern, MAC-Adressen, Schluessel, Passwoerter und aehnliches werden
vor der Ausgabe durch *** ersetzt (abschaltbar mit --ohne-maske, nur fuer
dich selbst - so nie teilen).

Eigene Speicher: config.py als config_local.py kopieren und dort die IPs
eintragen (config_local.py steht in .gitignore). Ohne IP auf der
Kommandozeile fragt das Programm die Speicher aus config_local.py ab.

Aufruf (nur Python-Standardbibliothek, ab Python 3.8):

    python3 zen_konsole.py liste                       bekannte Befehle anzeigen
    python3 zen_konsole.py                             Speicher aus config_local.py durchprobieren
    python3 zen_konsole.py Sys.GetStatus               ein Befehl an alle Speicher aus config_local.py
    python3 zen_konsole.py 192.168.1.51                alle Befehle durchprobieren
    python3 zen_konsole.py 192.168.1.51 Sys.GetStatus
    python3 zen_konsole.py 192.168.1.51 Device.GetPack --params '{"id":0}'
    python3 zen_konsole.py 192.168.1.51 Sys.GetZenconfig --filter PASSPORT
    python3 zen_konsole.py 192.168.1.50 192.168.1.51 Device.GetVer

Unter Windows statt python3 einfach python bzw. py.
"""
import argparse
import importlib.util
import json
import os
import re
import sys
import urllib.error
import urllib.request

VERSION = "1.0.1"
TIMEOUT_S = 8

# Bekannte lesende Befehle (Netzwerk-Firmware 3.x). Quelle: eigene Tests an
# SolarFlow 800 / 2400 Pro (Firmware 3.0.21) und das Projekt
# zarzak12/zendure-local-pilot. Nicht jedes Geraet kennt jeden Befehl.
BEFEHLE = [
    ("Sys.GetStatus", "Laufzeit seit Start (uptimeS), localMode, hemsRunning, freier Speicher"),
    ("Sys.GetMemory", "Speicher des Netzwerkmoduls (TLS-Arena, DMA)"),
    ("Sys.GetZenconfig", "Bau-Einstellungen der Netzwerk-Firmware als Text, z. B. BATTERY_PASSPORT_ENABLE"),
    ("Device.GetInfo", "Produkt, Netzwerk (IP, MAC), localApi"),
    ("Device.GetVer", "Firmware je Baugruppe (MASTER, AC, BMS..., MPPT, ESP32); 65535 = nicht vorhanden"),
    ("Device.GetStatus", "wie /properties/report"),
    ("Device.GetPack", "Akkupacks (packData); mit Batteriepass zusaetzlich u. a. batCycleNbr"),
    ("Device.GetError", "Fehlerzustand"),
    ("Energy.GetLedger", "Energiezaehler je Kanal (gridInput, outputHome, solar1 ...)"),
    ("OTA.GetStatus", "Stand Firmware-Update"),
    ("HEMS.GetConfig", "HEMS-Einstellungen"),
    ("HEMS.GetLcnStatus", "HEMS-Verbund: Zustand"),
    ("HEMS.GetLcnTopology", "HEMS-Verbund: Geraete"),
    ("HEMS.GetPriceTimeList", "HEMS: Preis-/Zeitliste"),
    ("Wifi.GetConfig", "WLAN-Einstellungen (wird maskiert)"),
    ("HA.Mqtt.GetStatus", "Home-Assistant-MQTT: Zustand"),
    ("HA.Mqtt.GetConfig", "Home-Assistant-MQTT: Einstellungen (wird maskiert)"),
]
GESPERRT = {"Energy.ExportJson", "MQTT.GetConfig"}   # MQTT.GetConfig: Zugangsdaten und Kennungen
NAMEN = {}   # ip -> Name aus config_local.py (nur fuer die Ausgabe)


def kopf(ip):
    return "%s (%s)" % (NAMEN[ip], ip) if ip in NAMEN else ip

# Feldnamen, deren Werte nie ausgegeben werden
RE_GEHEIM = re.compile(r"(sn$|serial|mac$|mac[A-Z_]|deviceid|devicekey|productkey|key$|secret|token|"
                       r"pass|pwd|ssid|user|account|mail|phone|cert|developer)", re.I)
RE_MAC = re.compile(r"\b[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}\b")
RE_SERIE = re.compile(r"\b(?=[A-Z0-9]*[0-9])(?=[A-Z0-9]*[A-Z])[A-Z0-9]{12,}\b")
# Zeilen im Zenconfig-Text, deren Wert ausgeblendet wird
RE_CFG_GEHEIM = re.compile(r"^(CONFIG_[A-Z0-9_]*(PASS|PWD|KEY|TOKEN|SECRET|USER|SSID|DEVELOPER|URL|HOST|CERT)"
                           r"[A-Z0-9_]*)=.*$", re.M)


def maske_text(s):
    s = RE_MAC.sub("**:**:**:**:**:**", s)
    s = RE_SERIE.sub("***", s)
    return RE_CFG_GEHEIM.sub(r"\1=***", s)


def ist_geheim(schluessel, wert):
    """"pass" im Report ist der Bypass-Zustand (Zahl), kein Passwort. Als Text
    bleibt ein Feld "pass" maskiert, in WLAN-/MQTT-Daten waere es eines."""
    if str(schluessel).lower() == "pass" and isinstance(wert, int):
        return False
    return bool(RE_GEHEIM.search(str(schluessel))) and wert not in (None, "", 0)


def maske(wert, schluessel=""):
    if isinstance(wert, dict):
        return {k: ("***" if ist_geheim(k, v) else maske(v, k))
                for k, v in wert.items()}
    if isinstance(wert, list):
        return [maske(v) for v in wert]
    if isinstance(wert, str):
        return maske_text(wert)
    return wert


def nur_lesend(methode):
    return methode not in GESPERRT and (".Get" in methode or ".List" in methode)


def rpc(ip, methode, params=None):
    """Ein Befehl an einen Speicher. Liefert (antwort_dict, fehlertext)."""
    body = json.dumps({"id": 1, "method": methode, "params": params or {}}).encode("utf-8")
    req = urllib.request.Request("http://%s/rpc" % ip, data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            text = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return None, "HTTP %s" % e.code
    except (urllib.error.URLError, OSError) as e:
        return None, "nicht erreichbar (%s)" % getattr(e, "reason", e)
    try:
        data = json.loads(text)
    except ValueError:
        return None, "keine JSON-Antwort"
    if isinstance(data, dict) and data.get("error"):
        return data, str(data.get("error"))
    return data, None


def version_text(v):
    """u16 = major<<12 | minor<<8 | patch (laut Zenconfig); 65535 = nicht vorhanden."""
    if not isinstance(v, int) or v == 65535:
        return "-"
    return "%d.%d.%d" % (v >> 12, (v >> 8) & 0xF, v & 0xFF)


def dauer_text(s):
    s = int(s)
    t, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    return ("%d Tage " % t if t else "") + "%d h %d min" % (h, m)


def kurzfassung(methode, d):
    """Ein paar lesbare Zeilen zu bekannten Antworten."""
    out = []
    if methode == "Sys.GetStatus" and isinstance(d.get("uptimeS"), (int, float)):
        out.append("Laufzeit seit Start: " + dauer_text(d["uptimeS"]))
    if methode == "Device.GetVer":
        for m in d.get("modules") or []:
            if m.get("version") != 65535:
                out.append("%-18s %s  (%s)" % (m.get("module"), version_text(m.get("version")), m.get("version")))
    if methode in ("Device.GetPack", "Device.GetStatus"):
        for i, p in enumerate(d.get("packData") or []):
            t = p.get("maxTemp")
            out.append("Pack %d: SoC %s %%, %s V, %s, Zellen %s-%s V%s" % (
                i + 1, p.get("socLevel"),
                p.get("totalVol", 0) / 100.0 if isinstance(p.get("totalVol"), int) else "?",
                ("%.1f °C" % ((t - 2731) / 10.0)) if isinstance(t, int) else "?",
                p.get("minVol", 0) / 100.0 if isinstance(p.get("minVol"), int) else "?",
                p.get("maxVol", 0) / 100.0 if isinstance(p.get("maxVol"), int) else "?",
                (", Zyklen %s" % p["batCycleNbr"]) if "batCycleNbr" in p else ", kein Batteriepass"))
    if methode == "Energy.GetLedger":
        for c in d.get("channels") or []:
            try:
                kwh = int(c.get("wattMinutes")) / 60000.0
            except (TypeError, ValueError):
                continue
            if kwh:
                out.append("%-16s %10.2f kWh" % (c.get("name"), kwh))
        if d.get("notReadyReason"):
            out.append("notReadyReason: %s" % d["notReadyReason"])
    return out


def zeige(ip, methode, params, ohne_maske, filt):
    if not nur_lesend(methode):
        print("%s: %s ist nicht als lesend erkannt oder gesperrt - wird nicht aufgerufen." % (ip, methode))
        return 2
    d, fehler = rpc(ip, methode, params)
    print("== %s  %s" % (kopf(ip), methode))
    if fehler:
        print("Fehler: " + fehler)
        return 1
    if not ohne_maske:
        d = maske(d)
    for z in kurzfassung(methode, d):
        print("  " + z)
    cfg = d.get("text") if isinstance(d.get("text"), str) else d.get("config")
    if methode == "Sys.GetZenconfig" and isinstance(cfg, str):
        zeilen = cfg.splitlines()
        if filt:
            zeilen = [z for z in zeilen if filt.lower() in z.lower()]
        print("\n".join(zeilen))
        return 0
    text = json.dumps(d, indent=2, ensure_ascii=False)
    if filt:
        text = "\n".join(z for z in text.splitlines() if filt.lower() in z.lower())
    print(text)
    return 0


def probe(ip):
    """Alle bekannten Befehle durchprobieren, nur Ergebnis und Feldzahl."""
    print("== %s" % kopf(ip))
    for m, info in BEFEHLE:
        d, fehler = rpc(ip, m)
        if fehler:
            st = "unbekannt" if "unknown method" in fehler.lower() else "Fehler: " + fehler
        else:
            st = "ok, %d Felder" % len(d) if isinstance(d, dict) else "ok"
        print("  %-22s %-16s %s" % (m, st, info))
        if fehler and "nicht erreichbar" in fehler:
            return 1
    return 0


def lade_speicher():
    """[(name, ip)] aus config_local.py (sonst config.py) neben diesem Programm.
    Immer per Dateipfad geladen - nie eine gleichnamige Datei aus einem
    anderen Ordner. Platzhalter (192.168.x.x) werden uebersprungen."""
    ordner = os.path.dirname(os.path.abspath(__file__))
    for name in ("config_local.py", "config.py"):
        pfad = os.path.join(ordner, name)
        if not os.path.isfile(pfad):
            continue
        spec = importlib.util.spec_from_file_location("zen_konsole_" + name[:-3], pfad)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        liste = [(str(s.get("name") or s.get("ip")), str(s.get("ip") or "").strip())
                 for s in getattr(mod, "SPEICHER", []) if isinstance(s, dict)]
        return name, [(n, ip) for n, ip in liste if ip and "x" not in ip.lower()]
    return None, []


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lesende Befehle der lokalen Zendure-Konsole (POST /rpc)")
    ap.add_argument("ziele", nargs="*", help="'liste', IP-Adresse(n) und/oder ein Befehl; "
                    "ohne IP gelten die Speicher aus config_local.py")
    ap.add_argument("--params", default="{}", help="Parameter als JSON, z. B. '{\"id\":0}'")
    ap.add_argument("--filter", default="", help="nur Zeilen mit diesem Text ausgeben")
    ap.add_argument("--ohne-maske", action="store_true", help="Seriennummern usw. NICHT maskieren (nicht teilen!)")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows-Konsole
    except (AttributeError, ValueError):
        pass

    if a.ziele == ["liste"]:
        for m, info in BEFEHLE:
            print("%-22s %s" % (m, info))
        print("\nGesperrt: " + ", ".join(sorted(GESPERRT)))
        return 0

    ips = [z for z in a.ziele if "." in z and not re.match(r"^[A-Z]", z)]
    befehle = [z for z in a.ziele if z not in ips]
    if len(befehle) > 1:
        ap.error("hoechstens ein Befehl")
    if not ips:
        datei, speicher = lade_speicher()
        if not speicher:
            print("Keine IP angegeben und keine Speicher in %s.\n"
                  "config.py als config_local.py kopieren und dort die IPs eintragen,\n"
                  "oder die IP auf der Kommandozeile angeben." % (datei or "config_local.py"))
            return 2
        ips = [ip for _n, ip in speicher]
        NAMEN.update((ip, n) for n, ip in speicher)
        print("Speicher aus %s: %s" % (datei, ", ".join("%s (%s)" % (n, ip) for n, ip in speicher)))
    try:
        params = json.loads(a.params)
    except ValueError:
        ap.error("--params ist kein gueltiges JSON")

    rc = 0
    for ip in ips:
        rc = max(rc, zeige(ip, befehle[0], params, a.ohne_maske, a.filter) if befehle else probe(ip))
    return rc


if __name__ == "__main__":
    sys.exit(main())
