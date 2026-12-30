#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
zendure_local_helper.py - lokaler Ein-Klick-Upload-Helfer fuer den
Zendure-Multi-Configurator (zendure-multi-configurator_multilang.html).

Loest drei Probleme, die ein reiner Browser nicht loesen kann:

  1. CORS: die Shelly-Firmware sendet keine CORS-Header, ein direkter
     fetch() vom Configurator zum Shelly wuerde vom Browser blockiert.
     Dieser Helfer laeuft lokal auf 127.0.0.1 und spricht das Shelly
     stattdessen serverseitig per RPC an - dort gelten keine
     Browser-CORS-Regeln.
  2. Chunked Upload: Shellys RPC hat ein Groessenlimit pro Aufruf, der
     Code muss daher in mehreren Script.PutCode-Aufrufen uebertragen
     werden (siehe upload_script()). Vorher wird der Bestand geprueft:
     pro Shelly wird genau EIN Script empfohlen. Ein Update ueberschreibt
     das vorhandene Script auf derselben ID; fremde, vertauschte oder
     mehrere Scripte fuehren zu einer Rueckfrage im Browser - der Nutzer
     entscheidet, ob die anderen Scripte geloescht oder behalten werden.
     Nach jedem erfolgreichen Upload merkt sich der Helfer die IP in
     zendure_helper_config.json (siehe save_settings()); der Configurator
     liest sie beim Start ueber GET /api/settings.
  3. Start-Komfort: der Helfer liefert die Configurator-Seite gleich
     selbst aus (genau wie zendure_proxy.py es heute fuers Dashboard
     macht) und oeffnet sie beim Start automatisch im Standardbrowser -
     kein manuelles Suchen der HTML-Datei noetig. Als Nebeneffekt laufen
     Seite und Helfer dann auf demselben Origin, das CORS-Thema aus
     Punkt 1 betrifft nur noch den Sonderfall "Configurator woanders
     geoeffnet" (z.B. die ueber GitHub Pages gehostete Version).

  4. Log-Aufzeichnung (POST /api/logcapture startet einen Hintergrund-Job,
     GET /api/logcapture?job=... liefert Stand und Ergebnis): stoppt ein Script, liest den
     Debug-Log-Stream des Shelly per WebSocket, startet das Script wieder
     und liefert das Log an den Browser (siehe capture_log()).

Kein "pip install" noetig, nur Python-Standardbibliothek.

Start:
    python3 zendure_local_helper.py

Der Browser oeffnet sich automatisch auf http://127.0.0.1:8787/ - dort
liegt der komplette Configurator, inklusive Erkennung des Helfers und
der Ziel-IP-Felder pro Script. Klappt der Auto-Open nicht (z.B. auf
einem Rechner ohne Standardbrowser-Registrierung), die Adresse manuell
in einen Browser eintragen.

WICHTIG - anders als zendure_proxy.py: es gibt hier bewusst KEINE feste
SHELLY_IP. Jeder Upload-Aufruf (POST /api/upload) traegt seine eigene
Ziel-IP im Request-Body mit ("ip"). Controller-, Watchdog- und
zenDash-API-Script koennen so ohne weitere Konfiguration auf drei
verschiedene Shellys gehen.

Fuers Bauen als exe (PyInstaller) muss die HTML-Datei mitgegeben werden,
siehe --add-data im build-and-release.yml-Workflow.

Beenden: Strg+C im Terminal.

Home-Assistant-App (Multiconfigurator/HA_zendure_installer): derselbe Code,
run.sh setzt nur Umgebungsvariablen:
    ZENDURE_HELPER_BIND           Adresse, Standard 127.0.0.1 (App: 0.0.0.0)
    ZENDURE_HELPER_PORT           Port, Standard 8787
    ZENDURE_HELPER_DATA_DIR       Ordner fuer zendure_helper_config.json (App: /data)
    ZENDURE_HELPER_NO_BROWSER     gesetzt = keinen Browser oeffnen
    ZENDURE_HELPER_TRUSTED_PEERS  kommagetrennte IPs, deren Anfragen ohne
                                  Origin-Pruefung gelten (App: 172.30.32.2,
                                  der Ingress-Proxy von Home Assistant - der
                                  hat den Nutzer bereits angemeldet)
    ZENDURE_HELPER_HOSTS          kommagetrennte eigene Namen des Geraets, unter
                                  denen die Seite im Netz laufen darf (Synology-
                                  Paket: hostname, hostname.local); sonst nur IPs
    ZENDURE_HELPER_HA_APP         gesetzt = Seite als HA-App kennzeichnen; der
                                  Configurator verweist fuer eigene Updates
                                  dann auf Home Assistant statt auf GitHub
"""

import base64
import datetime
import hashlib
import http.server
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

# ---------------------------------------------------------------
# Konfiguration - hier anpassen
# ---------------------------------------------------------------
PORT = int(os.environ.get("ZENDURE_HELPER_PORT") or 8787)
# bewusst NUR dieser Rechner, nicht das ganze Netz - ausser als HA-App
BIND_ADDRESS = os.environ.get("ZENDURE_HELPER_BIND") or "127.0.0.1"
OPEN_BROWSER = not os.environ.get("ZENDURE_HELPER_NO_BROWSER")
HA_APP = bool(os.environ.get("ZENDURE_HELPER_HA_APP"))
TRUSTED_PEERS = {p.strip() for p in (os.environ.get("ZENDURE_HELPER_TRUSTED_PEERS") or "").split(",")
                 if p.strip()}
# Eigene Namen des Geraets (Synology-Paket: hostname und hostname.local), unter
# denen die Seite im Netz aufgerufen werden darf - zusaetzlich zu IP-Adressen.
ALLOWED_HOSTS = {h.strip().lower() for h in (os.environ.get("ZENDURE_HELPER_HOSTS") or "").split(",")
                 if h.strip()}
CHUNK_SIZE = 1024            # Zeichen pro Script.PutCode-Aufruf
HTML_FILENAME = "zendure-multi-configurator_multilang.html"
# Gemeinsame Version von Helfer und Configurator: steht NUR in der
# Configurator-HTML (const APP_VERSION = "..."), der Helfer liest sie beim
# Start von dort. So gibt es genau eine Stelle zum Hochzaehlen.
# Faehigkeiten DIESES Helfer-Codes. Wichtig, weil die Seite bei jedem
# Aufruf frisch von der Platte gelesen wird, der Python-Code aber nur beim
# Start: laeuft noch ein alter Helfer-Prozess (oder eine alte exe mit dem
# Configurator per githack), kennt er neue Optionen nicht. Der Configurator
# bietet eine Funktion nur an, wenn sie hier aufgefuehrt ist.
HELPER_FEATURES = ["script_check", "keep_others", "read_config", "settings", "log_capture", "shelly_auth",
                   "upload_progress", "backup_code", "script_control", "device_scan", "kvs_reset"]
RE_APP_VERSION = re.compile(r"""\bAPP_VERSION\s*=\s*["']([^"']+)["']""")

# Herkunftspruefung: nur diese Seiten duerfen den Helfer aus dem Browser
# ansprechen. Der Browser setzt den Origin-Header selbst, eine Webseite
# kann ihn nicht faelschen. Anfragen OHNE Origin (curl, upload_shelly.py,
# andere lokale Programme) bleiben erlaubt - wer lokal Programme startet,
# hat ohnehin vollen Zugriff.
# githack ist bewusst zugelassen (Configurator per githack-Link + Helfer).
# Hinweis: githack liefert ALLE oeffentlichen GitHub-Repos unter derselben
# Adresse aus - diese Freigabe gilt damit auch fuer fremde Repos dort.
ALLOWED_ORIGINS = {
    "http://127.0.0.1:%d" % PORT,
    "http://localhost:%d" % PORT,
    "https://raw.githack.com",
    "https://rawcdn.githack.com",
}
SETTINGS_FILENAME = "zendure_helper_config.json"


def resource_path(filename):
    """Findet eine mitgelieferte Datei - im normalen Skriptbetrieb neben
    diesem Skript oder im Ordner darueber, in einer mit PyInstaller
    --onefile gebauten exe stattdessen im temporaeren Entpack-Ordner
    sys._MEIPASS."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, filename)
    # Skriptbetrieb: erst neben diesem Skript, sonst eine Ebene hoeher
    # (Repo-Layout: local_helper/ liegt unter Multiconfigurator/, wo auch
    # die HTML liegt) - so ist keine Kopie der HTML im Repo noetig.
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (here, os.path.dirname(here)):
        path = os.path.join(base, filename)
        if os.path.isfile(path):
            return path
    return os.path.join(here, filename)


# ---------------------------------------------------------------
# Gemerkte Shelly-IPs (zendure_helper_config.json)
#
# Vorbild: zendure_proxy_config.json des Dashboard-Proxys. Gespeichert
# werden NUR die beiden IPs (runtime-Rollen ctr_kvs / apidash_watch) und
# ab 3.4.4 der zuletzt installierte Ordner (install_path, immer im
# Benutzerordner, siehe remember_install_path()), keine Config, keine
# Zugangsdaten. Geschrieben wird nach jedem
# erfolgreichen Upload fuer die Rolle des hochgeladenen Scripts.
#
# Ablageort: neben der exe bzw. diesem Script (app_dir) - NICHT in
# sys._MEIPASS, das wird bei --onefile nach jedem Start geloescht. Ist
# app_dir nicht beschreibbar (z.B. C:\Programme, schreibgeschuetzter
# Ordner auf macOS), weicht der Helfer in den Benutzerordner aus. Beim
# Lesen werden beide Orte geprueft.
# ---------------------------------------------------------------
RUNTIME_KEYS = ("ctr_kvs", "apidash_watch")
KEY_TO_ROLE = {"ctrl": "ctr_kvs", "zdw": "apidash_watch"}
TYPE_TO_ROLE = {"zdmc-controller": "ctr_kvs", "zdmc-zendash-watch": "apidash_watch"}
RE_IP = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
_settings_lock = threading.Lock()


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def user_dir():
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ZendureHelper")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/ZendureHelper")
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"),
                        "zendure-helper")


def settings_candidates():
    data_dir = os.environ.get("ZENDURE_HELPER_DATA_DIR")
    if data_dir:                          # HA-App: nur /data uebersteht Updates
        return [os.path.join(data_dir, SETTINGS_FILENAME)]
    return [os.path.join(app_dir(), SETTINGS_FILENAME),
            os.path.join(user_dir(), SETTINGS_FILENAME)]


def load_settings():
    """Liefert (settings, pfad). settings enthaelt nur gueltige IPs."""
    for path in settings_candidates():
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        clean = {k: data[k].strip() for k in RUNTIME_KEYS
                 if isinstance(data.get(k), str) and RE_IP.match(data[k].strip())}
        return clean, path
    return {}, None


def save_settings(updates):
    """Uebernimmt gueltige IPs aus updates in die Datei (atomar ueber eine
    Temp-Datei). Gibt den Pfad zurueck oder None, wenn nirgends
    geschrieben werden konnte - das ist nie ein Fehler fuer den Upload."""
    updates = {k: v.strip() for k, v in updates.items()
               if k in RUNTIME_KEYS and isinstance(v, str) and RE_IP.match(v.strip())}
    if not updates:
        return None
    with _settings_lock:
        current, current_path = load_settings()
        merged = dict(current, **updates)
        if merged == current and current_path:
            return current_path
        targets = settings_candidates()
        if current_path in targets:       # zuerst dort, wo die Datei schon liegt
            targets.remove(current_path)
            targets.insert(0, current_path)
        for path in targets:
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                tmp = path + ".tmp"
                data = dict(_read_settings_raw(path), **merged)   # andere Schluessel (install_path) behalten
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(data, fh, indent=2)
                    fh.write("\n")
                os.replace(tmp, path)
                return path
            except OSError:
                continue
    return None


