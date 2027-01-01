#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
Zendure Dashboard Proxy
=======================
Kleiner lokaler Proxy, nur Python-Standardbibliothek (kein "pip install"
noetig). Loest zwei Probleme, die ein reiner Browser nicht loesen kann:

  1. CORS: die Shelly-Firmware sendet keine CORS-Header, ein direkter
     fetch() vom Dashboard zum Shelly wuerde vom Browser blockiert. Dieser
     Proxy laeuft lokal und spricht das Shelly stattdessen serverseitig an
     - dort gelten keine Browser-CORS-Regeln.
  2. Einrichtung ohne Editor: anders als frueher steht die Shelly-IP nicht
     mehr fest im Quelltext. Fehlt eine gueltige Konfiguration, liefert
     der Proxy unter "/" statt des Dashboards eine kleine Einrichtungsseite
     (IP + Script-ID, Speichern testet die Verbindung gleich mit). Das
     Ergebnis landet in "zendure_proxy_config.json" direkt neben der exe
     bzw. neben diesem Script - unter "/setup" bleibt die Seite jederzeit
     erreichbar, falls sich die Shelly-IP spaeter mal aendert (neues
     Geraet, DHCP-Wechsel).

Als exe gebaut (PyInstaller, --onefile) ist die Dashboard-HTML mit
eingebettet (siehe --add-data im build-and-release-dashboard.yml-Workflow) -
find_html() findet sie dann im temporaeren Entpack-Ordner
sys._MEIPASS. Im normalen Skriptbetrieb sucht der Proxy die HTML erst im
selben Ordner wie das Script, danach im uebergeordneten Ordner (z.B.
Script in "proxy/", Dashboard eine Ebene hoeher im Repo).
Die Konfigurationsdatei liegt dagegen bewusst NICHT dort, sondern in
app_dir() (siehe unten) - sys._MEIPASS wird bei --onefile bei jedem Start
neu angelegt und danach wieder geloescht, eine dort abgelegte config.json
waere beim naechsten Start unwiderruflich weg.

Start:
    python3 zendure_proxy.py         normal, mit Zugriffsprotokoll
    python3 zendure_proxy.py -q      leise: Startmeldung ja, Zugriffe nein
    python3 zendure_proxy.py -s      still: gar keine Ausgabe (Fehler nach stderr)
    python3 zendure_proxy.py --no-update-check
                                     nie bei GitHub nach neueren Versionen fragen
    python3 zendure_proxy.py --bericht=PFAD
                                     bericht.html der Log-Auswertung (stat/auswertung)
                                     unter /bericht_zendure ausliefern; PFAD = Datei
                                     oder Ordner. Ohne Angabe: Umgebungsvariable
                                     ZENDURE_BERICHT, sonst Suche, siehe
                                     bericht_candidates()

Das Zugriffsprotokoll ist im Normalbetrieb recht gespraechig - die Seite
fragt alle 4 Sekunden an. Zum Einrichten ist es hilfreich, im Dauerbetrieb
eher nicht.

Browser beim Start: auf einem Rechner mit Bildschirm (Windows, macOS,
Linux-Desktop, exe) oeffnet der Proxy http://localhost:8000/ automatisch.
Ohne Bildschirm (Synology-Aufgabe, Docker/Home Assistant, SSH) laesst er
das bleiben - dort wuerde es nichts bringen oder im schlechtesten Fall
einen Konsolenbrowser starten. Erzwingen bzw. abschalten:
    python3 zendure_proxy.py --browser      immer oeffnen
    python3 zendure_proxy.py --no-browser   nie oeffnen

Beenden: Strg+C im Terminal.

Anpassen falls noetig: PORT, BIND_ADDRESS weiter unten. SHELLY_IP und
SHELLY_SCRIPT_ID nicht mehr hier eintragen - das erledigt die
Einrichtungsseite unter /setup.
"""

import base64
import collections
import http.server
import json
import os
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import atexit
import datetime
import re
import signal
import threading
import time

# ThingSpeak-Upload ist optional: fehlt ts_bridge.py, laeuft der Proxy
# ganz normal weiter, nur ohne /thingspeak, /thingsboard und ohne Mitlesen.
try:
    import ts_bridge
except ImportError:
    ts_bridge = None

# Entlade-Zeitplan ebenfalls optional: fehlt zeitplan.py, gibt es kein
# /zeitplan und /schedule, sonst laeuft alles wie gehabt.
try:
    import zeitplan
except ImportError:
    zeitplan = None

# Strompreis (Boerse, Day-Ahead) ebenfalls optional: fehlt preise.py, gibt es
# kein /preise und /prices (ab 8.2.0). Schaltet nie selbst: Mit "Schalten"
# (ab 8.8.0, ab Werk aus) setzt zeitplan.py die Entscheidungen um.
try:
    import preise
except ImportError:
    preise = None

# Berichtsstatistik ebenfalls optional (ab 8.10.0): fehlt statistik.py, gibt es
# kein /statistik; der Bericht wird dann wie bisher nur gesucht.
try:
    import statistik
except ImportError:
    statistik = None

# Speicherkonsole ebenfalls optional (ab 9.4.0): fehlen konsole.py oder zen_konsole.py,
# gibt es kein /konsole. Liest nur, und nur auf Abruf.
try:
    import konsole
    if not konsole.verfuegbar():
        konsole = None
except ImportError:
    konsole = None

# Versionsstand des Proxys. Proxy und Dashboard tragen dieselbe Nummer,
# unabhaengig vom Shelly-Script (ab 5.0.0, siehe CHANGELOG_dashboard.md).
# APP_TYPE ist ein fester Bezeichner fuer versions.json (Manifest-Workflow).
# ts_bridge.py, zeitplan.py, preise.py, statistik.py und konsole.py tragen dieselbe Nummer als VERSION
# (ab 6.2.2, preise.py ab 8.2.0, statistik.py ab 8.10.0, konsole.py ab 9.4.0) - bei jeder neuen Version alle mitziehen.
APP_TYPE = "zdmc-proxy"
APP_VERSION = "9.5.1"
APP_CHANGELOG = "CHANGELOG_dashboard.md"

# ---------------------------------------------------------------
# Konfiguration - hier anpassen
# ---------------------------------------------------------------
PORT = 8000

# "0.0.0.0" = auf allen Netzwerk-Schnittstellen lauschen (von jedem Rechner
# im selben Netz erreichbar). Fuer "nur dieser Rechner" stattdessen wieder
# "localhost" eintragen.
BIND_ADDRESS = "0.0.0.0"

# Ausgabefreudigkeit. Laesst sich beim Start ueberschreiben:
#   -q / --quiet    kein Zugriffsprotokoll, Startmeldung bleibt
#   -s / --silent   gar keine Ausgabe
# Fehler gehen unabhaengig davon immer nach stderr - ein stiller Proxy, der
# einen kaputten Port verschweigt, waere schwer zu diagnostizieren.
QUIET = False
SILENT = False

# Browser beim Start oeffnen: None = automatisch (nur mit Bildschirm),
# True = immer (--browser), False = nie (--no-browser).
OPEN_BROWSER = None

# Das Dashboard (seit 4.0.0 das neue Design). Das klassische Dashboard
# (zendure-dashboard.html, /klassisch) ist seit 5.5.0 entfernt - /klassisch
# leitet auf die Startseite weiter.
HTML_FILENAME = "zendure-dashboard-neu.html"
# Bericht der Log-Auswertung (stat/auswertung/analyse.py), Adresse /bericht_zendure.
# BERICHT_PATH: --bericht=PFAD, sonst Umgebungsvariable ZENDURE_BERICHT.
BERICHT_FILENAME = "bericht.html"
BERICHT_PATH = None
CONFIG_FILENAME = "zendure_proxy_config.json"

# Update-Pruefung: der Proxy holt versions.json (vom GitHub-Workflow
# "Versions-Manifest" erzeugt) beim Start und danach alle 12 Stunden, im
# Hintergrund - keine Anfrage an das Dashboard wartet darauf. Ohne Internet
# bleibt einfach der letzte Stand (auch ueber einen Neustart, Datei in
# data_dir()) bzw. nichts; der Proxy laeuft normal weiter.
# Abschalten: --no-update-check (dann geht keine Anfrage an GitHub).
MANIFEST_URL = "https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/manifest/versions.json"
UPDATE_CHECK = True
VERSIONS_CACHE_FILENAME = "zendure_versions_cache.json"
VERSIONS_TTL_OK = 12 * 3600
VERSIONS_TTL_FEHLER = 1800
VERSIONS_TIMEOUT = 8
# Nur diese Eintraege gibt /versions weiter (Dashboard braucht nicht alles).
VERSIONS_TYPES = ("zdmc-zendash-watch", "zdmc-dashboard", "zdmc-proxy",
                  "zdmc-controller", "zdmc-configurator")
VERSIONS_LOCK = threading.Lock()
VERSIONS = {"manifest": None, "geholt": 0.0, "ok": False, "laeuft": False, "fehler": None}

# Fehlerzaehler fuer Anfragen an den Shelly (nur im Speicher, beginnt um
# Mitternacht und bei jedem Start neu). Das Dashboard liest ihn ueber
# /proxy_fehler und zeigt ihn im Fuss der Seite.
#   timeout        Shelly hat nicht innerhalb von TIMEOUT s geantwortet
#   unreachable    keine Verbindung (aus, WLAN weg, falsche IP ...)
#   shelly         Shelly hat mit einem Fehlerstatus geantwortet
FEHLER_LOCK = threading.Lock()
FEHLER = {"tag": None, "timeout": 0, "unreachable": 0, "shelly": 0, "letzter": None}


def fehler_merken(art, endpoint, grund):
    now = time.localtime()
    tag = time.strftime("%Y-%m-%d", now)
    with FEHLER_LOCK:
        if FEHLER["tag"] != tag:
            FEHLER.update({"tag": tag, "timeout": 0, "unreachable": 0, "shelly": 0, "letzter": None})
        FEHLER[art] += 1
        FEHLER["letzter"] = {"zeit": time.strftime("%H:%M:%S", now), "art": art,
                             "endpoint": endpoint, "grund": grund}
    # Auch mit -q protokollieren (Home-Assistant-App), nur --silent schweigt
    say("[proxy] Fehler bei {}: {} ({})".format(endpoint, art, grund))


# Bedienung im Dashboard protokollieren (ab 6.3.0): Jede Aenderung, die ueber
# den Proxy laeuft (kvs_set_api, Einrichtung, Cloud, Einspeisung), als eine
# lesbare Zeile - auch mit -q, damit sie im Protokoll der Home-Assistant-App
# steht. Ohne Adressen und Schluessel. Geraetenamen aus den config_api-
# Antworten, die ohnehin durch den Proxy laufen.
GERAETE_NAMEN = {}
RE_KVS_DEV = re.compile(r"^zdmc_dev(\d+)_(\w+)$")
OFFGRID_TEXT = {0: "EIN", 1: "Oeko", 2: "AUS"}


def namen_merken(body):
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, AttributeError):
        return
    for d in (data.get("devices") or []) if isinstance(data, dict) else []:
        if isinstance(d, dict) and isinstance(d.get("id"), int) and d.get("label"):
            GERAETE_NAMEN[d["id"]] = str(d["label"])[:40]
    hems_ips_merken(data)


# ---------------------------------------------------------------------------
# HEMS-Status der Speicher (ab 8.11.0)
#
# Neuere Firmware hat eine lokale Konsole. Ueber POST /rpc mit der Methode
# HEMS.GetLcnStatus liefert sie u. a. "sysState": 0 = Geraet nicht in HEMS,
# jeder andere Wert = Geraet aktiv in HEMS eingebunden (Zendure regelt mit).
# Nur zur Anzeige im Dashboard. Abgefragt wird nur, wenn das Dashboard /hems
# holt, hoechstens alle HEMS_TTL Sekunden, Geraet fuer Geraet. Antwortet ein
# Geraet nicht, bleibt der letzte Stand. Ohne Konsole (aeltere Firmware: HTTP 404
# oder kein sysState) meldet /hems "unsupported", das Dashboard zeigt das unter
# Details (ab 8.11.1). Die IPs kommen aus config_api. Die Diagnose fragt frisch.
# ---------------------------------------------------------------------------
HEMS_TTL = 300
HEMS_TIMEOUT = 3
HEMS_MAX_BYTES = 8192
HEMS_LOCK = threading.Lock()
HEMS = {"ips": {}, "geraete": {}, "geholt": 0.0, "laeuft": False}
# Namen der Zustaende, wie die Konsole des Geraets sie zeigt (nur Anzeige)
HEMS_NAMEN = (
    "HEMS_STATE_NOT_IN_HEMS",
    "HEMS_STATE_CLOUD_CTRL",
    "HEMS_SLAVE_NONE_CTRL",
    "HEMS_MASTER_LCN_METER_CTRL_SURPLUS",
    "HEMS_MASTER_LCN_METER_CTRL_SURPLUS_ONLY_CHARGE",
    "HEMS_MASTER_LCN_TS_CTRL_CHARGE",
    "HEMS_MASTER_LCN_TS_CTRL_DISCHARGE",
)
RE_IPV4 = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def hems_ips_merken(data):
    """IPs der Speicher aus config_api. Aendert sich die Liste, wird beim
    naechsten /hems sofort neu gefragt."""
    ips = {}
    for d in (data.get("devices") or []) if isinstance(data, dict) else []:
        if isinstance(d, dict) and isinstance(d.get("id"), int) and isinstance(d.get("ip"), str):
            ip = d["ip"].strip()
            if RE_IPV4.match(ip):
                ips[d["id"]] = ip
    with HEMS_LOCK:
        if ips != HEMS["ips"]:
            HEMS["ips"] = ips
            HEMS["geholt"] = 0.0
            HEMS["geraete"] = {k: v for k, v in HEMS["geraete"].items() if k in ips}


def _hems_abfrage(ip):
    """sysState und hemsId eines Speichers. Gibt ein Dict zurueck; ohne
    gueltige Antwort {"sysState": None, "error": ...}."""
    req = urllib.request.Request(
        "http://{}/rpc".format(ip), data=b'{"method":"HEMS.GetLcnStatus"}',
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=HEMS_TIMEOUT) as resp:
            d = json.loads(resp.read(HEMS_MAX_BYTES).decode("utf-8"))
    except urllib.error.HTTPError as e:
        # ab 8.11.1: 404/405/501 = Firmware ohne lokale Konsole (nicht abfragbar)
        return {"sysState": None, "error": "HTTP {}".format(e.code), "unsupported": e.code in (404, 405, 501)}
    except ValueError:
        return {"sysState": None, "error": "Antwort kein JSON", "unsupported": True}
    except Exception:
        return {"sysState": None, "error": "keine Antwort"}
    s = d.get("sysState") if isinstance(d, dict) else None
    if not isinstance(s, int) or isinstance(s, bool):
        return {"sysState": None, "error": "kein sysState", "unsupported": True}
    hid = d.get("hemsId")
    return {"sysState": s, "inHems": s != 0,
            "name": HEMS_NAMEN[s] if 0 <= s < len(HEMS_NAMEN) else None,
            "hemsId": hid if isinstance(hid, int) and not isinstance(hid, bool) else None}


def hems_holen():
    """Alle Speicher nacheinander fragen; Wechsel in oder aus HEMS ins Protokoll."""
    try:
        with HEMS_LOCK:
            ips = dict(HEMS["ips"])
        neu = {}
        for gid in sorted(ips):
            neu[gid] = _hems_abfrage(ips[gid])
        with HEMS_LOCK:
            alt = HEMS["geraete"]
            for gid, x in neu.items():
                vorher = (alt.get(gid) or {}).get("inHems")
                if x.get("sysState") is not None and vorher is not None and vorher != x["inHems"]:
                    say("HEMS: {} {} (sysState {})".format(
                        GERAETE_NAMEN.get(gid, "Geraet {}".format(gid)),
                        "jetzt in HEMS eingebunden" if x["inHems"] else "nicht mehr in HEMS",
                        x["sysState"]))
                if x.get("sysState") is None and (alt.get(gid) or {}).get("sysState") is not None:
                    # Aussetzer: letzten bekannten Stand behalten, Fehler dazuschreiben
                    x = dict(alt[gid], error=x.get("error"))
                neu[gid] = x
            HEMS["geraete"] = neu
            HEMS["geholt"] = time.time()
    finally:
        with HEMS_LOCK:
            HEMS["laeuft"] = False


def hems_stand():
    """Antwort fuer /hems; stoesst bei Bedarf eine neue Abfrage an."""
    with HEMS_LOCK:
        faellig = HEMS["ips"] and not HEMS["laeuft"] and time.time() - HEMS["geholt"] >= HEMS_TTL
        if faellig:
            HEMS["laeuft"] = True
        geraete = {str(k): v for k, v in HEMS["geraete"].items()}
        geholt = HEMS["geholt"]
    if faellig:
        threading.Thread(target=hems_holen, name="hems", daemon=True).start()
    return {"devices": geraete,
            "fetched": (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(geholt)) if geholt else None)}


# ---------------------------------------------------------------------------
# Alle Werte eines Speichers (ab 9.1.0)
#
# Das Dashboard holt /report?dev=<id> nur, solange sein Fenster "Alle Werte"
# offen ist: beim Oeffnen und dann alle 32 s. Der Proxy fragt den Speicher
# (GET /properties/report) nur auf diese Anfrage, nie von sich aus. Nur Geraete-
# IDs aus config_api, keine freie Adresse. Zwischenspeicher je Geraet REPORT_TTL
# Sekunden (mehrere Browser teilen ihn), hoechstens eine Abfrage je Geraet
# gleichzeitig. Antwortet der Speicher nicht, kommt der letzte Stand mit Alter
# und Fehler. Nichts wird dauerhaft gespeichert, nichts ins Protokoll.
# ---------------------------------------------------------------------------
REPORT_TTL = 25
REPORT_TIMEOUT = 4
REPORT_MAX_BYTES = 16384
REPORT_LOCK = threading.Lock()
REPORT = {}  # id -> {"report": dict|None, "geholt": float, "fehler": str|None, "lock": Lock}


def _report_abfrage(ip):
    """Report eines Speichers als Dict, sonst (None, Fehlertext)."""
    try:
        with urllib.request.urlopen("http://{}/properties/report".format(ip), timeout=REPORT_TIMEOUT) as resp:
            roh = resp.read(REPORT_MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        return None, "HTTP {}".format(e.code)
    except Exception:
        return None, "keine Antwort"
    if len(roh) > REPORT_MAX_BYTES:
        return None, "Antwort zu gross"
    try:
        d = json.loads(roh.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None, "Antwort kein JSON"
    if not isinstance(d, dict) or not isinstance(d.get("properties"), dict):
        return None, "kein Report"
    return d, None


def report_stand(gid):
    """Antwort fuer /report?dev=<id>; None, wenn die ID nicht bekannt ist."""
    with HEMS_LOCK:
        ips = dict(HEMS["ips"])
    ip = ips.get(gid)
    if ip is None:
        return None
    with REPORT_LOCK:
        e = REPORT.get(gid)
        if e is None or e.get("ip") != ip:
            e = REPORT[gid] = {"report": None, "geholt": 0.0, "fehler": None, "lock": threading.Lock(), "ip": ip}
        # Eintraege von Geraeten, die nicht mehr in config_api stehen, verwerfen
        for alt in [k for k in REPORT if k not in ips]:
            del REPORT[alt]
    with e["lock"]:
        # Wer auf eine laufende Abfrage gewartet hat, bekommt deren Ergebnis
        if time.time() - e["geholt"] >= REPORT_TTL:
            d, fehler = _report_abfrage(ip)
            e["fehler"] = fehler
            e["geholt"] = time.time()
            if d is not None:
                e["report"] = d
                e["stand"] = e["geholt"]
        stand = e.get("stand")
        return {"report": e["report"],
                "alter": int(time.time() - stand) if stand else None,
                "fehler": e["fehler"]}


def _zahl(v):
    try:
        f = float(v)
        return int(f) if f == int(f) else f
    except (TypeError, ValueError):
        return v


def bedienung_zeilen(data):
    """Lesbare Zeilen fuer einen kvs_set_api-Aufruf (ein dict Key -> Wert)."""
    zeilen, geraete = [], {}
    for k, v in data.items():
        m = RE_KVS_DEV.match(str(k))
        if m:
            geraete.setdefault(int(m.group(1)), {})[m.group(2)] = _zahl(v)
        elif k == "zdmc_setpoint":
            zeilen.append("Sollwert {} W".format(_zahl(v)))
        elif k == "zdmc_dischargeFixed":
            zeilen.append("Fix-Entladung " + ("aus" if _zahl(v) == 0 else "{} W".format(_zahl(v))))
        elif k == "zdmc_dischargeResetMargin":
            zeilen.append("Entlade-Sperre {} %".format(_zahl(v)))
        else:
            zeilen.append("{} = {}".format(k, v))
    for i, f in sorted(geraete.items()):
        teile = []
        il = f.get("inputLimit")
        if il is not None and il != 0 and f.get("dischargeAllowed") == 0 and f.get("reverse") == 0:
            teile.append("Manuelles Laden gestartet ({} W)".format(il))
            f = {k: v for k, v in f.items() if k not in ("inputLimit", "dischargeAllowed", "reverse")}
        elif il == 0 and len(f) == 1:
            teile.append("Manuelles Laden beendet")
            f = {}
        for feld, v in f.items():
            if feld == "dischargeAllowed":
                teile.append("Entladen erlaubt " + ("an" if v else "aus"))
            elif feld == "reverse":
                teile.append("Laden vom Netz erlaubt " + ("an" if v else "aus"))
            elif feld == "inputLimit":
                teile.append("Ladeleistung {} W".format(v))
            elif feld == "minSoc":
                teile.append("Reserve {} %".format(v))
            elif feld == "gridOffMode":
                teile.append("Offgrid " + OFFGRID_TEXT.get(v, str(v)))
            else:
                teile.append("{} = {}".format(feld, v))
        zeilen.append("{}: {}".format(GERAETE_NAMEN.get(i) or "Geraet {}".format(i), ", ".join(teile)))
    return zeilen


def bedienung_protokollieren(query, status, body):
    """Nach einem kvs_set_api-Aufruf ueber den Proxy: Zeilen mit Ergebnis."""
    try:
        data = json.loads(urllib.parse.parse_qs(query).get("data", [""])[0])
        if not isinstance(data, dict) or not data:
            return
        ok = False
        if status == 200:
            try:
                ok = json.loads(body.decode("utf-8")).get("success") is True
            except (ValueError, UnicodeDecodeError, AttributeError):
                ok = False
        nachsatz = "" if ok else (" - nicht vollstaendig uebernommen" if status == 200
                                  else " - nicht uebernommen (HTTP {})".format(status))
        for z in bedienung_zeilen(data):
            say_always("[dashboard] " + z + nachsatz)
    except Exception:
        pass                                  # Protokoll darf die Antwort nie stoeren


# Standort des Dashboard-Shellys fuer Sonnenauf-/-untergang im neuen Design.
# Gelesen ueber die Firmware-RPC Sys.GetConfig (nicht ueber das Script -
# kostet dort keinen Speicher), einmal pro Tag; bei Fehler neuer Versuch
# fruehestens nach 10 Minuten. Behalten werden nur Breite und Laenge.
STANDORT_LOCK = threading.Lock()
STANDORT = {"lat": None, "lon": None, "geholt": 0.0, "ok": False}
STANDORT_TTL_OK = 24 * 3600
STANDORT_TTL_FEHLER = 600


def standort_holen(neu=False):
    """{"lat", "lon"} des Dashboard-Shellys, None ohne Standort. neu (Diagnose,
    ab 7.7.1): ein gemerktes "kein Standort" nicht nutzen, sondern neu fragen -
    so greift ein eben im Shelly eingetragener Standort sofort."""
    now = time.time()
    with STANDORT_LOCK:
        alter = now - STANDORT["geholt"]
        frisch = not (neu and STANDORT["lat"] is None)
        if frisch and STANDORT["geholt"] and alter < (STANDORT_TTL_OK if STANDORT["ok"] else STANDORT_TTL_FEHLER):
            return {"lat": STANDORT["lat"], "lon": STANDORT["lon"]}
        STANDORT["geholt"] = now   # auch bei Fehler: nicht bei jedem Aufruf neu fragen
    lat = lon = None
    ok = False
    if is_configured():
        try:
            url = "http://{}/rpc/Sys.GetConfig".format(CONFIG["shelly_ip"])
            with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
                loc = (json.loads(resp.read().decode("utf-8")) or {}).get("location") or {}
            lat, lon = loc.get("lat"), loc.get("lon")
            if not (isinstance(lat, (int, float)) and isinstance(lon, (int, float))
                    and -90 <= lat <= 90 and -180 <= lon <= 180):
                lat = lon = None
            ok = True   # Antwort da; Standort kann trotzdem fehlen (dann null)
        except Exception as e:
            say("[proxy] Standort nicht lesbar: {}".format(e))
    with STANDORT_LOCK:
        STANDORT.update({"lat": lat, "lon": lon, "ok": ok})
    return {"lat": lat, "lon": lon}


# ---------------------------------------------------------------
# Einspeisung im Haushalt (ab 5.7.0, bis zu vier Shellys ab 9.2.0)
# ---------------------------------------------------------------
# Bis zu vier Shellys messen eine zusaetzliche Einspeisung (Wechselrichter,
# Balkonkraftwerk). Der Proxy fragt sie direkt ab (nicht ueber das Script),
# nur wenn das Dashboard im Energiefluss danach fragt. Je Quelle zaehlt der
# Betrag der Leistung (Vorzeichen je nach Shelly-Generation verschieden),
# unter EINSP_SCHWELLE_W gilt 0; erreichbare Quellen werden addiert.
# Gespeichert in EINSP_FILENAME neben der Proxy-Konfiguration.
EINSP_FILENAME = "zendure_einspeisung_config.json"
EINSP_MAX_QUELLEN = 4
EINSP_NAME_MAX = 24
EINSP_SCHWELLE_W = 5
EINSP_TIMEOUT = 2.5
EINSP_CACHE_S = 2.0      # mehrere Browser teilen sich eine Messung
EINSP_LOCK = threading.Lock()
EINSP = {"aktiv": False, "name": "", "ips": []}
EINSP_GEN = {}           # IP -> 1 (Gen1, /status) oder 2 (RPC, ab Gen2)
EINSP_MESSUNG = {"zeit": 0.0, "wert": None}


def einspeisung_pfad():
    return os.path.join(data_dir(), EINSP_FILENAME)


def einspeisung_pruefen(data):
    """Eingabe der Einstellungsseite pruefen. Gibt (cfg, fehler) zurueck."""
    if not isinstance(data, dict):
        return None, "Ungültige Daten"
    aktiv = data.get("aktiv") is True
    name = str(data.get("name") or "").strip()[:EINSP_NAME_MAX]
    ips = []
    roh = data.get("ips") if isinstance(data.get("ips"), list) else []
    for ip in roh[:EINSP_MAX_QUELLEN]:
        ip = str(ip or "").strip()
        if not ip:
            continue
        if not IP_PATTERN.match(ip) or any(int(t) > 255 for t in ip.split(".")):
            return None, "Das sieht nicht nach einer IPv4-Adresse aus: " + ip
        if ip not in ips:
            ips.append(ip)
    return {"aktiv": aktiv, "name": name, "ips": ips}, None


def einspeisung_laden():
    global EINSP
    try:
        with open(einspeisung_pfad(), "r", encoding="utf-8") as f:
            cfg, fehler = einspeisung_pruefen(json.load(f))
        if cfg is not None:
            with EINSP_LOCK:
                EINSP = cfg
    except (OSError, ValueError):
        pass   # keine oder kaputte Datei: Funktion bleibt aus


def einspeisung_speichern(data):
    """Pruefen, bei eingeschalteter Funktion jede Adresse testweise abfragen,
    dann speichern. Gibt ein Ergebnis fuer POST /einspeisung zurueck:
    {ok, error, code, ip, test}. code: "ip" (Format), "unreach" (keine Antwort),
    "nopower" (antwortet, aber ohne Leistungswert). test: Leistung je Adresse."""
    global EINSP
    cfg, fehler = einspeisung_pruefen(data)
    if cfg is None:
        if ": " in fehler:
            return {"ok": False, "error": fehler, "code": "ip", "ip": fehler.rsplit(": ", 1)[-1]}
        return {"ok": False, "error": fehler, "code": "data"}
    test = []
    if cfg["aktiv"] and cfg["ips"]:
        with EINSP_LOCK:
            EINSP_GEN.clear()               # Typ frisch erkennen
        ergebnisse = _einsp_alle(cfg["ips"], _einsp_abfrage)
        for ip, erg in zip(cfg["ips"], ergebnisse):
            w, code = erg if erg else (None, "unreach")
            if code == "unreach":
                return {"ok": False, "code": code, "ip": ip,
                        "error": "Shelly unter {} nicht erreichbar".format(ip)}
            if code == "nopower":
                return {"ok": False, "code": code, "ip": ip,
                        "error": "Shelly unter {} liefert keine Leistung".format(ip)}
            test.append(w)
    tmp = einspeisung_pfad() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    os.replace(tmp, einspeisung_pfad())
    with EINSP_LOCK:
        EINSP = cfg
        EINSP_MESSUNG.update({"zeit": 0.0, "wert": None})
    return {"ok": True, "error": None, "test": test}


def shelly_url(ip, pfad):
    """Adresse einer Abfrage an einen Shelly. Eigene Funktion, damit die Tests
    die Shellys auf einen lokalen Mock umlenken koennen (ab 9.2.0)."""
    return "http://{}{}".format(ip, pfad)


def _einsp_json(url, timeout=EINSP_TIMEOUT):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _mehrkanal(st, praefix):
    """True, wenn der Shelly neben Kanal 0 weitere Kanaele dieser Art hat."""
    return isinstance(st, dict) and (praefix + ":1") in st


def _einsp_feld_rpc(st):
    """Leistung aus Shelly.GetStatus (Gen2+). Kanal 0; Dreiphasen-Zaehler: Summe.
    Gibt (w, feld, hinweis) zurueck, w None ohne bekanntes Leistungsfeld.
    hinweis: "kanal0" (Mehrkanal-Geraet, nur Kanal 0), "summe3" (3 Phasen) oder None."""
    if not isinstance(st, dict):
        return None, None, None
    for key, feld in (("switch:0", "apower"), ("pm1:0", "apower"),
                      ("em1:0", "act_power"), ("em:0", "total_act_power"),
                      ("cover:0", "apower")):
        v = (st.get(key) or {}).get(feld)
        if isinstance(v, (int, float)):
            if key == "em:0":
                hinweis = "summe3"
            else:
                hinweis = "kanal0" if _mehrkanal(st, key.split(":")[0]) else None
            return float(v), key, hinweis
    return None, None, None


def _einsp_feld_gen1(st):
    """Leistung aus /status (Gen1). meters[0]; emeters: 3 Phasen (3EM) addiert,
    sonst Kanal 0. Rueckgabe wie _einsp_feld_rpc()."""
    if not isinstance(st, dict):
        return None, None, None
    em = st.get("emeters")
    if isinstance(em, list) and em:
        werte = [e.get("power") for e in em if isinstance(e, dict) and isinstance(e.get("power"), (int, float))]
        if werte:
            if len(em) == 3:
                return float(sum(werte)), "emeters", "summe3"
            return float(werte[0]), "emeters[0]", "kanal0" if len(em) > 1 else None
    m = st.get("meters")
    if isinstance(m, list) and m and isinstance(m[0], dict) and isinstance(m[0].get("power"), (int, float)):
        return float(m[0]["power"]), "meters[0]", "kanal0" if len(m) > 1 else None
    return None, None, None


def _einsp_leistung_rpc(st):
    """Nur die Leistung (fuer bestehende Aufrufer und Tests)."""
    return _einsp_feld_rpc(st)[0]


def _einsp_leistung_gen1(st):
    return _einsp_feld_gen1(st)[0]


def _einsp_lesen(ip, timeout=EINSP_TIMEOUT):
    """Eine Quelle abfragen. Gibt ein dict zurueck: w = Leistung in W (Betrag,
    unter EINSP_SCHWELLE_W = 0) oder None; code None, "unreach" (keine Antwort)
    oder "nopower" (antwortet, aber ohne bekanntes Leistungsfeld); feld und
    hinweis wie _einsp_feld_rpc(); gen 1 oder 2."""
    aus = {"w": None, "code": None, "feld": None, "hinweis": None, "gen": None}
    gen = EINSP_GEN.get(ip)   # beim ersten Mal unbekannt: erst RPC, dann Gen1
    w = None
    erreicht = False
    if gen != 1:
        try:
            w, feld, hinweis = _einsp_feld_rpc(_einsp_json(shelly_url(ip, "/rpc/Shelly.GetStatus"), timeout))
            erreicht = True
        except urllib.error.HTTPError:
            erreicht = True       # antwortet, aber ohne RPC: Gen1 versuchen
        except Exception:
            aus["code"] = "unreach"
            return aus
        if w is not None:
            EINSP_GEN[ip] = 2
            aus["gen"] = 2
        elif gen == 2:
            aus.update({"code": "nopower", "gen": 2})
            return aus
    if w is None:
        try:
            w, feld, hinweis = _einsp_feld_gen1(_einsp_json(shelly_url(ip, "/status"), timeout))
        except urllib.error.HTTPError:
            aus["code"] = "nopower"
            return aus
        except Exception:
            aus["code"] = "nopower" if erreicht else "unreach"
            return aus
        if w is None:
            aus["code"] = "nopower"
            return aus
        EINSP_GEN[ip] = 1
        aus["gen"] = 1
    w = abs(w)
    aus.update({"w": 0 if w < EINSP_SCHWELLE_W else int(round(w)), "feld": feld, "hinweis": hinweis})
    return aus


def _einsp_abfrage(ip):
    """Eine Quelle abfragen. Gibt (w, code) zurueck, siehe _einsp_lesen()."""
    erg = _einsp_lesen(ip)
    return erg["w"], erg["code"]


def _einsp_quelle(ip):
    """Leistung in W oder None, wenn nicht erreichbar/lesbar."""
    return _einsp_abfrage(ip)[0]


def _einsp_alle(ips, fn):
    """fn(ip) fuer alle Adressen parallel; Ergebnisse in Reihenfolge der Adressen."""
    werte = [None] * len(ips)

    def hole(i, ip):
        werte[i] = fn(ip)

    threads = [threading.Thread(target=hole, args=(i, ip), daemon=True) for i, ip in enumerate(ips)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(EINSP_TIMEOUT * 2 + 1)
    return werte


def einspeisung_messen():
    """Alle Quellen parallel abfragen; Ergebnis kurz zwischenspeichern."""
    with EINSP_LOCK:
        cfg = dict(EINSP)
        if not cfg["aktiv"] or not cfg["ips"]:
            return None
        m = EINSP_MESSUNG
        if m["wert"] is not None and time.time() - m["zeit"] < EINSP_CACHE_S:
            return m["wert"]
    werte = _einsp_alle(cfg["ips"], _einsp_quelle)
    online = [w for w in werte if w is not None]
    wert = {"power": sum(online) if online else None, "online": len(online), "anzahl": len(werte)}
    with EINSP_LOCK:
        EINSP_MESSUNG.update({"zeit": time.time(), "wert": wert})
    return wert


def einspeisung_stand(messen, detail=False):
    """Antwort fuer GET /einspeisung: Einstellung, mit messen=True auch die Leistung.
    detail=True (Seite /setup, ab 9.2.0): je Adresse Typ, Leistungsfeld und Leistung,
    auch wenn die Anzeige im Energiefluss aus ist."""
    with EINSP_LOCK:
        out = {"aktiv": EINSP["aktiv"], "name": EINSP["name"], "ips": list(EINSP["ips"]),
               "max": EINSP_MAX_QUELLEN}
    out["messung"] = einspeisung_messen() if messen else None
    if detail:
        out["quellen"] = _einsp_alle(out["ips"], shelly_beschreiben)
    return out


# ---------------------------------------------------------------
# Shellys im Netz suchen (ab 9.2.0, Seite /setup)
# ---------------------------------------------------------------
# Nur auf Knopfdruck. Fragt im /24-Netz des Dashboard-Shellys (sonst des
# Proxys) jede Adresse mit GET /shelly ab - das beantwortet jeder Shelly ohne
# Passwort. Nur private Netze, immer genau /24. Treffer mit Leistung lesen;
# laeuft auf einem Gen2-Shelly das zendash-Script, kann er als Dashboard-Shelly
# uebernommen werden. Nur Standardbibliothek (Python 3.8 reicht).
SUCHE_TIMEOUT = 1.0
SUCHE_PARALLEL = 32
SUCHE_CACHE_S = 60
SUCHE_LOCK = threading.Lock()
SUCHE_LETZTE = {"netz": None, "zeit": 0.0, "ergebnis": None}
RE_NETZ = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?:\.\d{1,3})?(?:/24)?$")

# Bekannte Gen1-Typen (Feld "type" in /shelly) - sonst steht der Code da
GEN1_TYPEN = {
    "SHPLG-S": "Plug S", "SHPLG-1": "Plug", "SHPLG2-1": "Plug", "SHPLG-U1": "Plug US",
    "SHSW-1": "1", "SHSW-PM": "1PM", "SHSW-L": "1L", "SHSW-21": "2", "SHSW-25": "2.5",
    "SHSW-44": "4Pro", "SHEM": "EM", "SHEM-3": "3EM", "SHUNI-1": "UNI",
    "SHDM-1": "Dimmer", "SHDM-2": "Dimmer 2",
}


def _privat(a, b):
    return a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)


def suche_netz_pruefen(text):
    """'192.168.1', '192.168.1.0', '192.168.1.0/24' oder eine Adresse darin ->
    '192.168.1' (die ersten drei Zahlen). None, wenn kein privates /24-Netz."""
    m = RE_NETZ.match(str(text or "").strip())
    if not m:
        return None
    a, b, c = (int(x) for x in m.groups())
    if a > 255 or b > 255 or c > 255 or not _privat(a, b):
        return None
    return "{}.{}.{}".format(a, b, c)


def _eigene_ip():
    """Adresse des Proxys im LAN (Route ins Netz, es wird nichts gesendet)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        finally:
            s.close()
    except OSError:
        return None


