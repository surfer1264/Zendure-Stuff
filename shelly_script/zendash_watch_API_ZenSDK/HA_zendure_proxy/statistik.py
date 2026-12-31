# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
Berichtsstatistik im Dashboard-Proxy (ab 8.10.0)
================================================
Schreibt das Log des Controller-Shellys mit und wertet es einmal am Tag aus.
Ersetzt fuer den Normalfall Log-Grabber (Script_poller/shelly_log_grabber.py)
und den Aufruf von stat/auswertung/analyse.py von Hand.

- Schalter auf der Seite /statistik, standardmaessig aus. Aus = keine
  Verbindung zum Controller, keine Dateien.
- Mitschreiben: WebSocket ws://<Controller>/debug/log, nur Ausgaben von
  Scripten (fd ab 100). Die Adresse des Controllers kommt aus der zendash-API
  (config_api, Feld kvsHost, zendash ab 4.7.1). Zeilen wie beim Log-Grabber:
  "[JJJJ-MM-TT hh:mm:ss] [Script N] Text", eine Datei je Tag
  (shelly_debug_JJMMTT.log.gz). Gesammelt alle 10 Minuten und gleich gepackt
  angehaengt (je Block ein gzip-Stueck, etwa 2 KB): rund 150 kleine
  Schreibvorgaenge und 0,3 MB am Tag statt 7,5 MB ungepackt (SD-Karten schonen).
  Seriennummern und Geheimnisse werden vor dem Schreiben ersetzt.
- Ablage: <Datenordner>/statistik/ (Arbeitsordner der Auswertung),
  Logs in logs/. Logs aelter als TAGE werden geloescht, ihre Tagesergebnisse
  bleiben in archiv/ und damit dauerhaft in CSV-Dateien und Bericht (ab 9.3.0).
- Vor jeder Auswertung merkt sich der Proxy die Summe maxOutput der Geraete
  aus config_api (geraete_konfig.json, ab 9.3.0): Grenze der Regelguete.
- Auswertung: taeglich um AUSWERTEN_UM als eigener Prozess
  (analyse.py --daten <Ordner>), mit niedriger Prioritaet. Dazu auf Knopfdruck.
  Der Bericht erscheint wie bisher unter /bericht_zendure.
  analyse.py liegt neben dem Proxy in auswertung/ (EXE, Home Assistant) oder
  im Repo bzw. in der Installation unter stat/auswertung. In der EXE startet
  der Proxy sich selbst: zendure_proxy --statistik-auswertung <Ordner>.
- Nur Standardbibliothek. Am Controller muss "WebSocket debug" an sein
  (Shelly: Settings -> Debug); die Seite kann es auf Knopfdruck einschalten.