def _read_settings_raw(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def install_path_file():
    """Ablage von install_path (ab 3.4.4): im Benutzerordner, damit jede EXE
    (egal wo sie liegt) und der installierte Helfer denselben Ordner finden.
    HA-App bzw. Tests: ZENDURE_HELPER_DATA_DIR."""
    data_dir = os.environ.get("ZENDURE_HELPER_DATA_DIR")
    return os.path.join(data_dir or user_dir(), SETTINGS_FILENAME)


def remember_install_path(path):
    """Merkt sich den zuletzt erfolgreich installierten Ordner. Fehler beim
    Schreiben sind nie ein Fehler fuer die Installation."""
    dest = install_path_file()
    with _settings_lock:
        data = _read_settings_raw(dest)
        if data.get("install_path") == path:
            return
        data["install_path"] = path
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            tmp = dest + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
                fh.write("\n")
            os.replace(tmp, dest)
        except OSError:
            pass


def app_version():
    try:
        with open(resource_path(HTML_FILENAME), "r", encoding="utf-8") as fh:
            m = RE_APP_VERSION.search(fh.read())
        return m.group(1) if m else "?"
    except OSError:
        return "?"


class RpcError(Exception):
    pass


class AuthRequired(RpcError):
    """Shelly verlangt ein Passwort (HTTP 401). wrong=True: das gemerkte
    Passwort wurde abgelehnt."""

    def __init__(self, ip, wrong=False):
        self.ip = ip
        self.wrong = wrong
        RpcError.__init__(self, (
            "Das Passwort fuer den Shelly %s ist falsch." if wrong else
            "Der Shelly %s ist passwortgeschuetzt - bitte Passwort eingeben.") % ip)


# ---------------------------------------------------------------
# Passwortgeschuetzte Shellys (Gen2+/Gen3): HTTP-Digest mit SHA-256,
# Benutzer immer "admin". Passwoerter liegen NUR im Arbeitsspeicher des
# Helfers (je IP), nie in einer Datei - nach dem Beenden sind sie weg.
# ---------------------------------------------------------------
SHELLY_USER = "admin"
SHELLY_PASSWORDS = {}      # ip -> Passwort
_DIGEST = {}               # ip -> {"realm", "nonce", "algorithm", "nc"}
_DIGEST_LOCK = threading.Lock()


def set_shelly_password(ip, password):
    with _DIGEST_LOCK:
        _DIGEST.pop(ip, None)
        if password:
            SHELLY_PASSWORDS[ip] = password
        else:
            SHELLY_PASSWORDS.pop(ip, None)


def _parse_challenge(header):
    if not header or not header.lower().startswith("digest"):
        return None
    fields = dict((k.lower(), v1 or v2) for k, v1, v2 in
                  re.findall(r'(\w+)\s*=\s*(?:"([^"]*)"|([^\s,]+))', header[6:]))
    if "nonce" not in fields:
        return None
    return {"realm": fields.get("realm", ""), "nonce": fields["nonce"],
            "algorithm": (fields.get("algorithm") or "SHA-256").upper(), "nc": 0}


def _remember_challenge(ip, header):
    ch = _parse_challenge(header)
    if ch:
        with _DIGEST_LOCK:
            _DIGEST[ip] = ch
    return ch


def _digest_header(ip, method, uri):
    """Authorization-Header aus der zuletzt gesehenen Challenge, oder None."""
    with _DIGEST_LOCK:
        pw = SHELLY_PASSWORDS.get(ip)
        ch = _DIGEST.get(ip)
        if not pw or not ch:
            return None
        ch["nc"] += 1
        nc = "%08x" % ch["nc"]
        realm, nonce, algo = ch["realm"], ch["nonce"], ch["algorithm"]
    h = (lambda x: hashlib.md5(x.encode("utf-8")).hexdigest()) if algo == "MD5" else \
        (lambda x: hashlib.sha256(x.encode("utf-8")).hexdigest())
    cnonce = base64.b16encode(os.urandom(8)).decode("ascii").lower()
    ha1 = h("%s:%s:%s" % (SHELLY_USER, realm, pw))
    ha2 = h("%s:%s" % (method, uri))
    response = h("%s:%s:%s:%s:auth:%s" % (ha1, nonce, nc, cnonce, ha2))
    return ('Digest username="%s", realm="%s", nonce="%s", uri="%s", algorithm=%s, '
            'response="%s", qop=auth, nc=%s, cnonce="%s"'
            % (SHELLY_USER, realm, nonce, uri, algo, response, nc, cnonce))


def rpc(ip, method, params=None, timeout=15, lenient=False):
    # lenient=True (nur Script.GetCode): Antwort mit "surrogateescape"
    # dekodieren. Der Shelly teilt den Code nach BYTES in Bloecke - ein
    # Umlaut oder Gedankenstrich (2-3 Byte) kann dabei mitten durchgeschnitten
    # werden. So bleiben die Rohbytes erhalten und werden in read_code()
    # wieder korrekt zusammengesetzt.
    # ensure_ascii=False, siehe upload_shelly.py: sonst kodiert json.dumps
    # Emojis als \uXXXX-Surrogatpaare, die der Shelly-JSON-Parser ablehnt.
    payload = json.dumps(
        {"id": 1, "method": method, "params": params or {}},
        ensure_ascii=False,
    ).encode("utf-8")
    body = None
    for attempt in range(3):
        headers = {"Content-Type": "application/json"}
        auth = _digest_header(ip, "POST", "/rpc")
        if auth:
            headers["Authorization"] = auth
        req = urllib.request.Request("http://%s/rpc" % ip, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8", "surrogateescape" if lenient else "strict"))
            break
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")[:200]
            if err.code == 401:
                ch = _remember_challenge(ip, err.headers.get("WWW-Authenticate"))
                if ip not in SHELLY_PASSWORDS or not ch:
                    raise AuthRequired(ip)
                # 1. Versuch ohne/mit veralteter Nonce -> mit neuer Nonce
                # wiederholen; wird auch das abgelehnt, ist das Passwort falsch.
                if attempt == 0 and not auth:
                    continue
                if attempt < 2 and 'stale=true' in (err.headers.get("WWW-Authenticate") or "").lower():
                    continue
                if attempt == 0:
                    continue
                raise AuthRequired(ip, wrong=True)
            raise RpcError("%s: HTTP %s %s" % (method, err.code, detail))
        except urllib.error.URLError as err:
            raise RpcError("%s: Shelly %s nicht erreichbar (%s)" % (method, ip, err.reason))
    if body is None:
        raise AuthRequired(ip, wrong=True)

    if "error" in body:
        raise RpcError("%s: %s" % (method, body["error"]))
    return body.get("result", {})


# ---------------------------------------------------------------
# Script-Erkennung und Upload
#
# Regel: pro Shelly genau EIN Script (Speicher). Vor jedem Upload wird
# der Bestand geprueft:
#   - kein Script                      -> neu anlegen
#   - genau eins, gleicher Script-Typ  -> auf derselben ID ueberschreiben
#                                         (Update; Script-ID bleibt, z.B.
#                                         fuer den Dashboard-Proxy)
#   - sonst (fremdes Script, anderer   -> NICHTS veraendern, sondern
#     Typ = vermutlich IP vertauscht,     needs_confirm an den Browser;
#     mehrere Scripte)                    der Nutzer entscheidet Ja/Nein,
#                                         ob die anderen Scripte geloescht
#                                         werden (force + confirm_ids +
#                                         delete_others)
# ---------------------------------------------------------------
KEY_TO_TYPE = {"ctrl": "zdmc-controller", "zdw": "zdmc-zendash-watch"}
READ_CHUNK = 2048            # Zeichen pro Script.GetCode-Aufruf
RE_SCRIPT_TYPE = re.compile(r"""\bSCRIPT_TYPE\s*=\s*["']([^"']+)["']""")
RE_VERSION = re.compile(r"""\bVERSION\s*=\s*["']([^"']+)["']""")
RE_LEGACY_VERSION = re.compile(r"""CONFIG\.version\s*=\s*["']([^"']+)["']""")
RE_SCHEMA = re.compile(r"""\bCONFIG_SCHEMA\s*=\s*(\d+)""")
RE_CONFIG_START = re.compile(r"^let CONFIG\s*=\s*\{", re.MULTILINE)


def find_config_block(text):
    """(start, ende) des Blocks 'let CONFIG = {...};' - beachtet Strings
    und Kommentare (gleiche Logik wie .github/scripts/build_manifest.py)."""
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


class UploadIncomplete(RpcError):
    """Upload nach dem ersten Block abgebrochen - auf dem Shelly liegt
    jetzt ein unvollstaendiges Script."""


def read_code(ip, sid, full=True):
    """Liest den Code eines Scripts per Script.GetCode. full=False liest
    nur den ersten Block (reicht fuer SCRIPT_TYPE, das in der Mini-
    Version ganz vorne steht).

    Wichtig: offset und left zaehlt der Shelly in BYTES, nicht in
    Zeichen. Enthaelt der Code Umlaute oder Sonderzeichen (z.B. "—" in
    den Kommentaren der Config), liefen Zeichen- und Bytezaehlung
    auseinander und Teile wurden doppelt gelesen. Deshalb: Rohbytes
    sammeln, den naechsten offset aus der Gesamtlaenge (erste Antwort:
    gelieferte Bytes + left) minus left berechnen und erst am Ende als
    UTF-8 dekodieren."""
    chunks, offset, total = [], 0, None
    while True:
        res = rpc(ip, "Script.GetCode", {"id": sid, "offset": offset, "len": READ_CHUNK},
                  lenient=True)
        raw = (res.get("data") or "").encode("utf-8", "surrogateescape")
        left = res.get("left") or 0
        chunks.append(raw)
        if total is None:
            total = offset + len(raw) + left
        next_offset = total - left
        if not full or not raw or left <= 0 or next_offset <= offset:
            break
        offset = next_offset
    return b"".join(chunks).decode("utf-8", "replace")


def detect_type(code):
    """Ermittelt (script_type, version, legacy) aus dem Code.
    legacy=True: Stand vor Einfuehrung von SCRIPT_TYPE, erkannt an
    typischen Merkmalen."""
    m = RE_SCRIPT_TYPE.search(code)
    if m:
        v = RE_VERSION.search(code)
        return m.group(1), (v.group(1) if v else None), False
    if "zdmc_" in code:
        if "kvs_set_api" in code or "status_api" in code:
            v = RE_VERSION.search(code)
            return "zdmc-zendash-watch", (v.group(1) if v else None), True
        if "zdmc_setpoint" in code:
            v = RE_LEGACY_VERSION.search(code)
            return "zdmc-controller", (v.group(1) if v else None), True
    return None, None, False


def inspect_scripts(ip):
    """Bestand eines Shelly: Liste aller Scripte mit erkanntem Typ."""
    result = []
    for s in rpc(ip, "Script.List").get("scripts", []):
        entry = {"id": s.get("id"), "name": s.get("name") or "",
                 "running": bool(s.get("running")), "enable": bool(s.get("enable")),
                 "type": None, "version": None, "schema": None, "legacy": False}
        try:
            code = read_code(ip, s["id"], full=False)
            stype, ver, legacy = detect_type(code)
            if not stype:
                # SCRIPT_TYPE steht in der Mini-Version vorne; fuer
                # aeltere Staende den ganzen Code lesen.
                code = read_code(ip, s["id"], full=True)
                stype, ver, legacy = detect_type(code)
            m_schema = RE_SCHEMA.search(code)
            entry.update(type=stype, version=ver, legacy=legacy,
                         schema=int(m_schema.group(1)) if m_schema else None)
        except RpcError:
            pass  # Code nicht lesbar -> Typ bleibt unbekannt
        result.append(entry)
    return result


def _own_script(ip, key):
    """Unser Script vom Typ zu key auf dem Shelly (genau eins) oder None."""
    expected = KEY_TO_TYPE.get(key)
    if not expected:
        raise RpcError("Unbekannter Script-Schluessel: %r" % key)
    matching = [s for s in inspect_scripts(ip) if s["type"] == expected]
    return matching[0] if len(matching) == 1 else None


def script_state(ip, key):
    """Zustand fuer den Ein/Aus-Schalter auf der Startseite.
    found False: kein oder mehr als ein passendes Script - kein Schalter."""
    sc = _own_script(ip, key)
    if sc is None:
        return {"found": False}
    return {"found": True, "id": sc["id"], "version": sc["version"],
            "running": sc["running"], "enable": sc["enable"]}


def script_switch(ip, key, run):
    """Script dauerhaft ein- bzw. ausschalten: Autostart (enable) setzen,
    dann starten bzw. stoppen und den Zustand vom Shelly zuruecklesen."""
    sc = _own_script(ip, key)
    if sc is None:
        raise RpcError("Auf %s liegt nicht genau ein passendes Script." % ip)
    sid = sc["id"]
    rpc(ip, "Script.SetConfig", {"id": sid, "config": {"enable": bool(run)}})
    if run:
        if not sc["running"]:
            rpc(ip, "Script.Start", {"id": sid})
    elif sc["running"]:
        rpc(ip, "Script.Stop", {"id": sid})
    running = bool(rpc(ip, "Script.GetStatus", {"id": sid}).get("running"))
    if run and not running:
        time.sleep(0.5)       # Start braucht einen Moment; einmal nachsehen
        running = bool(rpc(ip, "Script.GetStatus", {"id": sid}).get("running"))
    enable = bool(rpc(ip, "Script.GetConfig", {"id": sid}).get("enable"))
    return {"found": True, "id": sid, "version": sc["version"], "running": running, "enable": enable}


def read_config(ip, key):
    """Liest den CONFIG-Block des installierten Scripts (fuer den
    Update-Weg im Configurator). Erwartet genau ein Script vom Typ zu key
    auf dem Shelly - sonst Fehler (dann bitte 'Neu konfigurieren').
    Weitere, fremde Scripte stoeren hier nicht: sie fuehren erst beim
    Hochladen zur Rueckfrage "Alle entfernen und installieren"."""
    expected = KEY_TO_TYPE.get(key)
    if not expected:
        raise RpcError("Unbekannter Script-Schluessel: %r" % key)
    matching = [s for s in inspect_scripts(ip) if s["type"] == expected]
    if len(matching) != 1:
        raise RpcError("Auf %s liegt nicht genau ein passendes Script "
                       "- bitte 'Neu konfigurieren' waehlen." % ip)
    code = read_code(ip, matching[0]["id"], full=True)
    rng = find_config_block(code.replace("\r\n", "\n"))
    if rng is None:
        raise RpcError("CONFIG-Block im Script auf %s nicht gefunden." % ip)
    # code: das komplette installierte Script, damit der Configurator vor
    # dem Hochladen den alten Stand als Datei sichern kann (Feature
    # "backup_code"). Wird ohnehin schon ganz gelesen, kein Mehraufwand.
    return dict(matching[0], config=code.replace("\r\n", "\n")[rng[0]:rng[1]], code=code)


# Fortschritt laufender Uploads fuer GET /api/upload_status?id=...
# Schluessel ist eine vom Browser mitgeschickte Kennung (progress_id), damit
# eine Abfrage nie den Stand eines frueheren Uploads auf denselben Shelly
# sieht. Der Upload-Thread setzt seine Kennung in _progress_tls; die
# Upload-Funktionen melden ihre Phase ueber _progress(), ohne dass die
# Kennung durch alle Aufrufe gereicht werden muss.
UPLOAD_PROGRESS = {}
UPLOAD_PROGRESS_LOCK = threading.Lock()
UPLOAD_PROGRESS_KEEP_S = 600
_progress_tls = threading.local()


def _progress(phase, **info):
    pid = getattr(_progress_tls, "pid", None)
    if not pid:
        return
    now = time.time()
    with UPLOAD_PROGRESS_LOCK:
        for k in [k for k, v in UPLOAD_PROGRESS.items() if now - v["ts"] > UPLOAD_PROGRESS_KEEP_S]:
            del UPLOAD_PROGRESS[k]
        UPLOAD_PROGRESS[pid] = dict(info, phase=phase, ts=now)


def upload_progress(pid):
    with UPLOAD_PROGRESS_LOCK:
        st = UPLOAD_PROGRESS.get(pid)
        return dict(st) if st else None


def _put_code(ip, sid, code):
    # Bei einem Fehler die GANZE Uebertragung neu beginnen (Block 1 ohne
    # append ueberschreibt den Code), wie upload_shelly.py. Einen einzelnen
    # Block zu wiederholen waere unsicher: Bricht die Verbindung erst nach
    # dem Speichern ab (z. B. ConnectionResetError), stuende der Block
    # doppelt im Code. Ein solcher Abbruch kam bisher ausserdem als roher
    # OSError am RpcError vorbei.
    chunks = [code[i:i + CHUNK_SIZE] for i in range(0, len(code), CHUNK_SIZE)]
    touched = False   # Code auf dem Shelly moeglicherweise schon veraendert
    last = None
    for attempt in range(3):
        try:
            for n, chunk in enumerate(chunks):
                _progress("transfer", block=n + 1, blocks=len(chunks), attempt=attempt + 1)
                rpc(ip, "Script.PutCode",
                    {"id": sid, "code": chunk, "append": n > 0})
                touched = True
            return
        except AuthRequired:
            raise
        except (RpcError, OSError) as err:
            # OSError: Abbruch evtl. erst nach dem Senden - Block 1 kann
            # den alten Code dann schon ersetzt haben.
            if isinstance(err, OSError):
                touched = True
            last = err
            if attempt < 2:
                time.sleep(2)
    msg = str(last) if isinstance(last, RpcError) else "Script.PutCode: Verbindung abgebrochen (%s)" % last
    if touched:
        raise UploadIncomplete(msg)
    raise RpcError(msg)


def _start(ip, sid, name):
    _progress("start")
    rpc(ip, "Script.SetConfig", {"id": sid, "config": {"name": name, "enable": True}})
    rpc(ip, "Script.Start", {"id": sid})
    time.sleep(1.5)
    return bool(rpc(ip, "Script.GetStatus", {"id": sid}).get("running", False))


def _update_in_place(ip, script, code, name):
    """Ueberschreibt ein vorhandenes Script auf derselben ID (Update)."""
    sid = script["id"]
    was_running = script["running"]
    if was_running:
        _progress("stop", id=sid)
        rpc(ip, "Script.Stop", {"id": sid})
    try:
        _put_code(ip, sid, code)
    except UploadIncomplete:
        raise
    except RpcError:
        # Schon der erste Block kam nicht an -> der alte Code ist noch
        # vollstaendig; wieder starten, damit die Regelung weiterlaeuft.
        if was_running:
            try:
                rpc(ip, "Script.Start", {"id": sid})
            except RpcError:
                pass
        raise
    return {"action": "updated", "id": sid, "running": _start(ip, sid, name)}


def _install_new(ip, code, name, action="installed"):
    _progress("create")
    sid = rpc(ip, "Script.Create", {"name": name})["id"]
    _put_code(ip, sid, code)
    return {"action": action, "id": sid, "running": _start(ip, sid, name)}


def _delete(ip, script):
    _progress("delete", id=script["id"])
    if script["running"]:
        try:
            rpc(ip, "Script.Stop", {"id": script["id"]})
        except RpcError:
            pass  # wird gleich sowieso geloescht
    rpc(ip, "Script.Delete", {"id": script["id"]})


def upload_script(ip, name, code, key=None, force=False, confirm_ids=None,
                  delete_others=True):
    """Laedt code auf den Shelly (siehe Regel oben). Rueckgabe:
      {"action": "installed"|"updated"|"replaced", "id", "running",
       "kept_others": n}
    oder, wenn eine Bestaetigung noetig ist:
      {"needs_confirm": True, "reason": "foreign"|"wrong_type"|"multiple",
       "expected_type", "scripts": [...], "target_id", "keep_possible"}
    Nach der Rueckfrage entscheidet der Nutzer (delete_others):
      True  -> alle anderen Scripte loeschen
      False -> andere Scripte behalten, nur das eigene installieren bzw.
               aktualisieren
    Ein vorhandenes Script vom gleichen Typ wird in beiden Faellen auf
    seiner ID aktualisiert (Script-ID bleibt, z.B. fuer den Dashboard-Proxy).
    Wirft RpcError / UploadIncomplete bei Fehlern."""
    if not re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ip):
        raise RpcError("Ungueltige IP-Adresse: %r" % ip)
    name = name[:20]

    stype, _, _ = detect_type(code)
    expected = stype or KEY_TO_TYPE.get(key)
    if not expected:
        raise RpcError("Script-Typ des hochzuladenden Codes unbekannt")

    _progress("check")
    scripts = inspect_scripts(ip)
    matching = [s for s in scripts if s["type"] == expected]
    others = [s for s in scripts if s["type"] != expected]

    # Fall 1: leer -> neu anlegen
    if not scripts:
        return _install_new(ip, code, name)

    # Fall 2: genau ein Script vom gleichen Typ -> auf derselben ID ueberschreiben
    if len(scripts) == 1 and matching:
        return _update_in_place(ip, matching[0], code, name)

    # Fall 3: alles andere -> erst Rueckfrage, dann entscheidet der Nutzer
    current_ids = sorted(s["id"] for s in scripts)
    if not force or sorted(confirm_ids or []) != current_ids:
        if len(scripts) > 1:
            reason = "multiple"
        elif scripts[0]["type"]:
            reason = "wrong_type"
        else:
            reason = "foreign"
        return {"needs_confirm": True, "reason": reason,
                "expected_type": expected, "scripts": scripts,
                "target_id": matching[0]["id"] if len(matching) == 1 else None,
                # Mehrere Scripte vom gleichen Typ: unklar, welches
                # aktualisiert werden soll -> "Behalten" nicht moeglich
                "keep_possible": len(matching) <= 1}

    if not delete_others:
        if len(matching) > 1:
            raise RpcError("Mehrere Scripte vom gleichen Typ auf %s - "
                           "bitte andere Scripte entfernen lassen." % ip)
        if matching:
            result = _update_in_place(ip, matching[0], code, name)
        else:
            result = _install_new(ip, code, name)
        result["kept_others"] = len(others)
        return result

    if len(matching) == 1:
        for s in others:
            _delete(ip, s)
        result = _update_in_place(ip, matching[0], code, name)
        result["action"] = "replaced"
        return result
    for s in scripts:
        _delete(ip, s)
    return _install_new(ip, code, name, action="replaced")


def check_memory(ip):
    """Ermittelt den freien mJS-Skriptspeicher (mem_free) eines Shelly.
    Script.GetStatus liefert das nur fuer eine existierende Script-ID -
    bei einem Geraet ganz ohne Scripte wird deshalb kurz ein leeres
    Testscript angelegt, ausgelesen und danach wieder geloescht, damit
    auch ein jungfraeulicher Shelly geprueft werden kann. Referenzwert
    laut Zendure-Stuff-Wiki: mem_free 25200 = voller Standard-Heap, alles
    darunter deutet auf bereits belegten Speicher (z.B. durch andere
    Scripte) hin."""
    if not re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ip):
        raise RpcError("Ungueltige IP-Adresse: %r" % ip)

    scripts = rpc(ip, "Script.List").get("scripts", [])
    # Alle Scripte teilen sich einen Speicherbereich: mem_free ist fuer alle
    # gleich, mem_used gilt je Script. Gesamtspeicher = frei + Summe belegt.
    running = []
    mem_free = None
    for sc in scripts:
        if not sc.get("running"):
            continue
        st = rpc(ip, "Script.GetStatus", {"id": sc["id"]})
        if st.get("mem_free") is not None:
            mem_free = st["mem_free"]
        running.append({"id": sc["id"], "name": sc.get("name") or "",
                        "mem_used": st.get("mem_used") or 0, "mem_peak": st.get("mem_peak")})
    if running and mem_free is not None:
        used = sum(r["mem_used"] for r in running)
        return {
            "mem_free": mem_free,
            "mem_used": used,
            "mem_total": mem_free + used,
            "running": running,
            "script_count": len(scripts),
            "created_temp": False,
        }

    # Kein Script laeuft: mit einem leeren Hilfs-Script messen (danach geloescht)
    sid = rpc(ip, "Script.Create", {"name": "memcheck-tmp"})["id"]
    try:
        status = rpc(ip, "Script.GetStatus", {"id": sid})
        free = status.get("mem_free") or 0
        return {
            "mem_free": free,
            "mem_used": 0,
            "mem_total": free,
            "running": [],
            "script_count": len(scripts),
            "created_temp": True,
        }
    finally:
        try:
            rpc(ip, "Script.Delete", {"id": sid})
        except RpcError:
            pass  # Aufraeumen ist nicht kritisch fuers eigentliche Ergebnis