def suche_netz_vorschlag():
    """Netz fuer die Suche: das des Dashboard-Shellys, sonst das des Proxys."""
    for ip in (CONFIG.get("shelly_ip"), _eigene_ip()):
        netz = suche_netz_pruefen(ip)
        if netz:
            return netz
    return None


def _typ_lesbar(app):
    """'PlusPlugS' -> 'Plus Plug S', 'Pro3EM' -> 'Pro 3EM'."""
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", str(app or "")).strip()


def _shelly_kennung(ip, timeout):
    """GET /shelly. Gibt dict {gen, typ, name, auth} oder None (kein Shelly)."""
    try:
        d = _einsp_json(shelly_url(ip, "/shelly"), timeout)
    except Exception:
        return None
    if not isinstance(d, dict):
        return None
    gen = d.get("gen")
    if isinstance(gen, int) and gen >= 2:
        typ = _typ_lesbar(d.get("app")) or str(d.get("model") or "")
        return {"gen": gen, "typ": typ, "name": str(d.get("name") or ""), "auth": bool(d.get("auth_en"))}
    if isinstance(d.get("type"), str):
        typ = GEN1_TYPEN.get(d["type"], d["type"]) + " (Gen1)"
        aus = {"gen": 1, "typ": typ, "name": "", "auth": bool(d.get("auth"))}
        if not aus["auth"]:
            try:
                st = _einsp_json(shelly_url(ip, "/settings"), timeout)
                aus["name"] = str((st or {}).get("name") or "")
            except Exception:
                pass
        return aus
    return None


def _dashboard_script(ip, timeout):
    """Script-ID des laufenden zendash-Scripts auf einem Gen2-Shelly oder None."""
    try:
        d = _einsp_json(shelly_url(ip, "/rpc/Script.List"), timeout)
    except Exception:
        return None
    for sc in (d or {}).get("scripts") or []:
        if not isinstance(sc, dict) or not sc.get("running") or not isinstance(sc.get("id"), int):
            continue
        try:
            api = _einsp_json(shelly_url(ip, "/script/{}/config_api".format(sc["id"])), timeout + 1)
        except Exception:
            continue
        if isinstance(api, dict) and "devices" in api:
            return sc["id"]
    return None


def shelly_beschreiben(ip, timeout=EINSP_TIMEOUT, mit_script=False, k=None):
    """Alles, was /setup zu einem Shelly zeigt: Typ, Name, Leistung, Feld.
    shelly False, wenn unter der Adresse kein Shelly antwortet. k: schon
    gelesene Kennung aus _shelly_kennung() (spart bei der Suche eine Anfrage)."""
    if k is None:
        k = _shelly_kennung(ip, timeout)
    if k is None:
        return {"ip": ip, "shelly": False, "code": "unreach"}
    aus = {"ip": ip, "shelly": True, "gen": k["gen"], "typ": k["typ"], "name": k["name"],
           "auth": k["auth"], "w": None, "feld": None, "hinweis": None, "code": None, "script": None}
    if k["auth"]:
        aus["code"] = "auth"
        return aus
    with EINSP_LOCK:
        EINSP_GEN[ip] = 1 if k["gen"] == 1 else 2
    erg = _einsp_lesen(ip, timeout)
    aus.update({"w": erg["w"], "feld": erg["feld"], "hinweis": erg["hinweis"], "code": erg["code"]})
    if mit_script and k["gen"] >= 2:
        aus["script"] = _dashboard_script(ip, timeout)
    return aus


def shellys_suchen(netz_text=None):
    """Sucht im /24-Netz. Gibt {ok, netz, dauer_s, treffer} oder {ok: False, error, code}."""
    netz = suche_netz_pruefen(netz_text) if netz_text else suche_netz_vorschlag()
    if not netz:
        return {"ok": False, "code": "netz",
                "error": "Nur private Netze (10.x, 172.16-31.x, 192.168.x), z. B. 192.168.178.0"}
    with SUCHE_LOCK:   # zweiter Klick wartet auf dieselbe Suche
        l = SUCHE_LETZTE
        if l["netz"] == netz and l["ergebnis"] is not None and time.time() - l["zeit"] < SUCHE_CACHE_S:
            return l["ergebnis"]
        start = time.time()
        ips = ["{}.{}".format(netz, i) for i in range(1, 255)]
        from concurrent.futures import ThreadPoolExecutor

        def eine(ip):
            k = _shelly_kennung(ip, SUCHE_TIMEOUT)
            if k is None:
                return None
            return shelly_beschreiben(ip, SUCHE_TIMEOUT * 2, mit_script=True, k=k)

        with ThreadPoolExecutor(max_workers=SUCHE_PARALLEL) as pool:
            treffer = [t for t in pool.map(eine, ips) if t and t.get("shelly")]
        erg = {"ok": True, "netz": netz + ".0/24", "dauer_s": round(time.time() - start, 1), "treffer": treffer}
        SUCHE_LETZTE.update({"netz": netz, "zeit": time.time(), "ergebnis": erg})
        say_always("[dashboard] Shelly-Suche in {}.0/24: {} gefunden in {} s".format(
            netz, len(treffer), erg["dauer_s"]))
        return erg


def versions_cache_path():
    return os.path.join(data_dir(), VERSIONS_CACHE_FILENAME)


def version_tuple(v):
    """'4.1.0' -> (4, 1, 0); Nicht-Zahlen am Ende sortieren hinter Zahlen."""
    out = []
    for p in re.split(r"[.\-]", str(v or "")):
        out.append((0, int(p)) if p.isdigit() else (1, p))
    return tuple(out)


def manifest_kurz(m):
    """Nur das Noetige aus versions.json: Version, Aenderungen, Changelog-Link."""
    scripts = (m or {}).get("scripts") or {}
    out = {}
    for t in VERSIONS_TYPES:
        e = scripts.get(t)
        if isinstance(e, dict) and e.get("version"):
            out[t] = {"version": e.get("version"), "changes": e.get("changes") or [],
                      "notice": e.get("notice"), "changelogUrl": e.get("changelogUrl")}
    return {"generated": (m or {}).get("generated"), "scripts": out}