"""

import base64
import datetime
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import zlib

# Module der Auswertung (analyse.py, bericht.py), damit PyInstaller sie in die
# EXE packt; dort laeuft die Auswertung ohne eigenes Python.
import csv, glob, gzip, hashlib, html, math, shutil, unicodedata  # noqa: F401,E401

VERSION = "9.4.0"

DATEI = "zendure_statistik_config.json"
ORDNER = "statistik"
LOG_MUSTER = "shelly_debug_%y%m%d.log.gz"
RE_LOGNAME = re.compile(r"^shelly_debug_(\d{6})\.log(?:\.gz)?$")
TAGE = 60                      # Logs so lange aufbewahren (Tagesergebnisse bleiben)
KONFIG_DATEI = "geraete_konfig.json"   # Summe maxOutput mit Datum, liest analyse.py
AUSWERTEN_UM = (0, 20)         # taegliche Auswertung (Ortszeit)
SCHREIB_TAKT_S = 600           # gesammelt alle 10 Minuten schreiben, gleich gepackt
FD_SCRIPT = 100                # fd ab hier = Ausgabe eines Scripts (Shelly-Firmware)
STILLE_S = 600                 # so lange ohne Zeile: neu verbinden
WARTE_S = (5, 15, 30, 60, 120, 300)   # Wartezeit nach Fehlern, steigend
HOST_TTL_S = 600               # Controller-Adresse so lange merken
AUSWERTUNG_MAX_S = 1800
LOG_DL_TAGE = 7                # ab 9.0.2: so viele Tage hoechstens in einem Log-Download
AUSGABE_ZEILEN = 25            # letzte Zeilen der Auswertung fuer die Seite
LOG = True                     # vom Proxy gesetzt (aus bei -q / -s)

_lock = threading.Lock()
_cfg = {"aktiv": False}
_dir = None
_shelly_get = None
_say = print
_wake = threading.Event()      # weckt den Mitschreiber (Schalter, Beenden)
_threads = {}
_puffer = []                   # (Dateiname, Zeile), wird jede Minute geschrieben
_st = {"host": None, "host_zeit": 0.0, "host_fehler": None,
       "verbunden": False, "seit": None, "fehler": None, "fehler_art": None,
       "zeilen_heute": 0, "tag": None, "letzte_zeile": None,
       "lauf": False, "lauf_start": None, "letzte": None}


# ---------------------------------------------------------------- Pfade
def ordner():
    return os.path.normpath(os.path.join(_dir or ".", ORDNER))   # ohne ".\" in der Anzeige


def log_ordner():
    return os.path.join(ordner(), "logs")


def bericht_pfad():
    return os.path.join(ordner(), "bericht.html")


def _cfg_pfad():
    return os.path.join(_dir or ".", DATEI)


def _laden():
    try:
        with open(_cfg_pfad(), encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            _cfg["aktiv"] = d.get("aktiv") is True
            if isinstance(d.get("letzte"), dict):
                _st["letzte"] = d["letzte"]
    except (OSError, ValueError):
        pass


def _speichern():
    tmp = _cfg_pfad() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"aktiv": _cfg["aktiv"], "letzte": _st["letzte"]}, f)
    os.replace(tmp, _cfg_pfad())


def _log(msg):
    if LOG:
        _say("[statistik] " + msg)


# ---------------------------------------------------------------- Maskierung
# Wie im Helfer und im Log-Grabber: Logs werden gern geteilt. Geheimnisse und
# Seriennummern kommen gar nicht erst in die Datei. IP-Adressen bleiben.
_Q = r'\\*"'
_GEHEIM = r'(?:api_?key|apikey|token|access_token|auth|authorization|password|passwd|pwd|pass|secret|phone|chat_?id)'
_MASKEN = [
    (re.compile(r'(/api/webhook/)[^\s"\\/?&]+'), r'\1***'),
    (re.compile(r'(ntfy\.sh/)[^\s"\\/?&]+'), r'\1***'),
    (re.compile(r'(/bot)\d+:[A-Za-z0-9_-]+'), r'\1***'),
    (re.compile(r'(\w+://)[^/\s:@"\\]+:[^/\s@"\\]+@'), r'\1***:***@'),
    (re.compile(r'(\b' + _GEHEIM + r'=)[^&\s"\\]+', re.IGNORECASE), r'\1***'),
    (re.compile(r'(' + _Q + _GEHEIM + _Q + r'\s*:\s*' + _Q + r')[^"\\]+', re.IGNORECASE), r'\1***'),
    (re.compile(r'(' + _Q + r'(?:sn|serial|serialNumber|deviceSn)' + _Q + r'\s*:\s*' + _Q + r')[A-Za-z0-9]+',
                re.IGNORECASE), r'\1***'),
    # Zendure-Seriennummer frei im Text (wie im Log-Grabber)
    (re.compile(r"\b(?=[A-Z0-9]*\d[A-Z0-9]*\d)[A-Z]{2}[A-Z0-9]{8,22}\b"), "SN-***"),
    (re.compile(r"(?<![\w.])\+\d[\d ()/-]{6,}\d"), "+***"),
]


def maskieren(text):
    for rx, ersatz in _MASKEN:
        text = rx.sub(ersatz, text)
    return text


# ---------------------------------------------------------------- WebSocket
class WsFehler(Exception):
    def __init__(self, text, art="verbindung"):
        Exception.__init__(self, text)
        self.art = art


class _Ws:
    """Minimaler WebSocket-Client (RFC 6455), nur Lesen von Textframes.
    Wie WsLogStream im Helfer, ohne Passwort-Unterstuetzung."""

    def __init__(self, host, timeout=8):
        self.buf, self.frag = b"", b""
        h, _, port = host.partition(":")
        self.sock = socket.create_connection((h, int(port) if port.isdigit() else 80), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        self.sock.sendall(("GET /debug/log HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\n"
                           "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
                           "Sec-WebSocket-Version: 13\r\n\r\n" % (host, key)).encode("ascii"))
        head = b""
        while b"\r\n\r\n" not in head and len(head) < 16384:
            chunk = self.sock.recv(1024)
            if not chunk:
                break
            head += chunk
        status = head.split(b"\r\n", 1)[0].decode("latin-1", "replace")
        if " 101" not in status:
            self.close()
            if " 401" in status:
                raise WsFehler("Controller-Shelly verlangt ein Passwort", "passwort")
            raise WsFehler("Log-Stream nicht verfuegbar (%s)" % (status or "keine Antwort"), "debug_aus")
        self.buf = head.split(b"\r\n\r\n", 1)[1]

    def _need(self, n, deadline):
        while len(self.buf) < n:
            left = deadline - time.time()
            if left <= 0:
                return False
            self.sock.settimeout(min(left, 1.0))
            try:
                chunk = self.sock.recv(65536)
            except socket.timeout:
                continue
            if not chunk:
                raise WsFehler("Verbindung vom Controller beendet")
            self.buf += chunk
        return True

    def _send(self, opcode, payload=b""):
        mask = os.urandom(4)
        body = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        try:
            self.sock.sendall(bytes([0x80 | opcode, 0x80 | len(payload)]) + mask + body)
        except OSError:
            pass

    def lesen(self, deadline):
        """Naechste Textnachricht oder None, wenn die Zeit abgelaufen ist."""
        while True:
            if not self._need(2, deadline):
                return None
            b0, b1 = self.buf[0], self.buf[1]
            laenge, hdr = b1 & 0x7F, 2
            if laenge == 126:
                if not self._need(4, deadline):
                    return None
                laenge, hdr = int.from_bytes(self.buf[2:4], "big"), 4
            elif laenge == 127:
                if not self._need(10, deadline):
                    return None
                laenge, hdr = int.from_bytes(self.buf[2:10], "big"), 10
            maskiert = bool(b1 & 0x80)
            gesamt = hdr + (4 if maskiert else 0) + laenge
            if not self._need(gesamt, deadline):
                return None
            frame, self.buf = self.buf[:gesamt], self.buf[gesamt:]
            payload = frame[hdr + (4 if maskiert else 0):]
            if maskiert:
                m = frame[hdr:hdr + 4]
                payload = bytes(b ^ m[i % 4] for i, b in enumerate(payload))
            opcode, fin = b0 & 0x0F, bool(b0 & 0x80)
            if opcode == 0x9:
                self._send(0xA, payload[:125])
                continue
            if opcode == 0x8:
                raise WsFehler("Verbindung vom Controller beendet")
            if opcode in (0x1, 0x0):
                self.frag += payload
                if fin:
                    text, self.frag = self.frag.decode("utf-8", "replace"), b""
                    return text

    def close(self):
        try:
            self._send(0x8)
            self.sock.close()
        except (OSError, AttributeError):
            pass


def zeilen_aus(nachricht):
    """Shelly-Lognachricht -> [(Script-ID, Text)]; nur Ausgaben von Scripten."""
    try:
        d = json.loads(nachricht)
    except ValueError:
        return []
    if not isinstance(d, dict):
        return []
    fd = d.get("fd")
    if not isinstance(fd, int) or fd < FD_SCRIPT:
        return []
    text = d.get("data")
    if not isinstance(text, str):
        return []
    return [(fd - FD_SCRIPT, z) for z in text.rstrip("\r\n").split("\n") if z.strip()]


# ---------------------------------------------------------------- Mitschreiben
def _controller():
    """Adresse des Controller-Shellys aus der zendash-API (kvsHost), gemerkt."""
    with _lock:
        if _st["host"] and time.time() - _st["host_zeit"] < HOST_TTL_S:
            return _st["host"]
    try:
        cfg = json.loads(_shelly_get("config_api").decode("utf-8"))
        host = cfg.get("kvsHost") if isinstance(cfg, dict) else None
        fehler = None if host else "zendash meldet keinen Controller-Shelly (kvsHost, zendash ab 4.7.1)"
    except Exception as e:
        host, fehler = None, "zendash nicht erreichbar: %s" % str(e)[:100]
    if host and not re.match(r"^[\w.-]+(:\d{1,5})?$", str(host)):
        host, fehler = None, "Controller-Adresse ungueltig"
    with _lock:
        _st.update(host=host, host_zeit=time.time() if host else 0.0, host_fehler=fehler)
    return host


def _merken(sid, text):
    jetzt = datetime.datetime.now()
    zeile = "[%s] [Script %d] %s" % (jetzt.strftime("%Y-%m-%d %H:%M:%S"), sid, maskieren(text))
    tag = jetzt.strftime("%Y-%m-%d")
    with _lock:
        _puffer.append((jetzt.strftime(LOG_MUSTER), zeile))
        if _st["tag"] != tag:
            _st.update(tag=tag, zeilen_heute=0)
        _st["zeilen_heute"] += 1
        _st["letzte_zeile"] = time.time()


def schreiben():
    """Gesammelte Zeilen als gzip-Stueck an die Tagesdatei anhaengen. Mehrere
    Stuecke hintereinander sind eine gueltige .gz-Datei (analyse.py liest sie,
    ein beim Stromausfall abgebrochenes letztes Stueck ueberspringt sie)."""
    with _lock:
        teile, _puffer[:] = list(_puffer), []
    if not teile:
        return
    nach = {}
    for name, zeile in teile:
        nach.setdefault(name, []).append(zeile)
    try:
        os.makedirs(log_ordner(), exist_ok=True)
        for name, zeilen in nach.items():
            pfad = os.path.join(log_ordner(), name)
            daten = ("\n".join(zeilen) + "\n").encode("utf-8")
            alt = pfad[:-3]                      # ungepacktes Log desselben Tages (Vorversion) einbeziehen
            if os.path.isfile(alt):
                with open(alt, "rb") as f:
                    daten = f.read() + daten
            with open(pfad, "ab") as f:
                f.write(gzip.compress(daten, compresslevel=9, mtime=0))
                f.flush()
                os.fsync(f.fileno())
            if os.path.isfile(alt):
                os.remove(alt)
    except OSError as e:
        with _lock:
            _st["fehler"] = "Log nicht schreibbar: %s" % e


def _mitschreiben():
    fehlversuche = 0
    naechstes_schreiben = time.time() + SCHREIB_TAKT_S
    while True:
        if not _cfg["aktiv"]:
            schreiben()
            _wake.wait()
            _wake.clear()
            continue
        host = _controller()
        ws = None
        try:
            if not host:
                raise WsFehler(_st["host_fehler"] or "Controller unbekannt", "host")
            ws = _Ws(host)
            with _lock:
                _st.update(verbunden=True, seit=time.time(), fehler=None, fehler_art=None)
            _log("verbunden mit ws://%s/debug/log" % host)
            fehlversuche = 0
            zuletzt = time.time()
            while _cfg["aktiv"] and not _wake.is_set():
                msg = ws.lesen(time.time() + 5)
                if msg is not None:
                    for sid, text in zeilen_aus(msg):
                        _merken(sid, text)
                    zuletzt = time.time()
                elif time.time() - zuletzt > STILLE_S:
                    raise WsFehler("seit %d min keine Zeile vom Controller" % (STILLE_S // 60), "still")
                if time.time() >= naechstes_schreiben:
                    schreiben()
                    naechstes_schreiben = time.time() + SCHREIB_TAKT_S
            _wake.clear()
        except (WsFehler, OSError) as e:
            art = getattr(e, "art", "verbindung")
            with _lock:
                war = _st["verbunden"]
                _st.update(verbunden=False, fehler=str(e)[:160], fehler_art=art)
                if art != "host":
                    _st["host_zeit"] = 0.0          # Adresse beim naechsten Versuch neu holen
            if war or fehlversuche == 0:
                _log("Verbindung: %s" % e)
            warte = WARTE_S[min(fehlversuche, len(WARTE_S) - 1)]
            fehlversuche += 1
            schreiben()
            if _wake.wait(warte):
                _wake.clear()
        finally:
            if ws is not None:
                ws.close()
            with _lock:
                _st["verbunden"] = False


# ---------------------------------------------------------------- Aufraeumen und Auswertung
def konfig_merken():
    """Summe maxOutput aller Geraete aus config_api mit Datum merken, neuer
    Eintrag nur bei einer Aenderung. Aeltere Tage behalten so ihre Grenze.
    Ohne Antwort oder mit unvollstaendiger Liste bleibt alles, wie es ist."""
    try:
        cfg = json.loads(_shelly_get("config_api").decode("utf-8"))
        werte = [d.get("maxOutput") for d in cfg["devices"]]
        if not werte or not all(isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0 for w in werte):
            return False
        summe = int(sum(werte))
    except Exception:
        return False
    pfad = os.path.join(ordner(), KONFIG_DATEI)
    try:
        with open(pfad, encoding="utf-8") as f:
            liste = [x for x in json.load(f) if isinstance(x, dict) and "ab" in x and "max_w" in x]
    except (OSError, ValueError, TypeError):
        liste = []
    if liste and liste[-1]["max_w"] == summe:
        return True
    heute = datetime.date.today().isoformat()
    liste = [x for x in liste if x["ab"] != heute] + [{"ab": heute, "max_w": summe}]
    try:
        with open(pfad + ".tmp", "w", encoding="utf-8") as f:
            json.dump(liste, f)
        os.replace(pfad + ".tmp", pfad)
    except OSError:
        return False
    return True


def aufraeumen(heute=None):
    """Logs aelter als TAGE loeschen. Das Tagesergebnis zieht vorher aus cache/
    nach archiv/ um (ab 9.3.0). Ohne Tagesergebnis bleibt das Log liegen."""
    grenze = (heute or datetime.date.today()) - datetime.timedelta(days=TAGE)
    archiv = os.path.join(ordner(), "archiv")
    weg = 0
    try:
        namen = os.listdir(log_ordner())
    except OSError:
        return 0
    for n in sorted(namen):
        m = RE_LOGNAME.match(n)
        if not m:
            continue
        try:
            tag = datetime.datetime.strptime(m.group(1), "%y%m%d").date()
        except ValueError:
            continue
        if tag >= grenze:
            continue
        erg = (n[:-3] if n.endswith(".gz") else n) + ".json"      # Name wie in analyse.py (cache_pfad)
        quelle, ziel = os.path.join(ordner(), "cache", erg), os.path.join(archiv, erg)
        try:
            if os.path.isfile(quelle):
                os.makedirs(archiv, exist_ok=True)
                os.replace(quelle, ziel)
            if os.path.isfile(ziel):
                os.remove(os.path.join(log_ordner(), n))
                weg += 1
        except OSError:
            pass
    return weg


def analyse_pfad():
    """analyse.py: mitgeliefert neben dem Proxy (auswertung/) oder im Repo (stat/auswertung)."""
    hier = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(hier, "auswertung", "analyse.py"),
              os.path.join(os.path.dirname(hier), "stat", "auswertung", "analyse.py")):
        if os.path.isfile(p):
            return p
    return None


def _befehl():
    p = analyse_pfad()
    if p is None:
        return None
    if getattr(sys, "frozen", False):    # EXE: kein Python daneben, sie startet sich selbst
        return [sys.executable, "--statistik-auswertung", ordner()]
    return [sys.executable, "-X", "utf8", p, "--daten", ordner()]


def auswertung_hier(daten):
    """zendure_proxy --statistik-auswertung <Ordner>: Auswertung in diesem
    Prozess (fuer die EXE). Rueckgabe: Exit-Code."""
    p = analyse_pfad()
    if p is None:
        print("Auswertung nicht gefunden (analyse.py fehlt neben dem Proxy)")
        return 2
    sys.path.insert(0, os.path.dirname(p))
    sys.argv = [p, "--daten", daten]
    try:
        import analyse                   # liest dabei Einstellungen und --daten
        analyse.main()
    except SystemExit as e:
        if e.code in (None, 0):
            return 0
        if not isinstance(e.code, int):
            print(e.code)
        return e.code if isinstance(e.code, int) else 1
    return 0


def auswerten(anlass="Zeitplan"):
    """Auswertung als eigener Prozess. Kehrt erst am Ende zurueck."""
    with _lock:
        if _st["lauf"]:
            return False
        _st.update(lauf=True, lauf_start=time.time())
    start = time.time()
    geloescht = 0
    try:
        os.makedirs(ordner(), exist_ok=True)
        schreiben()
        konfig_merken()
        befehl = _befehl()
        if befehl is None:
            ok, ausgabe = False, ["Auswertung nicht gefunden (analyse.py fehlt neben dem Proxy)"]
        else:
            kw = {}
            if os.name == "nt":
                kw["creationflags"] = 0x08000000 | 0x00004000     # kein Fenster, niedrige Prioritaet
            elif hasattr(os, "nice"):
                kw["preexec_fn"] = lambda: os.nice(10)
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            env.pop("ZENDURE_STAT_DIR", None)
            try:
                r = subprocess.run(befehl, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   timeout=AUSWERTUNG_MAX_S, env=env, cwd=ordner(), **kw)
                text = r.stdout.decode("utf-8", "replace")
                ok = r.returncode == 0 and os.path.isfile(bericht_pfad())
            except subprocess.TimeoutExpired:
                ok, text = False, "abgebrochen nach %d min" % (AUSWERTUNG_MAX_S // 60)
            except OSError as e:
                ok, text = False, "nicht gestartet: %s" % e
            if ok:                       # erst nach der Auswertung: jedes Log ist dann ausgewertet
                geloescht = aufraeumen()
            ausgabe = [z for z in text.splitlines() if z.strip()][-AUSGABE_ZEILEN:]
        letzte = {"zeit": time.time(), "dauer_s": round(time.time() - start, 1), "ok": ok,
                  "anlass": anlass, "geloescht": geloescht, "ausgabe": [maskieren(z)[:300] for z in ausgabe]}
        with _lock:
            _st["letzte"] = letzte
        try:
            _speichern()
        except OSError:
            pass
        _say("[statistik] Auswertung %s (%s, %.0f s)%s" % ("fertig" if ok else "FEHLGESCHLAGEN", anlass,
                                                          letzte["dauer_s"], "" if ok else ": " + (ausgabe[-1] if ausgabe else "")))
        return ok
    finally:
        with _lock:
            _st["lauf"] = False


def naechste_auswertung(jetzt=None):
    jetzt = jetzt or datetime.datetime.now()
    t = jetzt.replace(hour=AUSWERTEN_UM[0], minute=AUSWERTEN_UM[1], second=0, microsecond=0)
    return t if t > jetzt else t + datetime.timedelta(days=1)


def _planer():
    while True:
        ziel = naechste_auswertung()
        while datetime.datetime.now() < ziel:
            time.sleep(min(60.0, max(1.0, (ziel - datetime.datetime.now()).total_seconds())))
        if _cfg["aktiv"]:
            auswerten("Zeitplan")


# ---------------------------------------------------------------- Steuerung
def _starten():
    for name, ziel in (("mit", _mitschreiben), ("plan", _planer)):
        if name not in _threads or not _threads[name].is_alive():
            t = threading.Thread(target=ziel, name="statistik-" + name, daemon=True)
            _threads[name] = t
            t.start()


def start(data_dir, shelly_get, say=print):
    """Vom Proxy beim Start aufgerufen."""
    global _dir, _shelly_get, _say
    _dir, _shelly_get, _say = data_dir, shelly_get, say
    _laden()
    _starten()
    if _cfg["aktiv"]:
        _log("an, Ablage %s" % ordner())


def state_aktiv():
    return _cfg["aktiv"]


def beenden():
    """Beim Beenden des Proxys: gesammelte Zeilen sichern."""
    schreiben()


def _logs_stand():
    n, groesse, tage, je = 0, 0, [], {}
    try:
        for e in os.scandir(log_ordner()):
            m = RE_LOGNAME.match(e.name)
            if m:
                n += 1
                b = e.stat().st_size
                groesse += b
                tage.append(m.group(1))
                je[m.group(1)] = je.get(m.group(1), 0) + b
    except OSError:
        pass
    tage.sort()
    fmt = lambda s: "20%s-%s-%s" % (s[:2], s[2:4], s[4:])
    # ab 9.0.2: je Tag Datum und Groesse fuer "Log herunterladen"; heute auch ohne Datei,
    # wenn Zeilen noch im Speicher stehen (geschrieben wird alle 10 Minuten)
    liste = {fmt(k): v for k, v in je.items()}
    heute = datetime.date.today().isoformat()
    with _lock:
        offen = any(name == datetime.date.today().strftime(LOG_MUSTER) for name, _z in _puffer)
    if offen and heute not in liste:
        liste[heute] = 0
    return {"anzahl": n, "bytes": groesse, "von": fmt(tage[0]) if tage else None, "bis": fmt(tage[-1]) if tage else None,
            "liste": sorted([k, v] for k, v in liste.items())}


def _entpacken(daten):
    """Tagesdatei aus vielen gzip-Stuecken lesen. Ein abgebrochenes letztes Stueck
    (Stromausfall beim Schreiben) wird bis zur letzten ganzen Zeile uebernommen."""
    teile = []
    while daten:
        if daten[:2] != b"\x1f\x8b":            # Rest ist kein gzip-Stueck (z. B. Nullen nach Stromausfall)
            break
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            teile.append(d.decompress(daten))
        except zlib.error:
            break
        if not d.eof:                            # abgebrochen
            rest = b"".join(teile[-1:])
            teile[-1:] = [rest[:rest.rfind(b"\n") + 1]] if b"\n" in rest else []
            break
        daten = d.unused_data
    return b"".join(teile)


def log_export(von, bis):
    """ab 9.0.2: Controller-Log der Tage von..bis (ISO-Daten) als eine saubere .log.gz.
    Zeilen, die noch im Speicher stehen, kommen mit, ohne extra auf die Karte zu
    schreiben. Gibt (Dateiname, Bytes) zurueck; ValueError mit Grund bei Fehlern."""
    try:
        a = datetime.date.fromisoformat(str(von))
        b = datetime.date.fromisoformat(str(bis))
    except ValueError:
        raise ValueError("Datum ungueltig")
    if b < a:
        raise ValueError("bis liegt vor von")
    if (b - a).days + 1 > LOG_DL_TAGE:
        raise ValueError("hoechstens %d Tage" % LOG_DL_TAGE)
    with _lock:
        offen = list(_puffer)
    text, gefunden = [], False
    tag = a
    while tag <= b:
        name = tag.strftime(LOG_MUSTER)
        for pfad in (os.path.join(log_ordner(), name[:-3]), os.path.join(log_ordner(), name)):
            try:
                with open(pfad, "rb") as f:
                    roh = f.read()
            except OSError:
                continue
            gefunden = True
            text.append(_entpacken(roh) if pfad.endswith(".gz") else roh)
        z = [zeile for n, zeile in offen if n == name]
        if z:
            gefunden = True
            text.append(("\n".join(z) + "\n").encode("utf-8"))
        tag += datetime.timedelta(days=1)
    if not gefunden:
        raise ValueError("kein Log in diesem Zeitraum")
    teil = a.isoformat() if a == b else "%s_%s" % (a.isoformat(), b.isoformat())
    return "shelly_debug_%s.log.gz" % teil, gzip.compress(b"".join(text), compresslevel=6, mtime=0)


def state():
    with _lock:
        st = {k: _st[k] for k in ("host", "host_fehler", "verbunden", "seit", "fehler", "fehler_art",
                                  "zeilen_heute", "letzte_zeile", "lauf", "lauf_start", "letzte")}
        if _st["tag"] != datetime.date.today().isoformat():
            st["zeilen_heute"] = 0
    st.update(ok=True, aktiv=_cfg["aktiv"], jetzt=time.time(), tage=TAGE,
              um="%02d:%02d" % AUSWERTEN_UM, naechste=naechste_auswertung().timestamp(),
              logs=_logs_stand(), bericht=os.path.isfile(bericht_pfad()),
              auswertung=_befehl() is not None, ordner=ordner())
    return st


def _ws_einschalten():
    host = _controller()
    if not host:
        return {"ok": False, "error": _st["host_fehler"] or "Controller unbekannt"}
    body = json.dumps({"id": 1, "method": "Sys.SetConfig",
                       "params": {"config": {"debug": {"websocket": {"enable": True}}}}}).encode("utf-8")
    req = urllib.request.Request("http://%s/rpc" % host, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            antwort = json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return {"ok": False, "error": "Controller nicht erreichbar: %s" % str(e)[:100]}
    if isinstance(antwort, dict) and antwort.get("error"):
        return {"ok": False, "error": str(antwort["error"])[:160]}
    _log("WebSocket debug am Controller eingeschaltet")
    _wake.set()
    return {"ok": True}


def handle_post(data):
    """POST /statistik: {"aktiv": bool} | {"aktion": "auswerten"} | {"aktion": "ws_ein"}."""
    if not isinstance(data, dict):
        return {"ok": False, "error": "ungueltige Anfrage"}
    aktion = data.get("aktion")
    if aktion == "auswerten":
        if not _cfg["aktiv"]:
            return {"ok": False, "error": "Statistik ist aus"}
        if _st["lauf"]:
            return {"ok": False, "error": "Auswertung laeuft schon"}
        threading.Thread(target=auswerten, args=("von Hand",), daemon=True).start()
        return {"ok": True}
    if aktion == "ws_ein":
        return _ws_einschalten()
    if "aktiv" in data:
        neu = data.get("aktiv") is True
        if neu != _cfg["aktiv"]:
            _cfg["aktiv"] = neu
            try:
                _speichern()
            except OSError as e:
                return {"ok": False, "error": "nicht gespeichert: %s" % e}
            _log("an, Ablage %s" % ordner() if neu else "aus")
            _wake.set()
        return {"ok": True}
    return {"ok": False, "error": "unbekannte Aktion"}


# ---------------------------------------------------------------- Seite
def page_html():
    return _PAGE


_PAGE = r"""<!DOCTYPE html>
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
<title>Zendure Grid · Statistik</title>
<style>
  /* Gestaltung wie Strompreis und Zeitplan (ab 8.10.2) */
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
  .banner{ margin-top:.875rem; padding:.75rem 1rem; border-radius:var(--radius-md); font-size:.84rem; line-height:1.45; background:var(--surface-2); border:1px solid var(--border); }
  .banner.warn{ color:var(--alert-text); }
  dl{ display:grid; grid-template-columns:auto 1fr; gap:.45rem 1rem; margin:0; font-size:.9rem; }
  dt{ color:var(--text-muted); } dd{ margin:0; font-variant-numeric:tabular-nums; min-width:0; overflow-wrap:anywhere; }
  .ok{ color:var(--teal-text); } .warn{ color:var(--amber-text); } .err{ color:var(--alert-text); }
  .sw-btn{ position:relative; width:3.25rem; height:1.875rem; flex-shrink:0; padding:0; cursor:pointer; border-radius:999px; border:1px solid var(--border); background:var(--surface-2); }
  .sw-btn::after{ content:""; position:absolute; top:.1875rem; left:.1875rem; width:1.375rem; height:1.375rem; border-radius:50%; background:var(--text-muted); transition:transform .2s ease; }
  .sw-btn[aria-checked="true"]{ background:var(--teal-deep); border-color:transparent; }
  .sw-btn[aria-checked="true"]::after{ transform:translateX(1.375rem); background:#fff; }
  .btn{ appearance:none; border:0; min-height:var(--tap); padding:0 1.25rem; border-radius:var(--radius-md); font:inherit; font-weight:600; cursor:pointer;
    background:var(--teal-text); color:var(--surface); display:inline-flex; align-items:center; text-decoration:none; }
  .btn:disabled{ opacity:.5; cursor:default; }
  .btn.sec{ background:var(--surface); color:var(--teal-text); border:1px solid var(--border); box-shadow:var(--shadow); }
  .btns{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.875rem; }
  /* ab 9.0.3: gefuellt = Aktion, Leiste = Auswahl. Fuellung teal-text mit surface-Schrift (WCAG AA hell und dunkel:
     Schrift 5,97/8,91:1, Abstand zur Leiste 5,52/7,98:1); weiss auf teal-deep hatte nur 3,12:1 */
  .seg{ display:inline-flex; flex-wrap:wrap; gap:.25rem; padding:.25rem; border-radius:var(--radius-md); background:var(--surface-2); border:1px solid var(--border); }
  .seg button{ appearance:none; border:0; background:transparent; color:var(--text-muted); font:inherit; font-size:.82rem; font-weight:600; min-height:2.1rem; padding:0 .8rem; border-radius:var(--radius-sm); cursor:pointer; }
  .seg button[aria-pressed="true"]{ background:var(--teal-text); color:var(--surface); }
  [hidden]{ display:none !important; }
  .fold{ margin-top:.875rem; }
  .fold > summary{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; min-height:var(--tap); cursor:pointer; list-style:none; font-size:.88rem; color:var(--teal-text); }
  .fold > summary::-webkit-details-marker{ display:none; }
  .fold > summary::after{ content:"\203A"; font-size:1.4rem; color:var(--text-muted); transition:transform .15s ease; }
  .fold[open] > summary::after{ transform:rotate(90deg); }
  pre{ background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); padding:.6rem .75rem; font-family:'IBM Plex Mono', ui-monospace, monospace;
    font-size:.72rem; overflow:auto; max-height:16rem; margin:.25rem 0 0; white-space:pre; }
  .dates{ display:flex; flex-wrap:wrap; gap:.75rem; }
  .dates label{ display:flex; flex-direction:column; gap:.25rem; font-size:.82rem; color:var(--text-muted); }
  .dates input{ min-height:var(--tap); padding:0 .6rem; border-radius:var(--radius-sm); border:1px solid var(--border); background:var(--surface-2); color:var(--text); font:inherit; }
  a.btn[aria-disabled="true"]{ opacity:.5; pointer-events:none; }
  .msg{ font-size:.84rem; margin-top:.75rem; } .msg:empty{ display:none; }
  .foot{ font-size:.78rem; color:var(--text-muted); margin:1.5rem .25rem 0; overflow-wrap:anywhere; }
  @media (prefers-reduced-motion:reduce){ .sw-btn::after, .fold > summary::after{ transition:none; } }