# ---------------------------------------------------------------
# Log-Aufzeichnung (POST /api/logcapture)
#
# Stoppt ein Script, liest den Debug-Log-Stream des Shelly per WebSocket
# (ws://<IP>/debug/log, wie Script_poller/shelly_log_grabber.py), startet
# das Script wieder und zeichnet eine feste Zeit lang auf. So ist der
# komplette Script-Start im Log - inklusive Fehlermeldungen, die als
# Systemmeldung kommen (z.B. "Uncaught ..." oder zu wenig Speicher).
#
# Eigener kleiner WebSocket-Client, damit der Helfer weiterhin ohne
# "pip install" auskommt (nur Standardbibliothek).
# ---------------------------------------------------------------
LOG_DEFAULT_SECONDS = 140
LOG_MIN_SECONDS = 10
LOG_MAX_SECONDS = 900
LOG_MAX_LINES = 50000
SCRIPT_FD_BASE = 100         # fd = 100 + Script-ID, siehe shelly_log_grabber.py


# ---------- Speicher suchen (/api/scan) ----------
# Sucht Zendure-Speicher mit lokaler API (zenSDK) im Heimnetz und liest
# aus ihrem Report die Werte fuer den Configurator. Erkannt wird ein
# Speicher am Inhalt von /properties/report (product, properties,
# packData), nicht an der Adresse. Abgesucht werden nur private /24-Netze
# (aus den Shelly-Adressen der Seite, den gemerkten Einstellungen und der
# eigenen Adresse), dazu die schon eingetragenen Speicher-Adressen -
# auch mit Port und Pfad (Bridge). Seriennummern verlassen den Helfer nicht.
RE_DEV_ADDR = re.compile(r"^\d{1,3}(\.\d{1,3}){3}(:\d{1,5})?(/[A-Za-z0-9_-]+)?$")
SCAN_MAX_NETS = 4          # hoechstens so viele /24-Netze je Suche
SCAN_THREADS = 64
SCAN_CONNECT_S = 0.4       # Port 80 offen?
SCAN_REPORT_S = 2.5        # Report lesen
SCAN_REPORT_MAX = 64 * 1024
_SCAN_LOCK = threading.Lock()
_NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _private_net(ip):
    """'a.b.c' fuer eine private IPv4 (10/8, 172.16/12, 192.168/16), sonst None."""
    try:
        o = [int(x) for x in ip.split(".")]
    except ValueError:
        return None
    if len(o) != 4 or any(x < 0 or x > 255 for x in o):
        return None
    if o[0] == 10 or (o[0] == 172 and 16 <= o[1] <= 31) or (o[0] == 192 and o[1] == 168):
        return "%d.%d.%d" % tuple(o[:3])
    return None