def versions_laden_aus_datei():
    try:
        with open(versions_cache_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        with VERSIONS_LOCK:
            VERSIONS["manifest"] = d.get("manifest")
            VERSIONS["geholt"] = float(d.get("geholt") or 0)
            VERSIONS["ok"] = VERSIONS["manifest"] is not None
    except (OSError, ValueError):
        pass


def versions_holen():
    """Laeuft im Hintergrund-Thread. Fehler werden nur gemerkt, nie geworfen."""
    try:
        req = urllib.request.Request(MANIFEST_URL, headers={
            "User-Agent": "zendure-proxy/" + APP_VERSION, "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=VERSIONS_TIMEOUT) as resp:
            m = manifest_kurz(json.loads(resp.read().decode("utf-8")))
        now = time.time()
        with VERSIONS_LOCK:
            VERSIONS.update({"manifest": m, "geholt": now, "ok": True, "fehler": None})
        try:
            with open(versions_cache_path(), "w", encoding="utf-8") as fh:
                json.dump({"geholt": now, "manifest": m}, fh)
        except OSError:
            pass
        neu = (m["scripts"].get(APP_TYPE) or {}).get("version")
        if neu and version_tuple(neu) > version_tuple(APP_VERSION):
            say("[proxy] Neuere Version {} verfuegbar (laeuft: {}) - "
                "https://github.com/surfer1264/Zendure-Stuff/releases/latest".format(neu, APP_VERSION))
    except Exception as e:
        with VERSIONS_LOCK:
            VERSIONS.update({"geholt": time.time(), "ok": VERSIONS["manifest"] is not None,
                             "fehler": str(e)[:200]})
        say("[proxy] Update-Pruefung nicht moeglich (offline?): {}".format(e))
    finally:
        with VERSIONS_LOCK:
            VERSIONS["laeuft"] = False


def versions_pruefen_falls_faellig():
    """Startet bei Bedarf einen Abruf im Hintergrund und kehrt sofort zurueck."""
    if not UPDATE_CHECK:
        return
    with VERSIONS_LOCK:
        alter = time.time() - VERSIONS["geholt"]
        ttl = VERSIONS_TTL_OK if VERSIONS["fehler"] is None and VERSIONS["ok"] else VERSIONS_TTL_FEHLER
        if VERSIONS["laeuft"] or (VERSIONS["geholt"] and alter < ttl):
            return
        VERSIONS["laeuft"] = True
    threading.Thread(target=versions_holen, name="versions", daemon=True).start()


def versions_stand():
    """Antwort fuer /versions: eigene Version + letzter bekannter Manifest-Stand."""
    versions_pruefen_falls_faellig()
    with VERSIONS_LOCK:
        m = VERSIONS["manifest"]
        geholt = VERSIONS["geholt"] if m is not None else None
    return {
        "proxy": {"type": APP_TYPE, "version": APP_VERSION},
        "updateCheck": UPDATE_CHECK,
        "manifest": m,
        "fetched": (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(geholt)) if geholt else None),
    }


def fehler_stand():
    tag = time.strftime("%Y-%m-%d")
    with FEHLER_LOCK:
        if FEHLER["tag"] != tag:
            return {"tag": tag, "timeout": 0, "unreachable": 0, "shelly": 0, "gesamt": 0, "letzter": None}
        d = dict(FEHLER)
    d["gesamt"] = d["timeout"] + d["unreachable"] + d["shelly"]
    return d


API_ENDPOINTS = ("config_api", "status_api", "kvs_set_api")
TIMEOUT = 5
# config_api braucht laenger: Das Script wartet bis zu 2 s, falls es gerade die
# Speicher abfragt, und liest dann die KVS - mit eigenem Controller-Shelly
# (kvsHost) per HTTP von dort, mit bis zu 5 s Timeout. Zusammen bis ~7 s;
# mit 5 s gab es hier gelegentlich Zeitueberschreitungen (/proxy_fehler).
CONFIG_TIMEOUT = 10
# kvs_set_api schreibt im Shelly-Script mehrere Keys nacheinander (je bis zu
# 5 s HTTP-Timeout, 0,5 s Pause dazwischen, vorher bis 2 s Warten auf den
# eigenen Poll). Mit 5 s brach der Proxy das Beenden des manuellen Ladens
# regelmaessig ab, obwohl alle Keys geschrieben wurden (Dashboard meldete
# "konnte nicht beendet werden").
KVS_SET_TIMEOUT = 25
SETUP_TEST_TIMEOUT = 4

IP_PATTERN = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
RE_FONT_FACE = re.compile(r"@font-face\s*\{[^}]*\}")

# Kleines SVG-Icon: Ligatur "ZS" aus dem Designsystem ZendureDashboard
# (Nacht-Farben Teal -> Amber auf dunklem Hintergrund, wie im Kopf des
# Dashboards). Wird fuer favicon.ico,
# favicon.svg und alle gaengigen Apple-Touch-Icon-Pfade ausgeliefert -
# damit hat der Browser-Tab ein Icon UND die vielen 404-Zeilen im Log
# fuer diese automatischen Anfragen verschwinden.
FAVICON_SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="14" fill="#0B1220"/>
<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="106" y1="0" x2="173.5" y2="0"><stop offset="0" stop-color="#4FD1C5"/><stop offset="1" stop-color="#F2A93B"/></linearGradient></defs>
<g transform="translate(32 32) scale(0.25) translate(-125.75 -120)"><path d="M44 64 H112 L44 176 H181.5 C207.5 176 207.5 120 181.5 120 H173.5 C147.5 120 147.5 64 173.5 64 H207.5" stroke="url(#g)" stroke-width="26" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>
</svg>"""

# iOS kann fuer das Home-Bildschirm-Symbol KEIN SVG verwenden und zeigt
# sonst ein graues Ersatzsymbol mit Buchstaben. Deshalb fuer die Apple-Pfade
# dasselbe Motiv als echtes PNG (180 x 180, volle Flaeche - die runden Ecken
# setzt iOS selbst), hier als Base64 eingebettet, damit keine Zusatzdatei
# noetig ist.
APPLE_TOUCH_ICON_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAALQAAAC0CAIAAACyr5FlAAARrklEQVR42u2de3QUdZbH76+qOp3uvBPSJEBICIFAAFF5rILMHg4yIwwyiivjsDLDjCgOOjM6M+rMzpx193g8q646s+gwiisiqIyvHQVFRGUQ5f0KhEcSXiEJ5NF5d6ffVXf/qO5O54Gmq7o6Vcn9Hk6f0Kn61a9Tn75169a998eSMguAROpLHP0JSAQHieAgERwkgoNEcJAIDhLBQSI4SAQHieAgkQgOEsFBIjhIBAeJ4CARHCSCg0RwkAgOEsFBIhEcJIKDRHCQCA4SwUEiOEgEB4ngIBEcJIKDRCI4SAQHieAgERwkgoNEcJAIDhLBQSI4SINegoZDJ1nTJo9LKcrnTKaB/ZAMkCFyIHGIktvdVlnVUn4p4PXFcw6ZKXz+MKEgWxidxZl4BoAALPRLJT/7AlhW4z9ywdfhlowEx6gf3Jy35HtJo0fo5BvAEAUQeRQFkHgpIL+2n6s+vuHj2kNntDvumNzExTem31RiKcoRUkwogMhLogASAMbwKGfr/K/u6nx9d2fs/26xbW9tzsqY/MfVGdeW6OzaiTyK8j9BfpVZQen8p/v3vbTF7/bG8HAZqaYFs7K+f0NGSZ65xxHl/2rxGXeXe3+1obW+XdQpHNZROTNfekJIsurt2slQEkDqYTkEkDgpYAKps87+3oNrfK7Y8LFgju2P94wNjy+AxGPXEeU5AKIWH7PDjbf8V+NFeyBWA/IJlvTYnADGrvvv31lybTp0rBgDDpAD5FDiABlKHAMGEg/AQLIkJ6YMS7mw97Ra+8SxXywvuu+O0ZHjc/IrIseQA+QBOdTKRTCb2LRC8+Y9nag3OMbc/YPc+Tfp0+tmGIIDkAPkGXAYJEN+tY0Zbq+oabvSovgQqcmmJ397zdyZwzhEngELj8+AocQx5BA5QAao6f1hTjrv8cPB8z593crm/+hW/d6TsS4vHwAQERhDQAYMARgwQJix9DuKh09I4J/+w7Qpxeny5QIRGYPg+Bgcn4VvNQA1/ayr5iXrK85hHZUjWC36hSN0jWeMBV9RPnMYvKdkkF2UyyJOYFR6ZPWUglHJ8sgYHB8YMAQEAAQEBhj2M5QepZ8alsLlZfE6giOtpEjX0Zzw+UDsZjnkcwmACCazKbswR8HYS24tvGH6cAyNz7pbJgCUWZHnwCJI1U7TxiToCI6UcWN0DQd2o6TLckDQ/gMDRMgZF3Vg5rqpth/fNQEwdOFiQfuEXeMzRAQWnANixEVOM10zWk9w+NsdBjEcYcvRh08Q8PmjGna4LenhX1wfGbr8dp+Dae5zAEC7S9IRHI5zl3RtOPrwOaCHz4EIbXWtUQ27+ufXWy1C8LJ0lfHj73MAwIkan67gqDKszyF7CeBu72w4e6X/Q06eYptQnBn0YRnDnpYpOD7Inkd8fY6yar+O4PA2tTZ+fdgAPkf4+x32CeR7CgalH+4XA1HEnn941yRgQdsg+6FhCHv6HBDhc4DmPseHh91NDklfcY4zz6zztbQZNM7hae888fHB/o93/bQRYwszAREirEK/fA6N4xwN7eKjb7XpLp/D7+g8/cw6g8Y59r62w9vp6f943104HoOOKPbwOQY2zrF6fWsMn+DHMpjbdOB46e+f9bV2GCvO0VhefWbHkf4PlpqWWDIpWx4uHMMY8DhHk0O6+y/Neyu9+s0Ea9p/bN+KR+p37jNKnAMl/HLN36MabPoNeeGARjiGMbBxjg8Pu2c/3vDFSQ/oPNnH3+E8+cSLlS9sTJs0Lm3y+JSifM6kYb5ZxtSJ/TIc2CvOgciAndrydUtVfVRHnHnj6NA9SNjniDz3IZ8De/kcCMDgZLXP4YmB5ff68WSt/8gF3+ELvlh5oHFKE/S1ddj3HLHvOaKpRciaObU/cHSLcyAwxkACBszV0nFk46dRHTHBLIyfkM1AQvmEy1ZB6nv8bnEOCe0d4vI/15Vf9gMM+RzSOGjCQz/tr8+BvXwOxEPrtvjd0cWLRhdkhK0CYITPgb3iHMHfdsU5lj5bd7HBD5R9HgcVrrjDkputOM5hP111YdexaA9aUJQl+w2y5eh/nOPjQw5jkWFgOCy5toJlixXHOSRR2vvcZgXHLSjMYgx6+RzfHufYvLsDqG4lPip59N4o/NxecY4z733RUduoBI6xmXLcLKo4R7Xdv7/CTXDEQ7Y5M6JLcO8e5+hsbDn55naFh85NDZ/1/sc59pzuBKp4i8eMzQnFD61QE+c4tvZd0avk8m82C1zQz4guznG52U9wxMkPNWemK87nqD906vKe48oObU1OkPOD+ohzfKPPQXDEQ9a83Pw7F4DSfA70B47+6Q3lR08yywSEnuX24XP0mc9xuYng0F6THlvFeF7xs5WKt7a57a0q4EgIhr4gIs7Rj3yOy80BgkNb5dw8O23SOFD6bKXzSmPFpq2q/lg8Y8F4V3RxDodbJDg0FG9NLH5wOajI5zjx3AaVc/C4/VfxOb4lzpGdJhAcGqronqWmtBRQms9Rv/tQc2m5yjm4Xf5QL4To4hzD0wkOzZRcmJd3+3cV7y75/KfXbFI/DbfLF3nW+x/nsBEcoGE8dJWaBKrzr73vbWmPBRx+pijOQXBopZGL5qYWKy+a6qypu/TuJzGZScAvOp1eBXGOmeOtBEfsJSRbi1b9CNRlPqMUs1yY6ostCuIc865NzkjmCY4Ya9z9y0zJSYp3r9vxddvJyhjOp/ZSq4I4BwNYelMqwRFLpRYXjvz+XMW7i25P5do3Yjul2kttyvI5lv0zwRE7MY4refQ+NSOcXfe3mBfx1la3KcvnGJVleuz2TKBWkzHRqNvmJxfmKd69o/Ji7QefxXxW1RdbnE5fepLQLc4RkUOKkTmk0C2H9Oe3pI21ce/tczo9GDmmy4uXmgKtnRLB0S8lZKYXrVyqZoTy59drNLfD+2vmzSvoinNIXTmk3eIcGFG3IgXzWBdeZ731WjNcpTT+UpNYZQ+cawhsP+6OVb0r6KEnWGw18dc/Sy0uVLz75Y92Xt66U6O5+f3iTd8p4EDiIvp98XLDMfnnb+gJhlftCZZoYsPT+OIRphvHmZfPSVo8zZKSyFU3iU4vAvkcEFGKknPzbDXNQs6t+5t20ztd1uBweKOKcyjozzE+1/Rvt6Ueeypn/f2ZaRaO4AAAYAI/8Tf3qPJDX97sd2iblnf4QG1UcQ41tbILplo++0N28QgTwQH5dy605uUq90MrLlz55EutJ7l9W2VUcQ6VtbJ5WcL2x7LnT0kc0j5Hoi1ryn/+ihMUBhNRlEp/90wcKrmdDl/uiJT80akMJbn3LR/scIoa9SEVeHbbdAvHsX1nvUPUcox/cDlvVt7srOaDHc4LNfGZ6jtvn0Iprv05GGO/Xpjy8MKUoQhH1oxrbHNmKN7d19J+/tV34zbbxsbOf+yqjn9/jkcWpf5TkXlowcGZTBMe/qmaESrXviG6PfGc8+ubyuobXPHvz7Hu3oz43L/oBY6Cf12spql+28nK+i/2xnnOHk/gqecOen1inPtz2FL5v/wsY6jAYcm1Ff5kiarYwwB1nKq97HzxlRPx70M6b3Li0husQwKOiY/cq2b3qre2umrqBmryX+2r+/iz6vj3IX1scapJYIP8VtY2Z0bBMuUrLngam0/8x/+gOJC5/0fLmq0WoaQoeGcbn/VWUiycvUMsveQftJaDMyf0twHLVVTxwkYpvkv59ZYk4bo3K5966XRAxHj2IX1oQYrZxAYtHGNX3JGQmQYq+hfaddMcd+fehl8+UdrU5otbH1JbGr94mmVwwmHNy837l1uUf1/9/vLnXwU9qeKiY+W/l5ZXdcatD+mSGdbB6XNMffI3lpxsxbtf3PiBfe9R0Jk8Xumj3Y1HK5yBgDRqWILFBDzTcI23vCx+09edLm0e6w8YHDk3zx6twmy4rzSeePzPADrttF7X5P3qePuGTxpPVbntbYE2ZwAlTElkJhbjNd44xmpbxGNV/sGTCcZbE4sfWK5mhPI/rQcjaPcJx+4TjsgF+vKyeBPf7coyIoNfOTd5ar7Ch/K3z7Cu39U5eOAoWvlDU7ryB0gNXx5oPlwGBlR9m1jf1sdd99aj7rceHDZrvJKHjtMLE6xmpsWVhRuYwtfb5iv3Q72+ijUbYXDJ68fV61skped3gjapQNxAFL7ep6rwdcP7+l27A1SthrHjhMKOgxMHBxwjF81VkznsqqmrfmcbDFJt+sql0HKMFAwPh5BsHbdqmZoRTj39cgwLX/Wmf5z21LaIim5ojQ/HuPuXCclWNYWv7afOwuAVIhxQlAWYZmHGhkNl4WvA5Y554asO1ahocYz0JN7AcKgvfD3/yts6X702NnC0K7mspFmNbDlUFr46L9bUfPg5DAHZFVoOzqhwJGSkFd2zVG2iF+KQgEOR5bCYDGs5xj9wN29VXpBzeevOjvILMDRkNTOlD1kMCEf6pPE582Yp90OdrrPrNsOQUU66EtfS4ZEkNBocTOAnPqoqP7Tyr28GnK6hA0euIjg63Gi8y0r+nQuTRo8ANYWv23bBUJIyy9HhkgwGR6Itq3DFHaAiM1O/S1yT5VBd+PpjLkH5A6Hqv8ev8FUnSk5k0wuVPLWv0WZVBq3gyLiuxDZnuuLdvS1t59e/O9TMxl2zkiwJSu46ymr8hoGDM5lKfqvKDz279k3R5RlSZDAGK+cq7LiqUQMxTeAoWHarZYTywtfW0tPxL3wdcC2Zac0fpvDhalmNzxhwWHJtqvxQgDPPrx9qZCy63vLiCoW10RftgR69K0G3OaQqK9gCTpfcEyxYayrXrav7GVDiQeKCryIPyKEoYM93eJA4KfyOxId/i6HfRm4vydtE7Cv/Vop8R+QB+Yjt5XcAQ/3EgAHiyCxhdJbyx6q7z3iN0YfUNmdG1sxrVCYEZUydGOPLOaCAIo+i/MqjKIDEY0BAKfymACIviQKENkCRB6lr+27bSDwG5DcFkHhJ5CG4TV/jB8LbhDeI7af7v0MuA1S8KVnxFeJVSRJRbSavZR+qZQ1XpEHwNdRkAyL6mge3RFC23kps+3NEqq5NPHjOZwA4FKz4GrcbAejZ7e+b+2cEQQh2vw9ep0LrQka/3krM+3OE9f4BlwFqZa2jcgruWgQ6Tb+7ap/Q4JWfRWQEBLuLBq1L5IoIoXMf9Xor2tXKvvZlpwHgyFvyPV3HECK+2pF9QhHkLl6h1TC6bwPdeowGv/YK1luJbU+wsF7Z6bzSKuodDibwOfNn6xcO7NmzscvnCNqALqsgn0HW0+eAUNs3pmy9lZj353D58PltDgO0fcqeNU3NekraW45ukER2+0Po5hOwHj4Hhn0O+EafIx59SHvo5c+dbRqvwhEbOJILRoLOc/57+gTYy+fAiG92yOdgffkc0a8rG3Of41x94IVPHcZoGCd6vKDz5xZX9TnCVoGF7kjDbmcvnyMIQ9TrysbW53B5cfnaZrcPDQLHQHflGlJxjlWvtlTZA2CUPqTeplaDGA7DxznWbHd8XuYxUnvrpv2lHnuLjl2OQRLn2H/O9/SWDjBWY3wUxZr3PqE4h6Zxji1H3MteaJLQgIvx1H60M8596YdOnMPllR7a2Lrqf1vi4IRqAofo8pT+/lmdpm8ZOc5RccU/70n72/tcxl7Gq/X4mYMPPO5raac4h/o4hy+A20rdP/lr87wnG+NzbwJat5r0t3XUf7GHM5mSx4ziBEE/LgcnL+3Zqzc5A+QBGYZW4ALkILgyFxfai0Fw1c/QNsDkbUAK9xhlVxk/cpv+9CFtcohlNYGXPnf+8vXWd/a5zjcEBrBGmCVlFmgxrpBkSZ9cbLZlJqSnMZ4b6KsKBs9Z5PkDZCjxXT+HsOhry257gcQjynz0tSVyIPUeLfJYELY6wADQ5YUqe6C6OXC+IRBnr2Jg4CANAnH0JyARHCSCg0RwkAgOEsFBIjhIBAeJ4CARHCSCg0QiOEgEB4ngIBEcJIKDRHCQCA4SwUEiOEgEB4lEcJAIDhLBQSI4SAQHieAgERwkgoNEcJAIDhKJ4CARHCSCg0RwkAgOEsFBIjhIBAeJ4CANev0/1QWZN9djojcAAAAASUVORK5CYII="
)

ICON_PATHS = (
    "favicon.ico",
    "favicon.svg",
)
APPLE_ICON_PATHS = (
    "apple-touch-icon.png",
    "apple-touch-icon-precomposed.png",
    "apple-touch-icon-120x120.png",
    "apple-touch-icon-120x120-precomposed.png",
    "apple-touch-icon-180x180.png",
    "apple-touch-icon-180x180-precomposed.png",
)


# ---------------------------------------------------------------
# Pfade - zwei bewusst getrennte Vorstellungen von "hier":
#   find_html()     = mitgelieferte, GEBUENDELTE Datei (Dashboard-HTML).
#                      Bei --onefile im temporaeren sys._MEIPASS, sonst
#                      neben diesem Script oder eine Ebene hoeher. Nur
#                      zum LESEN.
#   app_dir()       = Ordner der exe bzw. des Scripts selbst. Hier landet
#                      die Konfiguration - muss exe-Neustarts ueberleben,
#                      sys._MEIPASS tut das nicht.
#   data_dir()      = app_dir(), ausser ZENDURE_DATA_DIR ist gesetzt
#                      (Home-Assistant-App: /data). Ablage fuer Shelly-
#                      Config, ThingSpeak-Keys und Zeitplan.
# ---------------------------------------------------------------
def html_candidates(filename=HTML_FILENAME):
    """Alle Orte, an denen die Dashboard-HTML gesucht wird - in dieser
    Reihenfolge, die erste vorhandene gewinnt."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dirs = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dirs.append(meipass)                       # in die exe eingebettet
    if getattr(sys, "frozen", False):
        dirs.append(app_dir())                     # neben der exe
    dirs.append(script_dir)                        # neben dem Script
    dirs.append(os.path.dirname(script_dir))       # eine Ebene hoeher
    seen, result = set(), []
    for d in dirs:
        path = os.path.normpath(os.path.join(d, filename))
        if path not in seen:
            seen.add(path)
            result.append(path)
    return result


def find_html(filename=HTML_FILENAME):
    """Pfad der ersten gefundenen Dashboard-HTML, sonst None. Wird bei jedem
    Seitenaufruf neu ermittelt - eine nachtraeglich abgelegte oder
    verschobene HTML wirkt also ohne Neustart."""
    for path in html_candidates(filename):
        if os.path.isfile(path):
            return path
    return None


def bericht_candidates():
    """Orte fuer bericht.html, die erste vorhandene gewinnt. Mit --bericht
    bzw. ZENDURE_BERICHT nur dieser Ort (Datei oder Ordner). Sonst neben der
    Dashboard-HTML, neben der Konfiguration, neben exe/Script und im
    Repo-Ordner stat/auswertung. Ist die Berichtsstatistik an (ab 8.10.0),
    kommt ihr Bericht zuerst."""
    vorne = []
    if statistik is not None and statistik.state_aktiv():
        vorne.append(os.path.normpath(statistik.bericht_pfad()))   # Bericht der Berichtsstatistik
    fest = BERICHT_PATH or os.environ.get("ZENDURE_BERICHT")
    if fest:
        if os.path.isdir(fest):
            fest = os.path.join(fest, BERICHT_FILENAME)
        return vorne + [os.path.normpath(fest)]
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dirs = []
    html = find_html()
    meipass = getattr(sys, "_MEIPASS", None)
    if html and not (meipass and html.startswith(os.path.abspath(meipass))):
        dirs.append(os.path.dirname(html))         # neben der Dashboard-HTML (nicht im exe-Entpackordner)
    dirs += [data_dir(), app_dir(),
            os.path.join(os.path.dirname(script_dir), "stat", "auswertung"),                      # Repo
            os.path.join(os.path.dirname(os.path.dirname(script_dir)), "stat", "auswertung")]     # Repo, local_helper/
    seen, result = set(vorne), list(vorne)
    for d in dirs:
        path = os.path.normpath(os.path.join(d, BERICHT_FILENAME))
        if path not in seen:
            seen.add(path)
            result.append(path)
    return result


def find_bericht():
    """Wie find_html(): bei jedem Aufruf neu, ein frisch erzeugter Bericht wirkt sofort."""
    for path in bericht_candidates():
        if os.path.isfile(path):
            return path
    return None


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def data_dir():
    """Ablage fuer die Konfigurationsdateien (Shelly-IP, ThingSpeak-Keys).
    Normal der Ordner neben exe bzw. Script. Die Home-Assistant-App setzt
    ZENDURE_DATA_DIR=/data, weil nur /data Updates der App uebersteht.
    Kein automatisches Erkennen von /data: auf einem NAS oder Raspberry Pi
    kann es zufaellig einen solchen Ordner geben."""
    d = os.environ.get("ZENDURE_DATA_DIR")
    if d and os.path.isdir(d):
        return d
    return app_dir()


def config_path():
    return os.path.join(data_dir(), CONFIG_FILENAME)


# ---------------------------------------------------------------
# Konfiguration laden/speichern
# ---------------------------------------------------------------
# Im Speicher gehalten und bei jedem POST /setup ersetzt - kein Neustart
# noetig, damit eine geaenderte Shelly-IP sofort wirkt.
CONFIG = {"shelly_ip": None, "shelly_script_id": None}


def load_config():
    global CONFIG
    try:
        with open(config_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        ip = data.get("shelly_ip")
        sid = data.get("shelly_script_id")
        if isinstance(ip, str) and IP_PATTERN.match(ip) and isinstance(sid, int) and sid >= 0:
            CONFIG = {"shelly_ip": ip, "shelly_script_id": sid}
    except (OSError, ValueError, json.JSONDecodeError):
        pass  # keine oder kaputte Datei - bleibt unkonfiguriert, Setup-Seite greift


def save_config(ip, script_id):
    global CONFIG
    CONFIG = {"shelly_ip": ip, "shelly_script_id": script_id}
    # Erst in eine temporaere Datei schreiben, dann atomar umbenennen -
    # falls der Prozess mitten im Schreiben abbricht (Absturz, Stromausfall),
    # bleibt die alte config.json intakt statt halb geschrieben kaputtzugehen.
    tmp = config_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(CONFIG, f)
    os.replace(tmp, config_path())


def is_configured():
    return CONFIG["shelly_ip"] is not None and CONFIG["shelly_script_id"] is not None


def shelly_base():
    return "http://{}/script/{}/".format(CONFIG["shelly_ip"], CONFIG["shelly_script_id"])


def test_shelly(ip, script_id):
    """Ruft config_api mit den Kandidatenwerten auf. Gibt (True, None) bei
    Erfolg zurueck, sonst (False, <verstaendliche Fehlermeldung>) - damit
    ein Tippfehler in der IP gleich beim Speichern auffaellt statt erst
    beim naechsten Laden des Dashboards."""
    url = shelly_url(ip, "/script/{}/config_api".format(script_id))
    try:
        with urllib.request.urlopen(url, timeout=SETUP_TEST_TIMEOUT) as resp:
            body = resp.read()
            if resp.status != 200:
                return False, "Shelly antwortet mit Status {}".format(resp.status)
    except urllib.error.HTTPError as e:
        return False, "Shelly antwortet mit Status {} - Script-ID richtig?".format(e.code)
    except urllib.error.URLError as e:
        return False, "Shelly nicht erreichbar unter {}: {}".format(ip, e.reason)
    except Exception as e:
        return False, "Shelly nicht erreichbar: {}".format(e)

    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False, "Antwort ist kein gueltiges JSON - laeuft unter dieser Script-ID wirklich das API-Script?"
    if not isinstance(data, dict) or "devices" not in data:
        return False, "Antwort sieht nicht nach zendash_api_src.js aus - richtige Script-ID?"
    return True, None


# ---------------------------------------------------------------
# Einrichtungsseite /setup (ab 9.2.0 alle Shellys an einer Stelle) -
# bewusst als String eingebettet (nicht als eigene Datei gebuendelt),
# damit der PyInstaller-Build nur die Dashboard-HTML ueber --add-data
# mitbekommen muss. Gestaltung wie Statistik, Strompreis und Zeitplan.
# ---------------------------------------------------------------
def setup_html():
    cfg = {"ip": CONFIG["shelly_ip"] or "",
           "sid": "" if CONFIG["shelly_script_id"] is None else CONFIG["shelly_script_id"],
           "eingerichtet": is_configured(), "netz": suche_netz_vorschlag() or "",
           "max": EINSP_MAX_QUELLEN}
    return SETUP_PAGE.replace("__CFG__", json.dumps(cfg).replace("</", "<\\/"))


SETUP_PAGE = r"""<!DOCTYPE html>
<html lang="de" data-theme="dark">
<script>(function(){var d=document.documentElement,s=null,f=null;
  try{s=localStorage.getItem('zendash_b_theme');f=localStorage.getItem('zendash_b_fontsize');}catch(e){}
  try{if(s!=='dark'&&s!=='light'){var m=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;s=m&&!m.matches?'light':'dark';
      if(m&&m.addEventListener)m.addEventListener('change',function(e){d.setAttribute('data-theme',e.matches?'dark':'light');});}
    d.setAttribute('data-theme',s);}catch(e){}
  f=f||'large';if(f!=='normal')d.setAttribute('data-fontsize',f);})();</script>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0B1220">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
<link rel="stylesheet" href="fonts.css">
<title>Zendure Grid · Shellys einrichten</title>
<style>
  /* Gestaltung wie Statistik, Strompreis und Zeitplan (ab 9.2.0) */
  :root{ --amber:#F2A93B; --teal:#4FD1C5; --teal-deep:#1FA394; --alert:#E2574C;
    --radius-lg:1.25rem; --radius-md:.875rem; --radius-sm:.625rem; --tap:2.75rem; }
  html[data-theme="dark"]{ color-scheme:dark; --bg:#0B1220;
    --bg-glow:radial-gradient(circle at 15% -10%, rgba(79,209,197,0.14), transparent 42%),radial-gradient(circle at 92% 6%, rgba(242,169,59,0.11), transparent 38%);
    --surface:#141E33; --surface-2:#1B2740; --border:rgba(255,255,255,0.08); --text:#EAF0F6; --text-muted:#8B9BB4;
    --shadow:0 10px 30px rgba(0,0,0,0.35), 0 2px 8px rgba(0,0,0,0.25);
    --amber-text:#F2A93B; --teal-text:#4FD1C5; --alert-text:#F0776B; }
  html[data-theme="light"]{ color-scheme:light; --bg:#EEF3F1;
    --bg-glow:radial-gradient(circle at 12% -10%, rgba(79,209,197,0.20), transparent 42%),radial-gradient(circle at 92% 4%, rgba(242,169,59,0.18), transparent 38%);
    --surface:#FFFFFF; --surface-2:#F3F7F6; --border:rgba(15,23,32,0.08); --text:#10192B; --text-muted:#536379;
    --shadow:0 10px 24px rgba(20,30,45,0.10), 0 2px 6px rgba(20,30,45,0.06);
    --amber-text:#8A5608; --teal-text:#1B6F68; --alert-text:#CF2E22; }
  *{box-sizing:border-box;} html,body{margin:0;padding:0;}
  html{ font-size:100%; background:var(--bg); }
  html[data-fontsize="large"]{ font-size:115%; } html[data-fontsize="xlarge"]{ font-size:130%; } html[data-fontsize="xxlarge"]{ font-size:150%; }
  body{ font-family:'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color:var(--text); background:var(--bg); }
  .app{ min-height:100vh; background-image:var(--bg-glow); padding:calc(1.25rem + env(safe-area-inset-top, 0px)) 20px 3.75rem; }
  .shell{ max-width:40rem; margin:0 auto; }
  :focus-visible{ outline:2px solid var(--teal-text); outline-offset:3px; }
  h1,h2{ margin:0; font:inherit; }
  header{ display:flex; align-items:center; gap:.75rem; padding:.25rem .25rem 1.25rem; }
  .back{ display:inline-flex; align-items:center; justify-content:center; min-width:var(--tap); height:var(--tap); border-radius:999px;
    background:var(--surface); border:1px solid var(--border); box-shadow:var(--shadow); color:var(--text); text-decoration:none; font-size:1.1rem; }
  .title{ display:flex; flex-direction:column; gap:.15rem; min-width:0; }
  .title .word{ font-family:'IBM Plex Mono', monospace; font-feature-settings:'ss04' 1; font-weight:600; letter-spacing:.14em; text-transform:uppercase; font-size:1.1rem; }
  .title .word span{ color:var(--teal-text); }
  .title .sub{ font-size:.82rem; color:var(--text-muted); }
  .section-title{ font-size:.8rem; color:var(--text-muted); letter-spacing:.08em; text-transform:uppercase; margin:1.75rem .25rem .75rem; }
  .card{ background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow); padding:1rem 1.125rem; }
  .row{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; }
  .lbl{ font-size:.95rem; font-weight:600; }
  .hint{ display:block; font-size:.78rem; color:var(--text-muted); margin-top:.2rem; line-height:1.4; }
  .ok{ color:var(--teal-text); } .err{ color:var(--alert-text); }
  .sw-btn{ position:relative; width:3.25rem; height:1.875rem; flex-shrink:0; padding:0; cursor:pointer; border-radius:999px; border:1px solid var(--border); background:var(--surface-2); }
  .sw-btn::after{ content:""; position:absolute; top:.1875rem; left:.1875rem; width:1.375rem; height:1.375rem; border-radius:50%; background:var(--text-muted); transition:transform .2s ease; }
  .sw-btn[aria-checked="true"]{ background:var(--teal-deep); border-color:transparent; }
  .sw-btn[aria-checked="true"]::after{ transform:translateX(1.375rem); background:#fff; }
  .sw-btn:disabled{ opacity:.5; cursor:default; }
  .btn{ appearance:none; border:0; min-height:var(--tap); padding:0 1.25rem; border-radius:var(--radius-md); font:inherit; font-weight:600; cursor:pointer;
    background:var(--teal-text); color:var(--surface); display:inline-flex; align-items:center; justify-content:center; text-decoration:none; }
  .btn:disabled{ opacity:.5; cursor:default; }
  .btn.sec{ background:var(--surface); color:var(--teal-text); border:1px solid var(--border); box-shadow:var(--shadow); }
  .btn.del{ background:var(--surface); color:var(--alert-text); border:1px solid var(--border); min-width:var(--tap); padding:0; }
  .btn.small{ min-height:2.25rem; padding:0 .875rem; font-size:.84rem; }
  .btns{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.875rem; }
  [hidden]{ display:none !important; }
  .fields{ display:flex; flex-wrap:wrap; gap:.75rem; margin-top:.875rem; }
  .fields label{ display:flex; flex-direction:column; gap:.25rem; font-size:.82rem; color:var(--text-muted); flex:1 1 9rem; }
  .fields label.wide{ flex:3 1 14rem; }
  input[type=text], input[type=number]{ min-height:var(--tap); padding:0 .6rem; border-radius:var(--radius-sm); border:1px solid var(--border);
    background:var(--surface-2); color:var(--text); font:inherit; font-size:.95rem; width:100%; min-width:0; }
  .frows{ display:flex; flex-direction:column; gap:.625rem; margin-top:.875rem; }
  .frow{ display:grid; grid-template-columns:4.5rem 1fr auto; align-items:center; gap:.25rem .5rem; }
  .frow > label{ font-size:.82rem; color:var(--text-muted); }
  .frow .finfo{ grid-column:2 / 4; font-size:.78rem; color:var(--text-muted); min-height:0; }
  .frow .finfo:empty{ display:none; }
  .msg{ font-size:.84rem; margin-top:.75rem; } .msg:empty{ display:none; }
  .hits{ display:flex; flex-direction:column; gap:.5rem; margin-top:.875rem; }
  .hit{ display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.5rem .75rem; padding:.625rem .75rem;
    border-radius:var(--radius-md); background:var(--surface-2); border:1px solid var(--border); }
  .hit .who{ min-width:0; flex:1 1 14rem; }
  .hit .nm{ font-weight:600; font-size:.92rem; overflow-wrap:anywhere; }
  .hit .dt{ font-size:.78rem; color:var(--text-muted); margin-top:.15rem; overflow-wrap:anywhere; font-variant-numeric:tabular-nums; }
  .hit .dt a{ color:var(--teal-text); }
  .hit .act{ display:flex; flex-wrap:wrap; gap:.375rem; align-items:center; }
  .hit .note{ font-size:.78rem; color:var(--text-muted); }
  .hit.muted .nm{ color:var(--text-muted); font-weight:400; }
  .foot{ font-size:.78rem; color:var(--text-muted); margin:1.5rem .25rem 0; }
  @media (prefers-reduced-motion:reduce){ .sw-btn::after{ transition:none; } }
</style>
</head>
<body>
<div class="app"><div class="shell">
  <header>
    <a class="back" href="./" id="back" hidden>←</a>
    <div class="title"><h1 class="word" id="ttl"></h1><div class="sub" id="sub"></div></div>
  </header>

  <h2 class="section-title" id="dH"></h2>
  <div class="card" id="dashboard">
    <span class="hint" id="dHint"></span>
    <div class="fields">
      <label class="wide"><span id="dIpL"></span><input type="text" id="dIp" inputmode="decimal" autocomplete="off" placeholder="192.168.x.x"></label>
      <label><span id="dSidL"></span><input type="number" id="dSid" min="0" step="1" placeholder="1"></label>
    </div>
    <div class="btns"><button type="button" class="btn" id="dSave"></button></div>
    <div class="msg" id="dMsg" role="status" aria-live="polite"></div>
  </div>

  <div id="fCard" hidden>
    <h2 class="section-title" id="fH"></h2>
    <div class="card" id="einspeisung">
      <div class="row"><span><span class="lbl" id="fSwL"></span><span class="hint" id="fSwH"></span></span>
        <button type="button" class="sw-btn" id="fSw" role="switch" aria-checked="false" aria-labelledby="fSwL"></button></div>
      <div class="fields"><label class="wide"><span id="fNameL"></span><input type="text" id="fName" maxlength="24" autocomplete="off"></label></div>
      <div class="frows" id="fRows" role="group" aria-labelledby="fH"></div>
      <div class="btns"><button type="button" class="btn" id="fSave"></button></div>
      <div class="msg" id="fMsg" role="status" aria-live="polite"></div>
    </div>
  </div>

  <h2 class="section-title" id="sH"></h2>
  <div class="card" id="suche">
    <span class="hint" id="sHint"></span>
    <div class="fields"><label class="wide"><span id="sNetzL"></span><input type="text" id="sNetz" inputmode="decimal" autocomplete="off" placeholder="192.168.178.0"></label></div>
    <div class="btns"><button type="button" class="btn" id="sGo"></button></div>
    <div class="msg" id="sMsg" role="status" aria-live="polite"></div>
    <div class="hits" id="sRes"></div>
  </div>
  <p class="foot" id="foot"></p>
</div></div>
<script>
(function(){
  var CFG = __CFG__;
  var T = {
    de: { ttl:'Shellys |einrichten', sub:'Dashboard-Shelly · Einspeisung · Suche', back:'Zurück zum Dashboard',
      dH:'Dashboard-Shelly', dHint:'Der Shelly, auf dem das Script zendash_watch läuft. Die Script-ID steht auf der Webseite des Shellys unter Scripts.',
      dHintNeu:'Einmalig einrichten: IP-Adresse des Dashboard-Shellys und Script-ID von zendash_watch eintragen oder unten suchen.',
      dIpL:'IP-Adresse', dSidL:'Script-ID', dSave:'Speichern & testen', testing:'Prüfe Verbindung …',
      dSaved:'Gespeichert.', dSavedNeu:'Gespeichert. Weiter zum Dashboard …', dTaken:'Übernommen. Mit „Speichern & testen“ speichern.',
      fH:'Einspeisung im Energiefluss', fSwL:'Anzeige im Energiefluss', fSwH:'Ein Knoten über dem Haus mit der Summe aller eingetragenen Shellys (Wechselrichter, Balkonkraftwerk).',
      fNameL:'Name im Energiefluss', feedDefault:'Einspeisung', fRow:'Shelly {n}', fDel:'Shelly {n} leeren', fSave:'Speichern & testen',
      fSaved:'Gespeichert.', fTaken:'Shelly {n} übernommen. Mit „Speichern & testen“ speichern.',
      eIp:'Das sieht nicht nach einer IPv4-Adresse aus: {ip}', eUnreach:'Shelly unter {ip} nicht erreichbar', eNopower:'Shelly unter {ip} liefert keine Leistung',
      eSave:'Nicht gespeichert: {e}', eNet:'Netzwerkfehler: {e}',
      iUnreach:'nicht erreichbar', iNopower:'keine Leistungsmessung', iAuth:'Passwortgeschützt, wird nicht unterstützt', iNoShelly:'kein Shelly unter dieser Adresse',
      kanal0:'Kanal 0', summe3:'Summe 3 Phasen', script:'Script {id}',
      sH:'Shellys im Netz suchen', sHint:'Fragt alle 254 Adressen im Netz ab. Das dauert etwa 10 Sekunden und läuft nur, wenn du auf „Suchen“ drückst.',
      sNetzL:'Netz (/24)', sGo:'Suchen', sRun:'Suche läuft in {n} …', sDone:'{k} Shellys in {n} gefunden ({s} s).', sNone:'Keine Shellys in {n} gefunden ({s} s).',
      eNetz:'Nur private Netze (10.x, 172.16–31.x, 192.168.x), z. B. 192.168.178.0',
      take:'Übernehmen', asDash:'Als Dashboard-Shelly', isFeed:'eingetragen als Shelly {n}', isDash:'ist der Dashboard-Shelly', full:'Alle {m} Plätze belegt',
      foot:'Shellys mit Passwort werden nicht unterstützt. Die Suche fragt nur Adressen im angegebenen Heimnetz ab.' },
    en: { ttl:'Set up |Shellys', sub:'Dashboard Shelly · feed-in · search', back:'Back to the dashboard',
      dH:'Dashboard Shelly', dHint:'The Shelly running the zendash_watch script. The script ID is shown on the Shelly web page under Scripts.',
      dHintNeu:'One-time setup: enter the IP address of the dashboard Shelly and the script ID of zendash_watch, or search below.',
      dIpL:'IP address', dSidL:'Script ID', dSave:'Save & test', testing:'Checking connection …',
      dSaved:'Saved.', dSavedNeu:'Saved. Opening the dashboard …', dTaken:'Taken over. Press “Save & test” to save.',
      fH:'Feed-in in the energy flow', fSwL:'Show in the energy flow', fSwH:'One node above the house with the sum of all Shellys entered (inverter, balcony solar).',
      fNameL:'Name in the energy flow', feedDefault:'Feed-in', fRow:'Shelly {n}', fDel:'Clear Shelly {n}', fSave:'Save & test',
      fSaved:'Saved.', fTaken:'Shelly {n} taken over. Press “Save & test” to save.',
      eIp:'This does not look like an IPv4 address: {ip}', eUnreach:'Shelly at {ip} not reachable', eNopower:'Shelly at {ip} reports no power value',
      eSave:'Not saved: {e}', eNet:'Network error: {e}',
      iUnreach:'not reachable', iNopower:'no power metering', iAuth:'Password protected, not supported', iNoShelly:'no Shelly at this address',
      kanal0:'channel 0', summe3:'sum of 3 phases', script:'script {id}',
      sH:'Search for Shellys', sHint:'Asks all 254 addresses in the network. This takes about 10 seconds and only runs when you press “Search”.',
      sNetzL:'Network (/24)', sGo:'Search', sRun:'Searching {n} …', sDone:'{k} Shellys found in {n} ({s} s).', sNone:'No Shellys found in {n} ({s} s).',
      eNetz:'Private networks only (10.x, 172.16–31.x, 192.168.x), e.g. 192.168.178.0',
      take:'Use', asDash:'Use as dashboard Shelly', isFeed:'entered as Shelly {n}', isDash:'is the dashboard Shelly', full:'All {m} slots in use',
      foot:'Shellys with a password are not supported. The search only asks addresses in the given home network.' },
    fr: { ttl:'Configurer |Shellys', sub:'Shelly du tableau de bord · injection · recherche', back:'Retour au tableau de bord',
      dH:'Shelly du tableau de bord', dHint:'Le Shelly sur lequel tourne le script zendash_watch. L’ID du script figure sur la page web du Shelly sous Scripts.',
      dHintNeu:'Configuration unique : saisir l’adresse IP du Shelly du tableau de bord et l’ID du script zendash_watch, ou chercher plus bas.',
      dIpL:'Adresse IP', dSidL:'ID du script', dSave:'Enregistrer et tester', testing:'Vérification de la connexion …',
      dSaved:'Enregistré.', dSavedNeu:'Enregistré. Ouverture du tableau de bord …', dTaken:'Repris. Appuyer sur « Enregistrer et tester » pour enregistrer.',
      fH:'Injection dans le flux d’énergie', fSwL:'Afficher dans le flux d’énergie', fSwH:'Un nœud au-dessus de la maison avec la somme de tous les Shelly saisis (onduleur, centrale de balcon).',
      fNameL:'Nom dans le flux d’énergie', feedDefault:'Injection', fRow:'Shelly {n}', fDel:'Vider Shelly {n}', fSave:'Enregistrer et tester',
      fSaved:'Enregistré.', fTaken:'Shelly {n} repris. Appuyer sur « Enregistrer et tester » pour enregistrer.',
      eIp:'Ceci ne ressemble pas à une adresse IPv4 : {ip}', eUnreach:'Shelly à {ip} injoignable', eNopower:'Le Shelly à {ip} ne fournit aucune puissance',
      eSave:'Non enregistré : {e}', eNet:'Erreur réseau : {e}',
      iUnreach:'injoignable', iNopower:'pas de mesure de puissance', iAuth:'Protégé par mot de passe, non pris en charge', iNoShelly:'aucun Shelly à cette adresse',
      kanal0:'canal 0', summe3:'somme des 3 phases', script:'script {id}',
      sH:'Chercher des Shelly', sHint:'Interroge les 254 adresses du réseau. Cela prend environ 10 secondes et ne se lance que si vous appuyez sur « Chercher ».',
      sNetzL:'Réseau (/24)', sGo:'Chercher', sRun:'Recherche dans {n} …', sDone:'{k} Shelly trouvés dans {n} ({s} s).', sNone:'Aucun Shelly trouvé dans {n} ({s} s).',
      eNetz:'Réseaux privés uniquement (10.x, 172.16–31.x, 192.168.x), p. ex. 192.168.178.0',
      take:'Reprendre', asDash:'Comme Shelly du tableau de bord', isFeed:'saisi comme Shelly {n}', isDash:'est le Shelly du tableau de bord', full:'Les {m} places sont occupées',
      foot:'Les Shelly avec mot de passe ne sont pas pris en charge. La recherche n’interroge que les adresses du réseau domestique indiqué.' }
  };
  var lang = 'en';
  try { var sv = localStorage.getItem('zendash_lang'); if (T[sv]) lang = sv; else throw 0; }
  catch (e) { var nl = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || ''];
    for (var li = 0; li < nl.length; li++) { var b = String(nl[li] || '').slice(0, 2).toLowerCase(); if (T[b]) { lang = b; break; } } }
  document.documentElement.setAttribute('lang', lang);
  var L = T[lang];
  function t(k, p){ var s = L[k] || T.de[k] || k; if (p) Object.keys(p).forEach(function(n){ s = s.split('{' + n + '}').join(p[n]); }); return s; }
  function $(id){ return document.getElementById(id); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function msg(id, text, cls){ $(id).textContent = text || ''; $(id).className = 'msg' + (cls ? ' ' + cls : ''); }
  function post(url, body){
    return fetch(url, { method:'POST', cache:'no-store', headers:{ 'Content-Type':'application/json' }, body:JSON.stringify(body) })
      .then(function(r){ return r.json(); });
  }
  ['sub','dH','dIpL','dSidL','dSave','fH','fSwL','fSwH','fNameL','fSave','sH','sHint','sNetzL','sGo','foot'].forEach(function(k){ $(k).textContent = t(k); });
  var ttl = t('ttl').split('|');
  $('ttl').innerHTML = esc(ttl[0]) + '<span>' + esc(ttl[1] || '') + '</span>'; document.title = 'Zendure Grid · ' + ttl.join('');
  $('back').setAttribute('aria-label', t('back')); $('back').title = t('back');
  $('fName').placeholder = t('feedDefault');
  var MAX = CFG.max || 4;

  /* ---------- Dashboard-Shelly ---------- */
  function dashZeigen(){
    $('back').hidden = !CFG.eingerichtet;
    $('fCard').hidden = !CFG.eingerichtet;
    $('dHint').textContent = t(CFG.eingerichtet ? 'dHint' : 'dHintNeu');
  }
  $('dIp').value = CFG.ip || ''; $('dSid').value = CFG.sid === '' ? '' : CFG.sid;
  $('dSave').addEventListener('click', function(){
    var btn = $('dSave'); btn.disabled = true; msg('dMsg', t('testing'));
    var neu = !CFG.eingerichtet;
    post('setup', { shelly_ip: $('dIp').value.trim(), shelly_script_id: Number($('dSid').value) }).then(function(j){
      if (!j || !j.ok) throw new Error((j && j.error) || '?');
      CFG.ip = $('dIp').value.trim(); CFG.sid = Number($('dSid').value); CFG.eingerichtet = true;
      if (neu) { msg('dMsg', t('dSavedNeu'), 'ok'); setTimeout(function(){ location.href = './'; }, 900); return; }
      msg('dMsg', t('dSaved'), 'ok'); dashZeigen(); feedLaden(); trefferZeigen();
    }).catch(function(e){ msg('dMsg', e.message, 'err'); }).then(function(){ btn.disabled = false; });
  });

  /* ---------- Einspeisung (bis zu 4 Shellys, ein Knoten im Energiefluss) ---------- */
  var rows = '';
  for (var i = 0; i < MAX; i++) {
    rows += '<div class="frow"><label for="fIp' + i + '">' + esc(t('fRow', { n: i + 1 })) + '</label>' +
      '<input type="text" id="fIp' + i + '" inputmode="decimal" autocomplete="off" placeholder="192.168.x.x">' +
      '<button type="button" class="btn del" id="fDel' + i + '" aria-label="' + esc(t('fDel', { n: i + 1 })) + '" title="' + esc(t('fDel', { n: i + 1 })) + '">✕</button>' +
      '<span class="finfo" id="fInfo' + i + '"></span></div>';
  }
  $('fRows').innerHTML = rows;
  function ipFeld(i){ return $('fIp' + i); }
  function info(i, text, cls){ var el = $('fInfo' + i); el.textContent = text || ''; el.className = 'finfo' + (cls ? ' ' + cls : ''); }
  for (var j = 0; j < MAX; j++) (function(i){
    ipFeld(i).addEventListener('input', function(){ info(i, ''); trefferZeigen(); });
    $('fDel' + i).addEventListener('click', function(){ ipFeld(i).value = ''; info(i, ''); trefferZeigen(); ipFeld(i).focus(); });
  })(j);
  function feldText(q){
    if (!q.feld) return '';
    var s = q.feld;
    if (q.hinweis === 'kanal0') s += ' · ' + t('kanal0');
    else if (q.hinweis === 'summe3') s += ' · ' + t('summe3');
    return s;
  }
  function quelleText(q){
    if (!q || q.shelly === false) return [t('iNoShelly'), 'err'];
    if (q.code === 'auth') return [q.typ + ' · ' + t('iAuth'), 'err'];
    if (q.code === 'nopower') return [q.typ + ' · ' + t('iNopower'), 'err'];
    if (q.code === 'unreach') return [q.typ + ' · ' + t('iUnreach'), 'err'];
    return [[q.name, q.typ, (q.w == null ? '–' : q.w + ' W'), feldText(q)].filter(Boolean).join(' · '), ''];
  }
  var feedCfg = { aktiv:false, name:'', ips:[] };
  function feedFuellen(c, quellen){
    feedCfg = c;
    $('fSw').setAttribute('aria-checked', c.aktiv ? 'true' : 'false');
    $('fName').value = c.name || '';
    for (var i = 0; i < MAX; i++) {
      ipFeld(i).value = c.ips[i] || ''; info(i, '');
      if (quellen && quellen[i]) { var x = quelleText(quellen[i]); info(i, x[0], x[1]); }
    }
    trefferZeigen();
  }
  function feedLaden(){
    if (!CFG.eingerichtet) return;
    fetch('einspeisung?detail=1', { cache:'no-store' }).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
      if (j && typeof j.aktiv === 'boolean') feedFuellen({ aktiv:j.aktiv, name:j.name || '', ips:j.ips || [] }, j.quellen);
    }).catch(function(){});
  }
  function formIps(){ var a = []; for (var i = 0; i < MAX; i++) { var v = ipFeld(i).value.trim(); if (v) a.push(v); } return a; }
  var FEHLER = { ip:'eIp', unreach:'eUnreach', nopower:'eNopower' };
  function feedSpeichern(aktiv){
    var cfg = { aktiv: aktiv, name: $('fName').value.trim(), ips: formIps() };
    $('fSave').disabled = $('fSw').disabled = true; msg('fMsg', cfg.ips.length ? t('testing') : '');
    return post('einspeisung', cfg).then(function(j){
      if (!j || !j.ok) {
        var k = j && FEHLER[j.code];
        throw new Error(k ? t(k, { ip: j.ip || '' }) : ((j && j.error) || '?'));
      }
      msg('fMsg', t('fSaved'), 'ok'); feedLaden();
    }).catch(function(e){
      $('fSw').setAttribute('aria-checked', feedCfg.aktiv ? 'true' : 'false');
      msg('fMsg', t('eSave', { e: e.message }), 'err');
    }).then(function(){ $('fSave').disabled = $('fSw').disabled = false; });
  }
  $('fSw').addEventListener('click', function(){
    var an = $('fSw').getAttribute('aria-checked') !== 'true';
    $('fSw').setAttribute('aria-checked', an ? 'true' : 'false');
    feedSpeichern(an);
  });
  $('fSave').addEventListener('click', function(){ feedSpeichern($('fSw').getAttribute('aria-checked') === 'true'); });

  /* ---------- Suche (nur auf Knopfdruck) ---------- */
  var treffer = null;
  if (CFG.netz) $('sNetz').value = CFG.netz + '.0';
  function platzVon(ip){ for (var i = 0; i < MAX; i++) if (ipFeld(i).value.trim() === ip) return i; return -1; }
  function freierPlatz(){ for (var i = 0; i < MAX; i++) if (!ipFeld(i).value.trim()) return i; return -1; }
  function trefferZeigen(){
    if (!treffer) { $('sRes').innerHTML = ''; return; }
    var feedDa = CFG.eingerichtet;
    $('sRes').innerHTML = treffer.map(function(q, n){
      var messbar = !q.code && q.feld;
      var dt = ['<a href="http://' + esc(q.ip) + '/" target="_blank" rel="noopener">' + esc(q.ip) + '</a>', esc(q.typ)];
      if (messbar) dt.push(esc(feldText(q)), esc(q.w == null ? '–' : q.w + ' W'));
      if (q.script != null) dt.push(esc(t('script', { id: q.script })));
      var act = '';
      if (q.script != null) {
        act += (CFG.eingerichtet && CFG.ip === q.ip && Number(CFG.sid) === q.script)
          ? '<span class="note">' + esc(t('isDash')) + '</span>'
          : '<button type="button" class="btn sec small" data-dash="' + n + '">' + esc(t('asDash')) + '</button>';
      }
      if (q.code === 'auth') act += '<span class="note">' + esc(t('iAuth')) + '</span>';
      else if (!messbar) act += '<span class="note">' + esc(t('iNopower')) + '</span>';
      else if (feedDa) {
        var p = platzVon(q.ip);
        if (p >= 0) act += '<span class="note">' + esc(t('isFeed', { n: p + 1 })) + '</span>';
        else if (freierPlatz() < 0) act += '<span class="note">' + esc(t('full', { m: MAX })) + '</span>';
        else act += '<button type="button" class="btn sec small" data-take="' + n + '">' + esc(t('take')) + '</button>';
      }
      var grau = !messbar && q.script == null;
      return '<div class="hit' + (grau ? ' muted' : '') + '"><div class="who"><div class="nm">' + esc(q.name || q.typ) + '</div>' +
        '<div class="dt">' + dt.join(' · ') + '</div></div><div class="act">' + act + '</div></div>';
    }).join('');
  }
  $('sRes').addEventListener('click', function(e){
    var b = e.target.closest('button'); if (!b) return;
    if (b.hasAttribute('data-take')) {
      var q = treffer[Number(b.getAttribute('data-take'))], i = freierPlatz();
      if (i < 0) return;
      ipFeld(i).value = q.ip; var x = quelleText(q); info(i, x[0], x[1]);
      if (!$('fName').value.trim() && q.name) $('fName').value = q.name;
      msg('fMsg', t('fTaken', { n: i + 1 })); trefferZeigen();
      $('fSave').focus();
    } else if (b.hasAttribute('data-dash')) {
      var d = treffer[Number(b.getAttribute('data-dash'))];
      $('dIp').value = d.ip; $('dSid').value = d.script;
      msg('dMsg', t('dTaken')); $('dSave').focus();
    }
  });
  $('sGo').addEventListener('click', function(){
    var netz = $('sNetz').value.trim(), btn = $('sGo');
    btn.disabled = true; treffer = null; trefferZeigen();
    msg('sMsg', t('sRun', { n: netz || '…' }));
    post('setup/suche', netz ? { netz: netz } : {}).then(function(j){
      if (!j || !j.ok) throw new Error(j && j.code === 'netz' ? t('eNetz') : ((j && j.error) || '?'));
      treffer = j.treffer || [];
      $('sNetz').value = j.netz.replace('/24', '');
      msg('sMsg', t(treffer.length ? 'sDone' : 'sNone', { k: treffer.length, n: j.netz, s: String(j.dauer_s).replace('.', lang === 'en' ? '.' : ',') }), treffer.length ? 'ok' : '');
      trefferZeigen();
    }).catch(function(e){ msg('sMsg', e.message, 'err'); }).then(function(){ btn.disabled = false; });
  });

  dashZeigen(); feedLaden();
  if (location.hash === '#einspeisung' && CFG.eingerichtet) setTimeout(function(){ $('fCard').scrollIntoView(); }, 50);
})();
</script>
</body></html>
"""


class Handler(http.server.BaseHTTPRequestHandler):

    def handle(self):
        # Browser hat die Verbindung waehrend der Antwort geschlossen (Tab zu,
        # Reload, Seitenwechsel). Harmlos - kein Traceback ins Log.
        try:
            super().handle()
        except ConnectionError:
            pass

    def log_message(self, fmt, *args):
        if QUIET or SILENT:
            return
        print("[proxy] " + (fmt % args))

    def do_GET(self):
        if "?" in self.path:
            path, query = self.path.split("?", 1)
        else:
            path, query = self.path, ""

        endpoint = path.strip("/")

        if endpoint in ICON_PATHS:
            self.serve_favicon()
            return

        if endpoint in APPLE_ICON_PATHS:
            self.serve_apple_icon()
            return

        if path == "/setup":
            self.serve_setup()
            return

        if path == "/diagnose":
            self._html(DIAG_PAGE)
            return

        if path == "/diag_api":
            # Selbstcheck und Diagnosepaket (ab 7.0.0); namen=1: Geraetenamen behalten
            try:
                self._json(200, diag_sammeln("namen=1" in query.split("&")))
            except Exception as e:
                self._json(500, {"checks": [{"level": "err", "code": "shellyDown", "p": {"e": str(e)[:120]}}],
                                 "report": "Diagnose fehlgeschlagen: {}".format(e)})
            return

        if path in ("/thingspeak", "/thingsboard"):
            if ts_bridge is None:
                self.send_error(404, "Cloud-Upload nicht verfuegbar: ts_bridge.py fehlt neben dem Proxy")
                return
            if path == "/thingspeak":
                self._html(ts_bridge.page_html())
            else:
                self._html(ts_bridge.page_html_tb())
            return

        if path in ("/bericht_zendure", "/bericht_zendure/"):
            # ?download=1: als Datei speichern statt anzeigen (Knopf auf /statistik, ab 9.0.0)
            self.serve_bericht(download="download=1" in query.split("&"))
            return

        if path == "/standort":
            # Breite/Laenge des Dashboard-Shellys (oder null) fuer die Sonnenzeiten
            self._json(200, standort_holen())
            return

        if path == "/einspeisung":
            # Einstellung der Einspeisung; mit ?mess=1 auch die aktuelle Leistung
            q = query.split("&")
            self._json(200, einspeisung_stand("mess=1" in q, "detail=1" in q))
            return

        if path == "/versions":
            # Eigene Version + zuletzt geholtes versions.json fuer die Fusszeile
            self._json(200, versions_stand())
            return

        if path == "/hems":
            # HEMS-Status je Speicher fuer die Hinweise im Dashboard (ab 8.11.0)
            self._json(200, hems_stand())
            return

        if path == "/report":
            # Alle Werte eines Speichers fuer das Fenster im Dashboard (ab 9.1.0)
            dev = urllib.parse.parse_qs(query).get("dev", [""])[0]
            if not re.match(r"^\d{1,3}$", dev):
                self._json(400, {"fehler": "dev fehlt"})
                return
            stand = report_stand(int(dev))
            if stand is None:
                self._json(404, {"fehler": "Geraet unbekannt"})
                return
            self._json(200, stand)
            return

        if path in ("/konsole", "/konsole/", "/konsole_geraete", "/konsole_api"):
            self.get_konsole(path, query)
            return

        if path == "/proxy_fehler":
            # Fehlerzaehler des Tages fuer die Fusszeile des Dashboards
            self._json(200, fehler_stand())
            return

        if path == "/bericht_vorhanden":
            # Abfrage des Dashboards, ob es den Link zum Bericht zeigen soll. Als GET,
            # weil Home-Assistant-Ingress HEAD-Anfragen nicht durchreicht.
            body = json.dumps({"vorhanden": find_bericht() is not None,
                               "statistik": statistik is not None,
                               "konsole": konsole is not None}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store, must-revalidate")
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/" or path == "":
            if not is_configured():
                self.serve_setup()
            else:
                self.serve_html()
            return

        # Das klassische Dashboard ist entfernt (5.5.0) - alte Lesezeichen und
        # Home-Bildschirm-Verknuepfungen landen auf der Startseite. Relativ,
        # damit es auch hinter Ingress stimmt.
        if path == "/klassisch":
            self._redirect("./")
            return
        if path == "/klassisch/":
            self._redirect("../")
            return

        if path in ("/zeitplan", "/zeitplan/"):
            if zeitplan is None:
                self.send_error(404, "Zeitplan nicht verfuegbar: zeitplan.py fehlt neben dem Proxy")
            elif path == "/zeitplan/":
                self._redirect("../zeitplan")
            else:
                self._html(zeitplan.page_html())
            return

        if path == "/schedule":
            if zeitplan is None:
                self._json(404, {"ok": False, "error": "zeitplan.py fehlt neben dem Proxy"})
            else:
                self._json(200, zeitplan.state())
            return

        if path in ("/preise", "/preise/"):
            if preise is None:
                self.send_error(404, "Strompreis nicht verfuegbar: preise.py fehlt neben dem Proxy")
            elif path == "/preise/":
                self._redirect("../preise")
            else:
                self._html(preise.page_html())
            return

        if path in ("/statistik", "/statistik/"):
            if statistik is None:
                self.send_error(404, "Statistik nicht verfuegbar: statistik.py fehlt neben dem Proxy")
            elif path == "/statistik/":
                self._redirect("../statistik")
            else:
                self._html(statistik.page_html())
            return

        if path == "/statistik/log":          # Controller-Log als Datei (ab 9.0.2)
            if statistik is None:
                self.send_error(404, "Statistik nicht verfuegbar: statistik.py fehlt neben dem Proxy")
                return
            q = urllib.parse.parse_qs(query)
            try:
                name, body = statistik.log_export(q.get("von", [""])[0], q.get("bis", [""])[0])
            except ValueError as e:
                self.send_error(404, "Log: {}".format(e))
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/gzip")
            self.send_header("Content-Disposition", 'attachment; filename="{}"'.format(name))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/statistik_status":
            if statistik is None:
                self._json(404, {"ok": False, "error": "statistik.py fehlt neben dem Proxy"})
            else:
                st = statistik.state()
                st["bericht"] = find_bericht() is not None     # jeder Bericht, den /bericht_zendure zeigt
                self._json(200, st)
            return

        if path == "/prices":
            if preise is None:
                self._json(404, {"ok": False, "error": "preise.py fehlt neben dem Proxy"})
            else:
                self._json(200, preise.state())
            return

        if path == "/prices/probelauf":        # Entscheidungslog als Datei (ab 8.7.5)
            if preise is None:
                self._json(404, {"ok": False, "error": "preise.py fehlt neben dem Proxy"})
                return
            name, body = preise.probe_export()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="{}"'.format(name))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/fonts.css":
            self.serve_fonts()
            return

        # Alte Adresse des neuen Designs (3.5.12): Lesezeichen landen auf der
        # Startseite. Relativ, damit es auch hinter Ingress stimmt.
        if path == "/neu":
            self._redirect("./")
            return
        if path == "/neu/":
            self._redirect("../")
            return

        # Das bisherige Layout unter /b ist entfernt (3.5.12) - alte
        # Lesezeichen landen auf dem Dashboard. Relative Weiterleitung, damit
        # sie auch hinter einem Pfad-Praefix (z. B. Ingress) stimmt.
        if path == "/b" or path == "/b/":
            self.send_response(301)
            self.send_header("Location", "./" if path == "/b" else "../")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        if endpoint in API_ENDPOINTS:
            self.proxy_to_shelly(endpoint, query)
            return

        self.send_error(404, "Nicht gefunden: " + path)

    def do_HEAD(self):
        # Fuer den Bericht: das Dashboard fragt so ab, ob es den Link zeigen soll.
        # Fuer die Icons: iOS prueft das Home-Bildschirm-Symbol teils erst per
        # HEAD und nimmt sonst ein Ersatzsymbol.
        path = self.path.split("?", 1)[0]
        endpoint = path.strip("/")
        if endpoint in ICON_PATHS or endpoint in APPLE_ICON_PATHS:
            png = endpoint in APPLE_ICON_PATHS
            body = APPLE_TOUCH_ICON_PNG if png else FAVICON_SVG
            self.send_response(200)
            self.send_header("Content-Type", "image/png" if png else "image/svg+xml")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            return
        if path in ("/bericht_zendure", "/bericht_zendure/") and find_bericht():
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store, must-revalidate")
            self.end_headers()
            return
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        if self.path in ("/thingspeak", "/thingsboard"):
            self.post_cloud(self.path)
            return
        if self.path == "/schedule":
            self.post_schedule()
            return
        if self.path == "/einspeisung":
            self.post_einspeisung()
            return
        if self.path == "/setup/suche":
            self.post_suche()
            return
        if self.path in ("/prices/config", "/prices/plan", "/prices/weiter"):
            self.post_preise()
            return
        if self.path == "/statistik":
            self.post_statistik()
            return
        if self.path != "/setup":
            self.send_error(404, "Nicht gefunden: " + self.path)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            ip = str(data.get("shelly_ip") or "").strip()
            sid = data.get("shelly_script_id")

            if not IP_PATTERN.match(ip):
                self._json(200, {"ok": False, "error": "Das sieht nicht nach einer IPv4-Adresse aus."})
                return
            if not isinstance(sid, int) or isinstance(sid, bool) or sid < 0:
                self._json(200, {"ok": False, "error": "Script-ID muss eine Zahl sein (siehe Shelly-Scripts-\u00dcbersicht)."})
                return

            ok, error = test_shelly(ip, sid)
            if not ok:
                self._json(200, {"ok": False, "error": error})
                return

            save_config(ip, sid)
            say_always("[dashboard] Einrichtung gespeichert (Shelly-Script {})".format(sid))
            self._json(200, {"ok": True})
        except Exception as e:
            self._json(500, {"ok": False, "error": "Interner Fehler: {}".format(e)})

    def post_cloud(self, path):
        if ts_bridge is None:
            self._json(404, {"ok": False, "error": "ts_bridge.py fehlt neben dem Proxy"})
            return
        # Nur echtes JSON annehmen: erzwingt beim Browser einen CORS-Preflight,
        # den dieser Proxy nicht beantwortet - fremde Seiten koennen so keine
        # Keys unterschieben.
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(415, {"ok": False, "error": "JSON erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if path == "/thingspeak":
                ok, error = ts_bridge.handle_post(data)
            else:
                ok, error = ts_bridge.handle_post_tb(data)
            if ok:
                say_always("[dashboard] {}-Einstellungen gespeichert".format(
                    "ThingSpeak" if path == "/thingspeak" else "ThingsBoard"))
            self._json(200, {"ok": ok, "error": error})
        except Exception as e:
            self._json(500, {"ok": False, "error": "Interner Fehler: {}".format(e)})

    def post_schedule(self):
        if zeitplan is None:
            self._json(404, {"ok": False, "error": "zeitplan.py fehlt neben dem Proxy"})
            return
        # Nur echtes JSON annehmen (erzwingt beim Browser einen CORS-Preflight,
        # den dieser Proxy nicht beantwortet - wie bei /thingspeak).
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(415, {"ok": False, "error": "JSON erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 65536:
                self._json(413, {"ok": False, "error": "zu gross"})
                return
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            ok, error = zeitplan.handle_post(data)
            self._json(200, {"ok": ok, "error": error})
        except Exception as e:
            self._json(500, {"ok": False, "error": "Interner Fehler: {}".format(e)})

    def get_konsole(self, path, query):
        """Speicherkonsole: Seite, Geraeteliste, ein Befehl aus der festen Liste."""
        if konsole is None:
            self.send_error(404, "Konsole nicht verfuegbar: konsole.py oder zen_konsole.py fehlt neben dem Proxy")
        elif path == "/konsole/":
            self._redirect("../konsole")
        elif path == "/konsole":
            self._html(konsole.page_html())
        elif path == "/konsole_geraete":
            self._json(200, konsole.liste())
        else:
            q = urllib.parse.parse_qs(query)
            dev = q.get("dev", [""])[0]
            if not re.match(r"^[0-9]{1,3}$", dev):
                self._json(400, {"ok": False, "art": "geraet"})
                return
            self._json(*konsole.abfrage(int(dev), q.get("cmd", [""])[0]))

    def post_statistik(self):
        if statistik is None:
            self._json(404, {"ok": False, "error": "statistik.py fehlt neben dem Proxy"})
            return
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(415, {"ok": False, "error": "JSON erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 4096:
                self._json(413, {"ok": False, "error": "zu gross"})
                return
            self._json(200, statistik.handle_post(json.loads(self.rfile.read(length).decode("utf-8"))))
        except Exception as e:
            self._json(500, {"ok": False, "error": "Interner Fehler: {}".format(e)})

    def post_preise(self):
        if preise is None:
            self._json(404, {"ok": False, "error": "preise.py fehlt neben dem Proxy"})
            return
        # Nur echtes JSON annehmen (CORS-Preflight wie bei /schedule).
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(415, {"ok": False, "error": "JSON erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 8192:
                self._json(413, {"ok": False, "error": "zu gross"})
                return
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if self.path == "/prices/plan":        # nur Vorschau, speichert nichts (ab 8.5.0)
                plans, error = preise.handle_plan(data)
                self._json(200, {"ok": plans is not None, "plans": plans, "error": error})
                return
            if self.path == "/prices/weiter":      # "Preisplan fortsetzen" nach einem Eingriff von Hand (ab 8.8.0)
                if zeitplan is None or not hasattr(zeitplan, "preis_weiter"):
                    self._json(404, {"ok": False, "error": "zeitplan.py fehlt oder ist zu alt"})
                    return
                ok, error = zeitplan.preis_weiter()
                self._json(200, {"ok": ok, "error": error})
                return
            ok, error = preise.handle_config(data)
            self._json(200, {"ok": ok, "error": error})
        except Exception as e:
            self._json(500, {"ok": False, "error": "Interner Fehler: {}".format(e)})

    def post_einspeisung(self):
        # Nur echtes JSON annehmen (erzwingt beim Browser einen CORS-Preflight,
        # den dieser Proxy nicht beantwortet - wie bei /schedule).
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(415, {"ok": False, "error": "JSON erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 4096:
                self._json(413, {"ok": False, "error": "zu gross"})
                return
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            res = einspeisung_speichern(data)
            if res.get("ok"):
                say_always("[dashboard] Einspeisung im Energiefluss gespeichert ({})".format(
                    "an" if data.get("aktiv") else "aus"))
            self._json(200, res)
        except Exception as e:
            self._json(500, {"ok": False, "error": "Interner Fehler: {}".format(e)})

    def post_suche(self):
        """Shellys im Netz suchen (ab 9.2.0). POST statt GET, damit kein Vorabladen
        eines Links die Suche startet; nur JSON (CORS-Preflight wie /einspeisung)."""
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(415, {"ok": False, "error": "JSON erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 1024:
                self._json(413, {"ok": False, "error": "zu gross"})
                return
            data = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            netz = data.get("netz") if isinstance(data, dict) else None
            self._json(200, shellys_suchen(netz))
        except Exception as e:
            self._json(500, {"ok": False, "error": "Interner Fehler: {}".format(e)})

    def serve_fonts(self):
        """Die im Dashboard eingebetteten Schriften (@font-face) fuer
        Nebenseiten wie /zeitplan - so muessen sie nicht doppelt im Proxy
        stehen. Ohne Dashboard-Datei eine leere Datei (Ersatzschrift)."""
        body = b""
        path = find_html()
        if path:
            try:
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                body = "\n".join(RE_FONT_FACE.findall(text)).encode("utf-8")
            except OSError:
                pass
        self.send_response(200)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()
        self.wfile.write(body)

    def _html(self, text):
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, location):
        self.send_response(301)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _json(self, status, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def serve_favicon(self):
        self.send_response(200)
        self.send_header("Content-Type", "image/svg+xml")
        self.send_header("Content-Length", str(len(FAVICON_SVG)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(FAVICON_SVG)

    def serve_apple_icon(self):
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(APPLE_TOUCH_ICON_PNG)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(APPLE_TOUCH_ICON_PNG)

    def serve_setup(self):
        body = setup_html().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(body)

    def serve_bericht(self, download=False):
        path = find_bericht()
        if path is None:
            self.send_error(404, BERICHT_FILENAME + " nicht gefunden. Gesucht in: " + " | ".join(bericht_candidates()))
            return
        try:
            with open(path, "rb") as f:
                body = f.read()
        except OSError as e:
            self.send_error(500, "Bericht nicht lesbar ({}): {}".format(path, e))
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if download:
            # Dateiname mit dem Datum der Auswertung, z. B. bericht_2026-12-24.html
            try:
                tag = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path)))
            except OSError:
                tag = time.strftime("%Y-%m-%d")
            self.send_header("Content-Disposition", 'attachment; filename="bericht_{}.html"'.format(tag))
        # Bericht wird regelmaessig neu erzeugt - immer die aktuelle Fassung laden
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(body)

    def serve_html(self, filename=HTML_FILENAME):
        path = find_html(filename)
        if path is None:
            self.send_error(404, filename + " nicht gefunden. Gesucht in: " + " | ".join(html_candidates(filename)))
            return
        try:
            with open(path, "rb") as f:
                body = f.read()
        except OSError as e:
            msg = "Dashboard-HTML nicht lesbar ({}): {}".format(path, e)
            self.send_error(500, msg)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        # Ohne diese Angabe entscheidet der Browser selbst, wie lange er die
        # Seite behaelt - iOS Safari ist dabei sehr grosszuegig, erst recht
        # wenn die Seite als Web-App auf dem Home-Bildschirm liegt. Dann zeigt
        # das Geraet nach einem Update tagelang die alte Fassung. Im LAN kostet
        # das erneute Laden nichts.
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def proxy_to_shelly(self, endpoint, query):
        if not is_configured():
            self._json(503, {"success": False, "error": "Proxy noch nicht eingerichtet - siehe /setup"})
            return

        url = shelly_base() + endpoint
        if query:
            url += "?" + query

        try:
            wait = (KVS_SET_TIMEOUT if endpoint == "kvs_set_api" else
                    CONFIG_TIMEOUT if endpoint == "config_api" else TIMEOUT)
            with urllib.request.urlopen(url, timeout=wait) as resp:
                body = resp.read()
                status = resp.status
                content_type = resp.headers.get("Content-Type", "application/json")
            if ts_bridge is not None and endpoint == "status_api" and status == 200:
                ts_bridge.feed(body)   # mitlesen; tut nichts, wenn ThingSpeak inaktiv
            elif ts_bridge is not None and endpoint == "config_api" and status == 200:
                ts_bridge.feed_config(body)   # Sollwert; tut nichts, wenn das Attribut aus ist
            if endpoint == "config_api" and status == 200:
                namen_merken(body)            # Geraetenamen fuers Bedienungsprotokoll
                if preise is not None:
                    preise.feed_config(body)  # Ladeleistung und Reserve fuer die Preis-Vorschau
            elif endpoint == "status_api" and status == 200 and preise is not None:
                preise.feed_status(body)      # Ladestand fuer Probelauf und Vorschau (ab 8.7.0)
            if zeitplan is not None and status == 200 and endpoint in ("config_api", "status_api") \
                    and "bg=" not in query:
                zeitplan.feed(endpoint, body)   # Zeitplan spart sich so eigene Abfragen
            elif zeitplan is not None and status == 200 and endpoint == "kvs_set_api":
                zeitplan.feed_kvs(query, body)  # Schalter aus dem Dashboard sofort kennen
        except urllib.error.HTTPError as e:
            # Shelly hat selbst einen Fehlerstatus geliefert (z.B. 400/500) -
            # 1:1 durchreichen, damit die Seite die echte Fehlermeldung sieht.
            body = e.read()
            status = e.code
            content_type = "application/json"
            fehler_merken("shelly", endpoint, "HTTP {}".format(e.code))
        except Exception as e:
            # Zeitueberschreitung oder keine Verbindung. "art" liest das Dashboard.
            reason = getattr(e, "reason", e)
            art = "timeout" if isinstance(reason, (socket.timeout, TimeoutError)) or "timed out" in str(reason) else "unreachable"
            grund = str(reason)
            body = json.dumps({"success": False, "art": art,
                               "error": "Shelly nicht erreichbar: " + grund}).encode("utf-8")
            status = 502
            content_type = "application/json"
            fehler_merken(art, endpoint, grund)

        if endpoint == "kvs_set_api":
            bedienung_protokollieren(query, status, body)

        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def fetch_status_for_bridge(query=""):
    """Wird von ts_bridge nur aufgerufen, wenn ein Cloud-Upload aktiv ist.
    query: "bg=wake" (ein Poll im Script anstossen) oder "bg=read" (nur
    lesen) - beide ohne den schnellen 8-s-Takt des Scripts (ab 3.5.11)."""
    if not is_configured():
        raise RuntimeError("Proxy noch nicht eingerichtet")
    url = shelly_base() + "status_api" + ("?" + query if query else "")
    with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
        return resp.read()


def fetch_config_for_bridge():
    """Wird von ts_bridge nur fuer das Sollwert-Attribut aufgerufen, ohne
    offenes Dashboard hoechstens alle 15 min."""
    if not is_configured():
        raise RuntimeError("Proxy noch nicht eingerichtet")
    with urllib.request.urlopen(shelly_base() + "config_api", timeout=CONFIG_TIMEOUT) as resp:
        return resp.read()


def shelly_get(endpoint, query="", timeout=TIMEOUT):
    """Fuer den Zeitplan: ein API-Endpunkt des Shelly-Scripts, Antwort als
    Bytes. Fehler (auch HTTP-Status) werden geworfen und als Proxy-Fehler
    gezaehlt."""
    if not is_configured():
        raise RuntimeError("Proxy noch nicht eingerichtet")
    url = shelly_base() + endpoint + ("?" + query if query else "")
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read()
        if ts_bridge is not None and endpoint == "config_api":
            ts_bridge.feed_config(body)   # Abfrage des Zeitplans fuer den Sollwert mitnutzen
        if preise is not None and endpoint == "config_api":
            preise.feed_config(body)
        elif preise is not None and endpoint == "status_api":
            preise.feed_status(body)      # auch der Zeitplan liest status_api (ab 8.7.0)
        return body
    except urllib.error.HTTPError as e:
        fehler_merken("shelly", endpoint, "HTTP {}".format(e.code))
        raise
    except Exception as e:
        reason = getattr(e, "reason", e)
        art = "timeout" if isinstance(reason, (socket.timeout, TimeoutError)) or "timed out" in str(reason) else "unreachable"
        fehler_merken(art, endpoint, str(reason))
        raise


def konsole_geraete():
    """Fuer die Speicherkonsole: Speicher aus config_api als {id: {"ip", "name"}}.
    Hat seit dem Start noch kein Dashboard gefragt, holt der Proxy sie einmal selbst."""
    with HEMS_LOCK:
        ips = dict(HEMS["ips"])
    if not ips:
        try:
            namen_merken(shelly_get("config_api", timeout=CONFIG_TIMEOUT))
        except Exception:
            return {}
        with HEMS_LOCK:
            ips = dict(HEMS["ips"])
    return {i: {"ip": ip, "name": GERAETE_NAMEN.get(i, "Speicher {}".format(i + 1))} for i, ip in ips.items()}


def get_lan_ip():
    # Ermittelt die LAN-IP dieses Rechners (ohne eine echte Verbindung
    # aufzubauen) - fuer eine hilfreiche Ausgabe, von welcher Adresse aus
    # andere Rechner im Netz diesen Proxy erreichen koennen. Ohne bekannte
    # Shelly-IP wird stattdessen ein oeffentlicher Adressraum als Ziel fuer
    # die (nie tatsaechlich aufgebaute) UDP-"Verbindung" verwendet.
    target = CONFIG["shelly_ip"] or "192.168.1.1"
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((target, 80))
        return s.getsockname()[0]
    except Exception:
        return "<lan-ip-dieses-rechners>"
    finally:
        s.close()


def parse_args():
    global QUIET, SILENT, OPEN_BROWSER, BERICHT_PATH, UPDATE_CHECK
    for arg in sys.argv[1:]:
        if arg in ("-q", "--quiet"):
            QUIET = True
        elif arg in ("-s", "--silent"):
            SILENT = True
        elif arg == "--browser":
            OPEN_BROWSER = True
        elif arg == "--no-browser":
            OPEN_BROWSER = False
        elif arg == "--no-update-check":
            UPDATE_CHECK = False
        elif arg.startswith("--bericht="):
            BERICHT_PATH = arg.split("=", 1)[1] or None
        elif arg in ("-h", "--help"):
            print(__doc__)
            sys.exit(0)
        else:
            sys.stderr.write("Unbekannte Option: {}  (-h fuer Hilfe)\n".format(arg))
            sys.exit(1)


def has_display():
    """Grobe Schaetzung, ob hier jemand vor einem Bildschirm sitzt.
    Windows/macOS: ja (auch die exe). Linux: nur mit X11/Wayland - eine
    Synology-Aufgabe, ein Docker-Container (Home Assistant) oder eine
    SSH-Sitzung haben beides nicht."""
    if sys.platform.startswith("win") or sys.platform == "darwin":
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def say(msg):
    if not SILENT:
        print(msg)


def modul_versionen():
    """Zeilen fuers Startprotokoll: Version von ts_bridge.py, zeitplan.py und preise.py,
    mit Warnung, wenn sie nicht zur Proxy-Version passen (z. B. nur
    zendure_proxy.py erneuert). Dateien vor 6.2.2 haben keine VERSION."""
    zeilen = []
    for datei, modul in (("ts_bridge.py", ts_bridge), ("zeitplan.py", zeitplan), ("preise.py", preise),
                         ("statistik.py", statistik), ("konsole.py", konsole)):
        if modul is None:
            continue
        v = getattr(modul, "VERSION", None)
        if v == APP_VERSION:
            zeilen.append("  {:<13}{}".format(datei, v))
        else:
            zeilen.append("  WARNUNG: {} ist {}, Proxy {} - bitte alle Proxy-Dateien aus demselben "
                          "Release verwenden".format(datei, v or "aelter als 6.2.2", APP_VERSION))
    return zeilen


def say_always(msg):
    """Wie say(), aber auch mit -q (Schalten des Zeitplans gehoert ins Log
    der Home-Assistant-App). Nur --silent schweigt."""
    if not SILENT:
        print(msg, flush=True)


# ---------------------------------------------------------------
# Diagnose (ab 7.0.0): Selbstcheck und Diagnosepaket fuer den Support
# ---------------------------------------------------------------
# Das Protokoll des Proxys (letzte LOGBUF_MAX Zeilen) wird im Speicher
# mitgeschrieben - die Ausgabe auf der Konsole bleibt unveraendert.
LOGBUF_MAX = 300
LOGBUF = collections.deque(maxlen=LOGBUF_MAX)
# Ab 8.9.0 zusaetzlich in einer Datei, damit es Neustart und App-Update
# uebersteht. Beim Start wird sie wieder eingelesen.
LOG_FILENAME = "zendure_proxy.log"
LOG_MAX = 1000                  # so viele Zeilen (rund 100 KB) ...
LOG_TAGE = 14                   # ... und hoechstens so alt
LOG_LUFT = 200                  # erst mit so vielen Zeilen zu viel neu schreiben, sonst nur anhaengen
LOG_TAKT_S = 600                # gesammelt alle 10 Minuten schreiben (SD-Karten schonen)
LOG_ZEILE_MAX = 500             # laengere Zeilen kuerzen
RE_LOG_ZEIT = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ")
# Zeilen, die es nur ohne -q gibt (jede Anfrage, jeder Upload) - sie wuerden alles andere verdraengen.
# Ab 9.1.1 nur noch Abrufe, die geklappt haben (Status unter 400): Abrufe mit Fehler und Meldungen
# wie "[proxy] Fehler bei ..." oder "[proxy] Neuere Version ..." bleiben stehen (vorher fiel jede
# Zeile mit "[proxy] " weg). Gilt auch fuer die Diagnose (LOGBUF), nicht fuer die Konsole.
RE_LOG_OHNE = re.compile(r'^\[proxy\] "[A-Z]+ [^"]*" [123]\d\d |'
                         r"^\[(?:bridge|thingspeak|thingsboard)\] .*(?:gesendet|eigene Abfrage|: keine Daten)")
LOGDATEI = {"zeilen": collections.deque(maxlen=LOG_MAX), "neu": [], "n": 0, "fehler": None}
LOG_LOCK = threading.Lock()         # Zeilen im Speicher (kurz gehalten)
LOG_DATEI_LOCK = threading.Lock()   # Schreiben der Datei
DIAG_ZENDASH_DABY = "4.7.0"     # ab dieser Version meldet zendash den Grund einer Sperre
DIAG_KALT_C = 5                 # Geraet oder Akkupack darunter: Befund "kalt"
DIAG_FROST_C = 10               # kuehlstes Pack darunter + is_error 1: Kaelteschutz (wie Schneeflocke und Kaelte-Weckruf)
DIAG_ZENDASH_KVSHOST = "4.7.1"  # ab dieser Version nennt zendash den Controller-Shelly
DIAG_CTRL_TIMEOUT = 4
RE_DIAG_CTRL_TYPE = re.compile(r'SCRIPT_TYPE\s*=\s*"zdmc-controller"')
RE_DIAG_VERSION = re.compile(r'\bVERSION\s*=\s*"([^"]+)"')
DIAG_DISCUSSION_URL = "https://github.com/surfer1264/Zendure-Stuff/discussions/new?category=q-a"


class LogMitschnitt:
    """Reicht jede Ausgabe unveraendert weiter und merkt sich die letzten
    Zeilen mit Uhrzeit fuer das Diagnosepaket."""

    def __init__(self, stream):
        self._s = stream
        self._teil = ""
        self._lock = threading.Lock()

    def write(self, text):
        self._s.write(text)
        if text:
            with self._lock:
                zeilen = (self._teil + text).split("\n")
                self._teil = zeilen.pop()
                stempel = time.strftime("%Y-%m-%d %H:%M:%S ")
                for z in zeilen:
                    # ab 9.1.1 ohne die laufenden Abrufe (GET ... 200): sonst reichen die 300 Zeilen
                    # bei offenem Dashboard nur rund 18 Minuten zurueck
                    if z.strip() and not RE_LOG_OHNE.search(z):
                        LOGBUF.append(stempel + z)
                        logdatei_merken(stempel, z)
        return len(text) if text else 0

    def flush(self):
        self._s.flush()

    def __getattr__(self, name):
        return getattr(self._s, name)


def logdatei_merken(stempel, zeile):
    """Zeile fuer die Protokolldatei vormerken, geschrieben wird gesammelt."""
    if RE_LOG_OHNE.search(zeile):
        return
    z = stempel + diag_schluessel(RE_DIAG_MAIL.sub("<Mail>", zeile.strip("\r")[:LOG_ZEILE_MAX]))
    with LOG_LOCK:
        LOGDATEI["zeilen"].append(z)
        LOGDATEI["neu"].append(z)
        del LOGDATEI["neu"][:-LOG_MAX]


def _log_grenze():
    return (datetime.date.today() - datetime.timedelta(days=LOG_TAGE)).isoformat()


def logdatei_pfad():
    return os.path.join(data_dir(), LOG_FILENAME)


def logdatei_laden():
    """Beim Start: Protokoll von vor dem Neustart uebernehmen."""
    try:
        with open(logdatei_pfad(), encoding="utf-8", errors="replace") as f:
            alle = [z.rstrip("\r\n") for z in f]
    except OSError:
        return                                       # noch keine Datei
    ab = _log_grenze()
    gut = [z for z in alle if RE_LOG_ZEIT.match(z) and z[:10] >= ab][-LOG_MAX:]
    with LOG_LOCK:
        LOGDATEI["zeilen"].extend(gut)
        LOGDATEI["n"] = len(alle)
    LOGBUF.extend(gut[-LOGBUF_MAX:])


def logdatei_schreiben(warten=5):
    """Vorgemerkte Zeilen anhaengen. Wird die Datei zu lang, einmal neu
    schreiben (erst daneben, dann tauschen). Meldet Fehler nur in der
    Diagnose - eine Meldung im Protokoll wuerde sich selbst ausloesen."""
    if not LOG_DATEI_LOCK.acquire(timeout=warten):
        return
    try:
        if not LOG_LOCK.acquire(timeout=warten):
            return
        try:
            neu, LOGDATEI["neu"] = LOGDATEI["neu"], []
            alle = list(LOGDATEI["zeilen"])
        finally:
            LOG_LOCK.release()
        if not neu:
            return
        pfad = logdatei_pfad()
        try:
            if LOGDATEI["n"] + len(neu) > LOG_MAX + LOG_LUFT:
                ab = _log_grenze()
                alle = [z for z in alle if z[:10] >= ab]
                with open(pfad + ".tmp", "w", encoding="utf-8", newline="\n") as f:
                    f.write("\n".join(alle) + "\n")
                os.replace(pfad + ".tmp", pfad)
                LOGDATEI["n"] = len(alle)
            else:
                with open(pfad, "a", encoding="utf-8", newline="\n") as f:
                    f.write("\n".join(neu) + "\n")
                LOGDATEI["n"] += len(neu)
            LOGDATEI["fehler"] = None
        except OSError as e:
            LOGDATEI["fehler"] = e.strerror or type(e).__name__
            if LOG_LOCK.acquire(timeout=warten):     # beim naechsten Mal erneut
                try:
                    LOGDATEI["neu"] = (neu + LOGDATEI["neu"])[-LOG_MAX:]
                finally:
                    LOG_LOCK.release()
    finally:
        LOG_DATEI_LOCK.release()


def _logdatei_schleife():
    while True:
        time.sleep(LOG_TAKT_S)
        logdatei_schreiben()


def _beenden(signum, _frame):
    """SIGTERM (Home Assistant, Docker, systemd): Rest sichern, dann wie bisher enden."""
    logdatei_schreiben(1)
    if statistik is not None:
        statistik.beenden()
    signal.signal(signum, signal.SIG_DFL)
    os.kill(os.getpid(), signum)


_WIN_HANDLER = None   # Verweis halten, sonst raeumt Python den Rueckruf weg


def _win_schliessen_abfangen():
    """Windows: Fenster zu, Abmelden, Herunterfahren beenden den Prozess ohne
    atexit. Windows laesst dem Rueckruf dafuer ein paar Sekunden: Rest sichern.
    Strg+C und Strg+Pause laufen weiter normal (KeyboardInterrupt, atexit)."""
    global _WIN_HANDLER
    try:
        import ctypes
        from ctypes import wintypes

        def rueckruf(art):
            if art in (2, 5, 6):          # CTRL_CLOSE_EVENT, CTRL_LOGOFF_EVENT, CTRL_SHUTDOWN_EVENT
                try:
                    logdatei_schreiben(1)
                    if statistik is not None:
                        statistik.beenden()
                except Exception:
                    pass
            return False                  # Windows-Standard folgt (Prozess endet)

        _WIN_HANDLER = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)(rueckruf)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_WIN_HANDLER, True)
    except Exception:
        pass


def logdatei_start():
    threading.Thread(target=_logdatei_schleife, daemon=True).start()
    atexit.register(logdatei_schreiben)
    if statistik is not None:
        atexit.register(statistik.beenden)
    if os.name == "nt":
        _win_schliessen_abfangen()
    else:
        try:
            signal.signal(signal.SIGTERM, _beenden)
        except (ValueError, OSError):
            pass


def _ver_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split(".")[:3])
    except (TypeError, ValueError):
        return None


def _laufumgebung():
    if getattr(sys, "frozen", False):
        return "Programm (EXE/macOS)"
    if os.environ.get("ZENDURE_DATA_DIR") == "/data":
        return "Home-Assistant-App"
    return "Python-Script"


RE_DIAG_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
RE_DIAG_MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# Benutzerordner in Pfaden (Windows, macOS, Linux) - enthalten den Anmeldenamen
RE_DIAG_HOME = re.compile(r"(?i)\b([a-z]:[\\/](?:users|benutzer)[\\/]|/users/|/home/)[^\\/\s]+")
RE_DIAG_LANG = re.compile(r"(?<![\w-])[A-Za-z0-9]{12,}(?![\w-])")


def diag_schluessel(text):
    """Schluessel, Tokens, Seriennummern (lang, Ziffern UND Buchstaben) ersetzen."""
    def lang(m):
        z = m.group(0)
        return "<SCHLUESSEL>" if any(c.isdigit() for c in z) and any(c.isalpha() for c in z) else z
    return RE_DIAG_LANG.sub(lang, text)


def diag_anonym(text, namen):
    """Adressen, Mailadressen und lange Schluessel/Seriennummern ersetzen,
    Geraetenamen (namen: {name: ersatz}) ebenso, wenn uebergeben."""
    ips = {}

    def ip(m):
        if m.group(0) not in ips:
            ips[m.group(0)] = "<IP-{}>".format(len(ips) + 1)
        return ips[m.group(0)]

    host = CONFIG.get("shelly_ip")
    if host and not RE_DIAG_IP.fullmatch(str(host)):
        text = text.replace(str(host), "<Shelly-Adresse>")
    text = RE_DIAG_IP.sub(ip, text)
    text = RE_DIAG_MAIL.sub("<Mail>", text)
    text = RE_DIAG_HOME.sub(lambda m: m.group(1) + "<Benutzer>", text)

    text = diag_schluessel(text)
    for name in sorted(namen, key=len, reverse=True):
        if name and len(name) >= 3:
            text = text.replace(name, namen[name])
    return text


# Texte der Befunde fuer das Diagnosepaket (die Seite uebersetzt selbst)
DIAG_TEXTE = {
    "setup": "Proxy noch nicht eingerichtet (Dashboard-Shelly fehlt)",
    "proxyFiles": "Proxy-Dateien aus verschiedenen Versionen: {d}",
    "shellyDown": "Dashboard-Shelly nicht erreichbar: {e}",
    "kvsBad": "zendash kann die KVS nicht lesen - Netz zum Regel-Shelly gestoert?",
    "zendashUpdate": "zendash {v} - neuere Version {n} verfuegbar",
    "ctrlDown": "Controller-Shelly nicht erreichbar: {e}",
    "ctrlNone": "Auf dem Controller-Shelly kein Controller-Script gefunden",
    "ctrlStopped": "Controller-Script laeuft nicht (Script {i})",
    "ctrlUpdate": "Controller {v} - neuere Version {n} verfuegbar",
    "zendashOldDaBy": "zendash {v}: Grund einer Entladesperre erst ab {n}",
    "devOffline": "{d}: nicht erreichbar",
    "wdOff": "Watchdog im zendash-Script ist aus - der Zeitplan schaltet nicht",
    "noWatch": "{d}: vom Watchdog nicht ueberwacht (watch: false) - der Zeitplan schaltet dieses Geraet nicht",
    "planErr": "Zeitplan: {e}",
    "planStale": "Zeitplan: letzter Durchlauf vor {m} min",
    "daLocked": "{d}: Entladen gesperrt{g}",
    "cellLow": "{d}: schwaechste Zelle {v} V unter der Warnschwelle {w} V",
    "cellReset": "{d}: schwaechste Zelle {v} V unter der Freigabeschwelle {r} V",
    "devCold": "{d}: Geraet kalt ({t} °C, unter {g} °C)",
    "packCold": "{d}: kuehlstes Akkupack {t} °C (unter {g} °C)",
    "packFrost": "{d}: Kaeltewarnung",
    "empty": "{d}: leer (socLimit 2), Entladen vom Geraet gesperrt",
    "socSetCalib": "{d}: Ladegrenze am Geraet {v} % - Auto-Kalibrierung nicht moeglich",
    "calibRun": "{d}: Auto-Kalibrierung laeuft",
    "noLocation": "Kein Standort im Shelly - Sonnenauf- und -untergang nach Ersatzzeiten ({f})",
    "coldRun": "{d}: Kaelte-Weckruf laeuft",
    "errorsToday": "Heute {n} Fehler beim Zugriff auf den Shelly, zuletzt {z} ({a})",
    "allOk": "Keine Auffaelligkeiten gefunden",
}
DIAG_GRUND = {"volt": "Spannungssperre", "plan": "Zeitplan", "dash": "von Hand", "ext": "extern (z. B. Home Assistant)"}


def _diag_rpc(host, pfad):
    """Lesende RPC-Abfrage an einen Shelly (nur fuer die Diagnose)."""
    with urllib.request.urlopen("http://{}/rpc/{}".format(host, pfad), timeout=DIAG_CTRL_TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def diag_script(host, sid):
    """Zustand eines Scripts (ab 7.2.0): Speicher und Fehler aus
    Script.GetStatus, Laufzeit des Shellys aus Sys.GetStatus. Beides liest
    nur, auf allen Shellys mit Scripten gleich (Plus, Pro, Mini, Gen3, Gen4)."""
    try:
        s = _diag_rpc(host, "Script.GetStatus?id={}".format(int(sid)))
    except Exception as e:
        return {"error": str(e)[:120]}
    out = {k: s.get(k) for k in ("running", "mem_used", "mem_peak", "mem_free", "errors", "error_msg")}
    try:
        out["uptime"] = _diag_rpc(host, "Sys.GetStatus").get("uptime")
    except Exception:
        pass
    return out


def _diag_mem_prozent(s):
    """Speicherspitze in % des Script-Speichers (belegt + frei), oder None."""
    used, peak, free = s.get("mem_used"), s.get("mem_peak"), s.get("mem_free")
    if not all(isinstance(x, (int, float)) for x in (used, peak, free)) or used + free <= 0:
        return None
    return int(round(100.0 * peak / (used + free)))


def _diag_dauer(sek):
    """Laufzeit lesbar: '3 T 04:12 h' bzw. '04:12 h'."""
    if not isinstance(sek, (int, float)):
        return "?"
    sek = int(sek)
    t, rest = divmod(sek, 86400)
    return "{}{:02d}:{:02d} h".format("{} T ".format(t) if t else "", rest // 3600, (rest % 3600) // 60)


def diag_controller(host):
    """Version des Controller-Scripts auf dem Controller-Shelly (ab 7.1.0).
    Liest Script.List und vom Anfang jedes Scripts SCRIPT_TYPE und VERSION -
    nur wenn die Diagnose geoeffnet wird. Ergebnis: {"version", "id",
    "running"} oder {"error"} bzw. {"none": True}."""
    def rpc(pfad):
        return _diag_rpc(host, pfad)
    try:
        liste = rpc("Script.List").get("scripts") or []
    except Exception as e:
        return {"error": str(e)[:120]}
    for sc in liste[:10]:
        try:
            code = rpc("Script.GetCode?id={}&offset=0&len=600".format(int(sc.get("id")))).get("data") or ""
        except Exception:
            continue
        if not RE_DIAG_CTRL_TYPE.search(code):
            continue
        m = RE_DIAG_VERSION.search(code)
        return {"version": m.group(1) if m else None, "id": sc.get("id"), "running": sc.get("running")}
    return {"none": True}


def _diag_wann(zeit, tage):
    """'heute 19:00', 'morgen 19:00' oder '19:00 (in 3 Tagen)'."""
    if tage in (0, None):
        return "heute " + str(zeit)
    if tage == 1:
        return "morgen " + str(zeit)
    return "{} (in {} Tagen)".format(zeit, tage)


def diag_soclog():
    return zeitplan.soclog_data() if zeitplan is not None else {}


def diag_soclog_zeile(rows):
    """Eine Zeile je Geraet: "14.11. 54/d3, 15.11. 61/d4~ ... (n Werte, min 22, Median 47, max 91)"."""
    if not rows:
        return "noch keine Werte"
    teile, gut = [], []
    for datum, soc, tage, merker in rows:
        merker = merker or ""
        teile.append("{}.{}. {}/d{}{}{}".format(datum[8:10], datum[5:7], soc, "?" if tage is None else tage,
                                                "~" if "e" in merker else "", "*" if "k" in merker else ""))
        if "k" not in merker and isinstance(soc, (int, float)):
            gut.append(soc)
    zus = ""
    if gut:
        g = sorted(gut)
        med = g[len(g) // 2] if len(g) % 2 else (g[len(g) // 2 - 1] + g[len(g) // 2]) / 2
        zus = " ({} Werte, min {:g}, Median {:g}, max {:g})".format(len(g), g[0], med, g[-1])
    return ", ".join(teile) + zus


def diag_leistung(h):
    """Leistungen eines Geraets fuer die Diagnose, gerechnet wie die Kachel im
    Dashboard (acPower, ab 8.0.3): Solar + aus dem Akku - in den Akku - Offgrid.
    Die gemeldeten Werte stehen in Klammern daneben, damit eine haengende
    Hausabgabe (outputHomePower) auffaellt."""
    def w(k):
        v = h.get(k)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    home, grid, pv = w("home"), w("gridIn"), w("pv")
    rein, raus, off = w("packOut"), w("packIn"), w("offGrid")      # Sicht des Geraets: packOut laedt den Akku
    akku = rein - raus if rein is not None and raus is not None else None
    teile = []
    if home is not None:
        teile.append("ins Haus {}".format(home))
    if grid is not None:
        teile.append("vom Netz {}".format(grid))
    if pv is not None:
        teile.append("Solar {}".format(pv))
    if akku is not None:
        teile.append("Akku {}".format("laedt {}".format(akku) if akku > 0 else "entlaedt {}".format(-akku) if akku < 0 else "0"))
    if off:
        teile.append("Offgrid {}".format(off))
    if akku is not None:
        ges = round((pv or 0) - akku - (off or 0))
    elif home is not None and grid is not None:
        ges = round(home - grid)
    else:
        ges = h.get("power")
    return "Leistung {} W{}".format(ges, " (gemeldet: {})".format(", ".join(teile)) if teile else "")


def diag_sammeln(namen_behalten=False):
    """Selbstcheck + Diagnosepaket. Gibt {"checks": [...], "report": text}."""
    checks = []

    def befund(stufe, code, **p):
        checks.append({"level": stufe, "code": code, "p": p})

    if not is_configured():
        befund("err", "setup")
        return {"checks": checks, "report": "Proxy noch nicht eingerichtet.", "created": time.strftime("%Y-%m-%d %H:%M:%S")}

    # Versionen der Proxy-Dateien
    falsch = [z.strip() for z in modul_versionen() if "WARNUNG" in z]
    if falsch:
        befund("err", "proxyFiles", d="; ".join(falsch))

    cfg = st = None
    try:
        cfg = json.loads(shelly_get("config_api", "", CONFIG_TIMEOUT).decode("utf-8"))
    except Exception as e:
        befund("err", "shellyDown", e=str(e)[:120])
    try:
        st = json.loads(shelly_get("status_api", "bg=read").decode("utf-8"))
    except Exception as e:
        if cfg is not None:
            befund("err", "shellyDown", e=str(e)[:120])
    cfg = cfg if isinstance(cfg, dict) else {}
    st = st if isinstance(st, dict) else {}
    if cfg.get("kvs") is False:
        befund("err", "kvsBad")

    # zendash-Version
    zv = cfg.get("version")
    with VERSIONS_LOCK:
        m = VERSIONS["manifest"] or {}
    scripts = m.get("scripts") or {}
    neu_z = (scripts.get("zdmc-zendash-watch") or {}).get("version")
    neu_c = (scripts.get("zdmc-controller") or {}).get("version")
    if zv and neu_z and _ver_tuple(neu_z) and _ver_tuple(zv) and _ver_tuple(neu_z) > _ver_tuple(zv):
        befund("info", "zendashUpdate", v=zv, n=neu_z)
    if zv and _ver_tuple(zv) and _ver_tuple(zv) < _ver_tuple(DIAG_ZENDASH_DABY):
        befund("info", "zendashOldDaBy", v=zv, n=DIAG_ZENDASH_DABY)

    # Controller-Version (ab 7.1.0, braucht zendash ab 4.7.1 fuer die Adresse)
    ctrl = None
    if cfg.get("kvsHost"):
        ctrl = diag_controller(cfg.get("kvsHost"))
        if ctrl.get("error"):
            befund("warn", "ctrlDown", e=ctrl["error"])
        elif ctrl.get("none"):
            befund("warn", "ctrlNone")
        else:
            if ctrl.get("running") is False:
                befund("err", "ctrlStopped", i=ctrl.get("id"))
            cv = ctrl.get("version")
            if cv and neu_c and _ver_tuple(neu_c) and _ver_tuple(cv) and _ver_tuple(neu_c) > _ver_tuple(cv):
                befund("info", "ctrlUpdate", v=cv, n=neu_c)

    # Speicher, Fehler und Laufzeit beider Scripte (ab 7.2.0) - nur im
    # Diagnosepaket, nicht als Befund im Selbstcheck
    sstat = []
    if cfg:
        sstat.append(("zendash", CONFIG.get("shelly_script_id"),
                      diag_script(CONFIG.get("shelly_ip"), CONFIG.get("shelly_script_id"))))
    if ctrl and ctrl.get("id") is not None and not ctrl.get("error"):
        sstat.append(("Controller", ctrl.get("id"), diag_script(cfg.get("kvsHost"), ctrl.get("id"))))

    # Geraete
    devs = [d for d in cfg.get("devices") or [] if isinstance(d, dict)]
    hubs = {h.get("id"): h for h in st.get("hubs") or [] if isinstance(h, dict)}
    wd = cfg.get("watchdog") or {}
    namen = {}
    for k, d in enumerate(devs):
        if d.get("label"):
            namen[str(d.get("label"))] = "Geraet {}".format(k + 1)

    def nm(d):
        lbl = d.get("label") or "dev{}".format(d.get("id"))
        return lbl if namen_behalten else namen.get(str(lbl), lbl)

    plan = zs = None
    plan_an = False
    if zeitplan is not None:
        try:
            zs = zeitplan.state()
            plan = zs.get("plan") or {}
            plan_an = bool(zs.get("active"))
        except Exception as e:
            befund("err", "planErr", e=str(e)[:120])
    if plan_an and wd and not wd.get("enabled"):
        befund("warn", "wdOff")
    calib_on = {}
    for x in ((plan or {}).get("calib") or {}).get("devices") or []:
        if (plan or {}).get("calib", {}).get("enabled") and x.get("on"):
            calib_on[x.get("id")] = True
    calib_run = set(d.get("id") for d in ((zs or {}).get("calib") or {}).get("devices") or [] if d.get("running"))
    cold_run = set(d.get("id") for d in ((zs or {}).get("coldKick") or {}).get("devices") or [] if d.get("running"))

    for d in devs:
        i = d.get("id")
        h = hubs.get(i) or {}
        if h.get("online") is False:
            befund("warn", "devOffline", d=nm(d))
            continue
        if plan_an and not d.get("watch") and i not in (plan or {}).get("excluded", []):
            befund("info", "noWatch", d=nm(d))
        if i in calib_run:
            befund("info", "calibRun", d=nm(d))
        if i in cold_run:
            befund("info", "coldRun", d=nm(d))
        if not d.get("dischargeAllowed") and not (not d.get("reverse") and float(d.get("inputLimit") or 0) > 0):
            befund("info", "daLocked", d=nm(d), g=d.get("daBy") or "")
        if h.get("socLimit") == 2:
            befund("info", "empty", d=nm(d))
        mv = h.get("minVol")
        warn = wd.get("minVoltWarn")
        reset = wd.get("minVoltReset")
        if d.get("watch") and isinstance(mv, (int, float)) and mv > 0 and isinstance(warn, (int, float)) and mv / 100.0 < warn:
            befund("err", "cellLow", d=nm(d), v="%.2f" % (mv / 100.0), w="%.2f" % warn)
        elif (d.get("watch") and isinstance(mv, (int, float)) and mv > 0 and isinstance(reset, (int, float))
              and mv / 100.0 < reset):
            # zwischen Warn- und Freigabeschwelle: eine Spannungssperre wuerde nicht aufgehoben
            befund("info", "cellReset", d=nm(d), v="%.2f" % (mv / 100.0), r="%.2f" % reset)
        # Kaelte (ab 7.1.0): Geraet (hyperTmp) und kuehlstes Akkupack (kleinstes maxTemp)
        t = h.get("temp")
        if isinstance(t, (int, float)) and t < DIAG_KALT_C:
            befund("info", "devCold", d=nm(d), t="%g" % t, g=DIAG_KALT_C)
        t = h.get("packTempLow")
        # Kaelteschutz (ab 7.3.0, zendash_watch ab 4.8.0): Geraet meldet Fehler
        # (is_error 1) und kuehlstes Pack unter DIAG_FROST_C - ersetzt "packCold"
        if isinstance(t, (int, float)) and t < DIAG_FROST_C and h.get("isError") == 1:
            befund("err", "packFrost", d=nm(d))
        elif isinstance(t, (int, float)) and t < DIAG_KALT_C:
            befund("warn", "packCold", d=nm(d), t="%g" % t, g=DIAG_KALT_C)
        ss = h.get("socSet")
        if calib_on.get(i) and isinstance(ss, (int, float)) and ss < 100:
            befund("warn", "socSetCalib", d=nm(d), v="%g" % ss)

    # Standort (ab 7.7.1): nur melden, wenn eine Funktion die Sonnenzeiten braucht
    sonne = None
    if zs is not None and hasattr(zeitplan, "sun_info"):
        try:
            p = plan or {}
            brauchen = []
            if (p.get("minSoc") or {}).get("enabled"):
                brauchen.append("minSoc")
            if (p.get("calib") or {}).get("enabled") and (p.get("calib") or {}).get("sun"):
                brauchen.append("calib")
            if (p.get("coldKick") or {}).get("enabled"):
                brauchen.append("cold")
            if p.get("enabled") and hasattr(zeitplan, "plan_sun") and zeitplan.plan_sun(p):
                brauchen.append("sunwin")               # Sonnenfenster (ab 8.0.0)
            sonne = zeitplan.sun_info(standort_holen(neu=True))
            with STANDORT_LOCK:
                gelesen = STANDORT["ok"]
            sonne["gelesen"] = gelesen
            if brauchen and gelesen and not sonne["fromLocation"]:
                befund("info", "noLocation", f=",".join(brauchen))
        except Exception as e:
            sonne = {"fehler": str(e)[:120]}

    if zs is not None and plan_an:
        if zs.get("error"):
            befund("err", "planErr", e=str(zs.get("error"))[:160])
        last = (getattr(zeitplan, "_rt", {}) or {}).get("last_run")
        if isinstance(last, (int, float)) and time.time() - last > 300:
            befund("warn", "planStale", m=int((time.time() - last) // 60))

    fs = fehler_stand()
    if fs.get("gesamt"):
        lz = fs.get("letzter") or {}
        befund("warn", "errorsToday", n=fs["gesamt"], z=lz.get("zeit", "?"), a=lz.get("art", "?"))
    if not any(c["level"] in ("warn", "err") for c in checks):
        befund("ok", "allOk")

    # ---- Diagnosepaket (Text fuer den Support, deutsch) ----
    L = []
    L.append("Zendure-Diagnose - erstellt {} (Uhrzeit des Proxys)".format(time.strftime("%Y-%m-%d %H:%M:%S")))
    L.append("Geraetenamen: " + ("im Original" if namen_behalten else "ersetzt (Geraet 1, 2, ...)") +
             " - Adressen, Seriennummern und Schluessel sind ersetzt.")
    L.append("")
    L.append("== Umgebung ==")
    L.append("Proxy {} ({}), Python {}, {}".format(APP_VERSION, _laufumgebung(), sys.version.split()[0], sys.platform))
    for z in modul_versionen():
        L.append("  " + z.strip())
    L.append("zendash {}{}".format(zv or "?", " (neueste {})".format(neu_z) if neu_z else ""))
    neu_txt = " (neueste {})".format(neu_c) if neu_c else ""
    if ctrl and ctrl.get("version"):
        L.append("Controller {}{} - Script {}, {}".format(ctrl["version"], neu_txt, ctrl.get("id"),
                                                         "laeuft" if ctrl.get("running") else "gestoppt"))
    elif ctrl and ctrl.get("error"):
        L.append("Controller: Shelly nicht erreichbar{}".format(neu_txt))
    elif ctrl and ctrl.get("none"):
        L.append("Controller: kein Controller-Script gefunden{}".format(neu_txt))
    else:
        L.append("Controller: Version nicht abfragbar (zendash ab {} noetig){}".format(DIAG_ZENDASH_KVSHOST, neu_txt))
    for sname, sid, s in sstat:
        if s.get("error"):
            L.append("{}-Script {}: Zustand nicht abfragbar ({})".format(sname, sid, s["error"]))
            continue
        q = _diag_mem_prozent(s)
        fehler = [str(x) for x in (s.get("errors") or [])] + ([str(s["error_msg"])[:120]] if s.get("error_msg") else [])
        L.append("{}-Script {}: {}, Speicher belegt {}, Spitze {}, frei {} Byte{}, Fehler: {}; Shelly laeuft seit {}".format(
            sname, sid, "laeuft" if s.get("running") else "gestoppt",
            s.get("mem_used"), s.get("mem_peak"), s.get("mem_free"),
            " (Spitze {} %)".format(q) if q is not None else "",
            ", ".join(fehler) if fehler else "keine", _diag_dauer(s.get("uptime"))))
    L.append("Watchdog: {}{}".format("an" if wd.get("enabled") else "aus",
                                    ", Warnschwelle {} V, Freigabe {} V".format(wd.get("minVoltWarn"), wd.get("minVoltReset"))
                                    if wd.get("enabled") else ""))
    if ts_bridge is not None:
        try:
            L.append("Cloud-Upload: ThingSpeak {}, ThingsBoard {}".format(
                "an" if ts_bridge._ts_active() else "aus", "an" if ts_bridge._tb_active() else "aus"))
        except Exception:
            pass
    L.append("")
    L.append("== Befunde ==")
    for c in checks:
        p = dict(c["p"])
        if c["code"] == "daLocked":
            p["g"] = " (Grund: {})".format(DIAG_GRUND.get(p.get("g"), p.get("g"))) if p.get("g") else " (Grund unbekannt)"
        if c["code"] == "noLocation":
            p["f"] = ", ".join({"minSoc": "Reserve", "calib": "Auto-Kalibrierung", "cold": "Kaelte-Weckruf"}.get(k, k)
                               for k in p.get("f", "").split(","))
        L.append("[{}] {}".format(c["level"].upper(), DIAG_TEXTE.get(c["code"], c["code"]).format(**p)))
    L.append("")
    L.append("== Geraete ==")
    for d in devs:
        h = hubs.get(d.get("id")) or {}
        L.append("{}: {}, SoC {} %, {}, acMode {}, socLimit {}, socSet {}, minSoc {} (am Geraet {}), "
                 "Entladen {}{}, Laden vom Netz {}, inputLimit {}, schwaechste Zelle {}, watch {}".format(
                     nm(d), "online" if h.get("online") else "offline", h.get("soc"), diag_leistung(h), h.get("acMode"),
                     h.get("socLimit"), h.get("socSet"), d.get("minSoc"), h.get("minSocHw"),
                     "erlaubt" if d.get("dischargeAllowed") else "gesperrt",
                     "" if d.get("dischargeAllowed") or not d.get("daBy") else " ({})".format(DIAG_GRUND.get(d.get("daBy"), d.get("daBy"))),
                     "erlaubt" if d.get("reverse") else "gesperrt", d.get("inputLimit"),
                     "%.2f V" % (h["minVol"] / 100.0) if isinstance(h.get("minVol"), (int, float)) and h.get("minVol") else "?",
                     "ja" if d.get("watch") else "nein"))
    # HEMS (ab 8.11.1): jeden Speicher frisch fragen, nacheinander. Nur im
    # Diagnosepaket, nicht als Befund im Selbstcheck.
    L.append("")
    L.append("== HEMS (lokale Konsole der Speicher) ==")
    mit_konsole = []
    for d in devs:
        ip = d.get("ip").strip() if isinstance(d.get("ip"), str) else ""
        if not RE_IPV4.match(ip):
            L.append("{}: nicht abgefragt (keine einfache IP-Adresse, z. B. Bridge)".format(nm(d)))
            continue
        x = _hems_abfrage(ip)
        s = x.get("sysState")
        if s is not None:
            L.append("{}: sysState {}{} - {}".format(nm(d), s, " ({})".format(x["name"]) if x.get("name") else "",
                                                    "in HEMS eingebunden, Zendure regelt mit" if s else "nicht in HEMS"))
            mit_konsole.append(d)
        elif x.get("unsupported"):
            L.append("{}: nicht abfragbar - Firmware ohne lokale Konsole ({})".format(nm(d), x.get("error")))
        else:
            L.append("{}: nicht erreichbar ({})".format(nm(d), x.get("error")))
    # Fehlerzustand (ab 9.4.0): Antwort maskiert und unveraendert, ohne Deutung.
    # Nur Speicher, deren Konsole eben geantwortet hat.
    if konsole is not None and mit_konsole:
        L.append("")
        L.append("== Fehlerzustand der Speicher (Device.GetError) ==")
        for d in mit_konsole:
            _s, x = konsole.abfrage(d.get("id"), "Device.GetError")
            L.append("{}: {}".format(nm(d), json.dumps(x["daten"], ensure_ascii=False) if x.get("ok")
                                     else "nicht lesbar ({})".format(x.get("art"))))
    if zs is not None:
        L.append("")
        L.append("== Zeitplan ==")
        try:
            L.append("Plan: " + zeitplan.describe())
            tage = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
            wd_nr, nx = zs.get("weekday"), zs.get("next") or {}
            L.append("Jetzt: {} {}, Modus {}, naechster Wechsel {}".format(
                tage[wd_nr - 1] if isinstance(wd_nr, int) and 1 <= wd_nr <= 7 else "?", zs.get("now"),
                zs.get("mode") or "-",
                _diag_wann(nx.get("time"), nx.get("days")) if nx.get("time") else "-"))
            for d in zs.get("devices") or []:
                L.append("  {}: {}".format(nm(d), d.get("state")))
            L.append("minSoc-Reserve: " + zeitplan.minsoc_describe())
            if hasattr(zeitplan, "calib_describe"):
                L.append("Auto-Kalibrierung: " + zeitplan.calib_describe())
            if hasattr(zeitplan, "cold_describe"):
                L.append("Kaelte-Weckruf: " + zeitplan.cold_describe())
            if sonne and sonne.get("fehler"):
                L.append("Standort: nicht lesbar ({})".format(sonne["fehler"]))
            elif sonne:
                # nur ob vorhanden, nie die Koordinaten (Wohnort)
                L.append("Standort im Shelly: {} - heute Sonnenaufgang {}, Sonnenuntergang {} ({})".format(
                    "vorhanden" if sonne["fromLocation"] else
                    ("fehlt" if sonne["gelesen"] else "unbekannt (Shelly nicht erreichbar)"),
                    sonne["rise"], sonne["set"], "aus dem Standort" if sonne["fromLocation"] else "Ersatzzeiten"))
        except Exception as e:
            L.append("nicht lesbar: {}".format(e))
    if preise is not None and hasattr(preise, "describe"):
        L.append("")
        L.append("== Strompreis ==")
        try:
            L.extend(preise.describe())
        except Exception as e:
            L.append("nicht lesbar: {}".format(e))
    if zeitplan is not None and hasattr(zeitplan, "soclog_data"):
        L.append("")
        L.append("== SoC zum Sonnenuntergang +{} min (letzte {} Tage, ab 7.8.0) ==".format(
            zeitplan.SOCLOG_OFFSET_MIN, zeitplan.SOCLOG_DAYS))
        L.append("Je Tag: Datum SoC/Tage seit voll. ~ = Ersatzzeit (kein Standort), "
                 "* = Kalibrierung/Weckruf/manuelles Laden lief (nicht in min/Median/max)")
        try:
            for i, rows in sorted(diag_soclog().items()):
                d = next((x for x in devs if x.get("id") == i), {"id": i})
                L.append("{}: {}".format(nm(d), diag_soclog_zeile(rows)))
        except Exception as e:
            L.append("nicht lesbar: {}".format(e))
    L.append("")
    L.append("== Fehler heute ==")
    L.append(json.dumps(fs, ensure_ascii=False))
    L.append("")
    L.append("== config_api ==")
    L.append(json.dumps(cfg, ensure_ascii=False, indent=1))
    L.append("")
    L.append("== status_api ==")
    L.append(json.dumps(st, ensure_ascii=False, indent=1))
    L.append("")
    buf = list(LOGBUF)
    L.append("== Proxy-Protokoll (letzte {} Zeilen) ==".format(len(buf)))
    L.append("Ohne die laufenden Abrufe von Dashboard und Browser (z. B. \"GET /status_api ... 200\"). "
             "Abrufe mit Fehler (Status ab 400) stehen drin.")
    if LOGDATEI["fehler"]:
        L.append("Protokolldatei nicht beschreibbar: {}".format(LOGDATEI["fehler"]))
    L.extend(buf)

    # Ganzes Protokoll (ab 8.9.0) im selben Durchgang ersetzen: gleiche Adresse = gleiche Nummer
    with LOG_LOCK:
        ganz = list(LOGDATEI["zeilen"])
    report, ganz = diag_anonym("\n".join(L) + "\0" + "\n".join(ganz),
                               {} if namen_behalten else namen).split("\0", 1)
    return {"checks": [dict(c, p=json.loads(diag_anonym(json.dumps(c["p"], ensure_ascii=False),
                                                        {} if namen_behalten else namen))) for c in checks],
            "report": report, "log": ganz, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "discussionUrl": DIAG_DISCUSSION_URL}

DIAG_PAGE = r"""<!DOCTYPE html>
<html lang="de" data-theme="dark">
<script>(function(){var d=document.documentElement,s=null,f=null;
  try{s=localStorage.getItem('zendash_b_theme');f=localStorage.getItem('zendash_b_fontsize');}catch(e){}
  try{if(s!=='dark'&&s!=='light'){var m=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;s=m&&!m.matches?'light':'dark';
      if(m&&m.addEventListener)m.addEventListener('change',function(e){d.setAttribute('data-theme',e.matches?'dark':'light');});}
    d.setAttribute('data-theme',s);}catch(e){}
  f=f||'large';if(f!=='normal')d.setAttribute('data-fontsize',f);})();</script>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0B1220">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="fonts.css">
<title>Zendure Grid · Diagnose</title>
<style>
  :root{ --teal:#4FD1C5; --teal-deep:#1FA394; --radius-lg:1.25rem; --radius-sm:.625rem; --tap:2.75rem; }
  html[data-theme="dark"]{ color-scheme:dark; --bg:#0B1220; --surface:#141E33; --surface-2:#1B2740; --border:rgba(255,255,255,0.08);
    --text:#EAF0F6; --text-muted:#8B9BB4; --shadow:0 10px 30px rgba(0,0,0,0.35);
    --ok:#4FD1C5; --warn:#F2A93B; --err:#F0776B; --info:#8CC8FF; }
  html[data-theme="light"]{ color-scheme:light; --bg:#EEF3F1; --surface:#FFFFFF; --surface-2:#F3F7F6; --border:rgba(15,23,32,0.08);
    --text:#10192B; --text-muted:#536379; --shadow:0 10px 24px rgba(20,30,45,0.10);
    --ok:#1B6F68; --warn:#8A5608; --err:#CF2E22; --info:#24589E; }
  *{box-sizing:border-box;} html,body{margin:0;padding:0;}
  html{ font-size:100%; background:var(--bg); }
  html[data-fontsize="large"]{ font-size:115%; } html[data-fontsize="xlarge"]{ font-size:130%; } html[data-fontsize="xxlarge"]{ font-size:150%; }
  body{ font-family:'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color:var(--text); background:var(--bg); }
  .app{ min-height:100vh; padding:calc(1.25rem + env(safe-area-inset-top, 0px)) 16px 3.75rem; }
  .shell{ max-width:44rem; margin:0 auto; }
  :focus-visible{ outline:2px solid var(--teal); outline-offset:3px; }
  h1,h2{ margin:0; font:inherit; }
  header{ display:flex; align-items:center; gap:.75rem; padding:.25rem .25rem 1.25rem; }
  .back{ display:inline-flex; align-items:center; justify-content:center; min-width:var(--tap); height:var(--tap); border-radius:999px;
    background:var(--surface); border:1px solid var(--border); box-shadow:var(--shadow); color:var(--text); text-decoration:none; font-size:1.1rem; }
  .word{ font-family:'IBM Plex Mono', monospace; font-weight:600; letter-spacing:.14em; text-transform:uppercase; font-size:1.1rem; }
  .word span{ color:var(--teal); }
  .sub{ font-size:.82rem; color:var(--text-muted); }
  .section-title{ font-size:.8rem; color:var(--text-muted); letter-spacing:.08em; text-transform:uppercase; margin:1.75rem .25rem .75rem; }
  .card{ background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow); padding:1rem 1.125rem; }
  .chk{ display:flex; gap:.625rem; align-items:flex-start; padding:.5rem 0; font-size:.9rem; line-height:1.45; }
  .chk + .chk{ border-top:1px solid var(--border); }
  .dot{ flex:0 0 .75rem; height:.75rem; border-radius:50%; margin-top:.3rem; }
  .dot.ok{ background:var(--ok); } .dot.warn{ background:var(--warn); } .dot.err{ background:var(--err); } .dot.info{ background:var(--info); }
  .note{ font-size:.8rem; color:var(--text-muted); margin-top:.625rem; line-height:1.45; }
  .btns{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.875rem; }
  .btn{ font:inherit; font-size:.88rem; font-weight:600; color:var(--text); background:var(--surface-2); border:1px solid var(--border);
    border-radius:var(--radius-sm); min-height:var(--tap); padding:.5rem .875rem; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; }
  .btn.ok{ background:var(--teal-deep); color:#06201D; border-color:transparent; }
  .btn[disabled]{ opacity:.5; cursor:default; }
  .btns[hidden], .btn[hidden]{ display:none; }
  .opt{ display:flex; align-items:center; gap:.5rem; font-size:.88rem; margin-top:.75rem; }
  textarea{ width:100%; min-height:18rem; margin-top:.875rem; font-family:'IBM Plex Mono', ui-monospace, monospace; font-size:.75rem;
    color:var(--text); background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); padding:.625rem; }
  textarea[hidden]{ display:none; }
  ol{ margin:.5rem 0 0; padding-left:1.25rem; font-size:.86rem; line-height:1.55; color:var(--text-muted); }
  .toast{ position:fixed; left:50%; bottom:calc(1rem + env(safe-area-inset-bottom, 0px)); transform:translate(-50%, .75rem); max-width:calc(100vw - 32px);
    background:var(--text); color:var(--bg); border-radius:var(--radius-sm); padding:.625rem 1rem; font-size:.86rem; opacity:0; pointer-events:none; transition:opacity .2s ease, transform .2s ease; }
  .toast.show{ opacity:1; transform:translate(-50%, 0); }
</style>
</head>
<body>
<div class="app"><div class="shell">
  <header>
    <a class="back" href="./" id="back">←</a>
    <div><h1 class="word" id="ttl"></h1><div class="sub" data-t="sub"></div></div>
  </header>

  <h2 class="section-title" data-t="checkTitle"></h2>
  <div class="card">
    <div id="checks" aria-live="polite"></div>
    <div class="btns"><button type="button" class="btn" id="again" data-t="again"></button></div>
  </div>

  <h2 class="section-title" data-t="packTitle"></h2>
  <div class="card">
    <div class="note" style="margin-top:0" data-t="packHint"></div>
    <label class="opt"><input type="checkbox" id="names"> <span data-t="keepNames"></span></label>
    <div class="btns"><button type="button" class="btn ok" id="make" data-t="make"></button></div>
    <textarea id="report" readonly hidden spellcheck="false" aria-label="Diagnose"></textarea>
    <div class="btns" id="packBtns" hidden>
      <button type="button" class="btn" id="copy" data-t="copy"></button>
      <button type="button" class="btn" id="dl" data-t="download"></button>
      <button type="button" class="btn" id="dlLog" data-t="dlLog"></button>
    </div>
  </div>

  <h2 class="section-title" data-t="askTitle"></h2>
  <div class="card">
    <ol id="askSteps"></ol>
    <div class="btns"><a class="btn ok" id="ask" target="_blank" rel="noopener" data-t="ask"></a></div>
  </div>
</div></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>
(function(){
  'use strict';
  var T = {
    de: { ttl:'Diag|nose', sub:'Selbstcheck und Hilfe bei Problemen', back:'Zurück zum Dashboard', checkTitle:'Selbstcheck', again:'Erneut prüfen', checking:'Prüfe …',
      packTitle:'Diagnose für den Support', make:'Diagnose erstellen', copy:'Kopieren', download:'Herunterladen', dlLog:'Ganzes Protokoll (14 Tage)', copied:'In die Zwischenablage kopiert',
      packHint:'Fasst Versionen, Befunde, Gerätewerte, Zeitplan und die letzten Zeilen des Proxy-Protokolls zusammen. Adressen, Seriennummern, Schlüssel und Mailadressen werden ersetzt. Bitte vor dem Weitergeben lesen – du siehst genau, was drinsteht.',
      keepNames:'Gerätenamen behalten (sonst „Gerät 1“, „Gerät 2“ …)', askTitle:'Frage stellen', ask:'Frage auf GitHub stellen',
      steps:['Diagnose oben erstellen und herunterladen.','Auf „Frage auf GitHub stellen“ tippen (GitHub-Konto nötig).','Beschreiben: Was ist passiert, wann, was hast du erwartet?','Die Diagnosedatei per Ziehen in das Textfeld anhängen.'],
      askBody:'**Was ist passiert?**\n\n**Wann (Datum, Uhrzeit)?**\n\n**Was hätte passieren sollen?**\n\n**Diagnose:** Datei aus dem Dashboard (Diagnose → Herunterladen) hier anhängen.\n',
      loadFail:'Proxy nicht erreichbar: {e}',
      c:{ setup:'Proxy noch nicht eingerichtet – Dashboard-Shelly fehlt', proxyFiles:'Proxy-Dateien aus verschiedenen Versionen: {d}', shellyDown:'Dashboard-Shelly nicht erreichbar: {e}',
        kvsBad:'zendash kann die KVS nicht lesen – Netz zum Regel-Shelly gestört?', zendashUpdate:'zendash {v} – neuere Version {n} verfügbar (Configurator)', ctrlDown:'Controller-Shelly nicht erreichbar: {e}', ctrlNone:'Auf dem Controller-Shelly kein Controller-Script gefunden', ctrlStopped:'Controller-Script läuft nicht (Script {i})', ctrlUpdate:'Controller {v} – neuere Version {n} verfügbar (Configurator)',
        zendashOldDaBy:'zendash {v}: den Grund einer Entladesperre zeigt das Dashboard erst ab {n}', devOffline:'{d}: nicht erreichbar',
        wdOff:'Watchdog im zendash-Script ist aus – der Zeitplan schaltet nicht', noWatch:'{d}: vom Watchdog nicht überwacht (watch: false) – der Zeitplan schaltet dieses Gerät nicht',
        planErr:'Zeitplan: {e}', planStale:'Zeitplan: letzter Durchlauf vor {m} min – läuft der Proxy durchgehend?', daLocked:'{d}: Entladen gesperrt{g}',
        cellLow:'{d}: schwächste Zelle {v} V unter der Warnschwelle {w} V', cellReset:'{d}: schwächste Zelle {v} V unter der Freigabeschwelle {r} V – eine Spannungssperre würde noch nicht aufgehoben', devCold:'{d}: Gerät kalt ({t} °C, unter {g} °C)', packCold:'{d}: kühlstes Akkupack {t} °C (unter {g} °C) – das Gerät kann das Laden einschränken', packFrost:'{d}: Kältewarnung', empty:'{d}: leer – das Gerät sperrt das Entladen (socLimit 2)',
        socSetCalib:'{d}: Ladegrenze am Gerät {v} % – Auto-Kalibrierung nicht möglich', calibRun:'{d}: Auto-Kalibrierung läuft', noLocation:'Kein Standort im Shelly – Sonnenauf- und -untergang nach Ersatzzeiten (betrifft: {f}). Eintragen in der Weboberfläche des Dashboard-Shellys unter Einstellungen → Standort.', coldRun:'{d}: Kälte-Weckruf läuft',
        errorsToday:'Heute {n} Fehler beim Zugriff auf den Shelly, zuletzt {z} ({a})', allOk:'Keine Auffälligkeiten gefunden' },
      f:{ minSoc:'Reserve (minSoc)', calib:'Auto-Kalibrierung', cold:'Kälte-Weckruf', sunwin:'Zeitplan mit Sonnenzeit' },
      g:{ volt:' – Spannungssperre', plan:' – Zeitplan', dash:' – von Hand', ext:' – extern (z. B. Home Assistant)' } },
    en: { ttl:'Diag|nostics', sub:'Self-check and help with problems', back:'Back to the dashboard', checkTitle:'Self-check', again:'Check again', checking:'Checking …',
      packTitle:'Diagnostics for support', make:'Create diagnostics', copy:'Copy', download:'Download', dlLog:'Full log (14 days)', copied:'Copied to the clipboard',
      packHint:'Collects versions, findings, device values, schedule and the latest lines of the proxy log. Addresses, serial numbers, keys and e-mail addresses are replaced. Please read it before passing it on – you see exactly what it contains.',
      keepNames:'Keep device names (otherwise "Gerät 1", "Gerät 2" …)', askTitle:'Ask a question', ask:'Ask on GitHub',
      steps:['Create and download the diagnostics above.','Tap "Ask on GitHub" (GitHub account needed).','Describe what happened, when, and what you expected.','Attach the diagnostics file by dragging it into the text box.'],
      askBody:'**What happened?**\n\n**When (date, time)?**\n\n**What should have happened?**\n\n**Diagnostics:** attach the file from the dashboard (Diagnostics → Download) here.\n',
      loadFail:'Proxy not reachable: {e}',
      c:{ setup:'Proxy not set up yet – dashboard Shelly missing', proxyFiles:'Proxy files from different versions: {d}', shellyDown:'Dashboard Shelly not reachable: {e}',
        kvsBad:'zendash cannot read the KVS – network to the control Shelly disturbed?', zendashUpdate:'zendash {v} – newer version {n} available (Configurator)', ctrlDown:'Controller Shelly not reachable: {e}', ctrlNone:'No Controller script found on the Controller Shelly', ctrlStopped:'Controller script is not running (script {i})', ctrlUpdate:'Controller {v} – newer version {n} available (Configurator)',
        zendashOldDaBy:'zendash {v}: the dashboard shows the reason for a discharge lock from {n}', devOffline:'{d}: not reachable',
        wdOff:'Watchdog in the zendash script is off – the schedule doesn’t switch', noWatch:'{d}: not monitored by the watchdog (watch: false) – the schedule doesn’t switch this device',
        planErr:'Schedule: {e}', planStale:'Schedule: last run {m} min ago – is the proxy running continuously?', daLocked:'{d}: discharge disabled{g}',
        cellLow:'{d}: weakest cell {v} V below the warning threshold {w} V', cellReset:'{d}: weakest cell {v} V below the release threshold {r} V – a voltage lock would not be lifted yet', devCold:'{d}: device cold ({t} °C, below {g} °C)', packCold:'{d}: coolest battery pack {t} °C (below {g} °C) – the device may limit charging', packFrost:'{d}: cold warning', empty:'{d}: empty – the device blocks discharging (socLimit 2)',
        socSetCalib:'{d}: charge limit on the device {v} % – auto calibration not possible', calibRun:'{d}: auto calibration running', noLocation:'No location in the Shelly – sunrise and sunset use fallback times (affects: {f}). Enter it in the web interface of the dashboard Shelly under Settings → Location.', coldRun:'{d}: cold wake-up running',
        errorsToday:'{n} errors accessing the Shelly today, last at {z} ({a})', allOk:'No issues found' },
      f:{ minSoc:'reserve (minSoc)', calib:'auto calibration', cold:'cold wake-up', sunwin:'schedule with sun times' },
      g:{ volt:' – voltage lock', plan:' – schedule', dash:' – by hand', ext:' – external (e.g. Home Assistant)' } },
    fr: { ttl:'Diag|nostic', sub:'Autocontrôle et aide en cas de problème', back:'Retour au tableau de bord', checkTitle:'Autocontrôle', again:'Vérifier à nouveau', checking:'Vérification …',
      packTitle:'Diagnostic pour le support', make:'Créer le diagnostic', copy:'Copier', download:'Télécharger', dlLog:'Journal complet (14 jours)', copied:'Copié dans le presse-papiers',
      packHint:'Rassemble les versions, constats, valeurs des appareils, le planning et les dernières lignes du journal du proxy. Les adresses, numéros de série, clés et adresses e-mail sont remplacés. Merci de le lire avant de le transmettre – tu vois exactement ce qu’il contient.',
      keepNames:'Garder les noms des appareils (sinon « Gerät 1 », « Gerät 2 » …)', askTitle:'Poser une question', ask:'Poser la question sur GitHub',
      steps:['Créer et télécharger le diagnostic ci-dessus.','Toucher « Poser la question sur GitHub » (compte GitHub nécessaire).','Décrire ce qui s’est passé, quand, et ce que tu attendais.','Joindre le fichier de diagnostic en le glissant dans la zone de texte.'],
      askBody:'**Que s’est-il passé ?**\n\n**Quand (date, heure) ?**\n\n**Qu’aurait-il dû se passer ?**\n\n**Diagnostic :** joindre ici le fichier du tableau de bord (Diagnostic → Télécharger).\n',
      loadFail:'Proxy injoignable : {e}',
      c:{ setup:'Proxy pas encore configuré – Shelly du tableau de bord manquant', proxyFiles:'Fichiers du proxy de versions différentes : {d}', shellyDown:'Shelly du tableau de bord injoignable : {e}',
        kvsBad:'zendash ne peut pas lire le KVS – réseau vers le Shelly de régulation perturbé ?', zendashUpdate:'zendash {v} – version plus récente {n} disponible (Configurator)', ctrlDown:'Shelly contrôleur injoignable : {e}', ctrlNone:'Aucun script Controller trouvé sur le Shelly contrôleur', ctrlStopped:'Le script Controller ne tourne pas (script {i})', ctrlUpdate:'Controller {v} – version plus récente {n} disponible (Configurator)',
        zendashOldDaBy:'zendash {v} : le tableau de bord affiche la raison d’un blocage de décharge à partir de {n}', devOffline:'{d} : injoignable',
        wdOff:'Le watchdog du script zendash est arrêté – le planning ne commute pas', noWatch:'{d} : non surveillé par le watchdog (watch: false) – le planning ne commute pas cet appareil',
        planErr:'Planning : {e}', planStale:'Planning : dernier passage il y a {m} min – le proxy tourne-t-il en permanence ?', daLocked:'{d} : décharge désactivée{g}',
        cellLow:'{d} : cellule la plus faible {v} V sous le seuil d’alerte {w} V', cellReset:'{d} : cellule la plus faible {v} V sous le seuil de libération {r} V – un blocage par tension ne serait pas encore levé', devCold:'{d} : appareil froid ({t} °C, sous {g} °C)', packCold:'{d} : pack de batterie le plus froid {t} °C (sous {g} °C) – l’appareil peut limiter la charge', packFrost:'{d} : alerte de froid', empty:'{d} : vide – l’appareil bloque la décharge (socLimit 2)',
        socSetCalib:'{d} : limite de charge de l’appareil {v} % – calibrage automatique impossible', calibRun:'{d} : calibrage automatique en cours', noLocation:'Pas de position dans le Shelly – lever et coucher du soleil selon des heures de remplacement (concerne : {f}). La saisir dans l’interface web du Shelly du tableau de bord sous Paramètres → Position.', coldRun:'{d} : réveil par grand froid en cours',
        errorsToday:'Aujourd’hui {n} erreurs d’accès au Shelly, dernière à {z} ({a})', allOk:'Aucune anomalie trouvée' },
      f:{ minSoc:'réserve (minSoc)', calib:'calibrage automatique', cold:'réveil par grand froid', sunwin:'planning à l’heure solaire' },
      g:{ volt:' – blocage tension', plan:' – planning', dash:' – à la main', ext:' – externe (p. ex. Home Assistant)' } }
  };
  var lang = 'en';
  try { var sv = localStorage.getItem('zendash_lang'); if (T[sv]) lang = sv; else throw 0; }
  catch (e) { var nl = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || ''];
    for (var li = 0; li < nl.length; li++) { var b = String(nl[li] || '').slice(0, 2).toLowerCase(); if (T[b]) { lang = b; break; } } }
  document.documentElement.setAttribute('lang', lang);
  var L = T[lang];
  function $(id){ return document.getElementById(id); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function fill(s, p){ return String(s).replace(/\{(\w+)\}/g, function(m, k){ return p && p[k] !== undefined ? p[k] : m; }); }
  var toastTimer = null;
  function toast(msg){ var e = $('toast'); e.textContent = msg; e.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(function(){ e.classList.remove('show'); }, 2600); }
  document.querySelectorAll('[data-t]').forEach(function(el){ el.textContent = L[el.getAttribute('data-t')] || ''; });
  // Ueberschrift und Seitentitel in der gewaehlten Sprache; "|" trennt die Farben (ab 8.2.0)
  var ttl = L.ttl.split('|');
  $('ttl').innerHTML = esc(ttl[0]) + '<span>' + esc(ttl[1]) + '</span>'; document.title = 'Zendure Grid · ' + ttl.join('');
  $('report').setAttribute('aria-label', ttl.join(''));
  $('back').setAttribute('aria-label', L.back);
  $('askSteps').innerHTML = L.steps.map(function(s){ return '<li>' + esc(s) + '</li>'; }).join('');
  var ORDER = { err:0, warn:1, info:2, ok:3 };

  function load(withNames){
    return fetch('diag_api?namen=' + (withNames ? '1' : '0'), { cache:'no-store' }).then(function(r){
      if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }
  function showChecks(){
    $('checks').innerHTML = '<div class="chk"><span class="note" style="margin:0">' + esc(L.checking) + '</span></div>';
    load(true).then(function(j){
      var list = (j.checks || []).slice().sort(function(a, b){ return ORDER[a.level] - ORDER[b.level]; });
      $('checks').innerHTML = list.map(function(c){
        var p = Object.assign({}, c.p || {});
        if (c.code === 'daLocked') p.g = L.g[p.g] || '';
        if (c.code === 'noLocation') p.f = String(p.f || '').split(',').map(function(k){ return L.f[k] || k; }).join(', ');
        if (lang !== 'en') ['v', 'w'].forEach(function(k){ if (typeof p[k] === 'string' && /^\d+\.\d+$/.test(p[k])) p[k] = p[k].replace('.', ','); });
        return '<div class="chk"><span class="dot ' + esc(c.level) + '" aria-hidden="true"></span><span>' + esc(fill(L.c[c.code] || c.code, p)) + '</span></div>';
      }).join('');
    }).catch(function(e){ $('checks').innerHTML = '<div class="chk"><span class="dot err"></span><span>' + esc(fill(L.loadFail, { e:e.message })) + '</span></div>'; });
  }
  var created = '', log = '';
  $('again').addEventListener('click', showChecks);
  $('make').addEventListener('click', function(){
    var btn = $('make'); btn.disabled = true;
    load($('names').checked).then(function(j){
      created = (j.created || '').replace(/[^0-9]/g, '').slice(0, 12);
      log = j.log || ''; $('dlLog').hidden = !log; $('report').value = j.report || ''; $('report').hidden = false; $('packBtns').hidden = false;
    }).catch(function(e){ toast(fill(L.loadFail, { e:e.message })); }).then(function(){ btn.disabled = false; });
  });
  $('copy').addEventListener('click', function(){
    var t = $('report');
    (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject()).then(function(){ toast(L.copied); },
      function(){ t.focus(); t.select(); try { document.execCommand('copy'); toast(L.copied); } catch (e) {} });
  });
  function laden(text, name){
    var blob = new Blob([text], { type:'text/plain;charset=utf-8' });
    var a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = name + (created || 'jetzt') + '.txt';
    document.body.appendChild(a); a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  $('dl').addEventListener('click', function(){ laden($('report').value, 'zendure-diagnose-'); });
  $('dlLog').addEventListener('click', function(){ laden(log + '\n', 'zendure-protokoll-'); });
  $('ask').href = 'https://github.com/surfer1264/Zendure-Stuff/discussions/new?category=q-a&body=' + encodeURIComponent(L.askBody);
  showChecks();
})();
</script>
</body>
</html>
"""


def main():
    # Auswertung der Berichtsstatistik als eigener Prozess (ab 8.10.0, vor
    # allem fuer die EXE, die kein Python daneben hat). Startet keinen Server.
    if len(sys.argv) >= 3 and sys.argv[1] == "--statistik-auswertung":
        sys.exit(statistik.auswertung_hier(sys.argv[2]) if statistik is not None else 2)
    parse_args()
    logdatei_laden()                       # Protokoll von vor dem Neustart (ab 8.9.0)
    logdatei_start()
    # Diagnose (ab 7.0.0): letzte Zeilen der Ausgabe mitschreiben, Konsole unveraendert
    if sys.stdout is not None:
        sys.stdout = LogMitschnitt(sys.stdout)
    if sys.stderr is not None:
        sys.stderr = LogMitschnitt(sys.stderr)
    load_config()
    einspeisung_laden()

    html = find_html()
    if html is None:
        # Warnung auch im stillen Betrieb - ohne die Datei liefert der Proxy
        # nur 404 aus, und die Ursache waere sonst nirgends zu sehen.
        sys.stderr.write("WARNUNG: " + HTML_FILENAME + " nicht gefunden. Gesucht in:\n")
        for path in html_candidates():
            sys.stderr.write("  " + path + "\n")
        sys.stderr.write("Lege die Datei in den Ordner dieses Scripts oder eine Ebene hoeher,\n")
        sys.stderr.write("oder pruefe --add-data beim exe-Build.\n\n")

    say("Zendure Dashboard Proxy " + APP_VERSION)
    if is_configured():
        say("  Shelly:   " + shelly_base())
    else:
        say("  Shelly:   noch nicht eingerichtet - Einrichtungsseite oeffnet automatisch")
    say("  HTML:     " + (html or (HTML_FILENAME + " NICHT GEFUNDEN")))
    say("  Konfig:   " + config_path())
    bericht = find_bericht()
    say("  Bericht:  " + ("http://localhost:{}/bericht_zendure  ({})".format(PORT, bericht) if bericht
                          else "keiner gefunden (optional, --bericht=PFAD)"))
    url = "http://localhost:{}/".format(PORT)
    say("  Lokal:    " + url)
    if BIND_ADDRESS == "0.0.0.0":
        say("  Im Netz:  http://{}:{}/  (von jedem Rechner im selben Netzwerk)".format(get_lan_ip(), PORT))
    if QUIET:
        say("  Protokoll: aus (-q)")
    if ts_bridge is not None:
        say("  ThingSpeak:  http://localhost:{}/thingspeak".format(PORT))
        say("  ThingsBoard: http://localhost:{}/thingsboard".format(PORT))
    else:
        say("  Cloud-Upload: nicht verfuegbar (ts_bridge.py fehlt)")
    if zeitplan is not None:
        say("  Zeitplan:    http://localhost:{}/zeitplan".format(PORT))
    else:
        say("  Zeitplan: nicht verfuegbar (zeitplan.py fehlt)")
    if preise is not None:
        say("  Strompreis:  http://localhost:{}/preise".format(PORT))
    if statistik is not None:
        say("  Statistik:   http://localhost:{}/statistik".format(PORT))
    for zeile in modul_versionen():
        say_always(zeile)
    say("(Strg+C zum Beenden)\n")

    if UPDATE_CHECK:
        versions_laden_aus_datei()
        # Beim Start immer einmal frisch fragen (Hinweis auf neuere Version
        # in der Konsole), egal wie alt der gespeicherte Stand ist.
        with VERSIONS_LOCK:
            VERSIONS["geholt"] = 0.0
        versions_pruefen_falls_faellig()
    else:
        say("  Update-Pruefung: aus (--no-update-check)")

    if ts_bridge is not None:
        ts_bridge.LOG = not (QUIET or SILENT)
        ts_bridge.start(data_dir(), fetch_status_for_bridge, fetch_config_for_bridge)

    # Der Strompreis schaltet nur ueber den Zeitplan (ab 8.8.0), beide in derselben Version
    schaltet = zeitplan is not None and hasattr(zeitplan, "preis_stand") and hasattr(preise, "steuerung")
    if schaltet:
        preise.laden(data_dir(), say_always)       # vor dem Zeitplan: er muss wissen, ob der Preis schaltet
    if zeitplan is not None:
        zeitplan.LOG = not (QUIET or SILENT)
        if schaltet:
            zeitplan.start(data_dir(), shelly_get, say_always, standort_holen, preise.steuerung)
        else:
            zeitplan.start(data_dir(), shelly_get, say_always, standort_holen)

    if preise is not None:
        jetzt = zeitplan.jetzt if zeitplan is not None and hasattr(zeitplan, "jetzt") else None
        if schaltet:
            preise.start(data_dir(), say_always, shelly_get, jetzt, zeitplan.preis_stand, zeitplan.wecken)
        else:
            preise.start(data_dir(), say_always, shelly_get, jetzt)

    if statistik is not None:
        statistik.LOG = not (QUIET or SILENT)
        statistik.start(data_dir(), shelly_get, say_always)

    if konsole is not None:
        konsole.start(konsole_geraete)

    try:
        # Mehrere gleichzeitige Anfragen: waehrend der Proxy auf den Shelly
        # wartet (bis zu TIMEOUT Sekunden), blockierte ein einfacher
        # HTTPServer alle anderen Verbindungen. Auf einem Dauerlaeufer mit
        # mehreren offenen Dashboards ist das schnell spuerbar.
        server = http.server.ThreadingHTTPServer((BIND_ADDRESS, PORT), Handler)
    except OSError as e:
        sys.stderr.write("Konnte Port {} nicht oeffnen: {}\n".format(PORT, e))
        sys.stderr.write("Laeuft eventuell schon ein anderer Prozess auf diesem Port?\n")
        sys.exit(1)

    open_browser = OPEN_BROWSER if OPEN_BROWSER is not None else has_display()
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception as e:
            say("Konnte den Browser nicht automatisch oeffnen ({}) - Adresse manuell aufrufen: {}".format(e, url))

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        say("\nBeendet.")


if __name__ == "__main__":
    main()
