# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""Statistische Auswertung der Multi-Device-Controller-Logs (ein oder mehrere Zendure-Speicher).
Die Logs schreibt Script_poller/shelly_log_grabber.py mit (show_script_prefix und daily_log_rotation an).

Aufruf (aus beliebigem Verzeichnis):
    python analyse.py              # Logs aus LOG_ORDNER (Standard: Ordner über diesem Skript)
    python analyse.py <logordner>  # anderer Log-Ordner (überschreibt LOG_ORDNER)
    python analyse.py --neu        # Zwischenspeicher verwerfen, alle Logs neu auswerten
    python analyse.py --daten <ordner>  # eigener Arbeitsordner (ab 2.1.0, siehe unten)

Arbeitsordner (ab 2.1.0): Ergebnisse, Zwischenspeicher und analyse_config_local.json liegen im
Arbeitsordner. Das ist der Ordner aus --daten <ordner>, sonst aus der Umgebungsvariable
ZENDURE_STAT_DIR, sonst wie bisher der Ordner dieses Skripts. Mit eigenem Arbeitsordner liegen die
Logs standardmäßig in dessen Unterordner logs/ (LOG_ORDNER oder ein Log-Ordner als Parameter gehen vor).
Die Vorlage analyse_config.json und zendure_fonts.css bleiben neben dem Skript.

Arbeitsweise: Jede Logdatei (ein Tag) wird einmal ausgewertet; das Ergebnis landet im Ordner cache/.
Spätere Läufe lesen nur neue oder geänderte Logs und setzen den Rest aus dem Zwischenspeicher zusammen.
Abgeschlossene Tage werden auf Wunsch gepackt (.log -> .log.gz, etwa 25-mal kleiner); gepackte Logs
werden genauso gelesen. Ändern sich Einstellungen oder Version, wird automatisch neu gerechnet.

Erzeugt im Arbeitsordner (Standard: Ordner dieses Skripts):
    verlauf_15min.csv  15-Minuten-Mittel: Netzsaldo, Speicher-Ausgang, SOC und Ausgang je Gerät
    tage.csv           Tageswerte: Energie, SOC-Spanne, Regelgüte (gegen den jeweils gültigen Sollwert),
                       Sollwert, Stellbefehle, Störungen, Sparmodus, Zyklusdauer (ab Controller 5.2.6),
                       Klassen der Zyklusdauer zyklus_k0..k6 (ab Controller 5.3.6)
    tagesprofil.csv    Je Uhrzeit-Stunde: Netzsaldo und Speicher-Ausgang (Mittel und Verteilung über die Tage),
                       SOC-Verteilung je Gerät (Min, Perzentile, Max)
    tagesstunden.csv   Je voller Tag und Stunde: Summen und SOC-Häufigkeiten, daraus rechnet der Bericht den
                       typischen Tagesverlauf für den gewählten Zeitraum (ab 2.2.0)
    geraete.csv        Ausgewertete Geräte (Name wie im Log, Spaltenschlüssel) – für bericht.py
    bericht.html       Bericht zum Öffnen im Browser, erzeugt von bericht.py
    cache/             Zwischenspeicher, eine Datei je Logdatei
    archiv/            nur im Dashboard-Proxy (ab 2.2.0): Tagesergebnisse, deren Log nach 60 Tagen gelöscht
                       wurde. Sie bleiben in CSV-Dateien und Bericht. Nicht löschen, ohne Log nicht ersetzbar.