def _own_ip():
    """Eigene Adresse im Netz (ohne Paket zu senden: UDP-connect setzt nur die Route)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        finally:
            s.close()
    except OSError:
        return None


def _port_open(ip, port=80):
    try:
        with socket.create_connection((ip, port), timeout=SCAN_CONNECT_S):
            return True
    except OSError:
        return False


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def probe_device(addr):
    """Liest den Report hinter addr ('IP', 'IP:Port' oder 'IP:Port/Name').
    Liefert die Werte fuer den Configurator oder None, wenn dort kein
    Speicher antwortet."""
    try:
        with _NO_PROXY.open("http://%s/properties/report" % addr, timeout=SCAN_REPORT_S) as resp:
            raw = resp.read(SCAN_REPORT_MAX + 1)
        if len(raw) > SCAN_REPORT_MAX:
            return None
        rep = json.loads(raw.decode("utf-8", "replace"))
    except Exception:
        return None
    if not isinstance(rep, dict):
        return None
    pr, packs = rep.get("properties"), rep.get("packData")
    if not isinstance(pr, dict) or not isinstance(packs, list) or not isinstance(rep.get("product"), str):
        return None            # z. B. Zendure-Zaehler (kein packData) oder fremdes Geraet
    out = {"ip": addr, "product": rep["product"][:40], "soc": _num(pr.get("electricLevel")),
           "maxOutput": _num(pr.get("inverseMaxPower")), "maxInputPower": _num(pr.get("chargeMaxLimit")),
           "packNum": _num(pr.get("packNum")), "offgrid": "gridOffMode" in pr}
    ms, ss = _num(pr.get("minSoc")), _num(pr.get("socSet"))
    out["minSoc"] = int(round(ms / 10.0)) if ms is not None else None
    out["maxSoc"] = int(round(ss / 10.0)) if ss is not None else None
    return out


def scan_devices(addrs):
    """addrs: Adressen von der Seite (Shellys und Speicher). Liefert
    {"devices": [...], "nets": [...], "checked": n}."""
    if not _SCAN_LOCK.acquire(blocking=False):
        raise RpcError("Suche laeuft schon")
    try:
        direct, nets = [], []
        settings, _ = load_settings()
        hints = list(addrs) + list(settings.values()) + [_own_ip() or ""]
        for a in hints:
            a = (a or "").strip()
            if not RE_DEV_ADDR.match(a):
                continue
            host = a.split(":")[0].split("/")[0]
            net = _private_net(host)
            if not net:
                continue
            if a != host and a not in direct:
                direct.append(a)          # Bridge: Port/Pfad direkt fragen
            if net not in nets and len(nets) < SCAN_MAX_NETS:
                nets.append(net)
        hosts = ["%s.%d" % (n, i) for n in nets for i in range(1, 255)]

        def check(host):
            return probe_device(host) if _port_open(host) else None

        found = {}
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=SCAN_THREADS) as pool:
            for res in pool.map(check, hosts):
                if res:
                    found[res["ip"]] = res
            for res in pool.map(probe_device, direct):
                if res:
                    found[res["ip"]] = res
        devs = sorted(found.values(), key=lambda d: [int(x) for x in d["ip"].split(":")[0].split("/")[0].split(".")])
        print("Speichersuche: %d Speicher in %s" % (len(devs), ", ".join(n + ".0/24" for n in nets) or "-"))
        return {"devices": devs, "nets": [n + ".0/24" for n in nets], "checked": len(hosts) + len(direct)}
    finally:
        _SCAN_LOCK.release()


class WsLogStream:
    """Minimaler WebSocket-Client (RFC 6455), nur Lesen von Textframes."""

    def __init__(self, ip, timeout=5):
        self.buf = b""
        self.frag = b""
        for attempt in range(2):
            head = self._handshake(ip, timeout)
            status = head.split(b"\r\n", 1)[0]
            if b" 101" in status:
                self.buf = head.split(b"\r\n\r\n", 1)[1]
                return
            self.close()
            if b" 401" in status:
                m = re.search(rb"(?im)^www-authenticate:\s*(.+?)\r?$", head)
                ch = _remember_challenge(ip, m.group(1).decode("latin-1") if m else "")
                if ip in SHELLY_PASSWORDS and ch and attempt == 0:
                    continue
                raise AuthRequired(ip, wrong=ip in SHELLY_PASSWORDS)
            raise RpcError("Log-Stream von %s nicht verfuegbar (%s)"
                           % (ip, status.decode("latin-1", "replace") or "keine Antwort"))

    def _handshake(self, ip, timeout):
        self.sock = socket.create_connection((ip, 80), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        auth = _digest_header(ip, "GET", "/debug/log")
        req = ("GET /debug/log HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\n"
               "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
               "Sec-WebSocket-Version: 13\r\n%s\r\n"
               % (ip, key, ("Authorization: %s\r\n" % auth) if auth else ""))
        self.sock.sendall(req.encode("ascii"))
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(1024)
            if not chunk:
                break
            head += chunk
            if len(head) > 16384:
                break
        return head

    def _need(self, n, deadline):
        while len(self.buf) < n:
            left = deadline - time.time()
            if left <= 0:
                return False
            self.sock.settimeout(min(left, 1.0))
            try:
                chunk = self.sock.recv(4096)
            except socket.timeout:
                continue
            if not chunk:
                raise RpcError("Log-Stream wurde vom Shelly beendet")
            self.buf += chunk
        return True

    def _take(self, n):
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _send(self, opcode, payload=b""):
        mask = os.urandom(4)
        header = bytes([0x80 | opcode, 0x80 | len(payload)]) + mask
        body = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        try:
            self.sock.sendall(header + body)
        except OSError:
            pass

    def read_message(self, deadline):
        """Naechste Textnachricht oder None, wenn die Zeit abgelaufen ist."""
        while True:
            if not self._need(2, deadline):
                return None
            b0, b1 = self.buf[0], self.buf[1]
            length = b1 & 0x7F
            hdr = 2
            if length == 126:
                if not self._need(4, deadline):
                    return None
                length = int.from_bytes(self.buf[2:4], "big")
                hdr = 4
            elif length == 127:
                if not self._need(10, deadline):
                    return None
                length = int.from_bytes(self.buf[2:10], "big")
                hdr = 10
            masked = bool(b1 & 0x80)
            total = hdr + (4 if masked else 0) + length
            if not self._need(total, deadline):
                return None
            frame = self._take(total)
            payload = frame[hdr + (4 if masked else 0):]
            if masked:
                m = frame[hdr:hdr + 4]
                payload = bytes(b ^ m[i % 4] for i, b in enumerate(payload))
            opcode, fin = b0 & 0x0F, bool(b0 & 0x80)
            if opcode == 0x9:                       # Ping -> Pong
                self._send(0xA, payload[:125])
                continue
            if opcode == 0x8:                       # Close
                raise RpcError("Log-Stream wurde vom Shelly beendet")
            if opcode in (0x1, 0x0):
                self.frag += payload
                if fin:
                    text, self.frag = self.frag.decode("utf-8", "replace"), b""
                    return text
            # Binaer-/Pong-Frames ignorieren

    def close(self):
        try:
            self._send(0x8)
            self.sock.close()
        except (OSError, AttributeError):
            pass


# Maskierung: Logs werden gern in Issues/Foren geteilt. Geheimnisse und
# Kennungen kommen deshalb gar nicht erst in die Datei. IP-Adressen bleiben
# stehen (fuer die Fehlersuche noetig, im Heimnetz unkritisch).
# Der Shelly schreibt JSON teils mehrfach escaped (\"sn\\\":\\\"...),
# deshalb erlauben die Muster Backslashes vor den Anfuehrungszeichen.
_Q = r'\\*"'                   # optional escaptes Anfuehrungszeichen
_SECRET_NAMES = r'(?:api_?key|apikey|token|access_token|auth|authorization|password|passwd|pwd|pass|secret|phone|chat_?id)'
LOG_MASKS = [
    # Home-Assistant-Webhook-ID
    (re.compile(r'(/api/webhook/)[^\s"\\/?&]+'), r'\1***'),
    # ntfy-Topic, Telegram-Bot-Token
    (re.compile(r'(ntfy\.sh/)[^\s"\\/?&]+'), r'\1***'),
    (re.compile(r'(/bot)\d+:[A-Za-z0-9_-]+'), r'\1***'),
    # Zugangsdaten in URLs: http://user:pass@host
    (re.compile(r'(\w+://)[^/\s:@"\\]+:[^/\s@"\\]+@'), r'\1***:***@'),
    # URL-/Formular-Parameter: apikey=..., token=..., phone=...
    (re.compile(r'(\b' + _SECRET_NAMES + r'=)[^&\s"\\]+', re.IGNORECASE), r'\1***'),
    # JSON-Felder: "apikey":"...", "password":"..."
    (re.compile(r'(' + _Q + _SECRET_NAMES + _Q + r'\s*:\s*' + _Q + r')[^"\\]+', re.IGNORECASE), r'\1***'),
]
# Seriennummern: nur die letzten 4 Zeichen stehen lassen
RE_MASK_SN = re.compile(r'(' + _Q + r'(?:sn|serial|serialNumber|deviceSn)' + _Q + r'\s*:\s*' + _Q + r')([A-Za-z0-9]+)',
                        re.IGNORECASE)


def mask_secrets(text):
    for pattern, repl in LOG_MASKS:
        text = pattern.sub(repl, text)
    return RE_MASK_SN.sub(lambda m: m.group(1) + "***" + m.group(2)[-4:], text)


def _log_line(message, sid, only_script):
    """Wandelt eine Log-Nachricht in Textzeilen um (oder [] wenn gefiltert)."""
    try:
        data = json.loads(message)
    except ValueError:
        data = {"data": message}
    if not isinstance(data, dict):
        data = {"data": str(data)}
    text = str(data.get("data") or data.get("msg") or data.get("text") or "").rstrip("\r\n")
    fd = data.get("fd")
    script_id = fd - SCRIPT_FD_BASE if isinstance(fd, int) and fd >= SCRIPT_FD_BASE else None
    if only_script and script_id != sid:
        return []
    ts = data.get("ts")
    if isinstance(ts, (int, float)) and ts > 1e9:
        stamp = datetime.datetime.fromtimestamp(ts)
    else:
        stamp = datetime.datetime.now()
    prefix = "[%s] " % stamp.strftime("%H:%M:%S.%f")[:-3]
    if script_id is not None and not only_script:
        prefix += "[Script %d] " % script_id
    return [prefix + mask_secrets(part) for part in (text.split("\n") if text else [""])]


def capture_log(ip, sid, seconds=LOG_DEFAULT_SECONDS, only_script=True, progress=None):
    """Script stoppen, Log-Stream oeffnen, Script starten, aufzeichnen.
    Das Script wird in jedem Fall wieder gestartet (finally)."""
    seconds = max(LOG_MIN_SECONDS, min(LOG_MAX_SECONDS, int(seconds)))
    scripts = {s.get("id"): s for s in rpc(ip, "Script.List").get("scripts", [])}
    if sid not in scripts:
        raise RpcError("Script %s gibt es auf %s nicht" % (sid, ip))
    name = scripts[sid].get("name") or ""
    was_running = bool(scripts[sid].get("running"))

    # Debug-Log per WebSocket muss eingeschaltet sein; nur fuer die
    # Aufzeichnung einschalten und danach den alten Zustand wiederherstellen.
    debug_ws = ((rpc(ip, "Sys.GetConfig").get("debug") or {}).get("websocket") or {})
    switched_on = False
    if not debug_ws.get("enable"):
        res = rpc(ip, "Sys.SetConfig", {"config": {"debug": {"websocket": {"enable": True}}}})
        if res.get("restart_required"):
            raise RpcError("Auf %s wurde das Debug-Log eingeschaltet, dafuer ist ein Neustart "
                           "des Shelly noetig. Bitte den Shelly einmal neu starten und die "
                           "Aufzeichnung erneut starten." % ip)
        switched_on = True
        time.sleep(0.5)

    started = datetime.datetime.now()
    lines = ["# Log-Aufzeichnung Zendure Multi-Configurator %s" % APP_VERSION,
             "# Shelly %s, Script %s \"%s\", %d s, %s" % (
                 ip, sid, name, seconds,
                 "nur Script-Ausgaben" if only_script else "alle Meldungen (ungefiltert)"),
             "# Sensible Daten (Webhook-IDs, Tokens, API-Keys, Passwoerter, Telefonnummern) sind "
             "maskiert, Seriennummern bis auf die letzten 4 Zeichen",
             "# Beginn %s" % started.strftime("%Y-%m-%d %H:%M:%S"), ""]
    ws = None
    running_after = None
    try:
        ws = WsLogStream(ip)
        lines.append("# --- Script %s wird gestoppt ---" % sid)
        if was_running:
            rpc(ip, "Script.Stop", {"id": sid})
        time.sleep(1.0)
        lines.append("# --- Script %s wird gestartet ---" % sid)
        rpc(ip, "Script.Start", {"id": sid})
        deadline = time.time() + seconds
        if progress:
            progress(len(lines), deadline)
        while len(lines) < LOG_MAX_LINES:
            msg = ws.read_message(deadline)
            if msg is None:
                break
            lines.extend(_log_line(msg, sid, only_script))
            if progress:
                progress(len(lines))
        lines.append("")
        lines.append("# Ende %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    finally:
        if ws:
            ws.close()
        try:
            running_after = bool(rpc(ip, "Script.GetStatus", {"id": sid}).get("running"))
            if not running_after:
                rpc(ip, "Script.Start", {"id": sid})
                time.sleep(1.5)
                running_after = bool(rpc(ip, "Script.GetStatus", {"id": sid}).get("running"))
        except RpcError:
            pass
        if switched_on:
            try:
                rpc(ip, "Sys.SetConfig", {"config": {"debug": {"websocket": {"enable": False}}}})
            except RpcError:
                pass
    lines.append("# Script laeuft nach der Aufzeichnung: %s"
                 % ("ja" if running_after else ("NEIN" if running_after is False else "unbekannt")))
    return {"log": "\n".join(lines) + "\n", "lines": len(lines), "name": name,
            "running": running_after, "seconds": seconds}


# Aufzeichnungen laufen als Hintergrund-Job: bis zu 15 Minuten sind zu
# lang fuer einen einzelnen HTTP-Aufruf (Firefox bricht nach 300 s ab).
# Der Browser startet den Job per POST und fragt den Stand per GET ab.
LOG_JOBS = {}
LOG_JOBS_LOCK = threading.Lock()
LOG_JOB_KEEP = 3600          # fertige Jobs nach 1 Stunde verwerfen


def start_log_job(ip, sid, seconds, only_script):
    now = time.time()
    with LOG_JOBS_LOCK:
        for jid in [j for j, v in LOG_JOBS.items()
                    if v["state"] != "running" and now - v["created"] > LOG_JOB_KEEP]:
            del LOG_JOBS[jid]
        if any(v["state"] == "running" and v["ip"] == ip for v in LOG_JOBS.values()):
            raise RpcError("Auf %s laeuft bereits eine Log-Aufzeichnung" % ip)
        jid = base64.urlsafe_b64encode(os.urandom(9)).decode("ascii")
        job = {"ip": ip, "sid": sid, "state": "running", "created": now,
               "lines": 0, "deadline": None, "result": None, "error": None}
        LOG_JOBS[jid] = job

    def progress(n, deadline=None):
        job["lines"] = n
        if deadline:
            job["deadline"] = deadline

    def run():
        try:
            job["result"] = capture_log(ip, sid, seconds, only_script, progress)
            job["state"] = "done"
            print("Log-Aufzeichnung %s Script %s fertig: %d Zeilen, Script laeuft: %s"
                  % (ip, sid, job["result"]["lines"], job["result"]["running"]))
        except Exception as err:   # alles an den Browser melden
            job["error"] = str(err)
            job["auth_required"] = isinstance(err, AuthRequired)
            job["state"] = "error"
            print("Log-Aufzeichnung %s Script %s fehlgeschlagen: %s" % (ip, sid, err))

    threading.Thread(target=run, daemon=True).start()
    return jid


def log_job_status(jid):
    job = LOG_JOBS.get(jid)
    if not job:
        raise RpcError("Aufzeichnung nicht gefunden (Helfer neu gestartet?)")
    out = {"state": job["state"], "lines": job["lines"]}
    if job["deadline"]:
        out["remaining"] = max(0, int(round(job["deadline"] - time.time())))
    if job["state"] == "done":
        out.update(job["result"])
    elif job["state"] == "error":
        out["error"] = job["error"]
        if job.get("auth_required"):
            out.update(auth_required=True, ip=job["ip"])
    return out


# ---------------------------------------------------------------
# Einstellungen neu zuordnen (KVS zuruecksetzen, ab 3.6.0)
#
# Die Live-Werte (zdmc_dev{i}_...) haengen an der POSITION eines Geraets im
# Geraeteblock. Wird ein Geraet entfernt oder umsortiert, gehoeren sie zum
# falschen Speicher. Ablauf: zendash stoppen (schreibt selbst in die KVS),
# Controller stoppen, alle zdmc_*-Schluessel auf dem Controller-Shelly
# loeschen, Controller starten (legt fehlende Schluessel aus seiner CONFIG
# neu an), warten, zendash starten. Gestartet wird nur, was vorher lief.
# Scheitert ein Schritt, werden beide Scripte trotzdem wieder gestartet.
# ---------------------------------------------------------------
KVS_RESET_MATCH = "zdmc_*"
KVS_RESET_WAIT_S = 120       # hoechstens so lange auf das Neuanlegen warten
KVS_RESET_STEPS = ["check", "stop_zdw", "stop_ctrl", "delete", "start_ctrl", "wait", "start_zdw"]
RE_CFG_DEV_IP = re.compile(r"(?<![\w$])ip\s*:")
RE_CFG_KVS_ENABLED = re.compile(r"\bkvsEnabled\s*:\s*(true|false)\b")


def kvs_list_keys(ip):
    """Alle Schluessel zdmc_* im KVS des Shellys. KVS.List liefert je nach
    Firmware ein Objekt {key: {etag}} oder eine Liste; neuere Firmware
    blaettert (offset/total)."""
    keys, offset = [], 0
    for _ in range(50):
        params = {"match": KVS_RESET_MATCH}
        if offset:
            params["offset"] = offset
        res = rpc(ip, "KVS.List", params)
        raw = res.get("keys") or {}
        if isinstance(raw, dict):
            page = list(raw.keys())
        else:
            page = [x.get("key") if isinstance(x, dict) else x for x in raw]
        keys.extend(k for k in page if isinstance(k, str) and k.startswith("zdmc_"))
        offset += len(page)
        total = res.get("total")
        if not page or not isinstance(total, int) or offset >= total:
            break
    return sorted(set(keys))


def _ctrl_facts(config_text):
    """(Anzahl Geraete, kvsEnabled) aus dem CONFIG-Block des Controllers."""
    m = RE_CFG_KVS_ENABLED.search(config_text)
    return len(RE_CFG_DEV_IP.findall(config_text)), (m.group(1) == "true") if m else False


def _script_run(ip, sid, run):
    """Script starten/stoppen, OHNE den Autostart zu aendern; liefert running."""
    rpc(ip, "Script.Start" if run else "Script.Stop", {"id": sid})
    for _ in range(6):
        running = bool(rpc(ip, "Script.GetStatus", {"id": sid}).get("running"))
        if running == run:
            return running
        time.sleep(0.5)
    return running


def kvs_reset(ctrl_ip, dash_ip, step):
    """Ablauf oben. step(name, state, **info) meldet den Fortschritt."""
    step("check", "run")
    ctrl = read_config(ctrl_ip, "ctrl")
    devices, kvs_on = _ctrl_facts(ctrl.get("config") or "")
    if not kvs_on:
        step("check", "ok")
        return {"nothing": True, "reason": "kvs_off"}
    zdw = _own_script(dash_ip, "zdw") if dash_ip else None
    if dash_ip and zdw is None:
        raise RpcError("Auf %s liegt nicht genau ein Script zendash_watch." % dash_ip)
    step("check", "ok", devices=devices)

    ctrl_was, zdw_was = bool(ctrl.get("running")), bool(zdw and zdw["running"])
    out = {"devices": devices, "deleted": 0, "created": 0,
           "ctrl_running": None, "zdw_running": None, "ctrl_was": ctrl_was, "zdw_was": zdw_was}
    error = None
    try:
        if zdw_was:
            step("stop_zdw", "run")
            _script_run(dash_ip, zdw["id"], False)
        step("stop_zdw", "ok" if zdw_was else "skip")
        if ctrl_was:
            step("stop_ctrl", "run")
            _script_run(ctrl_ip, ctrl["id"], False)
        step("stop_ctrl", "ok" if ctrl_was else "skip")

        step("delete", "run")
        for key in kvs_list_keys(ctrl_ip):
            rpc(ctrl_ip, "KVS.Delete", {"key": key})
            out["deleted"] += 1
        left = kvs_list_keys(ctrl_ip)
        if left:
            raise RpcError("%d Einstellung(en) liessen sich nicht loeschen." % len(left))
        step("delete", "ok", deleted=out["deleted"])
    except Exception as err:   # weiter mit dem Wiederanlauf, Fehler danach melden
        error = err

    # Wiederanlauf: immer, auch nach einem Fehler - nur was vorher lief
    if ctrl_was:
        step("start_ctrl", "run")
        try:
            out["ctrl_running"] = _script_run(ctrl_ip, ctrl["id"], True)
            step("start_ctrl", "ok" if out["ctrl_running"] else "err")
        except RpcError as err:
            step("start_ctrl", "err")
            error = error or err
    else:
        step("start_ctrl", "skip")

    if error is None and out["ctrl_running"]:
        # Der Controller legt beim Start 3 globale Schluessel und je Geraet 4
        # an (gridOffMode nicht). Fertig, wenn der letzte davon da ist.
        step("wait", "run")
        last = "zdmc_dev%d_inputLimit" % (devices - 1) if devices > 0 else "zdmc_setpoint"
        until = time.time() + KVS_RESET_WAIT_S
        keys = []
        while time.time() < until:
            time.sleep(3)
            try:
                keys = kvs_list_keys(ctrl_ip)
            except RpcError:
                continue
            if "zdmc_setpoint" in keys and last in keys:
                break
        out["created"] = len(keys)
        out["complete"] = "zdmc_setpoint" in keys and last in keys
        step("wait", "ok" if out["complete"] else "err", created=out["created"])
    else:
        step("wait", "skip")

    if zdw_was:
        step("start_zdw", "run")
        try:
            out["zdw_running"] = _script_run(dash_ip, zdw["id"], True)
            step("start_zdw", "ok" if out["zdw_running"] else "err")
        except RpcError as err:
            step("start_zdw", "err")
            error = error or err
    else:
        step("start_zdw", "skip")

    if error is not None:
        err = RpcError("%s (Scripte laufen: Controller %s, zendash %s)" % (
            error, _yn(out["ctrl_running"], ctrl_was), _yn(out["zdw_running"], zdw_was)))
        err.result = out
        raise err
    return out


def _yn(running, was):
    if not was:
        return "war aus"
    return "ja" if running else "NEIN"


KVS_JOBS = {}
KVS_JOBS_LOCK = threading.Lock()


def start_kvs_job(ctrl_ip, dash_ip):
    now = time.time()
    with KVS_JOBS_LOCK:
        for jid in [j for j, v in KVS_JOBS.items()
                    if v["state"] != "running" and now - v["created"] > LOG_JOB_KEEP]:
            del KVS_JOBS[jid]
        if any(v["state"] == "running" for v in KVS_JOBS.values()):
            raise RpcError("Es laeuft bereits ein Zuruecksetzen.")
        jid = base64.urlsafe_b64encode(os.urandom(9)).decode("ascii")
        job = {"ip": ctrl_ip, "state": "running", "created": now,
               "steps": {s: "wait" for s in KVS_RESET_STEPS}, "result": None, "error": None}
        KVS_JOBS[jid] = job

    def step(name, st, **_info):
        job["steps"][name] = st
        print("Einstellungen zuruecksetzen: %s -> %s" % (name, st))

    def run():
        try:
            job["result"] = kvs_reset(ctrl_ip, dash_ip, step)
            job["state"] = "done"
            print("Einstellungen zuruecksetzen fertig: %s" % job["result"])
        except Exception as err:
            job["error"] = str(err)
            job["result"] = getattr(err, "result", None)
            job["auth_required"] = isinstance(err, AuthRequired)
            if isinstance(err, AuthRequired):
                job["ip"] = err.ip
            job["state"] = "error"
            for s, v in job["steps"].items():
                if v == "run":
                    job["steps"][s] = "err"
            print("Einstellungen zuruecksetzen fehlgeschlagen: %s" % err)

    threading.Thread(target=run, daemon=True).start()
    return jid


def kvs_job_status(jid):
    job = KVS_JOBS.get(jid)
    if not job:
        raise RpcError("Vorgang nicht gefunden (Helfer neu gestartet?)")
    out = {"state": job["state"], "steps": [[s, job["steps"][s]] for s in KVS_RESET_STEPS]}
    if job["result"]:
        out.update(job["result"])
    if job["state"] == "error":
        out["error"] = job["error"]
        if job.get("auth_required"):
            out.update(auth_required=True, ip=job["ip"])
    return out


# ---------------------------------------------------------------
# Installation auf diesem Rechner (ab 3.4.0)
# ---------------------------------------------------------------
# Laedt zendure_suite.zip aus dem neuesten Release (gebaut von
# .github/scripts/build_suite.py), prueft die Pruefsummen und entpackt nur
# die gewaehlten Teile in einen Zielordner. Dazu Start-Dateien fuer
# Configurator und Dashboard.
#
# Sicherheit:
#  - nur, wenn der Helfer allein auf diesem Rechner lauscht (nicht als
#    HA-App), und nur fuer die Seite, die der Helfer selbst ausliefert
#    (nicht githack) - siehe _install_origin_ok()
#  - Ziel: neu, leer oder eine fruehere Installation (install.json), nie
#    ein Laufwerk oder Systemordner
#  - Paket: SHA-256 des ZIP gegen die .sha256 aus dem Release, jede Datei
#    gegen suite.json; nur dort gelistete Dateien, kein Pfad ausserhalb
#  - vorhandene .json (eigene Einstellungen) werden nie ueberschrieben
GITHUB_REPO = "surfer1264/Zendure-Stuff"
SUITE_ASSET = "zendure_suite.zip"
SUITE_MAX_BYTES = 20 * 1024 * 1024
SUITE_FORMAT = 1
INSTALL_MARKER = "install.json"
MIN_PYTHON = (3, 7)
STAT_PYTHON = (3, 8)          # Statistik-Auswertung (analyse.py) braucht 3.8 (ab 2.0.0 ohne pandas)
# Zum Testen: Pfad zu einem lokal gebauten Paket (daneben <zip>.sha256)
SUITE_SOURCE = os.environ.get("ZENDURE_SUITE_SOURCE")
INSTALL_ALLOWED = not HA_APP and BIND_ADDRESS in ("127.0.0.1", "localhost")
if INSTALL_ALLOWED:
    HELPER_FEATURES.append("install")
# Teil: (Start-Datei, Ordner, Script, feste Parameter). Der Proxy startet mit
# -q (keine Zeile je Zugriff); weitere Parameter der Start-Datei, z. B. -s,
# werden angehaengt.
# auto_update (ab 3.4.3): auto_update.py --suite, kommt mit dem Configurator
# (START_PARTS). Unter Windows wartet sie am Ende auf eine Taste, mit /auto
# (Aufgabenplanung) nicht.
START_FILES = {"configurator": ("start_configurator", "Multiconfigurator/local_helper", "zendure_local_helper.py", ""),
               "dashboard": ("start_dashboard", "zendash_watch_API_ZenSDK", "zendure_proxy.py", "-q"),
               "auto_update": ("start_auto_update", "Multiconfigurator/local_helper", "auto_update.py", "--suite")}
START_PARTS = {"configurator": ("configurator", "auto_update"), "dashboard": ("dashboard",)}
_release_cache = {"at": 0.0, "data": None}
_python_cache = {"at": 0.0, "data": None}


def _python_candidates():
    if sys.platform.startswith("win"):
        return [["py", "-3"], ["python"], ["python3"]]
    return [["python3"], ["python"]]


def python_check(fresh=False):
    """Sucht ein Python fuer die installierten Scripte. Liefert
    {"found", "ok", "cmd", "version", "min"}, mit gefundenem Python zusaetzlich
    "stat_ok" und "stat_min" fuer die Statistik-Auswertung. Der Microsoft-Store-Platzhalter
    python.exe liefert keine Version und zaehlt nicht. Eine Minute
    zwischengespeichert: die Suche startet bis zu drei Prozesse."""
    import subprocess
    if not fresh and _python_cache["data"] and time.time() - _python_cache["at"] < 60:
        return _python_cache["data"]
    found = _python_search(subprocess)
    _python_cache.update(at=time.time(), data=found)
    return found


def _python_search(subprocess):
    flags = 0x08000000 if sys.platform.startswith("win") else 0     # CREATE_NO_WINDOW
    probe = "import sys;print('%d.%d.%d' % sys.version_info[:3])"
    first = None
    for cmd in _python_candidates():
        try:
            res = subprocess.run(cmd + ["-c", probe], capture_output=True, text=True,
                                 timeout=10, creationflags=flags)
        except (OSError, subprocess.SubprocessError):
            continue
        m = re.match(r"^(\d+)\.(\d+)\.(\d+)\s*$", res.stdout or "")
        if res.returncode != 0 or not m:
            continue
        ver = tuple(int(x) for x in m.groups())
        found = {"found": True, "ok": ver[:2] >= MIN_PYTHON, "cmd": " ".join(cmd),
                 "version": "%d.%d.%d" % ver, "min": "%d.%d" % MIN_PYTHON,
                 "stat_ok": ver[:2] >= STAT_PYTHON, "stat_min": "%d.%d" % STAT_PYTHON}
        if found["ok"]:
            return found
        first = first or found
    return first or {"found": False, "ok": False, "cmd": None, "version": None,
                     "min": "%d.%d" % MIN_PYTHON}


def _http_bytes(url, limit=SUITE_MAX_BYTES, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "zendure-local-helper/" + APP_VERSION,
                                               "Accept": "application/octet-stream, application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(limit + 1)
    if len(data) > limit:
        raise RpcError("Download zu gross (ueber %d MB)" % (limit // (1024 * 1024)))
    return data


class MissingParts(RpcError):
    """Gewaehlter Teil fehlt im Paket des Releases (Teil neuer als das Paket)."""
    def __init__(self, missing, tag):
        RpcError.__init__(self, "Im Paket von Release %s noch nicht enthalten: %s - kommt mit einem "
                          "neueren Release, bis dahin abwaehlen" % (tag, ", ".join(missing)))
        self.missing = missing
        self.tag = tag


def latest_suite():
    """{"tag", "zip_url", "sha_url", "size"} des neuesten Releases. Fuenf
    Minuten zwischengespeichert (GitHub erlaubt ohne Anmeldung 60 Abfragen
    pro Stunde)."""
    if SUITE_SOURCE:
        return {"tag": "lokal", "zip_url": SUITE_SOURCE, "sha_url": SUITE_SOURCE + ".sha256",
                "size": os.path.getsize(SUITE_SOURCE) if os.path.isfile(SUITE_SOURCE) else None}
    now = time.time()
    if _release_cache["data"] and now - _release_cache["at"] < 300:
        return _release_cache["data"]
    try:
        rel = json.loads(_http_bytes("https://api.github.com/repos/%s/releases/latest" % GITHUB_REPO,
                                     limit=2 * 1024 * 1024, timeout=15).decode("utf-8"))
    except (OSError, ValueError) as err:
        raise RpcError("GitHub nicht erreichbar: %s" % err)
    assets = {a.get("name"): a for a in rel.get("assets") or []}
    z, s = assets.get(SUITE_ASSET), assets.get(SUITE_ASSET + ".sha256")
    if not z or not s:
        raise RpcError("Release %s enthaelt kein %s" % (rel.get("tag_name"), SUITE_ASSET))
    data = {"tag": rel.get("tag_name"), "zip_url": z["browser_download_url"],
            "sha_url": s["browser_download_url"], "size": z.get("size")}
    _release_cache.update(at=now, data=data)
    return data


def own_install_root():
    """Ordner der Installation, aus der dieser Helfer laeuft (start_configurator),
    sonst None. Erkannt an install.json zwei Ebenen ueber local_helper."""
    if getattr(sys, "frozen", False):
        return None
    root = os.path.dirname(os.path.dirname(app_dir()))
    return root if os.path.isfile(os.path.join(root, INSTALL_MARKER)) else None


def remembered_install_path():
    """Zuletzt installierter Ordner, nur wenn dort noch eine Installation liegt."""
    p = _read_settings_raw(install_path_file()).get("install_path")
    if isinstance(p, str) and p and os.path.isfile(os.path.join(p, INSTALL_MARKER)):
        return p
    return None


def default_target():
    """Vorschlag fuer den Zielordner (ab 3.4.4): eigene Installation, sonst der
    zuletzt installierte Ordner, sonst ~/Zendure."""
    return own_install_root() or remembered_install_path() or os.path.join(os.path.expanduser("~"), "Zendure")


def _blocked_dirs():
    env = os.environ
    names = ["WINDIR", "SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData"]
    out = [env[n] for n in names if env.get(n)]
    out += ["/bin", "/sbin", "/boot", "/dev", "/etc", "/lib", "/proc", "/sys", "/usr", "/var",
            "/System", "/Library", "/Applications", "/private"]
    return [os.path.normcase(os.path.realpath(p)) for p in out]


def inspect_target(path):
    """Zustand eines Zielordners: state "new" | "empty" | "ours" | "foreign"
    | "invalid". Installiert wird nur bei new, empty oder ours."""
    if not isinstance(path, str) or not path.strip():
        return {"state": "invalid", "reason": "kein Pfad"}
    p = os.path.expanduser(path.strip())
    if not os.path.isabs(p):
        return {"state": "invalid", "reason": "Pfad muss vollstaendig sein (z. B. %s)" % default_target()}
    p = os.path.realpath(p)
    nc = os.path.normcase(p)
    if os.path.dirname(p) == p:
        return {"state": "invalid", "path": p, "reason": "nicht direkt in ein Laufwerk"}
    for b in _blocked_dirs():
        if nc == b or nc.startswith(b.rstrip("\\/") + os.sep):
            return {"state": "invalid", "path": p, "reason": "Systemordner"}
    if os.path.lexists(p) and not os.path.isdir(p):
        return {"state": "invalid", "path": p, "reason": "ist eine Datei"}
    if not os.path.exists(p):
        parent = p
        while not os.path.exists(parent):
            parent = os.path.dirname(parent)
        if not os.access(parent, os.W_OK):
            return {"state": "invalid", "path": p, "reason": "keine Schreibrechte"}
        return {"state": "new", "path": p}
    if not os.access(p, os.W_OK):
        return {"state": "invalid", "path": p, "reason": "keine Schreibrechte"}
    marker = os.path.join(p, INSTALL_MARKER)
    if os.path.isfile(marker):
        try:
            with open(marker, encoding="utf-8") as fh:
                info = json.load(fh)
        except (OSError, ValueError):
            info = {}
        return {"state": "ours", "path": p, "version": info.get("version"), "parts": info.get("parts") or []}
    if os.listdir(p):
        return {"state": "foreign", "path": p, "reason": "Ordner ist nicht leer"}
    return {"state": "empty", "path": p}


def _safe_dest(root, rel):
    if not rel or rel.startswith(("/", "\\")) or ":" in rel or ".." in re.split(r"[\\/]", rel):
        raise RpcError("ungueltiger Pfad im Paket: %s" % rel)
    dest = os.path.realpath(os.path.join(root, *rel.split("/")))
    if os.path.commonpath([os.path.normcase(dest), os.path.normcase(root)]) != os.path.normcase(root):
        raise RpcError("Pfad ausserhalb des Ziels: %s" % rel)
    return dest


def _write_atomic(dest, data, mode=None):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    if mode is not None:
        os.chmod(tmp, mode)
    os.replace(tmp, dest)


def _start_file(part, python_cmd):
    """(Dateiname, Inhalt, Modus) der Start-Datei fuer part (Schluessel in START_FILES)."""
    name, sub, script, args = START_FILES[part]
    script = (script + " " + args).strip()
    if sys.platform.startswith("win"):
        cmd = python_cmd or "py -3"
        if part == "auto_update":
            # Doppelklick: Ausgabe lesen, dann Taste. Aufgabenplanung: /auto,
            # sonst bliebe die Aufgabe am "pause" haengen. Exit-Code bleibt.
            text = ('@echo off\r\nrem Startet %s - angelegt vom Zendure-Helfer\r\n'
                    'rem Fuer die Aufgabenplanung mit /auto aufrufen (wartet am Ende nicht)\r\n'
                    'cd /d "%%~dp0%s"\r\nif /i "%%~1"=="/auto" goto auto\r\n'
                    '%s %s %%*\r\nset RC=%%errorlevel%%\r\npause\r\nexit /b %%RC%%\r\n'
                    ':auto\r\nshift\r\nset ARGS=\r\n:arg\r\nif "%%~1"=="" goto run\r\nset ARGS=%%ARGS%% %%1\r\n'
                    'shift\r\ngoto arg\r\n:run\r\n%s %s%%ARGS%%\r\nexit /b %%errorlevel%%\r\n') % (
                script, sub.replace("/", "\\"), cmd, script, cmd, script)
            return name + ".cmd", text.encode("utf-8"), None
        text = ('@echo off\r\nrem Startet %s - angelegt vom Zendure-Helfer\r\n'
                'cd /d "%%~dp0%s"\r\n%s %s %%*\r\npause\r\n') % (script, sub.replace("/", "\\"), cmd, script)
        return name + ".cmd", text.encode("utf-8"), None
    cmd = python_cmd or "python3"
    text = ('#!/bin/sh\n# Startet %s - angelegt vom Zendure-Helfer\n'
            'cd "$(dirname "$0")/%s" || exit 1\nexec %s %s "$@"\n') % (script, sub, cmd, script)
    ext = ".command" if sys.platform == "darwin" else ".sh"
    return name + ext, text.encode("utf-8"), 0o755


def install_suite(target, parts, progress=lambda **kw: None):
    """Installiert die Teile parts nach target. Liefert eine Zusammenfassung."""
    import io
    import zipfile
    info = inspect_target(target)
    if info["state"] not in ("new", "empty", "ours"):
        raise RpcError("Zielordner nicht moeglich: %s" % info.get("reason", info["state"]))
    root = info["path"]
    src = latest_suite()
    progress(phase="download", tag=src["tag"])
    if SUITE_SOURCE:
        with open(src["zip_url"], "rb") as fh:
            blob = fh.read()
        with open(src["sha_url"], "rb") as fh:
            sha_text = fh.read()
    else:
        blob = _http_bytes(src["zip_url"])
        sha_text = _http_bytes(src["sha_url"], limit=4096)
    want = (sha_text.decode("ascii", "replace").split() or [""])[0].lower()
    if hashlib.sha256(blob).hexdigest() != want:
        raise RpcError("Pruefsumme des Pakets stimmt nicht - Download beschaedigt")
    progress(phase="check")
    zf = zipfile.ZipFile(io.BytesIO(blob))
    suite = json.loads(zf.read("suite.json").decode("utf-8"))
    if suite.get("format") != SUITE_FORMAT:
        raise RpcError("Paketformat %s unbekannt - Helfer aktualisieren" % suite.get("format"))
    teile = suite.get("teile") or {}
    if not parts:
        raise RpcError("nichts ausgewaehlt")
    bad = [p for p in parts if p not in teile]
    if bad:
        raise MissingParts(bad, src["tag"])
    # Teile mit "immer" (z. B. die Shelly-Scripte) ohne Auswahl mit entpacken
    always = sorted(p for p, t in teile.items() if t.get("immer") and p not in parts)
    py = python_check()
    written, kept = [], []
    files = [d for p in list(parts) + always for d in teile[p]["dateien"]]
    os.makedirs(root, exist_ok=True)
    for n, d in enumerate(files, 1):
        progress(phase="extract", done=n, total=len(files))
        data = zf.read(d["pfad"])
        if hashlib.sha256(data).hexdigest() != d["sha256"]:
            raise RpcError("Pruefsumme falsch: %s" % d["pfad"])
        dest = _safe_dest(root, d["pfad"])
        if dest.lower().endswith(".json") and os.path.exists(dest):
            kept.append(d["pfad"])                       # eigene Einstellungen behalten
            continue
        _write_atomic(dest, data, 0o755 if dest.endswith((".sh", ".command")) else None)
        written.append(d["pfad"])
    starts = []
    for p in parts:
        for k in START_PARTS.get(p, ()):
            name, data, mode = _start_file(k, py["cmd"] if py["ok"] else None)
            _write_atomic(os.path.join(root, name), data, mode)
            starts.append(name)
    old = info.get("parts") or []
    marker = {"version": suite.get("version"), "commit": suite.get("commit"),
              "parts": sorted(set(old) | set(parts)), "python": py["cmd"],
              "installed": datetime.datetime.now().isoformat(timespec="seconds")}
    _write_atomic(os.path.join(root, INSTALL_MARKER),
                  (json.dumps(marker, indent=1) + "\n").encode("utf-8"))
    remember_install_path(root)
    return {"path": root, "version": suite.get("version"), "parts": parts, "always": always,
            "written": len(written),
            "kept": kept, "start": starts, "python": py,
            "commands": [os.path.join(root, s) for s in starts]}


INSTALL_JOBS = {}
INSTALL_JOBS_LOCK = threading.Lock()


def start_install_job(target, parts):
    with INSTALL_JOBS_LOCK:
        if any(j["state"] == "running" for j in INSTALL_JOBS.values()):
            raise RpcError("Es laeuft bereits eine Installation")
        jid = base64.urlsafe_b64encode(os.urandom(9)).decode("ascii")
        job = {"state": "running", "created": time.time(), "phase": "start", "result": None, "error": None}
        INSTALL_JOBS[jid] = job

    def progress(**kw):
        job.update(kw)

    def run():
        try:
            job["result"] = install_suite(target, parts, progress)
            job["state"] = "done"
            r = job["result"]
            print("Installation %s nach %s fertig: %d Dateien, %d Einstellungen behalten"
                  % (r["version"], r["path"], r["written"], len(r["kept"])))
        except Exception as err:   # alles an den Browser melden
            job["error"] = str(err)
            if isinstance(err, MissingParts):    # Seite zeigt die Teile mit Namen
                job["missing"] = err.missing
            job["state"] = "error"
            print("Installation fehlgeschlagen: %s" % err)

    threading.Thread(target=run, daemon=True).start()
    return jid


def install_job_status(jid):
    job = INSTALL_JOBS.get(jid)
    if not job:
        raise RpcError("Installation nicht gefunden (Helfer neu gestartet?)")
    out = {k: v for k, v in job.items() if k not in ("created", "result")}
    if job["state"] == "done":
        out.update(job["result"])
    return out


def install_check(target=None, only_target=False):
    if only_target:                      # beim Tippen: ohne Python-Suche und GitHub
        return {"target": inspect_target(target or default_target())}
    out = {"python": python_check(fresh=True), "default_target": default_target(),
           "target": inspect_target(target or default_target())}
    try:
        out["release"] = latest_suite()
    except (RpcError, OSError) as err:
        out["release_error"] = str(err)
    return out


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _origin_ok(self):
        origin = self.headers.get("Origin")
        if origin is None or origin in ALLOWED_ORIGINS:
            return True
        if self.client_address[0] in TRUSTED_PEERS:
            return True
        # Nur wenn der Helfer im Netz lauscht (HA-App mit freigegebenem Port,
        # Synology-Paket): Seite und Helfer auf demselben Origin. Nur fuer
        # IP-Adressen und die eigenen Namen des Geraets (ALLOWED_HOSTS) - ein
        # fremder Hostname koennte per DNS-Rebinding auf den Helfer umgebogen werden.
        if BIND_ADDRESS != "127.0.0.1":
            host = self.headers.get("Host") or ""
            name = host.rsplit(":", 1)[0].lower()
            if origin.lower() == "http://" + host.lower() and (RE_IP.match(name) or name in ALLOWED_HOSTS):
                return True
        return False

    def _install_origin_ok(self):
        """Installation nur von diesem Rechner und nur fuer die Seite, die
        der Helfer selbst ausliefert - nicht githack (dort liegen auch fremde
        Repos), nicht im Netz."""
        origin = self.headers.get("Origin")
        return (INSTALL_ALLOWED and self.client_address[0] in ("127.0.0.1", "::1") and
                origin in (None, "http://127.0.0.1:%d" % PORT, "http://localhost:%d" % PORT))

    def _reject(self):
        body = b'{"ok": false, "error": "origin not allowed"}'
        self.send_response(403)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        sys.stderr.write("Abgelehnt: Anfrage von %s\n" % self.headers.get("Origin"))

    def _cors(self):
        origin = self.headers.get("Origin")
        if origin not in ALLOWED_ORIGINS:
            return
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        # Chromes "Private Network Access": erlaubt einer von aussen (auch
        # https, z.B. githack) geladenen Seite, dieses 127.0.0.1
        # anzusprechen - ohne diesen Header blockt neueres Chrome sonst
        # den Preflight-Request.
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        if not self._origin_ok():
            self._reject()
            return
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _err(self, err):
        out = {"ok": False, "error": str(err)}
        if isinstance(err, AuthRequired):
            out.update(auth_required=True, ip=err.ip, wrong_password=err.wrong)
        self._json(200, out)

    def _handle_auth(self):
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(415, {"ok": False, "error": "Content-Type application/json erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            ip = (data.get("ip") or "").strip()
            if not RE_IP.match(ip):
                raise RpcError("ungueltige oder fehlende IP")
            password = data.get("password") or ""
            set_shelly_password(ip, password)
            if password:
                try:
                    rpc(ip, "Script.List")        # Passwort sofort pruefen
                except AuthRequired:
                    set_shelly_password(ip, "")
                    raise AuthRequired(ip, wrong=True)
                print("Passwort fuer %s gesetzt (nur im Arbeitsspeicher)" % ip)
            self._json(200, {"ok": True})
        except RpcError as err:
            self._err(err)
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})

    def _json(self, status, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # Browser hat nicht mehr gewartet (z. B. Zeitlimit von
            # /api/health) - harmlos, kein Traceback in der Konsole.
            pass

    def do_GET(self):
        if not self._origin_ok():
            self._reject()
            return
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path == "/api/health":
            self._json(200, {"ok": True, "helper": "zendure-local-helper", "version": APP_VERSION,
                             "features": HELPER_FEATURES})
        elif parsed.path == "/api/logcapture":
            params = urllib.parse.parse_qs(parsed.query)
            try:
                st = log_job_status((params.get("job") or [""])[0])
                if st["state"] == "error":
                    self._json(200, dict(st, ok=False))
                else:
                    self._json(200, dict({"ok": True}, **st))
            except RpcError as err:
                self._err(err)
        elif parsed.path == "/api/kvs_reset":
            params = urllib.parse.parse_qs(parsed.query)
            try:
                st = kvs_job_status((params.get("job") or [""])[0])
                self._json(200, dict(st, ok=st["state"] != "error"))
            except RpcError as err:
                self._err(err)
        elif parsed.path == "/api/upload_status":
            params = urllib.parse.parse_qs(parsed.query)
            st = upload_progress((params.get("id") or [""])[0])
            self._json(200, dict({"ok": True}, **st) if st else {"ok": True, "phase": None})
        elif parsed.path == "/api/inspect":
            self._handle_ip_call(parsed.query, lambda ip, q: {"scripts": inspect_scripts(ip)})
        elif parsed.path == "/api/config":
            self._handle_ip_call(parsed.query, lambda ip, q: read_config(ip, (q.get("key") or [""])[0]))
        elif parsed.path == "/api/script":
            self._handle_ip_call(parsed.query, lambda ip, q: script_state(ip, (q.get("key") or [""])[0]))
        elif parsed.path == "/api/scan":
            params = urllib.parse.parse_qs(parsed.query)
            addrs = [x for x in (params.get("addr") or [""])[0].split(",") if x][:40]
            try:
                self._json(200, dict({"ok": True}, **scan_devices(addrs)))
            except RpcError as err:
                self._err(err)
            except Exception as err:
                self._json(500, {"ok": False, "error": str(err)})
        elif parsed.path == "/api/memcheck":
            self._handle_memcheck(parsed.query)
        elif parsed.path in ("/api/install/check", "/api/install/status"):
            self._handle_install_get(parsed)
        elif parsed.path == "/api/settings":
            settings, path = load_settings()
            self._json(200, dict({"ok": True, "path": path}, **settings))
        elif parsed.path in ("/", "/index.html"):
            self._serve_html()
        else:
            self._json(404, {"ok": False, "error": "not found"})

    def _handle_install_get(self, parsed):
        if not self._install_origin_ok():
            self._reject()
            return
        params = urllib.parse.parse_qs(parsed.query)
        try:
            if parsed.path == "/api/install/check":
                self._json(200, dict({"ok": True}, **install_check((params.get("path") or [""])[0],
                                                                   (params.get("only") or [""])[0] == "target")))
                return
            st = install_job_status((params.get("job") or [""])[0])
            self._json(200, dict(st, ok=st["state"] != "error"))
        except RpcError as err:
            self._err(err)
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})

    def _handle_install(self):
        if not self._install_origin_ok():
            self._reject()
            return
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(415, {"ok": False, "error": "Content-Type application/json erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            target = data.get("path")
            parts = data.get("parts")
            if not isinstance(parts, list) or not all(isinstance(x, str) for x in parts):
                raise RpcError("parts (Liste) fehlt")
            info = inspect_target(target)
            if info["state"] not in ("new", "empty", "ours"):
                raise RpcError("Zielordner nicht moeglich: %s" % info.get("reason", info["state"]))
            print("Installation: %s nach %s" % (", ".join(parts), info["path"]))
            self._json(200, {"ok": True, "job": start_install_job(info["path"], parts)})
        except RpcError as err:
            self._err(err)
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})

    def _handle_ip_call(self, query, func):
        params = urllib.parse.parse_qs(query)
        ip = (params.get("ip") or [""])[0].strip()
        try:
            if not RE_IP.match(ip):
                raise RpcError("ungueltige oder fehlende IP")
            self._json(200, dict({"ok": True}, **func(ip, params)))
        except RpcError as err:
            self._err(err)
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})

    def _handle_memcheck(self, query):
        params = urllib.parse.parse_qs(query)
        ip = (params.get("ip") or [""])[0].strip()
        try:
            if not ip:
                raise RpcError("ip fehlt")
            result = check_memory(ip)
            self._json(200, dict({"ok": True}, **result))
        except RpcError as err:
            self._err(err)
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})

    def _serve_html(self):
        try:
            with open(resource_path(HTML_FILENAME), "rb") as fh:
                body = fh.read()
        except OSError as err:
            self._json(
                500,
                {"ok": False, "error": "Configurator-HTML nicht gefunden (%s): %s" % (HTML_FILENAME, err)},
            )
            return
        # Markierung "vom Helfer ausgeliefert": der Configurator spricht den
        # Helfer dann relativ an statt ueber http://127.0.0.1:8787 - noetig
        # hinter dem HA-Ingress (Pfad-Praefix) und von anderen Rechnern aus.
        # "ha-app": Updates des Configurators kommen ueber Home Assistant.
        mode = b"ha-app" if HA_APP else b"same-origin"
        body = body.replace(b"<head>", b'<head><meta name="zendure-helper" content="' + mode + b'">', 1)
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self._origin_ok():
            self._reject()
            return
        if self.path == "/api/logcapture":
            self._handle_logcapture()
            return
        if self.path == "/api/auth":
            self._handle_auth()
            return
        if self.path == "/api/script":
            self._handle_script_switch()
            return
        if self.path == "/api/install":
            self._handle_install()
            return
        if self.path == "/api/kvs_reset":
            self._handle_kvs_reset()
            return
        if self.path != "/api/upload":
            self._json(404, {"ok": False, "error": "not found"})
            return
        # Nur JSON: verhindert, dass eine Seite den Upload als "einfache"
        # Anfrage (text/plain, ohne Preflight) ausloest.
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(415, {"ok": False, "error": "Content-Type application/json erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            ip = (data.get("ip") or "").strip()
            name = (data.get("name") or "script").strip()
            code = data.get("code") or ""
            key = data.get("key")
            force = bool(data.get("force"))
            confirm_ids = data.get("confirm_ids") or []
            delete_others = data.get("delete_others", True) is not False
            pid = str(data.get("progress_id") or "")[:40]
            _progress_tls.pid = pid or None
            if not ip or not code:
                raise RpcError("ip und code sind Pflichtfelder")
            print("Upload: %d Zeichen -> %s (Name: %s%s)"
                  % (len(code), ip, name,
                     "" if not force else (", andere Scripte loeschen" if delete_others
                                           else ", andere Scripte behalten")))
            result = upload_script(ip, name, code, key=key, force=force,
                                   confirm_ids=confirm_ids, delete_others=delete_others)
            _progress("confirm" if result.get("needs_confirm") else "done")
            if result.get("needs_confirm"):
                print("  -> Bestaetigung noetig (%s), nichts veraendert" % result["reason"])
                self._json(200, dict({"ok": False}, **result))
            else:
                print("  -> %s, Script-ID %s, laeuft: %s"
                      % (result["action"], result["id"], result["running"]))
                stype, _, _ = detect_type(code)
                role = TYPE_TO_ROLE.get(stype) or KEY_TO_ROLE.get(key)
                if role:
                    saved = save_settings({role: ip})
                    if saved:
                        print("  -> IP gemerkt in %s" % saved)
                self._json(200, dict({"ok": True}, **result))
        except UploadIncomplete as err:
            _progress("error")
            self._json(200, {"ok": False, "error_code": "incomplete", "error": str(err)})
        except RpcError as err:
            # Kein Serverfehler, sondern ein erwartbarer Fall (falsche IP,
            # Shelly nicht erreichbar etc.) - der Browser zeigt err als
            # normale Fehlermeldung an, kein HTTP-500 noetig.
            _progress("error")
            self._err(err)
        except Exception as err:
            _progress("error")
            self._json(500, {"ok": False, "error": str(err)})
        finally:
            # Der Thread kann fuer die naechste Anfrage wiederverwendet werden
            _progress_tls.pid = None


    def _handle_script_switch(self):
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(415, {"ok": False, "error": "Content-Type application/json erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            ip = (data.get("ip") or "").strip()
            key = data.get("key") or ""
            run = data.get("run")
            if not RE_IP.match(ip):
                raise RpcError("ungueltige oder fehlende IP")
            if not isinstance(run, bool):
                raise RpcError("run (true/false) fehlt")
            print("Script %s auf %s: %s" % (key, ip, "EIN" if run else "AUS"))
            result = script_switch(ip, key, run)
            print("  -> laeuft: %s, Autostart: %s" % (result["running"], result["enable"]))
            self._json(200, dict({"ok": True}, **result))
        except RpcError as err:
            self._err(err)
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})

    def _handle_kvs_reset(self):
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(415, {"ok": False, "error": "Content-Type application/json erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            ctrl_ip = (data.get("ctrl_ip") or "").strip()
            dash_ip = (data.get("dash_ip") or "").strip()
            if not RE_IP.match(ctrl_ip):
                raise RpcError("ungueltige oder fehlende IP des Controller-Shellys")
            if dash_ip and not RE_IP.match(dash_ip):
                raise RpcError("ungueltige IP des Dashboard-Shellys")
            if dash_ip == ctrl_ip:
                raise RpcError("Controller- und Dashboard-Shelly haben dieselbe IP")
            # Erreichbarkeit/Passwort vorab, damit der Browser nach dem
            # Passwort fragen kann - im Hintergrund-Job ginge das nicht mehr.
            rpc(ctrl_ip, "Script.List")
            if dash_ip:
                rpc(dash_ip, "Script.List")
            print("Einstellungen zuruecksetzen: Controller %s, Dashboard %s" % (ctrl_ip, dash_ip or "-"))
            self._json(200, {"ok": True, "job": start_kvs_job(ctrl_ip, dash_ip)})
        except RpcError as err:
            self._err(err)
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})

    def _handle_logcapture(self):
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json(415, {"ok": False, "error": "Content-Type application/json erwartet"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            ip = (data.get("ip") or "").strip()
            if not RE_IP.match(ip):
                raise RpcError("ungueltige oder fehlende IP")
            sid = data.get("id")
            if not isinstance(sid, int):
                raise RpcError("Script-ID fehlt")
            seconds = data.get("seconds") or LOG_DEFAULT_SECONDS
            only_script = data.get("only_script", True) is not False   # Standard: gefiltert
            print("Log-Aufzeichnung: %s Script %s, %s s%s"
                  % (ip, sid, seconds, ", nur Script-Ausgaben" if only_script else ", ungefiltert"))
            rpc(ip, "Script.List")   # Erreichbarkeit/Passwort vorab pruefen
            self._json(200, {"ok": True, "job": start_log_job(ip, sid, seconds, only_script)})
        except RpcError as err:
            self._err(err)
        except (OSError, ValueError) as err:
            self._json(200, {"ok": False, "error": "Log-Aufzeichnung fehlgeschlagen: %s" % err})
        except Exception as err:
            self._json(500, {"ok": False, "error": str(err)})


APP_VERSION = app_version()


class HelperServer(http.server.ThreadingHTTPServer):
    """Port exklusiv belegen (ab 3.4.5). Unter Windows erlaubt SO_REUSEADDR
    (Standard von HTTPServer) einem zweiten Helfer, sich ohne Fehler auf
    denselben Port zu setzen - dann antwortet zufaellig der eine oder der
    andere. Linux/Mac: SO_REUSEADDR bleibt (Neustart trotz TIME_WAIT), ein
    zweites Lauschen scheitert dort ohnehin."""
    if sys.platform.startswith("win"):
        allow_reuse_address = False

        def server_bind(self):
            excl = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
            if excl is not None:
                self.socket.setsockopt(socket.SOL_SOCKET, excl, 1)
            super().server_bind()


def _running_helper():
    """Version des Helfers, der schon auf PORT antwortet, sonst None."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:%s/api/health" % PORT, timeout=2) as resp:
            d = json.loads(resp.read().decode("utf-8"))
        if d.get("helper") == "zendure-local-helper":
            return d.get("version") or "?"
    except (OSError, ValueError):
        pass
    return None