</style>
</head>
<body>
<div class="app"><div class="shell">
  <header>
    <a class="back" href="./" id="back">←</a>
    <div class="title"><h1 class="word" id="ttl"></h1><div class="sub" id="sub"></div></div>
  </header>
  <div class="card">
    <div class="row"><span><span class="lbl" id="swLbl"></span><span class="hint" id="swHint"></span></span>
      <button type="button" class="sw-btn" id="sw" role="switch" aria-checked="false" aria-labelledby="swLbl"></button></div>
    <div class="btns" id="openRow" hidden><a class="btn" id="open" href="bericht_zendure"></a><a class="btn sec" id="dl" href="bericht_zendure?download=1" download></a></div>
    <div class="msg" id="msg"></div>
  </div>
  <div id="recCard" hidden>
    <div class="section-title" id="recH"></div>
    <div class="card"><dl id="rec"></dl>
      <div class="banner warn" id="recHint" hidden></div>
      <div class="btns" id="wsBtns" hidden><button type="button" class="btn sec" id="wsOn"></button></div></div>
  </div>
  <div id="dlCard" hidden>
    <div class="section-title" id="dlH"></div>
    <div class="card">
      <div class="dates"><label><span id="vonL"></span><input type="date" id="von"></label><label><span id="bisL"></span><input type="date" id="bis"></label></div>
      <div class="btns"><div class="seg" role="group" aria-labelledby="dlH"><button type="button" aria-pressed="false" id="qH"></button><button type="button" aria-pressed="false" id="qG"></button><button type="button" aria-pressed="false" id="qGH"></button></div></div>
      <span class="hint" id="dlInfo"></span>
      <div class="btns"><a class="btn" id="logDl" download></a></div></div>
  </div>
  <div id="evCard" hidden>
    <div class="section-title" id="evH"></div>
    <div class="card"><dl id="ev"></dl>
      <div class="btns"><button type="button" class="btn" id="run"></button></div>
      <details class="fold" id="outBox" hidden><summary id="outH"></summary><pre id="out"></pre></details></div>
  </div>
  <p class="foot" id="foot"></p>