Benötigt: Python 3.8+, nur die Standardbibliothek (ab 2.0.0 ohne pandas).
Alle Einstellungen stehen im Block EINSTELLUNGEN direkt unter den Imports (Standardwerte).
Eigene Werte gehören in analyse_config.json neben diesem Skript – die bleibt bei Updates erhalten.
bericht.py hat keine eigenen Einstellungen, es übernimmt alles von hier.
"""
import csv
import datetime as dt
import glob
import gzip
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import time
import unicodedata
import zlib

# Version der Auswertung (analyse.py + bericht.py gemeinsam); erscheint in der Ausgabe und im Bericht
VERSION = "2.2.0"
# Stand der Tagesberechnung. Nur erhöhen, wenn sich Ergebnisse einzelner Tage ändern: dann werden alle Logs neu gerechnet.
# Reine Änderungen am Bericht (bericht.py) erhöhen nur VERSION.
RECHEN_VERSION = "2.2.0"

# =============================================================================
# EINSTELLUNGEN – nur hier anpassen
# =============================================================================

# --- Logdateien --------------------------------------------------------------
# Ordner mit den Logs. None = Ordner über diesem Skript (also ../),
# mit eigenem Arbeitsordner (--daten) dessen Unterordner logs/.
# Ein Ordner als Aufrufparameter hat Vorrang.
LOG_ORDNER = None
# Muster der Logdateinamen (glob: * = beliebige Zeichen, ? = ein Zeichen).
# Gepackte Logs (Muster + ".gz") werden automatisch mitgelesen. Sortierung nach Namen.
LOG_MUSTER = "shelly_debug_*.log"
# Abgeschlossene Logs nach der Auswertung packen (.log -> .log.gz). Das Original wird erst
# gelöscht, wenn die gepackte Datei geprüft ist. Das jüngste Log bleibt immer ungepackt.
LOGS_PACKEN = True

# --- Auswertungszeitraum (gilt für alle CSV-Dateien und den Bericht) ---------
# Format "JJJJ-MM-TT", jeweils einschließlich. None = keine Grenze.
# Tageswerte, Kennzahlen und Tagesprofil im Bericht nutzen nur volle Tage
# (siehe VOLLER_TAG_H) – angebrochene Tage am Rand fallen also automatisch weg.
# Bei neuen Logs muss hier nichts geändert werden, solange ZEITRAUM_BIS = None ist.
ZEITRAUM_VON = None                # None = ab dem ersten Log; Datum z. B. "2026-10-06"
ZEITRAUM_BIS = None                # None = bis zum Ende der Logs

# --- Geräte ------------------------------------------------------------------
# None = alle Geräte, die im Log vorkommen, in der Reihenfolge ihres ersten Auftretens.
# Oder eine Liste mit Namen wie im Log ("  SF2400: SOC ..."), z. B. ["SF2400", "SF800"] oder ["Keller Süd", "SF800"]:
# Leerzeichen und Umlaute im Namen sind erlaubt, genau so schreiben wie im Log.
# dann nur diese Geräte, in dieser Reihenfolge. Ein, zwei, drei oder mehr Geräte gehen.
GERAETE = None

# --- Rechenregeln --------------------------------------------------------------
TAKT_S = None                      # Taktlänge in s; None = automatisch aus dem Log (Median der Abstände).
                                   # Wird nur für den letzten Takt eines Logs gebraucht, sonst zählen die echten Abstände.
MAX_LUECKE_S = 30                  # Lücken zwischen zwei Takten zählen höchstens mit 30 s
VOLLER_TAG_H = 22                  # ab so vielen erfassten Stunden gilt ein Tag als voll
LEER_SCHWELLE_W = 15               # Ist-Summe < 15 W  = Speicher liefert nichts (leer/Entladegrenze)
SATT_SCHWELLE_W = None             # Ist-Summe ab hier = Speicher am Leistungslimit. None = automatisch (ab 2.2.0):
                                   # Summe maxOutput aller Geräte aus der Gerätekonfiguration minus SATT_ABSTAND_W,
                                   # siehe satt_grenze(). Eine Zahl gilt fest für alle Tage.
BAND_W = 20                        # Regelgüte: Takt gilt als gut bei |Netzsaldo - Sollwert| <= 20 W
PROFIL_PERZENTILE = (10, 25, 50, 75, 90)  # tagesprofil.csv: Verteilung je Stunde für SOC, Netzsaldo und Speicher-Ausgang.
                                          # Der Bericht rechnet ab 2.2.0 selbst und zeichnet immer 10/25/50/75/90
AKTIV_SCHWELLE_W = 10              # Gerät gilt als aktiv, wenn es >= 10 W ins Haus abgibt (Ist > 0 = Abgabe)
SOLLWERT_START_W = 0               # Sollwert, bis das Log einen meldet ("Setpoint   : N W" beim Start oder
                                   # "KVS zdmc_setpoint: Wert uebernommen (a -> b)"). Danach gilt der Wert aus dem Log,
                                   # auch über Mitternacht ins nächste Log hinein.
NEUSTART_ABSTAND_S = 10            # Startzeilen, die näher als 10 s beieinander liegen, gehören zu einem Neustart
                                   # (ein Startblock dauert etwa 2 s; echte Neustarts lagen schon 21 s auseinander)

# =============================================================================
# Ende der Einstellungen
# =============================================================================
SATT_ABSTAND_W = 20                # so weit unter der Summe maxOutput beginnt „am Leistungslimit“
SATT_ERSATZ_W = 1580               # Grenze, wenn die Gerätekonfiguration nirgends steht (Wert bis 2.1.1)

HIER = os.path.dirname(os.path.abspath(__file__))


def _arbeitsordner():
    """--daten <ordner> oder --daten=<ordner>, sonst ZENDURE_STAT_DIR, sonst der Ordner dieses Skripts."""
    a = sys.argv[1:]
    for i, x in enumerate(a):
        if x.startswith("--daten="):
            return x.split("=", 1)[1]
        if x == "--daten":
            if i + 1 >= len(a) or a[i + 1].startswith("--"):
                sys.exit("--daten braucht einen Ordner: --daten <ordner>")
            return a[i + 1]
    return os.environ.get("ZENDURE_STAT_DIR") or HIER


ARBEIT = os.path.abspath(_arbeitsordner())
EIGENER_ORDNER = os.path.normcase(ARBEIT) != os.path.normcase(HIER)
CACHE = os.path.join(ARBEIT, "cache")
ARCHIV = os.path.join(ARBEIT, "archiv")
# Summe maxOutput mit Datum, schreibt der Dashboard-Proxy (statistik.py) aus der zendash-API:
#     [{"ab": "2026-12-29", "max_w": 2800}, ...]   neuer Eintrag nur bei einer Änderung
GERAETE_KONFIG = os.path.join(ARBEIT, "geraete_konfig.json")

# Eigene Einstellungen: analyse_config_local.json im Arbeitsordner (wird nicht ins Git übernommen,
# übersteht also jedes Update). Angelegt als Kopie der Vorlage analyse_config.json (liegt im Git).
# Gelesen wird zuerst die lokale Datei; fehlt sie, die Vorlage; fehlen beide, gelten die Standardwerte
# oben. In der Datei stehen nur die Werte, die abweichen sollen, Schlüssel wie die Variablen oben,
# null = None. Schlüssel mit "_" am Anfang sind Hinweise und werden übergangen:
#     {"ZEITRAUM_VON": "2026-10-06", "GERAETE": ["SF2400", "SF800"], "BAND_W": 30}
CONFIG_LOCAL = os.path.join(ARBEIT, "analyse_config_local.json")
CONFIG_VORLAGE = os.path.join(HIER, "analyse_config.json")
CONFIG = CONFIG_LOCAL if os.path.exists(CONFIG_LOCAL) else CONFIG_VORLAGE
EINSTELLUNGEN = ["LOG_ORDNER", "LOG_MUSTER", "LOGS_PACKEN", "ZEITRAUM_VON", "ZEITRAUM_BIS", "GERAETE",
                 "TAKT_S", "MAX_LUECKE_S", "VOLLER_TAG_H", "LEER_SCHWELLE_W", "SATT_SCHWELLE_W", "BAND_W",
                 "PROFIL_PERZENTILE", "AKTIV_SCHWELLE_W", "SOLLWERT_START_W", "NEUSTART_ABSTAND_S"]


def config_laden():
    if not os.path.exists(CONFIG):
        return
    try:
        with open(CONFIG, encoding="utf-8-sig") as f:
            werte = json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"Fehler in {os.path.basename(CONFIG)}: {e}")
    if not isinstance(werte, dict):
        sys.exit(f"Fehler in {os.path.basename(CONFIG)}: erwartet wird ein Objekt {{\"NAME\": Wert, ...}}")
    melden = __name__ == "__main__"                      # beim Import durch bericht.py nicht doppelt ausgeben
    for k, v in werte.items():
        if k.startswith("_"):                            # Hinweis in der Datei, keine Einstellung
            continue
        if k not in EINSTELLUNGEN:
            if melden:
                print(f"Warnung: unbekannte Einstellung {k!r} in {os.path.basename(CONFIG)} – ignoriert")
            continue
        globals()[k] = tuple(v) if k == "PROFIL_PERZENTILE" else v
    if melden:
        print(f"Einstellungen aus {os.path.basename(CONFIG)}: {', '.join(k for k in werte if k in EINSTELLUNGEN) or '–'}")


config_laden()

TS = r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] \[Script \d+\] "
R_NETZ = re.compile(TS + r"Netzsaldo: (-?\d+) W \| Ist-Summe: (-?\d+) W \| Regelsignal: (-?\d+) W(?: \[FIX\])? \| Ladekorrektur: (-?\d+) W")
# Gerätename: freier Text aus CONFIG (label), ohne führendes Leerzeichen. Ab 2.1.1 auch mit : | [ ];
# die Zeile ist über den festen Text danach (": SOC ", ": Leistung gesetzt") eindeutig.
NAME = r"(\S.*?)"
# "| offGP <W> W" (Offgrid-Leistung, nur mit debug: true und Geräten mit Offgrid-Ausgang) ab 2.1.1 erlaubt,
# vorher fiel ein solches Gerät ganz aus der Auswertung
R_DEV = re.compile(TS + r"  " + NAME + r": SOC (\d+|n/a)%? \| socL (\S+) \| gridR (\S+) \| Ist (-?\d+) W \| Soll (-?\d+) W"
                   r"(?: \| offGP -?\d+ W)? \| acMode (\d)")
R_SET = re.compile(TS + NAME + r": Leistung gesetzt")
R_SPAR = re.compile(r"Sparmodus an: (\d+)|setze Polling fuer (\d+) Zyklen")
# Stundenzeile ab Controller 5.2.6
# Klassen "| s a/b/c/d/e/f/g" ab Controller 5.3.6: Zyklen je Viertel des Intervalls (0-25 % ... über 150 %)
R_ZYK = re.compile(TS + r"Zyklen 1h: n (\d+) \| avg (\d+) ms \| max (\d+) ms(?: \| uebersprungen \d+ \| interval (\d+) ms)?"
                   r"(?: \| s (\d+(?:/\d+){6}))?")
ZYK_KLASSEN = 7
# Sollwert: Startblock und Änderung per KVS
R_SOLL_START = re.compile(r"\] Setpoint   : (-?\d+) W")
R_SOLL_KVS = re.compile(r"KVS zdmc_setpoint: Wert uebernommen \((-?\d+) -> (-?\d+)\)")
# Neustart: jede Zeile des Startblocks zählt – so wird ein Neustart auch erkannt, wenn einzelne
# Zeilen (z. B. "gestartet") im Log fehlen. Zeilen innerhalb NEUSTART_ABSTAND_S = ein Neustart.
# Startblock: Anzahl der Geräte und je Gerät maxOutput
R_GERAETE = re.compile(r"\] Geraete    : (\d+)")
R_MAXOUT = re.compile(r"\]   - \[dev(\d+)\] .*, maxOutput (\d+) W, Laden vom Netz ")
R_START = re.compile(r"\] (Multi-Device Controller gestartet|Version \d|Geraete    :|Interval   :|Watchdog   :|Setpoint   :)")
EREIGNISSE = [
    ("nicht_erreichbar", "Geraet nicht erreichbar"),
    ("watchdog", "Watchdog-Timeout"),
    ("takt_uebersprungen", "Takt uebersprungen"),
]
EREIGNIS_SPALTEN = ["nicht_erreichbar", "watchdog", "takt_uebersprungen", "neustarts"]


# ============================================================================ Hilfen
def argumente():
    a, ordner, i = sys.argv[1:], [], 0
    while i < len(a):
        if a[i] == "--daten":                            # Wert gehört zu --daten, ist kein Log-Ordner
            i += 2
            continue
        if not a[i].startswith("--"):
            ordner.append(a[i])
        i += 1
    standard = os.path.join(ARBEIT, "logs") if EIGENER_ORDNER else os.path.dirname(HIER)
    return (ordner[0] if ordner else (LOG_ORDNER or standard)), "--neu" in a


def konfig_laden():
    """Verlauf der Summe maxOutput aus GERAETE_KONFIG als [(ab, W)], nach Datum. Fehlt die Datei: []."""
    try:
        with open(GERAETE_KONFIG, encoding="utf-8") as f:
            d = json.load(f)
        return sorted((str(x["ab"]), int(x["max_w"])) for x in d if int(x["max_w"]) > 0)
    except (OSError, ValueError, TypeError, KeyError):
        return []


KONFIG = konfig_laden()


def satt_grenze(tag, startblock):
    """Ab welcher Ist-Summe der Speicher am Leistungslimit ist. Reihenfolge:
    1. SATT_SCHWELLE_W, wenn dort eine Zahl steht
    2. Gerätekonfiguration vom Dashboard-Proxy, die an diesem Tag galt
    3. Startblock des Controllers im Log (startblock = Summe maxOutput oder None)
    4. älteste bekannte Gerätekonfiguration (Tage vor der ersten Aufzeichnung)
    5. SATT_ERSATZ_W"""
    if SATT_SCHWELLE_W is not None:
        return SATT_SCHWELLE_W
    summe_w = None
    for ab, w in KONFIG:
        if ab <= tag:
            summe_w = w
    summe_w = summe_w or startblock or (KONFIG[0][1] if KONFIG else None)
    return summe_w - SATT_ABSTAND_W if summe_w else SATT_ERSATZ_W


def satt_herkunft(tag, grenze, startblock):
    """Woher die Grenze dieses Tages kommt, für die Konsole. Reihenfolge wie satt_grenze()."""
    if SATT_SCHWELLE_W is not None:
        return "fest eingestellt"
    if startblock and not any(ab <= tag for ab, _w in KONFIG):
        quelle = "aus dem Startblock im Log"
    elif KONFIG:
        quelle = "aus der Gerätekonfiguration"
    else:
        return "Ersatzwert, Gerätekonfiguration nicht bekannt"
    return f"Summe maxOutput {grenze + SATT_ABSTAND_W:.0f} W − {SATT_ABSTAND_W} W, {quelle}"


def fingerabdruck():
    """Alles, was das Ergebnis eines einzelnen Tages beeinflusst. Ändert es sich, wird neu gerechnet."""
    teile = [RECHEN_VERSION, TAKT_S, MAX_LUECKE_S, LEER_SCHWELLE_W, SATT_SCHWELLE_W, BAND_W, AKTIV_SCHWELLE_W,
             SOLLWERT_START_W, NEUSTART_ABSTAND_S, list(GERAETE) if GERAETE else None, SATT_ABSTAND_W, KONFIG]
    return hashlib.sha256(json.dumps(teile).encode()).hexdigest()[:16]


def schluessel(namen):
    """Spaltenschlüssel je Gerätename: klein, Umlaute umschrieben, sonst nur a–z, 0–9 und _.
    "Keller Süd" -> "keller_sued". Gleiche Schlüssel bekommen eine Nummer (_2, _3 ...)."""
    keys = []
    for name in namen:
        k = name.lower()
        for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
            k = k.replace(a, b)
        k = unicodedata.normalize("NFKD", k).encode("ascii", "ignore").decode()
        k = re.sub(r"[^a-z0-9]+", "_", k).strip("_") or "geraet"
        basis, i = k, 2
        while k in keys:
            k, i = f"{basis}_{i}", i + 1
        keys.append(k)
    return keys


def stamm(pfad):
    name = os.path.basename(pfad)
    return name[:-3] if name.endswith(".gz") else name


def gz_text(pfad):
    """Gepacktes Log als Text, auch aus mehreren gzip-Stuecken hintereinander (so schreibt die
    Berichtsstatistik des Proxys, ab 8.10.0, alle 10 Minuten ein Stueck). Ist das letzte Stueck
    unvollstaendig (Stromausfall beim Schreiben), zaehlt alles bis zur letzten ganzen Zeile."""
    with open(pfad, "rb") as fh:
        roh = fh.read()
    teile, pos, kaputt = [], 0, False
    while pos < len(roh):
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            stueck = d.decompress(roh[pos:])
        except zlib.error:
            kaputt = True
            break
        if not d.eof:                                    # abgeschnitten: nur ganze Zeilen behalten
            teile.append(stueck[:stueck.rfind(b"\n") + 1])
            kaputt = True
            break
        teile.append(stueck)
        pos = len(roh) - len(d.unused_data)
        if not roh[pos:].strip(b"\0"):                  # nur noch Fuellbytes
            break
    if kaputt:
        print(f"Hinweis: {os.path.basename(pfad)} endet mit einem unvollständigen Stück – der Rest davor wird ausgewertet")
    text = b"".join(teile).decode("utf-8", "replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")    # wie Textmodus (universelle Zeilenenden)


def oeffnen(pfad):
    if pfad.endswith(".gz"):
        return io.StringIO(gz_text(pfad))
    return open(pfad, encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------- Rechenhilfen
# Bis 1.9.x rechnete die Auswertung mit pandas. Die Hilfen hier rechnen genauso (gleiche Rundung,
# gleiche Perzentile), damit CSV-Dateien und Bericht unverändert bleiben.
def json_wert(x):
    """float oder None (statt NaN) für den Zwischenspeicher."""
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) else x


def runden(x, n):
    """Runden wie pandas/numpy round: x * 10^n auf die nächste gerade Ganzzahl, dann zurück."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return x
    f = 10.0 ** n
    y = x * f
    r = float(round(y))
    if r == 0.0:
        r = math.copysign(0.0, y)            # wie numpy: -0.04 wird -0.0
    return r / f