def _port_busy(err):
    """Klare Meldung statt OSError, wenn der Port belegt ist. Laeuft dort schon
    ein Helfer, wird (wie beim Start) dessen Seite geoeffnet."""
    other = _running_helper()
    if other:
        print("Auf Port %s laeuft schon ein Helfer (Version %s). Dieser hier startet nicht."
              % (PORT, other), file=sys.stderr)
        print("Soll dieser hier laufen: den anderen beenden (Fenster schliessen oder Strg+C) "
              "und neu starten.", file=sys.stderr)
        if OPEN_BROWSER:
            try:
                webbrowser.open("http://127.0.0.1:%s/" % PORT)
            except Exception:
                pass
    else:
        print("Fehler: Port %s belegt bzw. nicht nutzbar (%s) - anderes Programm beenden oder "
              "ZENDURE_HELPER_PORT setzen." % (PORT, err), file=sys.stderr)
    if getattr(sys, "frozen", False) and OPEN_BROWSER:
        time.sleep(15)                   # EXE per Doppelklick: Meldung lesbar lassen
    return 1


def main():
    try:
        httpd = HelperServer((BIND_ADDRESS, PORT), Handler)
    except OSError as err:
        return _port_busy(err)

    url = "http://%s:%s/" % (BIND_ADDRESS, PORT)
    print("Zendure Multi-Configurator %s - lokaler Helfer laeuft auf %s" % (APP_VERSION, url))
    if TRUSTED_PEERS:
        print("Ohne Origin-Pruefung zugelassen: %s" % ", ".join(sorted(TRUSTED_PEERS)))
    if ALLOWED_HOSTS and BIND_ADDRESS != "127.0.0.1":
        print("Aufruf ausser ueber IP auch unter: %s" % ", ".join(sorted(ALLOWED_HOSTS)))
    if not OPEN_BROWSER:
        sys.stdout.flush()
    else:
        print("Oeffne den Configurator automatisch im Browser...")
        try:
            webbrowser.open(url)
        except Exception as err:
            print("Konnte den Browser nicht automatisch oeffnen (%s) - Adresse manuell aufrufen: %s"
                  % (err, url))
        print("Dieses Fenster offen lassen, solange hochgeladen wird.")
        print("Nach Konfiguration bzw. Update bitte dieses Fenster schliessen (Strg+C).")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())