</div></div>
<script>
(function(){
  var T = {
    de: { dlH:'Log herunterladen', vonL:'von', bisL:'bis', qH:'Heute', qG:'Gestern', qGH:'Gestern + heute', logDl:'Log herunterladen', dlInfo:'{n} {tg}, etwa {gr} gepackt (.log.gz).', dlMiss:'Ohne Log: {d}.', dlMax:'Höchstens {n} Tage auf einmal.', dlNone:'In diesem Zeitraum gibt es kein Log.', dlBad:'„bis“ liegt vor „von“.', ttl:'Berichts|statistik', sub:'Controller-Log mitschreiben · Bericht jede Nacht', back:'Zurück zum Dashboard (Taste S)', swLbl:'Berichtsstatistik', swHint:'Schreibt das Log des Controllers mit und erstellt jede Nacht um {um} Uhr den Bericht. Logs bleiben {tage} Tage, die Tageswerte im Bericht dauerhaft.',
      recH:'Mitschreiben', ctrl:'Controller', state:'Verbindung', on:'verbunden seit {t}', off:'nicht verbunden', today:'Zeilen heute', last:'letzte Zeile', logs:'Logs',
      logsTxt:'{n} {tg} ({von} bis {bis}), {gr}', tag1:'Tag', tagN:'Tage', kb:'KB', mbE:'MB', none:'noch keine', unknown:'unbekannt',
      hDebug:'Am Controller-Shelly ist „WebSocket debug“ vermutlich aus. Einschalten unter Settings → Debug oder mit dem Knopf.', wsOn:'WebSocket debug am Controller einschalten',
      hPass:'Der Controller-Shelly hat ein Passwort. Das wird für die Statistik noch nicht unterstützt.',
      hHost:'Der Proxy kennt die Adresse des Controller-Shellys nicht. Sie kommt von zendash (ab 4.7.1, Einstellung kvsHost).',
      hStill:'Der Controller schickt keine Zeilen. Läuft das Controller-Script?',
      evH:'Auswertung', next:'nächste', lastRun:'letzte', okTxt:'fertig in {s} s', errTxt:'fehlgeschlagen', running:'läuft seit {t} …', never:'noch nie',
      run:'Jetzt auswerten', open:'Bericht öffnen', dl:'Herunterladen', noTool:'Die Auswertung (analyse.py) liegt nicht neben dem Proxy.',
      saved:'Gespeichert.', started:'Auswertung gestartet …', wsDone:'Eingeschaltet. Verbindung wird neu aufgebaut.', err:'Fehler: {e}',
      foot:'Ablage: {o}', outH:'Ausgabe der letzten Auswertung', offTxt:'Aus: keine Verbindung zum Controller, keine Dateien.' },
    en: { dlH:'Download log', vonL:'from', bisL:'to', qH:'Today', qG:'Yesterday', qGH:'Yesterday + today', logDl:'Download log', dlInfo:'{n} {tg}, about {gr} compressed (.log.gz).', dlMiss:'No log: {d}.', dlMax:'At most {n} days at once.', dlNone:'There is no log in this period.', dlBad:'“to” is before “from”.', ttl:'Report |statistics', sub:'Record the controller log · report every night', back:'Back to the dashboard (key S)', swLbl:'Report statistics', swHint:'Records the controller log and builds the report every night at {um}. Logs are kept for {tage} days, the daily values in the report permanently.',
      recH:'Recording', ctrl:'Controller', state:'Connection', on:'connected since {t}', off:'not connected', today:'Lines today', last:'last line', logs:'Logs',
      logsTxt:'{n} {tg} ({von} to {bis}), {gr}', tag1:'day', tagN:'days', kb:'KB', mbE:'MB', none:'none yet', unknown:'unknown',
      hDebug:'“WebSocket debug” is probably off on the controller Shelly. Turn it on under Settings → Debug or with the button.', wsOn:'Turn on WebSocket debug on the controller',
      hPass:'The controller Shelly has a password. This is not supported for the statistics yet.',
      hHost:'The proxy does not know the address of the controller Shelly. It comes from zendash (4.7.1 or newer, setting kvsHost).',
      hStill:'The controller sends no lines. Is the controller script running?',
      evH:'Analysis', next:'next', lastRun:'last', okTxt:'done in {s} s', errTxt:'failed', running:'running since {t} …', never:'never',
      run:'Analyse now', open:'Open report', dl:'Download', noTool:'The analysis (analyse.py) is not next to the proxy.',
      saved:'Saved.', started:'Analysis started …', wsDone:'Turned on. Reconnecting.', err:'Error: {e}',
      foot:'Storage: {o}', outH:'Output of the last analysis', offTxt:'Off: no connection to the controller, no files.' },
    fr: { dlH:'Télécharger le journal', vonL:'du', bisL:'au', qH:'Aujourd’hui', qG:'Hier', qGH:'Hier + aujourd’hui', logDl:'Télécharger le journal', dlInfo:'{n} {tg}, environ {gr} compressé (.log.gz).', dlMiss:'Sans journal : {d}.', dlMax:'Au plus {n} jours à la fois.', dlNone:'Aucun journal sur cette période.', dlBad:'« au » est avant « du ».', ttl:'Stats |rapport', sub:'Enregistrer le journal du contrôleur · rapport chaque nuit', back:'Retour au tableau de bord (touche S)', swLbl:'Statistiques du rapport', swHint:'Enregistre le journal du contrôleur et crée le rapport chaque nuit à {um}. Les journaux sont conservés {tage} jours, les valeurs journalières du rapport durablement.',
      recH:'Enregistrement', ctrl:'Contrôleur', state:'Connexion', on:'connecté depuis {t}', off:'non connecté', today:'Lignes aujourd’hui', last:'dernière ligne', logs:'Journaux',
      logsTxt:'{n} {tg} ({von} au {bis}), {gr}', tag1:'jour', tagN:'jours', kb:'ko', mbE:'Mo', none:'aucun pour l’instant', unknown:'inconnu',
      hDebug:'« WebSocket debug » est probablement désactivé sur le Shelly contrôleur. L’activer sous Settings → Debug ou avec le bouton.', wsOn:'Activer WebSocket debug sur le contrôleur',
      hPass:'Le Shelly contrôleur a un mot de passe. Ce n’est pas encore pris en charge pour les statistiques.',
      hHost:'Le proxy ne connaît pas l’adresse du Shelly contrôleur. Elle vient de zendash (4.7.1 ou plus récent, réglage kvsHost).',
      hStill:'Le contrôleur n’envoie aucune ligne. Le script du contrôleur tourne-t-il ?',
      evH:'Analyse', next:'prochaine', lastRun:'dernière', okTxt:'terminée en {s} s', errTxt:'échec', running:'en cours depuis {t} …', never:'jamais',
      run:'Analyser maintenant', open:'Ouvrir le rapport', dl:'Télécharger', noTool:'L’analyse (analyse.py) ne se trouve pas à côté du proxy.',
      saved:'Enregistré.', started:'Analyse lancée …', wsDone:'Activé. Reconnexion en cours.', err:'Erreur : {e}',
      foot:'Stockage : {o}', outH:'Sortie de la dernière analyse', offTxt:'Désactivé : aucune connexion au contrôleur, aucun fichier.' }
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
  function zeit(ts){ if (!ts) return '–'; return new Date(ts * 1000).toLocaleString(lang === 'en' ? 'en-GB' : lang, { day:'2-digit', month:'2-digit', hour:'2-digit', minute:'2-digit' }); }
  function groesse(b){ var mb = b >= 1048576, z = mb ? (b / 1048576).toFixed(1) : String(Math.max(1, Math.round(b / 1024)));
    return (lang === 'en' ? z : z.replace('.', ',')) + ' ' + t(mb ? 'mbE' : 'kb'); }
  function datum(s){ if (!s) return ''; var p = s.split('-'); return p[2] + '.' + p[1] + '.'; }
  function zeilen(rows){ return rows.map(function(r){ return '<dt>' + esc(r[0]) + '</dt><dd' + (r[2] ? ' class="' + r[2] + '"' : '') + '>' + r[1] + '</dd>'; }).join(''); }
  ['sub','swLbl','recH','evH','run','open','dl','wsOn','outH','dlH','vonL','bisL','qH','qG','qGH','logDl'].forEach(function(k){ $(k).textContent = t(k); });
  // Ueberschrift wie Strompreis und Zeitplan: "|" trennt die Farben (ab 8.10.2)
  var ttl = t('ttl').split('|');
  $('ttl').innerHTML = esc(ttl[0]) + '<span>' + esc(ttl[1] || '') + '</span>'; document.title = 'Zendure Grid · ' + ttl.join('');
  $('back').setAttribute('aria-label', t('back')); $('back').title = t('back');
  var S = null, offenFuer = null;
  function msg(text, cls){ $('msg').textContent = text || ''; $('msg').className = 'msg' + (cls ? ' ' + cls : ''); }
  function zeigen(){
    var s = S; $('sw').setAttribute('aria-checked', s.aktiv ? 'true' : 'false');
    $('swHint').textContent = t('swHint', { um: s.um, tage: s.tage }) + (s.aktiv ? '' : ' ' + t('offTxt'));
    $('recCard').hidden = $('evCard').hidden = !s.aktiv;
    $('foot').textContent = t('foot', { o: s.ordner });
    $('openRow').hidden = !s.bericht;              // auch bei ausgeschalteter Statistik, wenn ein Bericht da ist
    logBlock();
    if (!s.aktiv) return;
    var lg = s.logs || {};
    $('rec').innerHTML = zeilen([
      [t('ctrl'), esc(s.host || t('unknown'))],
      [t('state'), s.verbunden ? esc(t('on', { t: zeit(s.seit) })) : esc(t('off') + (s.fehler ? ' – ' + s.fehler : '')), s.verbunden ? 'ok' : 'warn'],
      [t('today'), String(s.zeilen_heute || 0) + (s.letzte_zeile ? ' · ' + esc(t('last')) + ' ' + zeit(s.letzte_zeile) : '')],
      [t('logs'), lg.anzahl ? esc(t('logsTxt', { n: lg.anzahl, von: datum(lg.von), bis: datum(lg.bis), tg: t(lg.anzahl === 1 ? 'tag1' : 'tagN'), gr: groesse(lg.bytes) })) : esc(t('none'))]
    ]);
    var h = { debug_aus:'hDebug', passwort:'hPass', host:'hHost', still:'hStill' }[s.verbunden ? '' : s.fehler_art];
    $('recHint').hidden = !h; if (h) $('recHint').textContent = t(h);
    $('wsBtns').hidden = !(h === 'hDebug' || h === 'hStill');
    var l = s.letzte;
    $('ev').innerHTML = zeilen([
      [t('next'), zeit(s.naechste)],
      [t('lastRun'), s.lauf ? esc(t('running', { t: zeit(s.lauf_start) })) : (l ? zeit(l.zeit) + ' · ' + esc(l.ok ? t('okTxt', { s: Math.round(l.dauer_s) }) : t('errTxt')) : esc(t('never'))),
        s.lauf ? '' : (l ? (l.ok ? 'ok' : 'err') : '')]
    ]);
    $('run').disabled = s.lauf || !s.auswertung;
    if (!s.auswertung) msg(t('noTool'), 'warn');
    $('outBox').hidden = !(l && l.ausgabe && l.ausgabe.length);
    // Nach einem Fehlschlag einmal aufklappen, danach bleibt es, wie man es eingestellt hat
    if (l && !l.ok && l.zeit !== offenFuer) { $('outBox').open = true; offenFuer = l.zeit; }
    if (l && l.ausgabe) $('out').textContent = l.ausgabe.join('\n');
  }
  // Log herunterladen (ab 9.0.2): Tage von..bis, Standard gestern + heute, hoechstens MAXT Tage
  var MAXT = 7, dlInit = false;
  function iso(d){ return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  function tagPlus(s, n){ var p = s.split('-'), d = new Date(+p[0], +p[1] - 1, +p[2] + n); return iso(d); }
  function setzeTage(v, b){ $('von').value = v; $('bis').value = b; logPruefen(); }
  function logBlock(){
    var li = ((S.logs || {}).liste) || [];
    $('dlCard').hidden = !li.length;
    if (!li.length) return;
    var erst = li[0][0], letzt = li[li.length - 1][0], heute = iso(new Date());
    ['von','bis'].forEach(function(k){ $(k).min = erst; $(k).max = letzt > heute ? letzt : heute; });
    if (!dlInit) { dlInit = true; var b = letzt; setzeTage(tagPlus(b, -1) < erst ? erst : tagPlus(b, -1), b); } else logPruefen();
  }
  function logPruefen(){
    var li = ((S && S.logs || {}).liste) || [], v = $('von').value, b = $('bis').value, f = '', ok = false;
    var gr = {}; li.forEach(function(x){ gr[x[0]] = x[1]; });
    if (!v || !b) f = '';
    else if (b < v) f = t('dlBad');
    else {
      var tage = [], d = v; while (d <= b && tage.length <= MAXT) { tage.push(d); d = tagPlus(d, 1); }
      if (tage.length > MAXT) f = t('dlMax', { n: MAXT });
      else {
        var da = tage.filter(function(x){ return x in gr; }), fehlt = tage.filter(function(x){ return !(x in gr); });
        if (!da.length) f = t('dlNone');
        else {
          ok = true;
          f = t('dlInfo', { n: da.length, tg: t(da.length === 1 ? 'tag1' : 'tagN'), gr: groesse(da.reduce(function(s, x){ return s + gr[x]; }, 0) || 1024) })
            + (fehlt.length ? ' ' + t('dlMiss', { d: fehlt.map(datum).join(', ') }) : '');
        }
      }
    }
    $('dlInfo').textContent = f;
    // ab 9.0.3: Kurzwahl hervorheben, solange von/bis genau dazu passen
    var h = iso(new Date()), g = tagPlus(h, -1);
    [['qH', h, h], ['qG', g, g], ['qGH', g, h]].forEach(function(q){ $(q[0]).setAttribute('aria-pressed', String(v === q[1] && b === q[2])); });
    var a = $('logDl');
    if (ok) { a.href = 'statistik/log?von=' + v + '&bis=' + b; a.removeAttribute('aria-disabled'); }
    else { a.removeAttribute('href'); a.setAttribute('aria-disabled', 'true'); }
  }
  $('von').addEventListener('change', logPruefen); $('bis').addEventListener('change', logPruefen);
  $('qH').addEventListener('click', function(){ var h = iso(new Date()); setzeTage(h, h); });
  $('qG').addEventListener('click', function(){ var g = tagPlus(iso(new Date()), -1); setzeTage(g, g); });
  $('qGH').addEventListener('click', function(){ var h = iso(new Date()); setzeTage(tagPlus(h, -1), h); });
  function laden(){ return fetch('statistik_status', { cache:'no-store' }).then(function(r){ return r.json(); }).then(function(j){ S = j; zeigen(); }).catch(function(){}); }
  function senden(body, ok){
    return fetch('statistik', { method:'POST', headers:{ 'Content-Type':'application/json' }, body: JSON.stringify(body) })
      .then(function(r){ return r.json(); }).then(function(d){ if (d.ok) msg(ok, 'ok'); else msg(t('err', { e: d.error || '?' }), 'err'); return laden(); })
      .catch(function(e){ msg(t('err', { e: e }), 'err'); });
  }
  $('sw').addEventListener('click', function(){
    var an = $('sw').getAttribute('aria-checked') !== 'true';
    $('sw').setAttribute('aria-checked', an ? 'true' : 'false');
    senden({ aktiv: an }, t('saved'));
  });
  // S zurueck zum Dashboard (wie P im Strompreis, B im Bericht, ab 8.10.2). Nicht beim Tippen, nicht mit Strg/Alt/Cmd
  document.addEventListener('keydown', function(e){
    if (e.ctrlKey || e.altKey || e.metaKey || e.repeat || e.isComposing) return;
    var tg = e.target;
    if (tg && (tg.isContentEditable || (tg.closest && tg.closest('input, textarea, select')))) return;
    if ((e.key || '').toLowerCase() === 's') { e.preventDefault(); location.href = $('back').href; }
  });
  $('run').addEventListener('click', function(){ $('run').disabled = true; senden({ aktion:'auswerten' }, t('started')); });
  $('wsOn').addEventListener('click', function(){ senden({ aktion:'ws_ein' }, t('wsDone')); });
  laden(); setInterval(laden, 5000);
})();
</script>
</body></html>
"""