def summe(werte):
    """Summe mit Kahan-Ausgleich (genauer als die einfache Summe, wie pandas groupby sum)."""
    s = c = 0.0
    for x in werte:
        y = x - c
        t = s + y
        c = (t - s) - y
        s = t
    return s


def median(werte):
    """Median wie pandas (Mittel der beiden mittleren Werte bei gerader Anzahl); None bei leer."""
    w = sorted(werte)
    n = len(w)
    if not n:
        return None
    return float(w[n // 2]) if n % 2 else (w[n // 2 - 1] + w[n // 2]) / 2


def _lerp(a, b, t):
    d = b - a
    return b - d * (1 - t) if t >= 0.5 else a + d * t


def quantil_serie(wert_an, n, q):
    """Perzentil wie pandas Series.quantile (linear). wert_an(i) = i-ter Wert der sortierten Reihe."""
    qq = (q * 100.0) / 100.0                 # pandas rechnet in Prozent (q*100, dann /100)
    idx = (n - 1) * qq
    lo = math.floor(idx)
    hi = min(lo + 1, n - 1)
    return _lerp(float(wert_an(lo)), float(wert_an(hi)), idx - lo)


def quantil_gruppe(sortiert, q):
    """Perzentil wie pandas GroupBy.quantile (linear)."""
    idx = q * (len(sortiert) - 1)
    lo = int(idx)
    frac = idx % 1
    v = sortiert[lo]
    if frac == 0:
        return float(v)
    return float(v + (sortiert[lo + 1] - v) * frac)


def sek(ts):
    """'JJJJ-MM-TT hh:mm:ss' -> Sekunden (ohne Zeitzone, nur für Abstände und Raster)."""
    return (dt.date(int(ts[:4]), int(ts[5:7]), int(ts[8:10])).toordinal() * 86400
            + int(ts[11:13]) * 3600 + int(ts[14:16]) * 60 + int(ts[17:19]))


def viertel(ts):
    """Beginn des 15-Minuten-Fensters als Minuten seit Jahr 1."""
    return sek(ts) // 900 * 15


def viertel_text(m):
    d = dt.datetime.fromordinal(m // 1440) + dt.timedelta(minutes=m % 1440)
    return d.strftime("%Y-%m-%dT%H:%M")


def taktlaenge(t):
    """TAKT_S oder, wenn None, der übliche Abstand zweier Takte (Median, Lücken ausgenommen). t = Sekunden."""
    if TAKT_S:
        return TAKT_S
    d = [b - a for a, b in zip(t, t[1:]) if 0 < b - a <= MAX_LUECKE_S]
    return round(median(d), 1) if d else 4.0


def dauer_h(t, takt):
    """Stunden bis zum nächsten Takt, Lücken gekappt; der letzte Takt eines Logs zählt mit der Taktlänge."""
    out = [min(b - a, MAX_LUECKE_S) / 3600 for a, b in zip(t, t[1:])]
    if t:
        out.append(takt / 3600)
    return out


def csv_wert(x):
    """Wie pandas to_csv: leer für fehlend, float mit repr, sonst str."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    return repr(x) if isinstance(x, float) else str(x)


def csv_schreiben(name, spalten, zeilen):
    """CSV wie pandas to_csv(index=False): Komma, Zeilenende des Systems, UTF-8."""
    with open(os.path.join(ARBEIT, name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator=os.linesep)
        w.writerow(spalten)
        for z in zeilen:
            w.writerow([csv_wert(x) for x in z])


def im_zeitraum(tag):
    return (not ZEITRAUM_VON or tag >= ZEITRAUM_VON) and (not ZEITRAUM_BIS or tag <= ZEITRAUM_BIS)


# ============================================================================ Ein Log auswerten
def zustand_anfang():
    """Zustand, der von einem Log ins nächste weiterläuft."""
    return {"pause": 0, "soll": SOLLWERT_START_W, "start": None, "max_w": None}


def lesen(pfad, zustand):
    """Liest ein Log. zustand = vom Vortag offene Sparmodus-Takte, gültiger Sollwert, letzte Startzeile,
    Summe maxOutput aus dem letzten vollständigen Startblock.
    Liefert Rohdaten und den Zustand am Ende des Logs."""
    netz, dev, ev = [], [], []
    takte, gespart, zyklen = {}, {}, {}
    pause, soll, start = zustand["pause"], zustand["soll"], zustand["start"]
    max_w, anzahl, max_je = zustand.get("max_w"), 0, {}
    start_text = start
    start_t = sek(start) if start else None
    with oeffnen(pfad) as fh:
        for l in fh:
            m = R_NETZ.match(l)
            if m:
                netz.append((m[1], int(m[2]), int(m[3]), soll, max_w))
                tag = m[1][:10]
                takte[tag] = takte.get(tag, 0) + 1
                if pause > 0:
                    gespart[tag] = gespart.get(tag, 0) + 1
                    pause -= 1
                continue
            m = R_DEV.match(l)
            if m:
                dev.append((m[1], m[2], None if m[3] == "n/a" else int(m[3]), int(m[6]), len(netz) - 1))  # letzte Zahl = Takt-Nr.
                continue
            m = R_SET.match(l)
            if m:
                ev.append((m[1], "stell:" + m[2]))     # Gerätename unverändert; Spaltenschlüssel erst beim Zusammensetzen
                continue
            m = R_ZYK.match(l)
            if m:
                # je Tag: Anzahl, Summe der Dauern, längster Zyklus, größtes Intervall, Klassen (oder None)
                # (Fenster zählt zum Tag seiner Zeile)
                z = zyklen.setdefault(m[1][:10], [0, 0, 0, None, None])
                n = int(m[2])
                z[0] += n
                z[1] += n * int(m[3])
                z[2] = max(z[2], int(m[4]))
                if m[5]:
                    z[3] = max(z[3] or 0, int(m[5]))
                if m[6]:
                    k = [int(x) for x in m[6].split("/")]
                    z[4] = [a + b for a, b in zip(z[4], k)] if z[4] else k
                continue
            m = R_START.search(l)
            if m:
                t = sek(l[1:20])
                if start_t is None or abs(t - start_t) > NEUSTART_ABSTAND_S:
                    ev.append((l[1:20], "neustarts"))
                    pause = 0
                start_t, start_text = t, l[1:20]
                s = R_SOLL_START.search(l)
                if s:
                    soll = int(s[1])
                s = R_GERAETE.search(l)
                if s:
                    anzahl, max_je = int(s[1]), {}
                continue
            m = R_MAXOUT.search(l)
            if m:
                max_je[int(m[1])] = int(m[2])
                if anzahl and len(max_je) == anzahl:     # nur mit allen Geräten; fehlt eine Zeile, gilt der alte Wert
                    max_w = sum(max_je.values()) or None
                continue
            m = R_SOLL_KVS.search(l)
            if m:
                soll = int(m[2])
                continue
            if "Sparmodus" in l:
                s = R_SPAR.search(l)
                if s:
                    pause = int(s[1] or s[2])
                elif "Sparmodus aus" in l or "Sparmodus beendet" in l:
                    pause = 0
            for key, text in EREIGNISSE:
                if text in l:
                    ev.append((l[1:20], key))
                    break
    ende = {"pause": pause, "soll": soll, "start": start_text, "max_w": max_w}
    return netz, dev, ev, takte, gespart, zyklen, ende


def auswerten(pfad, zustand):
    """Wertet ein Log aus. Ergebnis enthält nur Summen/Zählungen je Tag, aus denen sich alles exakt zusammensetzen lässt."""
    netz, dev, ev, takte, gespart, zyklen, zustand_ende = lesen(pfad, zustand)
    erg = {"zustand_ende": zustand_ende, "geraete": [], "takt": None, "tage": {}, "verlauf": None, "profil": [], "soc_hist": {}}
    if not netz:
        return erg
    # Takte (Netzsaldo-Zeilen) und Gerätezeilen nach Zeit, bei gleicher Zeit in Logreihenfolge
    n = sorted(((t, w, ist, soll, nr, max_w) for nr, (t, w, ist, soll, max_w) in enumerate(netz)), key=lambda z: z[0])
    soc_float = any(z[2] is None for z in dev)        # wie bisher: mit "SOC n/a" im Log sind SOC-Werte Kommazahlen
    d = sorted(dev, key=lambda z: z[0])

    im_log = []
    for z in d:
        if z[1] not in im_log:
            im_log.append(z[1])
    geraete = [g for g in GERAETE if g in im_log] if GERAETE else im_log
    d = [z for z in d if z[1] in geraete]
    erg["geraete"] = im_log if not GERAETE else geraete
    je_geraet = {g: [z for z in d if z[1] == g] for g in geraete}

    # 15-Minuten-Verlauf (alle Geräte dieses Logs; Auswahl beim Zusammensetzen)
    def fenster(zeilen, spalte):
        g = {}
        for z in zeilen:
            if z[spalte] is not None:
                g.setdefault(viertel(z[0]), []).append(z[spalte])
        return {k: sum(v) / len(v) for k, v in g.items()}
    spalten = {"netzsaldo_w": fenster(n, 1), "speicher_w": fenster(n, 2)}
    for g in geraete:
        spalten["soc:" + g] = fenster(je_geraet[g], 2)       # Gerätename unverändert, siehe oben
        spalten["ausgang:" + g] = fenster(je_geraet[g], 3)
    von, bis = viertel(n[0][0]), viertel(n[-1][0])
    raster = [m for m in range(von, bis + 1, 15) if any(m in werte for werte in spalten.values())]
    erg["verlauf"] = {"t": [viertel_text(m) for m in raster]}
    erg["verlauf"].update({c: [json_wert(werte.get(m)) for m in raster] for c, werte in spalten.items()})

    # Tageswerte
    t_s = [sek(z[0]) for z in n]
    takt = taktlaenge(t_s)
    erg["takt"] = takt
    dts = dauer_h(t_s, takt)
    # Aktivzeit gesamt: Takte, in denen mindestens ein Gerät selbst >= AKTIV_SCHWELLE_W abgibt
    # (nicht über die Ist-Summe: lädt ein anderes Gerät gleichzeitig, wäre die Summe zu klein)
    aktiv_nr = {z[4] for z in d if z[3] >= AKTIV_SCHWELLE_W}
    tage_n = {}
    grenzen = {}                                         # je (Tag, Startblock) nur einmal bestimmen
    for z, dth in zip(n, dts):
        w, ist, soll, nr = z[1], z[2], z[3], z[4]
        x = tage_n.setdefault(z[0][:10], {"bezug": [], "einsp": [], "b_leer": [], "b_rest": [], "akt": [], "dt": [],
                                          "soll": [], "abw": [], "satt": 0})
        gk = (z[0][:10], z[5])
        if gk not in grenzen:
            grenzen[gk] = satt_grenze(*gk)
        satt = grenzen[gk]
        x["satt"] = max(x["satt"], satt)
        bezug = max(w, 0) * dth / 1000
        b_leer = bezug if ist < LEER_SCHWELLE_W else 0
        x["bezug"].append(bezug)
        x["einsp"].append(max(-w, 0) * dth / 1000)
        x["b_leer"].append(b_leer)
        x["b_rest"].append(bezug - b_leer)
        x["akt"].append(dth if nr in aktiv_nr else 0)
        x["dt"].append(dth)
        x["soll"].append(soll)
        if LEER_SCHWELLE_W < ist < satt:  # Regelgüte gegen den in jedem Takt gültigen Sollwert
            x["abw"].append(w - soll)
    geraet_tag = {}
    for g in geraete:
        gz = je_geraet[g]
        a = {}
        for z, dth in zip(gz, dauer_h([sek(z[0]) for z in gz], takt)):
            y = a.setdefault(z[0][:10], {"ent": [], "lad": [], "akt": [], "soc": []})
            y["ent"].append(max(z[3], 0) * dth / 1000)
            y["lad"].append(max(-z[3], 0) * dth / 1000)
            y["akt"].append(dth if z[3] >= AKTIV_SCHWELLE_W else 0)
            if z[2] is not None:
                y["soc"].append(z[2])
        geraet_tag[g] = a
    ec = {}
    for t, k in ev:
        ec[(t[:10], k)] = ec.get((t[:10], k), 0) + 1
    for tag in sorted(tage_n):
        x = tage_n[tag]
        abw = x["abw"]
        eintrag = {"netzbezug_kwh": summe(x["bezug"]), "einspeisung_kwh": summe(x["einsp"]),
                   "bezug_speicher_aus_kwh": summe(x["b_leer"]), "bezug_regelrest_kwh": summe(x["b_rest"]),
                   "aktiv_gesamt_h": summe(x["akt"]), "erfasst_h": summe(x["dt"]),
                   "sollwert_min_w": float(min(x["soll"])), "sollwert_max_w": float(max(x["soll"])),
                   "regel_im_band_pct": sum(1 for v in abw if abs(v) <= BAND_W) / len(abw) * 100 if abw else None,
                   "regel_median_abw_w": median(abs(v) for v in abw),
                   "regel_versatz_w": median(abw), "regel_grenze_w": float(x["satt"])}
        eintrag["takte"] = takte.get(tag, 0)
        eintrag["gespart"] = gespart.get(tag, 0)
        eintrag["zyklen"] = zyklen.get(tag)
        eintrag["ereignisse"] = {k: ec[(t, k)] for t, k in sorted(ec) if t == tag}
        eintrag["geraete"] = {}
        for g, a in geraet_tag.items():
            if tag in a:
                y = a[tag]
                smin = min(y["soc"]) if y["soc"] else None
                smax = max(y["soc"]) if y["soc"] else None
                if soc_float:
                    smin, smax = json_wert(smin), json_wert(smax)
                eintrag["geraete"][g] = {"ent": summe(y["ent"]), "lad": summe(y["lad"]), "akt": summe(y["akt"]),
                                         "smin": smin, "smax": smax}
        erg["tage"][tag] = eintrag

    # Tagesprofil-Bausteine: Summen je Tag und Stunde, SOC-Häufigkeiten je Tag/Gerät/Stunde
    prof = {}
    for z in n:
        p = prof.setdefault((z[0][:10], int(z[0][11:13])), [0, 0, 0])
        p[0] += z[1]
        p[1] += z[2]
        p[2] += 1
    erg["profil"] = [[t, h, p[0], p[1], p[2]] for (t, h), p in sorted(prof.items())]
    hist = {}
    for z in d:
        if z[2] is not None:
            k = (z[0][:10], z[1], int(z[0][11:13]), z[2])
            hist[k] = hist.get(k, 0) + 1
    for (tag, g, h, soc), anz in sorted(hist.items()):
        erg["soc_hist"].setdefault(tag, {}).setdefault(g, {}).setdefault(str(h), {})[str(soc)] = anz
    return erg


# ============================================================================ Zwischenspeicher
def cache_pfad(st):
    return os.path.join(CACHE, st + ".json")


def cache_lesen(st):
    try:
        with open(cache_pfad(st), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def cache_schreiben(st, inhalt):
    os.makedirs(CACHE, exist_ok=True)
    tmp = cache_pfad(st) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(inhalt, fh, separators=(",", ":"))
    os.replace(tmp, cache_pfad(st))


def archiv_lesen(vorhanden):
    """Tagesergebnisse aus ARCHIV als [(Stamm, Ergebnis)], ohne Tage, deren Log noch da ist. Sie werden
    genommen, wie sie sind: Ohne Log lassen sie sich nicht neu rechnen, auch nicht mit neuen Einstellungen."""
    out = []
    for pfad in sorted(glob.glob(os.path.join(glob.escape(ARCHIV), "*.json"))):
        st = os.path.basename(pfad)[:-5]
        if st in vorhanden:
            continue
        try:
            with open(pfad, encoding="utf-8") as fh:
                c = json.load(fh)
            if all(k in c for k in ("tage", "geraete", "takt", "verlauf", "profil", "soc_hist", "zustand_ende")):
                out.append((st, c))
                continue
        except (OSError, ValueError):
            pass
        print("Warnung: Archivdatei nicht lesbar, Tag fehlt im Bericht:", os.path.basename(pfad))
    return out


def quelle_info(pfad):
    s = os.stat(pfad)
    return {"datei": os.path.basename(pfad), "groesse": s.st_size, "mtime": s.st_mtime}


def logs_finden(logdir):
    """Je Stamm genau eine Quelle; liegen .log und .log.gz nebeneinander, gilt das ungepackte."""
    quellen = {}
    for f in glob.glob(os.path.join(logdir, LOG_MUSTER + ".gz")) + glob.glob(os.path.join(logdir, LOG_MUSTER)):
        quellen[stamm(f)] = f            # .log überschreibt .log.gz
    return [quellen[k] for k in sorted(quellen)]


def alle_auswerten(dateien, neu, archiv=()):
    fa = fingerabdruck()
    if neu and os.path.isdir(CACHE):
        shutil.rmtree(CACHE)
        print("Zwischenspeicher verworfen – alles wird neu ausgewertet")
    ergebnisse, gelesen, zustand = [], 0, zustand_anfang()
    quellen = [(stamm(f), f, None) for f in dateien] + [(st, None, c) for st, c in archiv]
    for st, f, c in sorted(quellen, key=lambda q: q[0]):
        if f is None:                                    # aus dem Archiv, Log gibt es nicht mehr
            ergebnisse.append((None, c))
            zustand = c["zustand_ende"]
            continue
        info = quelle_info(f)
        c = cache_lesen(st)
        gueltig = (c is not None and c.get("fingerabdruck") == fa and c.get("zustand_start") == zustand
                   and c.get("quelle") == info)
        if not gueltig:
            erg = auswerten(f, zustand)
            c = {"fingerabdruck": fa, "zustand_start": zustand, "quelle": info, **erg}
            cache_schreiben(st, c)
            gelesen += 1
        ergebnisse.append((f, c))
        zustand = c["zustand_ende"]
    print(f"{len(dateien)} Logs: {gelesen} neu ausgewertet, {len(dateien) - gelesen} aus dem Zwischenspeicher"
          + (f", dazu {len(archiv)} Tage aus dem Archiv" if archiv else ""))
    return ergebnisse


# ============================================================================ Packen
def packen(pfad):
    """pfad.log -> pfad.log.gz; Original erst löschen, wenn der Inhalt der gepackten Datei geprüft ist."""
    ziel, tmp = pfad + ".gz", pfad + ".gz.tmp"
    h1 = hashlib.sha256()
    with open(pfad, "rb") as src, gzip.open(tmp, "wb", compresslevel=9) as dst:
        for block in iter(lambda: src.read(1 << 20), b""):
            h1.update(block)
            dst.write(block)
    h2 = hashlib.sha256()
    with gzip.open(tmp, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h2.update(block)
    if h1.digest() != h2.digest():
        os.remove(tmp)
        return None
    s = os.stat(pfad)
    os.replace(tmp, ziel)
    os.utime(ziel, (s.st_atime, s.st_mtime))
    os.remove(pfad)
    return ziel


def alte_logs_packen(ergebnisse):
    if not LOGS_PACKEN:
        return
    jetzt, gepackt, vorher, nachher = time.time(), 0, 0, 0
    for f, c in ergebnisse[:-1]:                         # das jüngste Log bleibt ungepackt
        if f is None or f.endswith(".gz") or jetzt - os.path.getmtime(f) < 600:
            continue                                     # schon gepackt oder vor < 10 min noch beschrieben
        groesse = os.path.getsize(f)
        ziel = packen(f)
        if ziel is None:
            print("Warnung: Prüfung beim Packen fehlgeschlagen, Original bleibt:", os.path.basename(f))
            continue
        c["quelle"] = quelle_info(ziel)                  # Zwischenspeicher bleibt gültig
        cache_schreiben(stamm(f), c)
        gepackt += 1
        vorher += groesse
        nachher += os.path.getsize(ziel)
    if gepackt:
        print(f"{gepackt} Logs gepackt: {vorher / 1e6:.1f} MB -> {nachher / 1e6:.1f} MB")


# ============================================================================ Zusammensetzen
def zusammensetzen(ergebnisse):
    tage_roh, verlauf, profil, soc_hist, im_log, takte_s = {}, [], [], {}, [], []
    for _, c in ergebnisse:
        tage_im = [t for t in c["tage"] if im_zeitraum(t)]
        if not tage_im:
            continue
        for t in tage_im:
            if t in tage_roh:
                print("Warnung: Tag", t, "kommt in mehreren Logs vor – es zählt das spätere")
            tage_roh[t] = c["tage"][t]
        im_log += [g for g in c["geraete"] if g not in im_log]
        takte_s.append(c["takt"])
        verlauf.append(c["verlauf"])
        profil += [z for z in c["profil"] if im_zeitraum(z[0])]
        for t in tage_im:
            if t in c["soc_hist"]:
                soc_hist[t] = c["soc_hist"][t]
    if not tage_roh:
        sys.exit(f"Keine Takte im Zeitraum {ZEITRAUM_VON or 'Anfang'} bis {ZEITRAUM_BIS or 'Ende'}")
    if GERAETE:
        fehlt = [g for g in GERAETE if g not in im_log]
        if fehlt:
            print("Hinweis: nicht im Log/Zeitraum gefunden:", ", ".join(fehlt))
        geraete = list(GERAETE)
    else:
        geraete = im_log
    if not geraete:
        sys.exit("Keine Gerätezeilen im Log gefunden")
    keys = schluessel(geraete)
    print("Geräte:", ", ".join(f"{g} ({k})" if g != k else g for g, k in zip(geraete, keys)))
    if not TAKT_S:
        print(f"Takt: {median(takte_s):.1f} s (aus dem Log)")
    # Zeitraum je Gerät: erster und letzter Tag mit Gerätezeilen (für den Hinweis im Bericht)
    da = {g: sorted(t for t, x in tage_roh.items() if g in x["geraete"]) for g in geraete}
    csv_schreiben("geraete.csv", ["name", "key", "von", "bis"],
                  [[g, k, da[g][0] if da[g] else "", da[g][-1] if da[g] else ""] for g, k in zip(geraete, keys)])
    alle_tage = sorted(tage_roh)
    for g in geraete:
        if da[g] and (da[g][0] != alle_tage[0] or da[g][-1] != alle_tage[-1]):
            print(f"Hinweis: {g} kommt nur von {da[g][0]} bis {da[g][-1]} im Log vor – an den anderen Tagen bleiben seine Spalten leer")

    # ------------------------------------------------ verlauf_15min.csv
    umbenennen = {**{"soc:" + g: "soc_" + k for g, k in zip(geraete, keys)},
                  **{"ausgang:" + g: "ausgang_" + k + "_w" for g, k in zip(geraete, keys)}}
    spalten = ["t", "netzsaldo_w", "speicher_w"] + [c for k in keys for c in ("soc_" + k, "ausgang_" + k + "_w")]
    # Wie bis 1.9.x: Ist eine Spalte in einem Log durchgehend leer, bleibt sie in der CSV ungerundet
    ungerundet = set()
    zeilen = []
    for v in verlauf:
        cols = {umbenennen.get(c, c): werte for c, werte in v.items()}
        for c, werte in cols.items():
            if c != "t" and c in spalten and all(x is None for x in werte):
                ungerundet.add(c)
        for i, t in enumerate(v["t"]):
            if not im_zeitraum(t[:10]):
                continue
            z = [t] + [cols[c][i] if c in cols else None for c in spalten[1:]]
            if any(x is not None for x in z[1:]):
                zeilen.append(z)
    zeilen = [[x if (j == 0 or spalten[j] in ungerundet) else runden(x, 1) for j, x in enumerate(z)] for z in zeilen]
    csv_schreiben("verlauf_15min.csv", spalten, zeilen)

    # ------------------------------------------------ tage.csv
    nan = float("nan")

    def f(x):
        return nan if x is None else float(x)
    zeilen = []
    for t in sorted(tage_roh):
        x = tage_roh[t]
        z = {"tag": t}
        for c in ("netzbezug_kwh", "einspeisung_kwh", "bezug_speicher_aus_kwh", "bezug_regelrest_kwh", "aktiv_gesamt_h"):
            z[c] = f(x[c])
        erfasst = f(x["erfasst_h"])
        lad = 0
        for g, k in zip(geraete, keys):
            a = x["geraete"].get(g)
            z["entladung_" + k + "_kwh"] = f(a["ent"]) if a else nan
            z["soc_min_" + k] = f(a["smin"]) if a else nan
            z["soc_max_" + k] = f(a["smax"]) if a else nan
            z["aktiv_" + k + "_h"] = f(a["akt"]) if a else nan
            lad += a["lad"] if a else 0
        z["netzladen_kwh"] = f(lad)
        for c in ("regel_im_band_pct", "regel_median_abw_w", "regel_versatz_w", "sollwert_min_w", "sollwert_max_w", "regel_grenze_w"):
            z[c] = f(x.get(c))
        for g, k in zip(geraete, keys):
            # Gerät an diesem Tag nicht im Log (noch nicht oder nicht mehr da): leer statt 0
            z["stellbefehle_" + k] = x["ereignisse"].get("stell:" + g, 0) if g in x["geraete"] else None
        for c in EREIGNIS_SPALTEN:
            z[c] = x["ereignisse"].get(c, 0)
        zy = x.get("zyklen")
        z["zyklus_avg_ms"] = f(round(zy[1] / zy[0])) if zy and zy[0] else nan
        z["zyklus_max_ms"] = f(zy[2]) if zy and zy[0] else nan
        z["zyklus_interval_ms"] = f(zy[3]) if zy and zy[0] and len(zy) > 3 else nan
        kl = zy[4] if zy and len(zy) > 4 else None
        for i in range(ZYK_KLASSEN):
            z[f"zyklus_k{i}"] = kl[i] if kl else None   # leer bei Logs vor Controller 5.3.6
        ent = 0
        for k in keys:                                   # nur vorhandene Geräte
            e = z["entladung_" + k + "_kwh"]
            ent = ent + (0.0 if math.isnan(e) else e)
        z["entladung_gesamt_kwh"] = float(ent)
        try:
            z["deckung_pct"] = 100 * ent / (ent + z["netzbezug_kwh"])
        except ZeroDivisionError:
            z["deckung_pct"] = nan
        z["takte_gesamt"] = x["takte"]
        z["takte_ohne_abfrage"] = x["gespart"]
        z["takte_mit_abfrage"] = x["takte"] - x["gespart"]
        z["spar_anteil_pct"] = runden(100 * x["gespart"] / x["takte"], 1) if x["takte"] else nan
        # voller Tag = mindestens VOLLER_TAG_H Stunden erfasst (kurze Ausfälle zählen nicht)
        z["vollstaendig"] = int(erfasst >= VOLLER_TAG_H)
        zeilen.append(z)
    # Regelgüte bleibt leer, wenn an dem Tag kein Speicher im Regelbereich war (sonst sähe es nach 0 % aus);
    # Zyklusdauer bleibt leer bei Logs ohne Stundenzeile (Controller vor 5.2.6); Spalten der Einzelgeräte
    # bleiben leer, wenn das Gerät an dem Tag nicht im Log war. Alle anderen Lücken werden 0.
    regel = ["regel_im_band_pct", "regel_median_abw_w", "regel_versatz_w", "regel_grenze_w", "zyklus_avg_ms", "zyklus_max_ms",
             "zyklus_interval_ms"] + [f"zyklus_k{i}" for i in range(ZYK_KLASSEN)]
    geraet_spalten = [c for k in keys for c in ("entladung_" + k + "_kwh", "soc_min_" + k, "soc_max_" + k,
                                                 "aktiv_" + k + "_h", "stellbefehle_" + k)]
    offen = set(regel + geraet_spalten)
    ganz = set(EREIGNIS_SPALTEN + ["stellbefehle_" + k for k in keys] + [f"zyklus_k{i}" for i in range(ZYK_KLASSEN)]
               + ["takte_gesamt", "takte_ohne_abfrage", "takte_mit_abfrage", "vollstaendig"])
    tspalten = ["tag", "vollstaendig"] + [c for c in zeilen[0] if c not in ("tag", "vollstaendig")]
    tage_tab = []
    for z in zeilen:
        r = []
        for c in tspalten:
            x = z[c]
            if c not in offen and isinstance(x, float) and math.isnan(x):
                x = 0.0
            if c not in ganz and c != "tag" and isinstance(x, float):
                x = runden(x, 2)
            r.append(x)
        tage_tab.append(r)
    csv_schreiben("tage.csv", tspalten, tage_tab)
    voll_tage = {z["tag"] for z in zeilen if z["vollstaendig"] == 1}

    # ------------------------------------------------ tagesprofil.csv (nur volle Tage)
    p = [z for z in profil if z[0] in voll_tage]
    stunden = sorted({z[1] for z in p})
    je_h = {h: [z for z in p if z[1] == h] for h in stunden}
    H = {h: {} for h in stunden}
    for h, zz in je_h.items():
        anz = sum(z[4] for z in zz)
        H[h]["netzsaldo_w"] = runden(sum(z[2] for z in zz) / anz, 1)
        H[h]["speicher_w"] = runden(sum(z[3] for z in zz) / anz, 1)
    # Leistung: erst Stundenmittel je Tag, dann Verteilung über die Tage (Rohwerte wären von kurzen Lastspitzen geprägt)
    for j, name in ((2, "netzsaldo"), (3, "speicher")):
        for q in PROFIL_PERZENTILE:
            for h, zz in je_h.items():
                H[h][f"{name}_p{q}_w"] = runden(quantil_gruppe(sorted(z[j] / z[4] for z in zz), q / 100), 1)
    for h, zz in je_h.items():
        H[h]["tage"] = len(zz)
    pspalten = (["stunde", "netzsaldo_w", "speicher_w"]
                + [f"{name}_p{q}_w" for name in ("netzsaldo", "speicher") for q in PROFIL_PERZENTILE] + ["tage"])
    # SOC: Verteilung über alle Takte dieser Stunde an allen vollen Tagen – exakt aus den Häufigkeiten
    for gname, k in zip(geraete, keys):
        werte = {}
        for t in voll_tage:
            for h, zaehl in soc_hist.get(t, {}).get(gname, {}).items():
                ziel = werte.setdefault(int(h), {})
                for soc, anz in zaehl.items():
                    ziel[int(soc)] = ziel.get(int(soc), 0) + anz
        for h in stunden:
            zaehl = werte.get(h)
            if not zaehl:
                H[h]["soc_min_" + k] = H[h]["soc_max_" + k] = None
                for q in PROFIL_PERZENTILE:
                    H[h][f"soc_p{q}_" + k] = None
                continue
            soc = sorted(zaehl)
            grenzen, lauf = [], 0
            for v in soc:
                lauf += zaehl[v]
                grenzen.append(lauf)

            def wert_an(i, soc=soc, grenzen=grenzen):
                for v, g in zip(soc, grenzen):
                    if i < g:
                        return v
                return soc[-1]
            H[h]["soc_min_" + k], H[h]["soc_max_" + k] = float(soc[0]), float(soc[-1])
            for q in PROFIL_PERZENTILE:
                H[h][f"soc_p{q}_" + k] = runden(quantil_serie(wert_an, lauf, q / 100), 1)
        pspalten += ["soc_min_" + k, "soc_max_" + k] + [f"soc_p{q}_" + k for q in PROFIL_PERZENTILE]
    csv_schreiben("tagesprofil.csv", pspalten, [[h] + [H[h].get(c) for c in pspalten[1:]] for h in stunden])

    # Grenze „am Leistungslimit“ (neuester Tag) und Hinweis, wenn ein fester Wert nicht zu den Geräten passt
    startblock = ergebnisse[-1][1]["zustand_ende"].get("max_w")
    grenze = zeilen[-1]["regel_grenze_w"]
    print(f"Regelgüte bis {grenze:.0f} W Ist-Summe ({satt_herkunft(zeilen[-1]['tag'], grenze, startblock)})")
    summe_w = KONFIG[-1][1] if KONFIG else startblock
    if SATT_SCHWELLE_W is not None and summe_w and SATT_SCHWELLE_W != summe_w - SATT_ABSTAND_W:
        print(f"Hinweis: SATT_SCHWELLE_W steht fest auf {SATT_SCHWELLE_W} W, zur Gerätekonfiguration ({summe_w} W) passen "
              f"{summe_w - SATT_ABSTAND_W} W – null in {os.path.basename(CONFIG)} stellt auf automatisch")

    # ------------------------------------------------ tagesstunden.csv (Bausteine des Tagesprofils je Tag, nur volle Tage)
    def haeufig(tag, g, h):
        """SOC-Häufigkeiten als "SOC:Anzahl SOC:Anzahl", nach SOC sortiert."""
        z = soc_hist.get(tag, {}).get(g, {}).get(str(h), {})
        return " ".join(f"{s}:{z[s]}" for s in sorted(z, key=int))
    csv_schreiben("tagesstunden.csv", ["tag", "stunde", "netzsaldo_summe", "speicher_summe", "takte"] + ["soc_" + k for k in keys],
                  [[t, h, a, b, anz] + [haeufig(t, g, h) for g in geraete] for t, h, a, b, anz in sorted(p)])

    # Kurzübersicht in der Konsole
    kurz = ["tag", "vollstaendig", "netzbezug_kwh", "entladung_gesamt_kwh", "sollwert_max_w", "regel_im_band_pct",
            "nicht_erreichbar", "neustarts", "spar_anteil_pct"]
    tab = [[csv_wert(r[tspalten.index(c)]) or "NaN" for c in kurz] for r in tage_tab]
    breite = [max([len(c)] + [len(z[i]) for z in tab]) for i, c in enumerate(kurz)]
    print(" ".join(c.rjust(b) for c, b in zip(kurz, breite)))
    for z in tab:
        print(" ".join(x.rjust(b) for x, b in zip(z, breite)))
    # Plausibilität: Im Regelbetrieb sollte der Netzsaldo im Median nahe am Sollwert liegen.
    # Weicht er stark ab, wurde womöglich eine Sollwert-Änderung im Log verschluckt.
    for r in tage_tab:
        z = dict(zip(tspalten, r))
        v = z["regel_versatz_w"]
        if not math.isnan(v) and abs(v) > BAND_W / 2:
            print(f"Hinweis {z['tag']}: Netzsaldo liegt im Regelbetrieb im Median {v:+.0f} W neben dem Sollwert "
                  f"({z['sollwert_min_w']:.0f}–{z['sollwert_max_w']:.0f} W) – Sollwert-Änderung im Log verschluckt?")
    if voll_tage:
        print(f"Volle Tage im Zeitraum: {min(voll_tage)} bis {max(voll_tage)} ({len(voll_tage)})")
    print("Geschrieben nach", ARBEIT)


def main():
    print(f"Auswertung Zendure-Speicher v{VERSION}")
    logdir, neu = argumente()
    if EIGENER_ORDNER:
        print("Arbeitsordner:", ARBEIT)
    dateien = logs_finden(logdir)
    # Archiv nur zu den eigenen Logs: ein Log-Ordner als Parameter wird für sich ausgewertet
    fremd = os.path.abspath(logdir) != os.path.abspath(LOG_ORDNER or (os.path.join(ARBEIT, "logs") if EIGENER_ORDNER
                                                                      else os.path.dirname(HIER)))
    archiv = [] if fremd else archiv_lesen({stamm(f) for f in dateien})
    if not dateien and not archiv:
        sys.exit(f"Keine Logs nach Muster {LOG_MUSTER} (auch .gz) gefunden in {logdir}")
    os.makedirs(ARBEIT, exist_ok=True)
    ergebnisse = alle_auswerten(dateien, neu, archiv)
    zusammensetzen(ergebnisse)
    alte_logs_packen(ergebnisse)

    # ------------------------------------------------ bericht.html
    sys.path.insert(0, HIER)
    import bericht
    bericht.erzeugen(ARBEIT)


if __name__ == "__main__":
    main()
