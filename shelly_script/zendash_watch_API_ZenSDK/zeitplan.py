# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
zeitplan.py - Lade- und Entlade-Zeitplan fuer den Zendure Dashboard Proxy
==========================================================================
Optionales Modul neben zendure_proxy.py (wie ts_bridge.py). Fehlt die
Datei, laeuft der Proxy ohne Zeitplan weiter.

Ein gemeinsamer Plan fuer alle Geraete: In den Entladefenstern darf
entladen werden, ausserhalb ist Entladen gesperrt. Jedes Fenster hat eine
Betriebsart (ab 5.6.0):
  zero   - Nulleinspeisung (Regelung nach Zaehler), zdmc_dischargeFixed 0
  fixed  - Entladen mit fester Leistung, zdmc_dischargeFixed = power (W)
  charge - Laden aus dem Netz mit maxInputPower je Geraet (ab 6.2.0),
           optional bis soc (%) und mit chargePower (W je Geraet, ab 6.5.0;
           hoechstens maxInputPower des Geraets). Entladen ist im
           Ladefenster gesperrt.

Ladefenster (ab 6.2.0) - wie "Manuelles Laden" im Dashboard:
  - Start am Fensterbeginn: je Geraet ein eigener kvs_set_api-Aufruf mit
    dischargeAllowed 0, reverse 0, inputLimit = chargePower bzw.
    maxInputPower (das kleinere), nacheinander
    mit Pause (wie das Dashboard). zendash merkt sich dabei den Vorzustand
    (preManual). Laedt ein Geraet nach einem Startversuch, gilt das als
    Start des Plans, auch wenn die Antwort verloren ging (ab 6.2.1).
  - Kommt ein Start nur teilweise an und wird nicht mehr nachgeholt (Ziel
    erreicht, Fensterende, Plan aus), setzt der Proxy Netzladen und
    Ladeleistung auf den Stand vor dem Versuch zurueck (ab 6.2.1).
  - Nicht gestartet wird, wenn das Geraet schon manuell laedt, voll ist
    (socLimit 1) oder den Ziel-SoC erreicht hat. Offline: Start, sobald es
    im Fenster wieder erreichbar ist.
  - Ende: Ziel-SoC erreicht oder Fensterende -> nur inputLimit 0, zendash
    stellt reverse/dischargeAllowed aus preManual her. Gilt danach keine
    Entladefreigabe (Ladefenster laeuft noch oder es folgt eine Sperre),
    geht dischargeAllowed 0 gleich mit. socLimit 1 beendet zendash selbst
    (Auto-Stop). Danach greift der Entladeplan fuer das Geraet wie an
    einer Planzeit.
  - Wird chargePower bei laufendem Ladefenster geaendert und gespeichert,
    schreibt der Proxy je Geraet nur das neue inputLimit (ab 6.5.0).
  - Beendet jemand das Laden von Hand, startet der Plan es in diesem
    Fenster nicht neu. Nach einem Neustart des Proxys mitten im Fenster
    wird ein laufendes Laden uebernommen und beendet, aber keins gestartet.
Geschaltet wird ueber das Shelly-Script (kvs_set_api, Keys
zdmc_devN_dischargeAllowed und zdmc_dischargeFixed, im Ladefenster auch
zdmc_devN_reverse und zdmc_devN_inputLimit) - an den Shelly-Scripten
selbst aendert sich nichts. Die Fix-Leistung ist ein gemeinsamer Wert: Der
Regler verteilt sie auf alle Geraete, die entladen duerfen.

Schreiben: Der Plan haelt einen Sollzustand und vergleicht ihn mit config_api.
Nur Abweichungen gehen raus, alle in einem kvs_set_api-Aufruf (Reihenfolge:
erst sperren, dann Fix-Leistung, zuletzt freigeben). Schlaegt das fehl oder
kommt nur ein Teil an, liest der naechste Takt frisch und schreibt den Rest.

Regeln (je Geraet):
  - Geschaltet wird nur zu den Planzeiten (Flanke). Was dazwischen von Hand
    umgestellt wird, bleibt bis zum naechsten Wechsel stehen.
  - Sperren klappt immer.
  - Freigeben nur, wenn die schwaechste Zelle ueber minVoltReset des
    Watchdogs liegt (sonst ist dessen Unterspannungssperre noch nicht wieder
    scharf). Sonst neuer Versuch alle zwei Minuten, solange das Fenster offen ist.
  - Der Zeitplan braucht den Watchdog (watchdog.enabled) und schaltet nur
    Geraete mit watch:true. Er liest dessen Werte mit (status_api?bg=read,
    kein eigener Poll der Speicher); geprueft wird alle zwei Minuten, an den
    Planzeiten sofort.
  - Manuelles Laden (dischargeAllowed 0, reverse 0, inputLimit > 0): Der
    Plan laesst das Geraet in Ruhe, solange es laeuft. Danach (ab 5.6.0)
    uebernimmt er sofort wieder, wenn der Schalter auf dem Planstand steht,
    sonst gilt "von Hand" bis zum naechsten Wechsel.
  - Voller Akku (socLimit 1) waehrend einer Plansperre: freigeben nur, wenn
    ALLE Geraete des Reglers voll sind (ab 9.2.2, #214) - dann verbietet der
    Regler das Einspeisen (gridReverse 2) und PV kaeme sonst nicht ins Haus.
    Ist nur eines voll, bleibt es gesperrt: die Firmware leitet PV durch,
    der Export laedt das andere Geraet. Wieder gesperrt wird je Geraet, wenn
    es nicht mehr voll ist und sein Akku mehr als FULL_RELOCK_W abgibt.
  - Jeder Wechsel der Betriebsart ist ein Planwechsel (auch fix 800 W ->
    Nulleinspeisung oder 800 W -> 200 W).
  - Fix-Leistung von Hand (Dashboard) verstellt: gilt bis zum naechsten
    Wechsel; wieder auf den Planwert gestellt, uebernimmt der Plan erneut.
  - Nach einem Neustart des Proxys greift der Plan beim naechsten Wechsel,
    nach dem Speichern eines geaenderten Plans sofort.

minSoc-Reserve (minSoC je Kalendermonat):
  - Im Plan unter "minSoc": {"enabled", "values": [12 Werte Jan..Dez in %]}.
    Ein Wert fuer alle Geraete, unabhaengig vom Ein/Aus des Zeitplans und
    ohne Watchdog-Bedingung. Gepflegt auf /zeitplan.
  - Geschrieben werden die bestehenden KVS-Keys zdmc_devN_minSoc ueber
    kvs_set_api; das Regel-Script uebernimmt sie wie eine Reserve-Aenderung
    aus dem Dashboard aufs Geraet. An den Shelly-Scripten aendert sich nichts.
  - Flanke wie beim Zeitplan: Monatswechsel, Einschalten, Speichern
    geaenderter Werte, Proxy-Start nach verpasstem Monatswechsel (der
    zuletzt angewendete Monat steht in MINSOC_STATE_FILE). Dazwischen wird
    nichts geschrieben - eine Reserve von Hand bleibt bis zum naechsten
    Monatswechsel stehen.
  - Taeglicher Abgleich zum Sonnenuntergang (Standort des Shellys ueber
    location() vom Proxy, gleiche Formel wie im Dashboard; ohne Standort
    SUNSET_FALLBACK_MIN): config_api lesen, nur abweichende Geraete
    schreiben. Eine Reserve von Hand gilt also bis zum naechsten Abgleich.
  - Nie gleichzeitig: laeuft im selben Thread wie der Zeitplan, nicht in
    einem Takt, in dem der Zeitplan geschrieben hat, und hoechstens EIN
    Geraet je Takt (eine Minute Abstand). So schreibt das Regel-Script nie
    zwei SolarFlows gleichzeitig wegen der minSoc-Reserve.
  - Jeder Schritt steht im Log ([zeitplan] minSoc-Reserve ...).

Kaelte-Weckruf (ab 7.4.0):
  - Im Plan unter "coldKick": {"enabled", "inputLimit" (W), "maxHours",
    "sunOffset" (min, ab 7.5.0), "devices": [ids]}. Standard aus, kein Geraet
    gewaehlt. Unabhaengig vom
    Ein/Aus des Zeitplans, braucht Watchdog, watch:true und zendash 4.8.0.
  - Anlass: Im Kaelteschutz (is_error 1) laesst z. B. der SolarFlow 2400 Pro
    keine PV zu, also heizt er auch nicht. Kurzes Laden aus dem Netz weckt
    Heizung und PV. acMode 1 mit 0 W reicht dafuer nicht (getestet).
  - Start: isError 1 und packTempLow unter COLD_TEMP_C, zwischen
    Sonnenaufgang + sunOffset und Sonnenuntergang. Nicht bei manuellem Laden,
    Ladefenster, Kalibrierung oder vollem Akku (socLimit 1).
  - Geladen wird wie "Manuelles Laden" mit inputLimit; das Geraet ist so
    lange fuer alle Plaene nicht vorhanden (wie in der Kalibrierung).
  - Ende: isError 0 und heatState 0, beides COLD_CLEAR_MIN durchgehend,
    sonst nach maxHours. Hoechstens COLD_PER_DAY je Geraet und Tag mit
    COLD_PAUSE_MIN Abstand, nach einem Ende von Hand heute keiner mehr.
  - Der Vorzustand der Schalter steht in COLD_FILE: zendash merkt ihn sich
    nur im Arbeitsspeicher und gaebe nach einem Neustart alles frei.

Sonnenfenster (ab 8.0.0):
  - Start und/oder Ende eines Fensters koennen "sunrise"/"sunset" sein,
    mit Versatz fromOffset/toOffset (-60 bis 60 min). Dann hat der Plan
    genau EIN Fenster, ausserhalb gilt outside - so koennen sich Fenster
    nicht ueberschneiden, wenn die Sonnenzeiten uebers Jahr wandern.
  - Nachtfenster (Ende am Folgetag): Start Sonnenuntergang oder ab 12:00
    UND Ende Sonnenaufgang oder bis 12:00. Aufgang wird vor, Untergang nach
    12:00 gehalten - der Start liegt also immer hinter dem Ende.
  - Alles andere endet am selben Tag (z. B. Sonnenuntergang bis
    22:00). Liegt der Start an einem Tag nicht vor dem Ende, gibt es an
    diesem Tag kein Fenster - nie ein Fenster ueber Mitternacht. Wie viele
    Tage im Jahr das sind, zeigt /zeitplan (skip_days).
  - Sonnenzeiten aus dem Standort des Shellys, je Datum einmal berechnet.
    Ein bekannter Standort bleibt gemerkt; ohne Standort Ersatzzeiten
    06:00/18:00 (einmal am Tag im Log). Speichern ohne Standort lehnt der
    Proxy ab.

Massgeblich ist die Uhrzeit des Rechners, auf dem der Proxy laeuft.
Endpunkte (im Proxy verdrahtet): GET /zeitplan (Seite), GET /schedule
(Plan + Zustand), POST /schedule (Plan speichern, nur JSON).
"""

import datetime
import json
import math
import os
import re
import threading
import time
import urllib.error

# Immer gleich APP_VERSION in zendure_proxy.py (ab 6.2.2). Der Proxy meldet
# beim Start, wenn die Dateien aus verschiedenen Versionen stammen.
VERSION = "9.5.1"

SCHEDULE_FILE = "zendure_schedule_config.json"
MINSOC_STATE_FILE = "zendure_minsoc_state.json"   # zuletzt angewendeter Monat
CALIB_FILE = "zendure_calib_state.json"          # laufende Kalibrierung (ab 6.7.0)

PREIS_FILE = "zendure_preis_schalten.json"        # Strompreis steuert: Pause, Aufraeumen (ab 8.8.0)
COLD_FILE = "zendure_coldkick_state.json"        # Kaelte-Weckruf (ab 7.4.0)

LOG = True
_say = print            # vom Proxy gesetzt
_location = None        # vom Proxy gesetzt: () -> {"lat", "lon"}
_get = None             # vom Proxy gesetzt: _get(endpoint, query, timeout) -> bytes
_data_dir = "."

CONFIG_TIMEOUT = 10
STATUS_TIMEOUT = 5
KVS_SET_TIMEOUT = 25
CHECK_S = 120           # zwischen den Planzeiten: so oft pruefen (voll, Zellspannung, Hand)
CACHE_CONFIG_S = 45     # config_api vom Dashboard (alle 32 s) gilt so lange als aktuell
CACHE_EDGE_S = 10       # an einer Planzeit: nur ganz frische config_api nutzen
CACHE_STATUS_S = 30     # status_api vom Dashboard gilt so lange als aktuell
CACHE_IDLE_S = 600      # Plan aus: Geraeteliste nur so oft auffrischen
TICK_OFFSET_S = 3       # Sekunden nach der vollen Minute
MAX_WINDOWS = 20
# Sonnenfenster (ab 8.0.0): Start/Ende zu Sonnenaufgang bzw. -untergang,
# dann genau ein Fenster im Plan. 12:00 trennt Tag- und Nachtfenster.
SUN_TIMES = ("sunrise", "sunset")
WIN_SUN_OFFSET_MAX = 60             # Versatz zum Sonnenstand: +- so viele Minuten
WIN_SUNRISE_FALLBACK_MIN = 6 * 60   # Sonnenfenster ohne Sonnenzeit (kein Standort, Polartag)
WIN_SUNSET_FALLBACK_MIN = 18 * 60
WIN_SUN_ASK_S = 120     # ohne Standort: so oft den Shelly neu fragen (Seite /zeitplan)
NOON = 12 * 60
MAX_DEVICES = 64
MAX_POWER = 20000       # obere Grenze fuer die Fix-Leistung ohne Geraeteliste
MODES = ("zero", "fixed", "charge", "locked")   # locked als Fenster ab 6.6.0
OUTSIDE = ("locked", "zero")  # was ausserhalb der Fenster gilt (ab 6.6.0)
CHARGE_MIN_W = 50       # kleinste Ladeleistung im Ladefenster (ab 6.5.0)
DISCHARGE_MODES = ("zero", "fixed")
# Ab 6.6.1: "laedt nicht mehr" (Ladefenster) bzw. "Schalter von Hand verstellt"
# gilt erst, wenn es so viele Pruefungen hintereinander so aussieht. Eine
# einzelne Fehlantwort (z. B. aelteres zendash, das bei nicht lesbarer KVS
# still die CONFIG-Vorgaben liefert) nimmt dem Plan so nicht das Geraet ab.
# Sofort gilt es bei eindeutigem Signal: Akku voll (socLimit 1, online) bzw.
# Schalter des Geraets in den letzten HAND_S Sekunden im Dashboard geaendert.
CONFIRM_N = 3
HAND_S = 180
CALIB_DAYS_MIN, CALIB_DAYS_MAX = 5, 29   # Abstand der Auto-Kalibrierung (ab 6.7.0)
CALIB_MAX_H = 12        # Sicherheitsabbruch, wenn das Geraet nicht voll wird
CALIB_START_TRIES = 5   # Startversuche, bis aufgegeben wird

# Kaelte-Weckruf (ab 7.4.0)
COLD_TEMP_C = 10        # kuehlstes Pack darunter + is_error 1 = Kaelteschutz (wie Dashboard und Diagnose)
COLD_POWER_W = 50       # Vorgabe fuer inputLimit
COLD_MAX_H = 4          # Vorgabe der Sicherheitsgrenze
COLD_MAX_H_LIMIT = 8    # groesste einstellbare Sicherheitsgrenze
COLD_SUN_OFFSET_MIN = 60    # Vorgabe fuer sunOffset: fruehester Start nach Sonnenaufgang
COLD_SUN_OFFSET_MAX = 60    # groesster einstellbarer Wert
COLD_SUNRISE_FALLBACK_MIN = 8 * 60  # angenommener Sonnenaufgang ohne Standort
COLD_PER_DAY = 2        # Weckrufe je Geraet und Tag
COLD_PAUSE_MIN = 30     # Abstand zwischen zwei Weckrufen
COLD_CLEAR_MIN = 2      # so lange muessen isError und heatState 0 sein

MINSOC_MIN = 10        # wie im Regel-Script
SOC_GAP = 5            # Mindestabstand minSoc/maxSoc, wie im Regel-Script
MINSOC_TRIES = 5       # Versuche je Geraet und Monatswechsel
MINSOC_DEFAULT = [15] * 12
SUNSET_FALLBACK_MIN = 18 * 60   # taeglicher Abgleich ohne Standort
SOCLOG_OFFSET_MIN = 10          # SoC-Aufzeichnung: Sonnenuntergang + so viele Minuten (ab 7.8.0)
SOCLOG_LATE_MIN = 30            # ... spaeter am Tag nicht mehr nachholen
SOCLOG_DAYS = 30                # ... so viele Tage behalten
MONTHS = ("Januar", "Februar", "Maerz", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember")

RE_HHMM = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

# Sonnenfenster (ab 8.0.0): Standort des Shellys und Sonnenzeiten je Datum
_wsun = {
    "loc": None,            # (lat, lon), einmal bekannt bleibt er gemerkt
    "days": {},             # Datum -> (Aufgang, Untergang) oder () bei Polartag/-nacht
    "asked": -1e9,          # monotonic der letzten frischen Standortfrage
    "note": None,           # Datum, an dem die Zeiten von heute geloggt wurden
}

_lock = threading.RLock()
_wake = threading.Event()
_thread = None

PLAN = {"enabled": False, "outside": "locked", "windows": [], "excluded": [],
        "minSoc": {"enabled": False, "values": list(MINSOC_DEFAULT)},
        "calib": {"enabled": False, "start": "01:00", "sun": False, "serial": False, "devices": []},
        "coldKick": {"enabled": False, "inputLimit": COLD_POWER_W, "maxHours": COLD_MAX_H,
                     "sunOffset": COLD_SUN_OFFSET_MIN, "devices": []}}

# Laufzeitzustand, nur im Speicher
_rt = {
    "prev_key": None,       # Planzustand beim letzten Takt ("locked", "zero",
                            # "fixed:800"; None = noch keiner)
    "fixed": {"owned": True, "want": None},   # Fix-Leistung (gemeinsamer Wert)
    "charge": {},           # id -> {"st": wait|run|stop|done} (Ladefenster)
    "write_error": None,    # Schreiben vom Shelly-Script abgelehnt (kein neuer Versuch)
    "apply_now": False,     # nach dem Speichern sofort anwenden
    "devices": {},          # id -> {"owned", "pending", "reason", "want"}
    "cfg": None, "cfg_at": 0.0,
    "status": None, "status_at": 0.0,
    "last_write_at": 0.0,
    "last_run": None, "error": None,
    "last_check": 0.0,      # monotonic des letzten Pruefens
    "no_watchdog": False,   # Watchdog aus: Plan schaltet nicht
    "kvs_bad": None,        # monotonic seit "KVS nicht lesbar" (ab 6.6.1)
    "hand_fix": None,       # monotonic der letzten Fix-Leistung aus dem Dashboard (ab 8.8.0)
    "hand_neu": False,      # Dashboard-Eingabe seit der letzten Pruefung (ab 8.8.0)
    "hand_at": {},          # id -> monotonic der letzten Dashboard-Eingabe (ab 6.6.1)
    "calib_back": set(),    # Kalibrierung bzw. Kaelte-Weckruf vorbei: wie an einer Planzeit schalten (ab 6.7.0)
}

# Auto-Kalibrierung (ab 6.7.0): run und tried/act werden gespeichert
_cal = {
    "run": {},              # id -> {"since": epoch, "phase": start|run, "pre", "handover", "tries", "gone"}
    "tried": {},            # id -> "JJJJ-MM-TT": heute schon gestartet/abgebrochen/gepruefte Huerde
    "act": {},              # id -> "JJJJ-MM-TT": eingeschaltet am (Zaehlbeginn ohne lastFull)
    "noted": {},            # id -> "JJJJ-MM-TT": "wartet" schon gemeldet (nur im Speicher)
    "soc": {},              # id -> [[Datum, SoC, Tage seit voll, Merker], ...] (ab 7.8.0, SOCLOG_DAYS Tage)
}

# Kaelte-Weckruf (ab 7.4.0): run und days werden gespeichert
_cold = {
    "run": {},              # id -> {"since", "phase": start|run|stop, "pre", "why", "tries", "clear", "cw", "fixpre"}
    "days": {},             # id -> {"d": "JJJJ-MM-TT", "n": Weckrufe, "end": epoch, "block": heute keiner mehr}
    "seen": {},             # id -> {"cold", "heat"}: zuletzt protokollierter Zustand
    "why": {},              # id -> Grund, warum (noch) nicht gestartet wird
    "noted": {},            # id -> "JJJJ-MM-TT": "Akku voll" schon gemeldet
    "sun": None,            # (Datum, (von, bis, True)) aus dem Standort
    "last": -1e9,           # monotonic des letzten Pruefens
    "err": False,
}

# Strompreis steuert (ab 8.8.0): preise.py liefert die Betriebsart, tick() setzt sie
# mit dem Ablauf der Fenster um. an, pause, raeum und laden werden gespeichert.
_preis = None               # vom Proxy gesetzt: () -> None (aus) | {"mode": Betriebsart | None}
_pr = {
    "soll": False,          # "Schalten" ist an (auch pausiert): Zeitplan-Fenster ruhen
    "an": False,            # der Preis hat die Geraete uebernommen
    "mode": None,           # zuletzt umgesetzte Betriebsart
    "sb": None,             # Minute, in der zwischen Laden und Entladen gewartet wird
    "pause": None,          # Eingriff von Hand: {"t", "id", "art", "mode"} (art: da|laden|ladeende|fix);
                            # mode: was der Preis beim Eingriff wollte - aendert sich das, endet die Pause
    "nach_pause": False,    # vor dem Laden erst eine Minute Standby (die Geraete waren frei)
    "bis": None,            # voraussichtlich naechster Wechsel des Preisplans (ISO)
    "raeum": None,          # Aufraeumen: {"keep": [ids bleiben, wie sie sind], "neu": noch nicht begonnen}
    "laden": [],            # Geraete, die fuer den Preis laden
    "cnt": {},              # Bestaetigung eines Eingriffs (wie CONFIRM_N)
}

# minSoc-Reserve: Laufzeitzustand ("applied" wird gespeichert)
_ms = {
    "applied": None,        # "JJJJ-MM": zuletzt an allen Geraeten angewendet
    "flank": None,          # "JJJJ-MM": offener Wechsel, wird gerade geschrieben
    "apply_now": False,     # nach Einschalten/Speichern sofort anwenden
    "tries": {},            # id -> Schreibversuche in dieser Flanke
    "skip": set(),          # ids, die in dieser Flanke ausgelassen werden
    "error": None,
    "why": "",              # Anlass der offenen Flanke (fuers Log)
    "quiet": False,         # taeglicher Abgleich: nur melden, wenn geschrieben wird
    "wrote": False,
    "daily": None,          # "JJJJ-MM-TT": Abgleich heute schon begonnen
    "sun": None,            # (Datum, Minute) Sonnenuntergang aus dem Standort
    "sun_note": None,       # Datum, an dem "ohne Standort" gemeldet wurde
}


# ---------------------------------------------------------------
# Hilfen
# ---------------------------------------------------------------
def _log(msg):
    if LOG:
        _say("[zeitplan] " + msg)


def _err(msg):
    _say("[zeitplan] " + msg)


_note = _err            # Schaltvorgaenge: immer ins Log, auch mit -q


def _path():
    return os.path.join(_data_dir, SCHEDULE_FILE)


def _to_min(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _fmt(m):
    m %= 1440
    return "%02d:%02d" % (m // 60, m % 60)


def _prev_day(d):
    return 7 if d == 1 else d - 1


def _is_sun(v):
    return v in SUN_TIMES


def window_sun(w):
    """Fenster mit Sonnenaufgang oder -untergang als Start oder Ende (ab 8.0.0)."""
    return _is_sun(w.get("from")) or _is_sun(w.get("to"))


def plan_sun(plan=None):
    p = plan or PLAN
    return any(window_sun(w) for w in p.get("windows") or [])


def _sun_pair(day_date, loc):
    """(Aufgang, Untergang) in Minuten aus dem Standort, () bei Polartag/-nacht."""
    a, b = sun_minute(day_date, loc[0], loc[1], True), sun_minute(day_date, loc[0], loc[1])
    return (a, b) if a is not None and b is not None else ()


def win_sun(day_date):
    """(Aufgang, Untergang, aus Standort?) in Minuten fuer Sonnenfenster an
    diesem Datum. Rechnet nur mit dem gemerkten Standort (kein Netz), ohne
    Standort bzw. bei Polartag/-nacht die Ersatzzeiten. Aufgang bleibt vor,
    Untergang nach 12:00 - ein Nachtfenster beginnt so immer nach seinem Ende."""
    loc = _wsun["loc"]
    if loc:
        days = _wsun["days"]
        hit = days.get(day_date)
        if hit is None:
            hit = _sun_pair(day_date, loc)
            if len(days) > 16:
                days.clear()
            days[day_date] = hit
        if hit:
            return min(hit[0], NOON - 1), max(hit[1], NOON + 1), True
    return WIN_SUNRISE_FALLBACK_MIN, WIN_SUNSET_FALLBACK_MIN, False


def _win_min(w, key, day_date=None, sun=None):
    """Start (key "from") bzw. Ende ("to") des Fensters als Minute des Tages.
    Sonnenzeiten fuer day_date (None = heute) samt Versatz; sun = (Aufgang,
    Untergang) schon bekannt (Jahresrechnung in skip_days)."""
    v = w[key]
    if not _is_sun(v):
        return _to_min(v)
    rise, sset = sun if sun else win_sun(day_date or _now()[2].date())[:2]
    off = w.get(key + "Offset") or 0
    if v == "sunrise":
        return max(0, min(NOON - 1, rise + off))
    return max(NOON + 1, min(1439, sset + off))


def win_label(w, key):
    """Start/Ende fuers Log: HH:MM oder Sonnenaufgang/-untergang mit Versatz."""
    v = w[key]
    if not _is_sun(v):
        return v
    o = w.get(key + "Offset") or 0
    return ("Sonnenaufgang" if v == "sunrise" else "Sonnenuntergang") + ("%+d min" % o if o else "")


def win_night(w):
    """Sonnenfenster, das am Folgetag endet: Start Sonnenuntergang oder ab
    12:00 und Ende Sonnenaufgang oder bis 12:00. Alle anderen Sonnenfenster
    enden am selben Tag."""
    f, t = w["from"], w["to"]
    return ((f == "sunset" or (not _is_sun(f) and _to_min(f) >= NOON)) and
            (t == "sunrise" or (not _is_sun(t) and _to_min(t) <= NOON)))


def win_today(w, day_date=None, sun=None):
    """(Start, Ende, findet statt?) eines Sonnenfensters an diesem Datum. Ein
    Fenster am selben Tag entfaellt, wenn der Start nicht vor dem Ende liegt."""
    f, t = _win_min(w, "from", day_date, sun), _win_min(w, "to", day_date, sun)
    if w["to"] == "00:00" and not win_night(w):
        t = 1440                                     # Ende 00:00 = bis Mitternacht
    return f, t, win_night(w) or f < t


def skip_days(w, start):
    """Tage ohne Fenster in den 365 Tagen ab start (ab 8.0.0): (Anzahl,
    [(von, bis), ...]). Gezaehlt werden nur die Wochentage des Fensters,
    die Zeitraeume gelten fuer den Kalender. None bei Nachtfenstern (die
    finden immer statt). Ohne Standort mit den Ersatzzeiten."""
    if not window_sun(w) or win_night(w):
        return None
    loc = _wsun["loc"]
    key = (start, loc, json.dumps(w, sort_keys=True))
    hit = _wsun.get("skip")
    if hit and hit[0] == key:
        return hit[1]
    fb = (WIN_SUNRISE_FALLBACK_MIN, WIN_SUNSET_FALLBACK_MIN)
    n, ranges, run = 0, [], None
    for k in range(365):
        d = start + datetime.timedelta(days=k)
        p = _sun_pair(d, loc) if loc else ()
        sun = (min(p[0], NOON - 1), max(p[1], NOON + 1)) if p else fb
        off = not win_today(w, sun=sun)[2]
        if off:
            if d.isoweekday() in w["days"]:
                n += 1
            if run is None:
                run = [d, d]
            else:
                run[1] = d
        elif run is not None:
            ranges.append(tuple(run))
            run = None
    if run is not None:
        ranges.append(tuple(run))
    # Zeitraum ueber das Ende der Rechnung hinaus = derselbe wie am Anfang
    if len(ranges) > 1 and ranges[0][0] == start and ranges[-1][1] == start + datetime.timedelta(days=364):
        ranges = [(ranges[-1][0], ranges[0][1])] + ranges[1:-1]
    ranges.sort(key=lambda r: r[0])
    res = (n, ranges)
    _wsun["skip"] = (key, res)
    return res


def _win_sort(w):
    return 0 if _is_sun(w["from"]) else _to_min(w["from"])


def plan_active(plan=None):
    p = plan or PLAN
    return bool(p.get("enabled")) and bool(p.get("windows"))


def _in_window(w, day, minute, d=None):
    """d: Datum zu day/minute (nur fuer Sonnenfenster, None = heute)."""
    if window_sun(w) and not win_night(w):
        f, t, on = win_today(w, d)                   # selber Tag
        return on and day in w["days"] and f <= minute < t
    f, t = _win_min(w, "from", d), _win_min(w, "to", d)
    days = w["days"]
    if f < t:
        return day in days and f <= minute < t
    return (day in days and minute >= f) or (_prev_day(day) in days and minute < t)


def window_at(windows, day, minute, d=None):
    """day: 1 = Mo ... 7 = So. Fenster ueber Mitternacht zaehlen zum Starttag.
    Gibt das gueltige Fenster zurueck oder None (= ausserhalb, siehe
    outside_mode)."""
    for w in windows or []:
        if _in_window(w, day, minute, d):
            return w
    return None


def allowed_at(plan, day, minute, d=None):
    return effective_mode(plan, day, minute, d)[0] in DISCHARGE_MODES


def window_mode(w):
    """("locked", 0), ("zero", 0), ("fixed", power) oder
    ("charge", soc, chargePower); soc 0 = ohne Ziel (bis Fensterende oder
    voll), chargePower 0 = Max (maxInputPower je Geraet)."""
    if w is None:
        return "locked", 0
    if w.get("mode") == "fixed":
        return "fixed", int(w.get("power") or 0)
    if w.get("mode") == "charge":
        return "charge", int(w.get("soc") or 0), int(w.get("chargePower") or 0)
    if w.get("mode") == "locked":
        return "locked", 0
    return "zero", 0


def outside_mode(plan):
    """Betriebsart ausserhalb der Fenster (ab 6.6.0): gesperrt (Standard,
    wie bisher) oder Nulleinspeisung."""
    return ("zero", 0) if plan.get("outside") == "zero" else ("locked", 0)


def _cpow(mode, i=None):
    """Ladeleistung je Geraet aus der Betriebsart, 0 = Max. Beim Strompreis
    (ab 8.8.0) gilt der Wert fuer alle zusammen; mit i der Anteil des Geraets."""
    if i is not None and mode and len(mode) > 3 and mode[3]:
        return mode[3].get(i, 0)
    return mode[2] if mode and mode[0] == "charge" and len(mode) > 2 else 0


def mode_at(plan, day, minute, d=None):
    """Betriebsart laut Fensterliste (ohne Wechselminute, siehe effective_mode).
    Ausserhalb der Fenster gilt plan["outside"]."""
    w = window_at(plan.get("windows"), day, minute, d)
    return outside_mode(plan) if w is None else window_mode(w)


def _kind(mode):
    return "charge" if mode[0] == "charge" else ("discharge" if mode[0] in DISCHARGE_MODES else None)


def effective_mode(plan, day, minute, d=None):
    """Was der Plan zu dieser Minute schaltet (ab 6.2.2). Schliessen Lade-
    und Entladefenster direkt aneinander an (in beide Richtungen), gilt die
    erste Minute als gesperrt: An der Planzeit wird das alte Fenster
    abgeschlossen (Laden beenden bzw. Entladen sperren, Fix-Leistung 0),
    eine Minute spaeter das neue begonnen. So liegen die KVS-Schreibvorgaenge
    fuers Beenden und fuers Beginnen nie im selben Durchlauf, und das Geraet
    wechselt die Richtung nicht ohne Standby."""
    if d is None and plan_sun(plan):
        d = _now()[2].date()
    m = mode_at(plan, day, minute, d)
    pd, pm = (day, minute - 1) if minute else (_prev_day(day), 1439)
    pdd = d - datetime.timedelta(days=1) if d is not None and not minute else d
    k_prev, k_now = _kind(mode_at(plan, pd, pm, pdd)), _kind(m)
    if k_prev and k_now and k_prev != k_now:
        return "locked", 0
    return m


def mode_key(mode):
    if mode[0] == "charge":
        return "charge:%d:%d" % (mode[1], _cpow(mode))
    return mode[0] + (":%d" % mode[1] if mode[0] == "fixed" else "")


def mode_text(mode):
    if mode[0] == "fixed":
        return "fix %d W" % mode[1]
    if mode[0] == "charge":
        p = _cpow(mode)
        return "Laden" + (" mit %d W" % p if p else "") + (" bis %d %%" % mode[1] if mode[1] else "")
    return {"locked": "gesperrt", "zero": "Nulleinspeisung"}[mode[0]]


def _now():
    n = datetime.datetime.now()
    return n.isoweekday(), n.hour * 60 + n.minute, n


def next_change(plan, day, minute, d=None):
    """Naechster Wechsel ab jetzt: (minute_des_tages, tage_voraus) oder None.
    d: heutiges Datum (nur fuer Sonnenfenster, None = heute)."""
    if not plan_active(plan):
        return None
    if d is None and plan_sun(plan):
        d = _now()[2].date()
    cur = mode_key(effective_mode(plan, day, minute, d))
    for k in range(1, 8 * 1440 + 1):
        m = minute + k
        add = m // 1440
        dk = day
        for _ in range(add):
            dk = 1 if dk == 7 else dk + 1
        dd = d + datetime.timedelta(days=add) if d is not None else None
        if mode_key(effective_mode(plan, dk, m % 1440, dd)) != cur:
            return m % 1440, add
    return None


def _overlap(windows):
    """Erstes Paar sich ueberschneidender Fenster (Indizes) oder None."""
    for day in range(1, 8):
        for m in range(1440):
            hit = None
            for i, w in enumerate(windows):
                if _in_window(w, day, m):
                    if hit is not None:
                        return hit, i
                    hit = i
    return None


def validate(data):
    """Prueft einen Plan aus dem Browser. (plan, None) oder (None, Fehlertext)."""
    if not isinstance(data, dict):
        return None, "Ungueltige Daten"
    enabled = data.get("enabled")
    if not isinstance(enabled, bool):
        return None, "enabled fehlt"
    outside = data.get("outside", "locked")
    if outside not in OUTSIDE:
        return None, "outside ungueltig (locked oder zero)"
    windows = data.get("windows")
    if not isinstance(windows, list) or len(windows) > MAX_WINDOWS:
        return None, "Fensterliste ungueltig (hoechstens %d)" % MAX_WINDOWS
    out = []
    for w in windows:
        if not isinstance(w, dict):
            return None, "Fenster ungueltig"
        f, t, days = w.get("from"), w.get("to"), w.get("days")
        if not all(isinstance(x, str) and (RE_HHMM.match(x) or _is_sun(x)) for x in (f, t)):
            return None, "Zeit ungueltig (HH:MM, sunrise oder sunset)"
        if f == t:
            return None, "Start und Ende sind gleich"
        if not isinstance(days, list) or not days:
            return None, "Mindestens ein Wochentag"
        clean = sorted(set(d for d in days if isinstance(d, int) and not isinstance(d, bool) and 1 <= d <= 7))
        if len(clean) != len(set(days)):
            return None, "Wochentag ungueltig (1 = Mo ... 7 = So)"
        mode = w.get("mode", "zero")
        if mode not in MODES:
            return None, "Betriebsart ungueltig (zero, fixed, charge oder locked)"
        win = {"from": f, "to": t, "days": clean, "mode": mode}
        for k, x in (("from", f), ("to", t)):
            o = w.get(k + "Offset")
            if o is None or not _is_sun(x):
                continue                             # Versatz nur bei Sonnenzeit
            if not (isinstance(o, int) and not isinstance(o, bool) and abs(o) <= WIN_SUN_OFFSET_MAX):
                return None, "Versatz zum Sonnenstand ungueltig (-{0} bis {0} Minuten)".format(WIN_SUN_OFFSET_MAX)
            if o:
                win[k + "Offset"] = o
        if mode == "fixed":
            p = w.get("power")
            if not (isinstance(p, int) and not isinstance(p, bool) and 1 <= p <= MAX_POWER):
                return None, "Fix-Leistung ungueltig (ganze Watt)"
            win["power"] = p
        elif mode == "charge":
            s = w.get("soc")
            if s is not None:
                if not (isinstance(s, int) and not isinstance(s, bool) and 1 <= s <= 99):
                    return None, "Ziel-SoC ungueltig (1 bis 99 % oder leer)"
                win["soc"] = s
            cp = w.get("chargePower")
            if cp is not None:
                if not (isinstance(cp, int) and not isinstance(cp, bool) and CHARGE_MIN_W <= cp <= MAX_POWER):
                    return None, "Ladeleistung ungueltig ({} W bis Max oder leer)".format(CHARGE_MIN_W)
                win["chargePower"] = cp
        out.append(win)
    out.sort(key=_win_sort)
    if any(window_sun(w) for w in out):
        error = _sun_error(out, outside)
        if error:
            return None, error
    ov = _overlap(out) if len(out) > 1 else None
    if ov:
        a, b = out[ov[0]], out[ov[1]]
        return None, "Fenster {}-{} und {}-{} ueberschneiden sich".format(a["from"], a["to"], b["from"], b["to"])
    excluded = data.get("excluded", [])
    if not isinstance(excluded, list) or len(excluded) > MAX_DEVICES:
        return None, "excluded ungueltig"
    ex = sorted(set(e for e in excluded if isinstance(e, int) and not isinstance(e, bool) and 0 <= e < MAX_DEVICES))
    if len(ex) != len(set(excluded)):
        return None, "excluded ungueltig"
    ms = data.get("minSoc")
    if ms is None:
        ms_out = {"enabled": False, "values": list(MINSOC_DEFAULT)}
    else:
        if not isinstance(ms, dict) or not isinstance(ms.get("enabled"), bool):
            return None, "minSoc-Reserve ungueltig"
        vals = ms.get("values")
        if not (isinstance(vals, list) and len(vals) == 12 and
                all(isinstance(v, int) and not isinstance(v, bool) and
                    MINSOC_MIN <= v <= 100 - SOC_GAP for v in vals)):
            return None, "minSoc-Reserve: 12 ganze Werte von {} bis {} % noetig".format(MINSOC_MIN, 100 - SOC_GAP)
        ms_out = {"enabled": ms["enabled"], "values": list(vals)}
    cb = data.get("calib")
    if cb is None:
        cb_out = calib_default()
    else:
        if not isinstance(cb, dict) or not isinstance(cb.get("enabled"), bool):
            return None, "Kalibrierung ungueltig"
        st = cb.get("start", "01:00")
        if not (isinstance(st, str) and RE_HHMM.match(st)):
            return None, "Kalibrierung: Startzeit ungueltig (HH:MM)"
        serial = cb.get("serial", False)
        if not isinstance(serial, bool):
            return None, "Kalibrierung: serial ungueltig"
        sun = cb.get("sun", False)                   # ab 7.7.0: Start zum Sonnenuntergang
        if not isinstance(sun, bool):
            return None, "Kalibrierung: sun ungueltig"
        devs = cb.get("devices", [])
        if not isinstance(devs, list) or len(devs) > MAX_DEVICES:
            return None, "Kalibrierung: Geraeteliste ungueltig"
        dv_out, seen = [], set()
        for x in devs:
            i = x.get("id") if isinstance(x, dict) else None
            if not (isinstance(i, int) and not isinstance(i, bool) and 0 <= i < MAX_DEVICES) or i in seen:
                return None, "Kalibrierung: Geraet ungueltig"
            if not isinstance(x.get("on"), bool):
                return None, "Kalibrierung: on ungueltig"
            dd = x.get("days")
            if not (isinstance(dd, int) and not isinstance(dd, bool) and CALIB_DAYS_MIN <= dd <= CALIB_DAYS_MAX):
                return None, "Kalibrierung: Abstand {} bis {} Tage".format(CALIB_DAYS_MIN, CALIB_DAYS_MAX)
            seen.add(i)
            dv_out.append({"id": i, "on": x["on"], "days": dd})
        dv_out.sort(key=lambda x: x["id"])
        cb_out = {"enabled": cb["enabled"], "start": st, "sun": sun, "serial": serial, "devices": dv_out}
    ck = data.get("coldKick")
    if ck is None:
        ck_out = cold_default()
    else:
        if not isinstance(ck, dict) or not isinstance(ck.get("enabled"), bool):
            return None, "Kaelte-Weckruf ungueltig"
        il, mh, cd = ck.get("inputLimit", COLD_POWER_W), ck.get("maxHours", COLD_MAX_H), ck.get("devices", [])
        so = ck.get("sunOffset", COLD_SUN_OFFSET_MIN)
        if not (isinstance(il, int) and not isinstance(il, bool) and CHARGE_MIN_W <= il <= MAX_POWER):
            return None, "Kaelte-Weckruf: Ladeleistung ungueltig (ab {} W)".format(CHARGE_MIN_W)
        if not (isinstance(mh, int) and not isinstance(mh, bool) and 1 <= mh <= COLD_MAX_H_LIMIT):
            return None, "Kaelte-Weckruf: Sicherheitsgrenze 1 bis {} Stunden".format(COLD_MAX_H_LIMIT)
        if not (isinstance(so, int) and not isinstance(so, bool) and 0 <= so <= COLD_SUN_OFFSET_MAX):
            return None, "Kaelte-Weckruf: Start 0 bis {} Minuten nach Sonnenaufgang".format(COLD_SUN_OFFSET_MAX)
        if not (isinstance(cd, list) and len(cd) <= MAX_DEVICES and
                all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < MAX_DEVICES for i in cd)):
            return None, "Kaelte-Weckruf: Geraeteliste ungueltig"
        ck_out = {"enabled": ck["enabled"], "inputLimit": il, "maxHours": mh, "sunOffset": so,
                  "devices": sorted(set(cd))}
    return {"enabled": enabled, "outside": outside, "windows": out, "excluded": ex, "minSoc": ms_out,
            "calib": cb_out, "coldKick": ck_out}, None


def _sun_error(windows, outside):
    """Regeln fuer Sonnenfenster (ab 8.0.0): genau ein Fenster. Was kein
    Nachtfenster ist, endet am selben Tag und entfaellt
    an Tagen, an denen der Start nicht vor dem Ende liegt. Sonnenaufgang bis
    -aufgang bzw. -untergang bis -untergang lehnt schon validate() ab (Start
    = Ende). Fehlertext oder None."""
    if len(windows) != 1:
        return "Sonnenzeit nur mit genau einem Fenster - die anderen Fenster vorher loeschen"
    w = windows[0]
    if w["mode"] == "locked" and outside == "locked":
        return "Sonnenfenster gesperrt bewirkt nichts, wenn ausserhalb der Fenster ebenfalls gesperrt ist"
    return None


def _wsun_refresh(fresh=False):
    """Standort des Shellys fuer Sonnenfenster holen (ausserhalb des Locks,
    evtl. Netz; der Proxy merkt sich den Standort einen Tag). Ein einmal
    bekannter Standort bleibt gemerkt - faellt der Shelly kurz aus, rechnet
    das Fenster weiter mit echten Sonnenzeiten. Ohne bekannten Standort wird
    hoechstens alle WIN_SUN_ASK_S frisch gefragt (fresh: sofort)."""
    if _location is None:
        return _wsun["loc"]
    neu = fresh or (_wsun["loc"] is None and time.monotonic() - _wsun["asked"] >= WIN_SUN_ASK_S)
    if neu:
        _wsun["asked"] = time.monotonic()
    try:
        try:
            loc = (_location(neu=True) if neu else _location()) or {}
        except TypeError:                            # location() ohne Parameter neu
            loc = _location() or {}
    except Exception:
        loc = {}
    lat, lon = _num(loc.get("lat")), _num(loc.get("lon"))
    if lat is not None and lon is not None and _wsun["loc"] != (lat, lon):
        _wsun["loc"] = (lat, lon)
        _wsun["days"] = {}
    return _wsun["loc"]


def wsun_tick():
    """Vor tick(): Standort fuer ein Sonnenfenster auffrischen und die Zeiten
    des Tages einmal ins Log schreiben (ohne Sonnenzeit: Ersatzzeit)."""
    if not plan_sun(PLAN):
        return
    _wsun_refresh()
    today = _now()[2].date()
    if _wsun["note"] == today:
        return
    _wsun["note"] = today
    rise, sset, by_loc = win_sun(today)
    w = (PLAN.get("windows") or [None])[0]
    times = ""
    if w:
        f, t, on = win_today(w, today)
        times = "{}-{}".format(_fmt(f), _fmt(t))
        if not on:
            _note("Sonnenfenster entfaellt heute (Start {} nicht vor Ende {})".format(_fmt(f), _fmt(t)))
            times = "entfaellt"
    if by_loc:
        _log("Sonnenfenster heute {} (Aufgang {}, Untergang {})".format(times, _fmt(rise), _fmt(sset)))
    else:
        _note("Sonnenfenster: keine Sonnenzeit (Standort fehlt im Shelly) - heute Ersatzzeit {} "
              "(Aufgang {}, Untergang {})".format(times, _fmt(WIN_SUNRISE_FALLBACK_MIN), _fmt(WIN_SUNSET_FALLBACK_MIN)))


def _sun_state(today):
    """Sonnenzeiten fuer /zeitplan (ab 8.0.0): heutige Zeiten, Herkunft und
    das heutige Sonnenfenster in Uhrzeiten."""
    rise, sset, by_loc = win_sun(today)
    w = next((x for x in PLAN.get("windows") or [] if window_sun(x)), None)
    win = skip = None
    if w:
        f, t, on = win_today(w, today)
        win = {"from": _fmt(f), "to": _fmt(t), "today": on, "night": win_night(w)}
        sk = skip_days(w, today)                     # Tage ohne Fenster im Jahr
        if sk is not None:
            skip = {"days": sk[0], "ranges": [[a.isoformat(), b.isoformat()] for a, b in sk[1]]}
    return {"known": _wsun["loc"] is not None, "fromLocation": by_loc,
            "rise": _fmt(rise), "set": _fmt(sset), "offsetMax": WIN_SUN_OFFSET_MAX,
            "fallback": {"rise": _fmt(WIN_SUNRISE_FALLBACK_MIN), "set": _fmt(WIN_SUNSET_FALLBACK_MIN)},
            "window": win, "skip": skip}


# ---------------------------------------------------------------
# Laden / Speichern
# ---------------------------------------------------------------
def _load():
    global PLAN
    try:
        with open(_path(), encoding="utf-8") as fh:
            plan, error = validate(json.load(fh))
        if plan is not None:
            PLAN = plan
        else:
            _err("Plandatei ungueltig ({}) - Zeitplan aus".format(error))
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        _err("Plandatei nicht lesbar ({}) - Zeitplan aus".format(e))


def _save(plan):
    tmp = _path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=1)
    os.replace(tmp, _path())


def handle_post(data):
    """POST /schedule. Gibt (ok, fehler) zurueck."""
    global PLAN
    plan, error = validate(data)
    if plan is None:
        return False, error
    if plan_sun(plan) and not _wsun_refresh(fresh=True):
        return False, "Sonnenzeit braucht den Standort des Shellys - bitte im Shelly eintragen"
    with _lock:
        cfg = _rt["cfg"]
    error = power_error(plan, cfg) or charge_power_error(plan, cfg) or minsoc_error(plan, cfg)
    if error:
        return False, error
    try:
        _save(plan)
    except OSError as e:
        return False, "Speichern nicht moeglich: {}".format(e)
    with _lock:
        old_ms = PLAN.get("minSoc") or {}
        new_ms = plan["minSoc"]
        ms_changed = new_ms != old_ms
        cb_changed = plan["calib"] != (PLAN.get("calib") or calib_default())
        ck_changed = plan["coldKick"] != (PLAN.get("coldKick") or cold_default())
        if ck_changed:
            _cold["last"] = -1e9                 # gleich pruefen
        if new_ms["enabled"] and (not old_ms.get("enabled") or new_ms["values"] != old_ms.get("values")):
            _ms["apply_now"] = True              # eingeschaltet oder Werte geaendert: sofort
        if not new_ms["enabled"]:
            _ms["flank"] = None
            _ms["apply_now"] = False
        PLAN = plan
        _wsun["note"] = None                     # Zeiten des Sonnenfensters neu ins Log
        _rt["apply_now"] = plan_active(plan)
        _rt["write_error"] = None
        if not plan_active(plan) and not _pr["soll"] and not _pr["raeum"]:
            _rt["prev_key"] = None
            _rt["devices"] = {}
            _rt["fixed"] = {"owned": True, "want": None}
    _note("Plan gespeichert: " + describe(plan))
    if ms_changed:
        _note("minSoc-Reserve gespeichert: " + minsoc_describe(plan))
    if cb_changed:
        _note("Kalibrierung gespeichert: " + calib_describe(plan))
    if ck_changed:
        _note("Kaelte-Weckruf gespeichert: " + cold_describe(plan))
    _wake.set()
    return True, None


def _limits(cfg):
    """(dischargeStartupPower, Summe maxOutput) aus config_api; None = unbekannt."""
    if not isinstance(cfg, dict):
        return None, None
    lo = cfg.get("dischargeStartupPower")
    lo = lo if isinstance(lo, (int, float)) and lo > 0 else None
    outs = [d.get("maxOutput") for d in cfg.get("devices") or []]
    hi = sum(o for o in outs if isinstance(o, (int, float)) and o > 0) or None
    return lo, hi


def power_error(plan, cfg):
    """Fix-Leistung gegen den Regler pruefen: >= dischargeStartupPower (sonst
    lehnt kvs_set_api ab) und <= Summe maxOutput. Ohne config_api: nur Plan."""
    lo, hi = _limits(cfg)
    for w in plan.get("windows") or []:
        if w.get("mode") != "fixed":
            continue
        p = w.get("power")
        if lo is not None and p < lo:
            return "Fix-Leistung {} W unter dischargeStartupPower ({} W)".format(p, int(lo))
        if hi is not None and p > hi:
            return "Fix-Leistung {} W ueber der Summe maxOutput ({} W)".format(p, int(hi))
    return None


def charge_max(cfg):
    """Groesstes maxInputPower der Geraete (Obergrenze der Ladeleistung im
    Ladefenster); None = unbekannt."""
    vals = [d.get("maxInputPower") for d in (cfg or {}).get("devices") or []]
    vals = [int(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0]
    return max(vals) if vals else None


def charge_power_error(plan, cfg):
    """Ladeleistung beim Speichern pruefen: hoechstens das groesste
    maxInputPower. Ein Geraet mit kleinerem Maximum laedt mit seinem."""
    hi = charge_max(cfg) if isinstance(cfg, dict) else None
    for w in plan.get("windows") or []:
        cp = w.get("chargePower") if w.get("mode") == "charge" else None
        if cp and hi and cp > hi:
            return "Ladeleistung {} W ueber dem groessten maxInputPower ({} W)".format(cp, hi)
    return None


def minsoc_ceiling(cfg):
    """Hoechste Reserve, die fuer ALLE Geraete gilt (maxSoc - SOC_GAP, wie im
    Regel-Script), dazu das begrenzende Geraet. Ohne config_api: (95, None)."""
    best, who = 100 - SOC_GAP, None
    for d in (cfg or {}).get("devices") or []:
        mx = d.get("maxSoc")
        if isinstance(mx, (int, float)) and not isinstance(mx, bool):
            c = int(mx) - SOC_GAP
            if c < best:
                best, who = c, d.get("label") or "dev%s" % d.get("id")
    return max(MINSOC_MIN, best), who


def minsoc_error(plan, cfg):
    ms = plan.get("minSoc") or {}
    if not ms.get("enabled") or not isinstance(cfg, dict):
        return None
    ceil, who = minsoc_ceiling(cfg)
    for k, v in enumerate(ms["values"]):
        if v > ceil:
            return "minSoc-Reserve {}: {} % ueber der Obergrenze {} % ({})".format(
                MONTHS[k], v, ceil, who or "maxSoc - {}".format(SOC_GAP))
    return None


def minsoc_describe(plan=None):
    ms = (plan or PLAN).get("minSoc") or {}
    short = ("Jan", "Feb", "Mrz", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez")
    vals = " ".join("{}:{}".format(short[k], v) for k, v in enumerate(ms.get("values") or []))
    return ("an" if ms.get("enabled") else "aus") + (" - " + vals if vals else "")


def describe(plan=None):
    p = plan or PLAN
    if not p["enabled"]:
        return "aus"
    if not p["windows"]:
        return "an, aber kein Fenster - tut nichts"
    return "an, " + ", ".join("{}-{} ({}) {}".format(win_label(w, "from"), win_label(w, "to"),
                                                      ",".join(str(d) for d in w["days"]),
                                                      mode_text(window_mode(w)))
                              for w in p["windows"]) +         (", sonst Nulleinspeisung" if p.get("outside") == "zero" else "") + \
        (" - ohne Geraet " + ",".join(str(e) for e in p["excluded"]) if p["excluded"] else "")


# ---------------------------------------------------------------
# Mitlesen: Antworten, die das Dashboard ohnehin ueber den Proxy holt
# ---------------------------------------------------------------
class KvsUnreadable(RuntimeError):
    """config_api meldet kvs:false (zendash ab 4.6.2): die Werte sind nur die
    CONFIG-Vorgaben, nicht der echte Schalterstand."""


def kvs_bad(cfg):
    return isinstance(cfg, dict) and cfg.get("kvs") is False


def feed(endpoint, body):
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, AttributeError):
        return
    now = time.monotonic()
    with _lock:
        if endpoint == "config_api" and isinstance(data, dict) and "devices" in data and not kvs_bad(data):
            # Eine Antwort, die vor unserem letzten Schreiben angefragt wurde,
            # kann noch den alten Wert tragen - erst danach wieder uebernehmen.
            if now - _rt["last_write_at"] > CONFIG_TIMEOUT:
                _rt["cfg"], _rt["cfg_at"] = data, now
        elif endpoint == "status_api" and isinstance(data, dict) and "hubs" in data:
            _rt["status"], _rt["status_at"] = data, now


RE_DEV_KEY = re.compile(r"^zdmc_dev(\d+)_(dischargeAllowed|reverse|inputLimit)$")


def feed_kvs(query, body):
    """Erfolgreiches kvs_set_api aus dem Dashboard: die geschriebenen
    Geraetewerte gleich im Zwischenspeicher nachziehen, damit die naechste
    Pruefung nicht mit einem veralteten Schalterstand arbeitet."""
    try:
        from urllib.parse import parse_qs
        res = json.loads(body.decode("utf-8"))
        if not (isinstance(res, dict) and res.get("success") is True):
            return
        data = json.loads(parse_qs(query).get("data", [""])[0])
    except (ValueError, UnicodeDecodeError, AttributeError):
        return
    if not isinstance(data, dict):
        return
    with _lock:
        cfg = _rt["cfg"] or {}
        devs = {d.get("id"): d for d in (cfg.get("devices") or [])}
        for k, v in data.items():
            if k == "zdmc_dischargeFixed":
                _rt["hand_fix"], _rt["hand_neu"] = time.monotonic(), True
            if k == "zdmc_dischargeFixed" and cfg:
                try:
                    cfg["dischargeFixed"] = int(float(v))
                except (TypeError, ValueError):
                    pass
                continue
            m = RE_DEV_KEY.match(str(k))
            if m:
                _rt["hand_at"][int(m.group(1))] = time.monotonic()   # klare Aktion von Hand
                _rt["hand_neu"] = True
            if not m or int(m.group(1)) not in devs:
                continue
            d = devs[int(m.group(1))]
            if m.group(2) == "inputLimit":
                try:
                    d["inputLimit"] = float(v)
                except (TypeError, ValueError):
                    pass
            else:
                d[m.group(2)] = bool(int(v)) if str(v).lstrip("-").isdigit() else bool(v)


def _fetch_json(endpoint, query, timeout):
    return json.loads(_get(endpoint, query, timeout).decode("utf-8"))


def _config(max_age=CACHE_CONFIG_S):
    with _lock:
        if _rt["cfg"] is not None and time.monotonic() - _rt["cfg_at"] < max_age:
            return _rt["cfg"]
    cfg = _fetch_json("config_api", "", CONFIG_TIMEOUT)
    if not isinstance(cfg, dict) or not isinstance(cfg.get("devices"), list):
        raise RuntimeError("config_api ohne Geraeteliste")
    if kvs_bad(cfg):
        raise KvsUnreadable("zendash kann die KVS nicht lesen")
    with _lock:
        _rt["cfg"], _rt["cfg_at"] = cfg, time.monotonic()
    return cfg


def _status():
    """Nur lesen (bg=read): die Werte, die der Watchdog alle intervalSec
    holt bzw. das offene Dashboard. Kein zusaetzlicher Poll der Speicher."""
    with _lock:
        if _rt["status"] is not None and time.monotonic() - _rt["status_at"] < CACHE_STATUS_S:
            return _rt["status"]
    st = _fetch_json("status_api", "bg=read", STATUS_TIMEOUT)
    with _lock:
        _rt["status"], _rt["status_at"] = st, time.monotonic()
    return st


# ---------------------------------------------------------------
# Entscheidung je Geraet
# ---------------------------------------------------------------
def _manual(d):
    return (not d.get("dischargeAllowed")) and (not d.get("reverse")) and float(d.get("inputLimit") or 0) > 0


def _volt_ok(d, hub, wd):
    """Darf freigegeben werden? (Watchdog an und watch:true sind Voraussetzung,
    siehe evaluate.)"""
    reset = wd.get("minVoltReset")
    if not isinstance(reset, (int, float)):
        return True                              # aelteres Script ohne Schwellen
    mv = (hub or {}).get("minVol")
    if not isinstance(mv, (int, float)) or mv <= 0:
        return False                             # unbekannt: warten
    return mv / 100.0 > reset


FULL_RELOCK_W = 30      # Akku gibt mehr als das ab -> Freigabe "voll" zuruecknehmen


def _alle_voll(cfg, hubs):
    """Alle Geraete des Reglers online und voll (socLimit 1)? Offline oder
    ohne Statuswert: nein (wie allDevicesAtChargeLimit im Regler)."""
    ids = [d.get("id") for d in cfg.get("devices") or [] if isinstance(d.get("id"), int)]
    if not ids:
        return False
    for i in ids:
        h = hubs.get(i) or {}
        if h.get("online") is False or h.get("socLimit") != 1:
            return False
    return True


def _pack_discharging(hub):
    """Entlaedt der Akku selbst (packInputPower)? Ohne Messwert: nein."""
    p = (hub or {}).get("packIn")
    return isinstance(p, (int, float)) and p > FULL_RELOCK_W


def _confirm(r, hub, key, sure=False):
    """Abweichung erst glauben, wenn sie CONFIRM_N Pruefungen hintereinander
    besteht (ab 6.6.1). Zaehlt in r[key]; offline wird nicht gezaehlt.
    sure: eindeutiges Signal, sofort glauben (Zaehlerstand dann 0).
    Gibt (bestaetigt, Zaehlerstand) zurueck."""
    if sure:
        r.pop(key, None)
        return True, 0
    if (hub or {}).get("online") is False:
        return False, 0
    n = r.get(key, 0) + 1
    if n < CONFIRM_N:
        r[key] = n
        return False, n
    r.pop(key, None)
    return True, n


def evaluate(plan, cfg, status, allowed, edge, rt_devices, force=(), notes=None, busy=(), hand=(), skip=(), voll=True):
    """Reine Entscheidung ohne Ein-/Ausgabe (auch fuer Tests).
    Aendert rt_devices und gibt {id: 0/1} zurueck, was geschrieben werden soll.
    force: Geraete, fuer die dieser Durchlauf wie eine Planzeit zaehlt
    (Laden aus dem Ladefenster gerade beendet). notes: Liste fuer
    Protokollzeilen (id, art, n). busy: Geraete, die das Ladefenster noch
    als ladend fuehrt (ab 6.6.1) - gelten hier als manuell. hand: Geraete mit
    frischer Eingabe im Dashboard - Abweichung gilt sofort als von Hand.
    skip: Geraete in der Kalibrierung (ab 6.7.0) bzw. im Kaelte-Weckruf
    (ab 7.4.0) - wie ausgenommen. voll: vollen Akku trotz Sperre freigeben
    (PV-Durchleitung); False beim Strompreis (ab 8.8.0): reines Laden aus dem
    Netz, ein voller Akku soll warten wie jeder andere."""
    writes = {}
    edge_all = edge
    wd = cfg.get("watchdog") or {}
    if not wd.get("enabled"):
        rt_devices.clear()                       # ohne Watchdog schaltet der Plan nicht
        return writes
    hubs = {h.get("id"): h for h in ((status or {}).get("hubs") or []) if isinstance(h, dict)}
    # ab 9.2.2 (#214): voll freigeben nur, wenn ALLE Geraete voll sind - wie
    # der Regler fuer gridReverse 2 (allDevicesAtChargeLimit). Ist nur eines
    # voll, bleibt es gesperrt: die Firmware leitet PV durch, der Export
    # laedt das andere Geraet.
    alle_voll = _alle_voll(cfg, hubs)
    for d in cfg.get("devices") or []:
        i = d.get("id")
        if not isinstance(i, int):
            continue
        if i in plan["excluded"] or i in skip or not d.get("watch"):
            rt_devices.pop(i, None)              # nicht im Plan, kalibriert bzw. vom Watchdog nicht ueberwacht
            continue
        r = rt_devices.setdefault(i, {"owned": True, "pending": False, "reason": None, "want": None})
        # pending: False | True (Freigabe wartet auf Zellspannung) | "lock"
        # (Spannungssperre des Watchdogs, ab 6.8.0: keine Freigabe bis zum
        # naechsten Wechsel - wie beim Watchdog nur von Hand)
        da = bool(d.get("dischargeAllowed"))
        hub = hubs.get(i) or {}
        soc_limit = hub.get("socLimit") if voll else None
        voll_frei = soc_limit == 1 and alle_voll  # voll UND alle voll: freigeben
        edge = edge_all or i in force
        man = _manual(d) or i in busy
        sus = False                              # Schalter weicht ab, noch unbestaetigt

        if not edge and not r["owned"] and r["reason"] == "manual" and not man:
            # Manuelles Laden vorbei (zendash hat den Vorzustand hergestellt):
            # gleich wieder uebernehmen; die Pruefung unten entscheidet, ob der
            # Schalter zum Plan passt (sonst "von Hand", voll -> "full").
            r.update({"owned": True, "pending": False, "reason": None, "want": None})

        if edge:
            r.update({"owned": True, "pending": False, "reason": None, "want": None})
            if man:
                r.update({"owned": False, "reason": "manual"})
            elif not allowed:
                if voll_frei:
                    r.update({"owned": False, "reason": "full"})   # gar nicht erst sperren
                    if not da:
                        r["want"] = 1
                elif da:
                    r["want"] = 0
            else:
                if not da:
                    if _volt_ok(d, hub, wd):
                        r["want"] = 1
                    else:
                        r["pending"] = True
        elif r["owned"]:
            if man:
                r.update({"owned": False, "pending": False, "reason": "manual", "want": None})
            elif r["want"] is not None:
                pass                                 # Schreiben fehlgeschlagen: erneut
            elif not allowed:
                if voll_frei:
                    r.update({"owned": False, "reason": "full"})
                    if not da:
                        r["want"] = 1
                elif da:
                    sus = True
                    ok, n = _confirm(r, hub, "susp", i in hand)
                    if ok:
                        r.update({"owned": False, "reason": "hand"})
                    if notes is not None and (ok or n):
                        notes.append((i, "hand1" if ok else "hand?", n))
            else:
                if r["pending"]:
                    if da:
                        r["pending"] = False     # schon frei (von Hand)
                    elif r["pending"] == "lock":
                        pass                     # Spannungssperre: Freigabe nur von Hand oder am naechsten Wechsel
                    elif _volt_ok(d, hub, wd):
                        r["pending"] = False
                        r["want"] = 1
                elif not da and d.get("daBy") == "volt" and i not in hand:
                    # zendash (ab 4.7.0) meldet: gesperrt vom Spannungs-
                    # Watchdog - kein Eingriff von Hand
                    r["pending"] = "lock"
                    if notes is not None:
                        notes.append((i, "voltlock", 0))
                elif not da:
                    sus = True
                    ok, n = _confirm(r, hub, "susp", i in hand)
                    if ok:
                        r.update({"owned": False, "reason": "hand"})
                    if notes is not None and (ok or n):
                        notes.append((i, "hand0" if ok else "hand?", n))
        elif r["reason"] == "hand" and da == allowed and not man:
            # Von Hand wieder auf den Planstand gestellt: Plan uebernimmt wieder
            r.update({"owned": True, "reason": None})
        elif (r["reason"] == "full" and not allowed and da and not man
              and soc_limit != 1 and _pack_discharging(hub)):
            # Freigabe wegen vollem Akku war nur fuer die PV-Durchleitung
            # gedacht. Nicht mehr voll und der Akku gibt selbst ab (PV reicht
            # nicht mehr): Plansperre wieder herstellen. Wird er wieder voll,
            # gibt der naechste Durchlauf erneut frei.
            r.update({"owned": True, "reason": None, "want": 0})
        elif r["want"] is not None and man:
            r["want"] = None
        if not sus:
            r.pop("susp", None)

        if r["want"] is not None and r["want"] != (1 if da else 0):
            writes[i] = r["want"]
        elif r["want"] is not None:
            r["want"] = None
    return writes


def _cfg_fixed(cfg):
    v = cfg.get("dischargeFixed")
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def evaluate_fixed(cfg, mode, edge, fx, follow_any):
    """Fix-Leistung (ein gemeinsamer Wert fuer alle Geraete). Reine
    Entscheidung wie evaluate(); aendert fx und gibt den zu schreibenden Wert
    zurueck oder None.
    Soll: im Fenster "fixed" die Leistung, sonst 0. Geschrieben wird an jedem
    Wechsel; dazwischen gilt eine Aenderung von Hand bis zum naechsten Wechsel."""
    cur = _cfg_fixed(cfg)
    if not follow_any or cur is None:
        fx.update({"owned": True, "want": None})  # kein Geraet im Plan bzw. aelteres Script
        return None
    target = mode[1] if mode[0] == "fixed" else 0
    if edge:
        fx.update({"owned": True, "want": target})
    elif fx["owned"]:
        if fx["want"] is None and cur != target:
            fx["owned"] = False                  # von Hand verstellt
    elif cur == target:
        fx["owned"] = True                       # wieder auf den Planwert gestellt
    if fx["want"] is not None and fx["want"] == cur:
        fx["want"] = None                        # steht schon so (auch: Rest nach Teilerfolg)
    return fx["want"]


# ---------------------------------------------------------------
# Ladefenster (ab 6.2.0)
# ---------------------------------------------------------------
def _soc(hub):
    v = (hub or {}).get("soc")
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def charge_power(d, want=0):
    """Ladeleistung im Ladefenster: want (chargePower des Fensters), aber
    hoechstens maxInputPower des Geraets; want 0 = maxInputPower (wie "Max"
    im Dashboard). None = maxInputPower unbekannt, dann wird nicht geladen."""
    p = d.get("maxInputPower")
    if not (isinstance(p, (int, float)) and not isinstance(p, bool) and p > 0):
        return None
    return min(int(want), int(p)) if want else int(p)


def _charge_needed(d, hub, target):
    """Soll (noch) gestartet werden? Nicht bei laufendem manuellem Laden,
    vollem Akku (socLimit 1) oder erreichtem Ziel-SoC."""
    if _manual(d) or charge_power(d) is None or (hub or {}).get("socLimit") == 1:
        return False
    s = _soc(hub)
    return not (target and s is not None and s >= target)


def follow_ids(plan, cfg):
    """Geraete, die der Plan schaltet: Watchdog an, watch:true, nicht ausgenommen."""
    if not (cfg.get("watchdog") or {}).get("enabled"):
        return set()
    return set(d.get("id") for d in cfg.get("devices") or []
               if isinstance(d.get("id"), int) and d.get("watch") and d.get("id") not in plan["excluded"])


def _partial(d, pre, with_da):
    """Startversuch nur teilweise angekommen? (laedt nicht, aber Netzladen,
    Ladeleistung bzw. - wenn der Entladeplan das Geraet nicht schaltet -
    Entladen weichen vom Stand vor dem Versuch ab)"""
    return bool(pre) and not _manual(d) and bool(_restore_fields(d, pre, with_da))


def _restore_fields(d, pre, with_da):
    """Felder, die einen teilweise geschriebenen Start zuruecknehmen.
    dischargeAllowed nur, wenn der Entladeplan das Geraet nicht schaltet."""
    f = {}
    if float(d.get("inputLimit") or 0) > 0:
        f["inputLimit"] = 0
    if bool(d.get("reverse")) != pre["rv"]:
        f["reverse"] = 1 if pre["rv"] else 0
    if with_da and bool(d.get("dischargeAllowed")) != pre["da"]:
        f["dischargeAllowed"] = 1 if pre["da"] else 0
    return f


def evaluate_charge(cfg, status, mode, edge, restart, follow, rc, notes=None, hand=()):
    """Reine Entscheidung fuer die Ladefenster (auch fuer Tests).
    mode: Planzustand oder None (Plan aus). restart: erster Durchlauf nach
    Proxy-Start bzw. Einschalten des Plans. follow: siehe follow_ids.
    rc: id -> {"st": ..., "pre": {...}}, wird geaendert:
      wait - soll laden, Start steht aus (Schreiben offen oder Geraet offline)
      run  - laedt, vom Plan gestartet (bzw. nach Neustart uebernommen)
      stop - Ende angefordert (Schreiben offen oder fehlgeschlagen)
      ended - Ende bestaetigt geschrieben; wartet auf config_api, schreibt
             nichts mehr (laedt das Geraet wieder, ist das Laden von Hand)
      fix  - Start kam nur teilweise an: Schalter werden zurueckgesetzt
      done - in diesem Fenster fertig bzw. nicht gestartet: kein neuer Start
      pre  - Schalter vor dem ersten Startversuch (gesetzt = Start versucht)
    Ein Geraet in "wait", das nach einem Startversuch laedt, gilt als vom
    Plan gestartet (Antwort auf den Start ging verloren).
    Gibt (start {id: W}, stop {id: {feld: wert}}, reedge {id}) zurueck.
    stop: je Geraet ein eigener kvs_set_api-Aufruf (Laden beenden bzw.
    Reste eines Startversuchs zuruecknehmen). reedge: Laden ist vorbei, der
    Entladeplan soll das Geraet wie an einer Planzeit schalten.
    Ab 6.6.1 gilt ein vom Plan geladenes Geraet erst als "laedt nicht mehr",
    wenn config_api das CONFIRM_N-mal hintereinander meldet (offline zaehlt
    nicht, gemeldet wird es einmal); bis dahin bleibt es in run/stop.
    Sofort gilt es, wenn der Akku voll ist (socLimit 1) oder das Geraet in
    hand steht (frische Eingabe im Dashboard). notes: Liste fuer
    Protokollzeilen (id, art, n)."""
    start, stop, reedge = {}, {}, set()
    charging = bool(mode) and mode[0] == "charge"
    target = mode[1] if charging else 0
    lock_after = bool(mode) and mode[0] not in DISCHARGE_MODES
    end = {"inputLimit": 0}
    if lock_after:
        end["dischargeAllowed"] = 0
    hubs = {h.get("id"): h for h in ((status or {}).get("hubs") or []) if isinstance(h, dict)}
    devs = {d.get("id"): d for d in cfg.get("devices") or [] if isinstance(d.get("id"), int)}
    for i in sorted(set(devs) | set(rc)):
        d = devs.get(i)
        r = rc.get(i)
        if d is None:
            rc.pop(i, None)
            continue
        man = _manual(d)
        hub = hubs.get(i) or {}
        if r is not None and r["st"] in ("run", "stop"):
            if man:
                n = r.pop("gone", 0)
                if n and notes is not None:
                    notes.append((i, "back", n))
            elif i in hand or (hub.get("online") is not False and hub.get("socLimit") == 1):
                r.pop("gone", None)                       # eindeutig: von Hand bzw. voll
                if notes is not None:
                    notes.append((i, "byhand" if i in hand else "full", 0))
            elif hub.get("online") is False:
                man = True                                # offline: nichts entscheiden
                if not r.get("offl") and notes is not None:
                    notes.append((i, "offline", 0))
                r["offl"] = True
            else:
                ok, n = _confirm(r, hub, "gone")
                if not ok:
                    man = True                            # noch nicht bestaetigt: laedt weiter
                if notes is not None:
                    notes.append((i, "gone" if ok else "gone?", n))
            if hub.get("online") is not False:
                r.pop("offl", None)
        tried = r is not None and "pre" in r
        own = r is not None and (r["st"] in ("run", "stop") or (r["st"] == "wait" and tried and man))
        planned = bool(mode) and i in follow
        fix = r is not None and r["st"] in ("wait", "fix") and _partial(d, r.get("pre"), not planned)
        if not planned:
            # Plan aus bzw. Geraet folgt nicht mehr: eigenes Laden beenden,
            # Schalter nur aus dem Vorzustand (der Plan schaltet hier nicht)
            if own and man:
                r["st"] = "stop"
                stop[i] = {"inputLimit": 0}
            elif fix:
                r["st"] = "fix"
                stop[i] = _restore_fields(d, r["pre"], True)
            else:
                rc.pop(i, None)
            continue
        if r is not None and r["st"] == "fix":
            if fix:
                stop[i] = _restore_fields(d, r["pre"], False)
                continue
            rc.pop(i, None)                               # zurueckgesetzt
            r = None
        if r is not None and r["st"] == "ended":
            # Ende wurde bestaetigt geschrieben. Laedt das Geraet jetzt, hat es
            # jemand von Hand neu gestartet: nicht noch einmal beenden.
            if not man:
                reedge.add(i)
            if edge or not charging:
                rc.pop(i, None)
                r = None
            else:
                r["st"] = "done"
                continue
        if edge:
            if own and man:
                r["st"] = "run" if charging else "stop"     # Ladefenster -> Ladefenster: weiterladen
            elif r is not None and r["st"] == "wait" and charging:
                pass                                      # Start offen: im neuen Ladefenster weiter
            elif fix:
                r["st"] = "fix"
                stop[i] = _restore_fields(d, r["pre"], False)
                continue
            else:
                r = None
            if r is None:
                if not charging:
                    rc.pop(i, None)
                    continue
                r = rc[i] = {"st": "wait" if _charge_needed(d, hub, target) else "done"}
        elif restart:
            if not charging:
                rc.pop(i, None)
                continue
            r = rc[i] = {"st": "run" if man else "done"}  # laufendes Laden uebernehmen, keins starten
        elif r is None:
            continue
        if r["st"] == "wait":
            if man:
                r["st"] = "run"                           # Start angekommen (Antwort ggf. verloren)
            elif not charging:
                rc.pop(i, None)
                continue
            elif not _charge_needed(d, hub, target):
                if fix:
                    r["st"] = "fix"
                    stop[i] = _restore_fields(d, r["pre"], False)
                    continue
                r["st"] = "done"
            elif hub.get("online") is not False:
                if not tried:
                    r["pre"] = {"da": bool(d.get("dischargeAllowed")), "rv": bool(d.get("reverse"))}
                start[i] = charge_power(d, _cpow(mode, i))
        if r["st"] == "run":
            if not man:
                r["st"] = "stop"                          # beendet (voll/Hand): unten bestaetigen
            elif not charging:
                r["st"] = "stop"
            elif target and _soc(hub) is not None and _soc(hub) >= target:
                r["st"] = "stop"
            elif edge or r.get("adj"):
                # Ladeleistung im laufenden Fenster geaendert (ab 6.5.0): nur
                # inputLimit nachziehen; "adj" haelt den Wunsch bis zum Erfolg
                p = charge_power(d, _cpow(mode, i))
                if p and abs(float(d.get("inputLimit") or 0) - p) >= 1:
                    start[i] = p
                    r["adj"] = True
                else:
                    r.pop("adj", None)
        if r["st"] == "stop":
            if not man:
                reedge.add(i)
                if charging:
                    r["st"] = "done"
                else:
                    rc.pop(i, None)
            else:
                stop[i] = dict(end)
    return start, stop, reedge


def build_data(writes, fixed):
    """Aufruf fuer den Entladeplan: erst sperren, dann Fix-Leistung, zuletzt
    freigeben - so entlaedt kein Zwischenstand mehr als geplant. (zendash
    schreibt die Keys nacheinander mit 500 ms Pause.)"""
    data = {}
    for i, v in sorted(writes.items()):
        if v == 0:
            data["zdmc_dev{}_dischargeAllowed".format(i)] = 0
    if fixed is not None:
        data["zdmc_dischargeFixed"] = fixed
    for i, v in sorted(writes.items()):
        if v == 1:
            data["zdmc_dev{}_dischargeAllowed".format(i)] = 1
    return data


def dev_data(i, fields):
    """Ein Aufruf fuer ein Geraet, Felder in der gegebenen Reihenfolge.
    Laden starten wie das Dashboard: dischargeAllowed 0, reverse 0, dann
    inputLimit (zendash merkt sich dabei den Vorzustand). Laden beenden:
    nur inputLimit 0 - zendash ergaenzt die Schalter aus dem Vorzustand;
    dischargeAllowed 0 nur, wenn danach keine Freigabe gilt."""
    return {"zdmc_dev{}_{}".format(i, k): v for k, v in fields.items()}


def start_fields(p):
    return {"dischargeAllowed": 0, "reverse": 0, "inputLimit": p}


STEP_PAUSE_S = 1.5      # Pause zwischen zwei Aufrufen (wie SETTLE_MS im Dashboard)


def _send(data):
    """Ein kvs_set_api-Aufruf. Gibt (ok, abgelehnt) zurueck; abgelehnt ist
    der Fehlertext bei HTTP 400 (ein neuer Versuch aendert nichts)."""
    # by=plan: zendash ab 4.7.0 merkt sich, wer gesperrt hat (aeltere ignorieren es)
    query = "data=" + _quote(json.dumps(data, separators=(",", ":"))) + "&by=plan"
    with _lock:
        _rt["last_write_at"] = time.monotonic()
    rejected = None
    try:
        res = _fetch_json("kvs_set_api", query, KVS_SET_TIMEOUT)
        ok = isinstance(res, dict) and res.get("success") is True
        if not ok:
            _err("Schreiben nur teilweise oder gar nicht geklappt - neuer Versuch in einer Minute")
    except urllib.error.HTTPError as e:
        ok = False
        if e.code == 400:
            # Vom Script abgelehnt (z. B. Fix-Leistung unter dischargeStartupPower)
            try:
                rejected = json.loads(e.read().decode("utf-8")).get("error")
            except Exception:
                rejected = None
            rejected = rejected or "HTTP 400"
            _err("Schreiben abgelehnt ({}) - kein neuer Versuch bis zum naechsten Wechsel".format(rejected))
        else:
            _err("Schreiben fehlgeschlagen ({}) - neuer Versuch in einer Minute".format(e))
    except Exception as e:
        ok = False
        _err("Schreiben fehlgeschlagen ({}) - neuer Versuch in einer Minute".format(e))
    with _lock:
        _rt["last_write_at"] = time.monotonic()
        # Nach jedem Schreibversuch frisch lesen: Ein Teilerfolg zeigt sich dann
        # in config_api, und nur der Rest geht noch einmal raus.
        _rt["cfg_at"] = 0.0
    return ok, rejected


def _cache_dev(i, fields):
    for d in (_rt["cfg"] or {}).get("devices") or []:
        if d.get("id") == i:
            for k, v in fields.items():
                d[k] = bool(v) if k in ("dischargeAllowed", "reverse") else v


def _write(writes, fixed, cfg, start=None, stop=None):
    """Erst der Entladeplan (ein Aufruf), dann je Geraet ein eigener Aufruf
    zum Beenden, zuletzt je Geraet einer zum Starten - nacheinander mit
    Pause, wie das Dashboard (dort immer nur ein Geraet je Aufruf).
    Geraete, die gerade starten oder beenden, sind im ersten Aufruf nicht
    dabei: Ihr Aufruf enthaelt dischargeAllowed selbst, und zendash soll den
    Vorzustand unverfaelscht sehen. Offene Wuensche des Entladeplans fuer
    sie gehen im naechsten Durchlauf raus."""
    start, stop = start or {}, stop or {}
    labels = {d.get("id"): d.get("label") for d in cfg.get("devices") or []}

    def lbl(i):
        return labels.get(i) or "dev%d" % i

    rest = {i: v for i, v in writes.items() if i not in start and i not in stop}
    calls = 0
    if rest or fixed is not None:
        calls += 1
        ok, rejected = _send(build_data(rest, fixed))
        with _lock:
            if rejected:
                _rt["write_error"] = rejected
                for r in _rt["devices"].values():
                    r["want"] = None
                _rt["fixed"]["want"] = None
            elif ok:
                _rt["write_error"] = None
                for i, v in rest.items():
                    r = _rt["devices"].get(i)
                    if r is not None:
                        r["want"] = None
                    _cache_dev(i, {"dischargeAllowed": v})
                    _note("{}: Entladen {}".format(lbl(i), "freigegeben" if v else "gesperrt"))
                if fixed is not None:
                    _rt["fixed"]["want"] = None
                    if _rt["cfg"]:
                        _rt["cfg"]["dischargeFixed"] = fixed
                    _note("Fix-Leistung {}".format("{} W".format(fixed) if fixed else "aus (Nulleinspeisung)"))
    for i, f in sorted(stop.items()):
        if calls:
            time.sleep(STEP_PAUSE_S)
        calls += 1
        ok, _r = _send(dev_data(i, f))
        if not ok:
            continue
        with _lock:
            r = _rt["charge"].get(i)
            rd = _rt["devices"].get(i)
            if f.get("dischargeAllowed") == 0 and rd is not None and rd["want"] == 0:
                rd["want"] = None
            _cache_dev(i, f)
            if r is not None and r["st"] == "fix":
                _note("{}: Ladestart kam nur teilweise an - Schalter zurueckgesetzt".format(lbl(i)))
            else:
                if r is not None and r["st"] == "stop":
                    r["st"] = "ended"                    # kein zweites Ende (Laden von Hand danach)
                _note("{}: Laden beendet".format(lbl(i)))
    for i, p in sorted(start.items()):
        if calls:
            time.sleep(STEP_PAUSE_S)
        calls += 1
        with _lock:
            adj = bool((_rt["charge"].get(i) or {}).get("adj"))
        f = {"inputLimit": p} if adj else start_fields(p)
        ok, _r = _send(dev_data(i, f))
        if not ok:
            continue
        with _lock:
            r = _rt["charge"].get(i)
            if adj:
                if r is not None:
                    r.pop("adj", None)
                _cache_dev(i, f)
                _note("{}: Ladeleistung {} W".format(lbl(i), p))
                continue
            if r is not None and r["st"] == "wait":
                r["st"] = "run"
            rd = _rt["devices"].get(i)
            if rd is not None and rd["want"] == 0:
                rd["want"] = None                        # Sperre war im Startaufruf
            _cache_dev(i, f)
            _note("{}: Laden gestartet ({} W)".format(lbl(i), p))
    return True


def _quote(s):
    from urllib.parse import quote
    return quote(s, safe="")


def tick():
    """Ein Durchlauf. Laeuft im Thread einmal pro Minute; zwischen den
    Planzeiten wird nur alle CHECK_S geprueft."""
    day, minute, _ = _now()
    pj = _preis_job()                                # None: der Zeitplan schaltet wie immer
    with _lock:
        plan = pj["plan"] if pj else PLAN
        active = pj["art"] != "ruhe" if pj else plan_active(plan)
        if not active:
            _rt["prev_key"] = None
            _rt["devices"] = {}
            _rt["fixed"] = {"owned": True, "want": None}
            _rt["last_run"] = time.time()
            _rt["error"] = None
            stale = _rt["cfg"] is None or time.monotonic() - _rt["cfg_at"] > CACHE_IDLE_S
            own = any(r["st"] in ("run", "stop", "fix") or "pre" in r for r in _rt["charge"].values())
            if not own:
                _rt["charge"] = {}
            _rt["calib_back"] = set()
        if not active:
            if own:
                # Plan ausgeschaltet, waehrend er laedt: Laden beenden
                try:
                    cfg = _config(CACHE_EDGE_S)
                except Exception:
                    return
                with _lock:
                    _s, stop, _r = evaluate_charge(cfg, None, None, False, False, set(), _rt["charge"])
                if stop:
                    _write({}, None, cfg, None, stop)
                return
            # Nur fuer die Geraeteliste auf /zeitplan, selten
            if stale:
                try:
                    _config()
                except Exception:
                    pass
            return
        mode = pj["mode"] if pj else effective_mode(plan, day, minute)    # Sonnenfenster: Datum aus _now()
        key = mode_key(mode)
        allowed = mode[0] in DISCHARGE_MODES
        prev = _rt["prev_key"]
        edge = _rt["apply_now"] or (prev is not None and prev != key)
        restart = prev is None and not edge
        if pj:
            edge, restart = pj["edge"], False
        retry = any(r["want"] is not None for r in _rt["devices"].values()) or _rt["fixed"]["want"] is not None
        # Laden: jede Minute pruefen (Ziel-SoC, Ende, offener Start)
        charging = any(r["st"] in ("wait", "run", "stop", "ended", "fix") for r in _rt["charge"].values())
        due = time.monotonic() - _rt["last_check"] >= CHECK_S - 5
        wach = pj and (_rt["hand_neu"] or _pr["raeum"] or _pr["cnt"] or
                       any(r.get("susp") for r in _rt["devices"].values()))
        if not (edge or due or retry or charging or prev is None or _rt["calib_back"] or wach):
            return                                   # zwischen den Planzeiten: alle zwei Minuten
    try:
        cfg = _config(CACHE_EDGE_S if edge else CACHE_CONFIG_S)
        status = _status()
    except KvsUnreadable as e:
        with _lock:
            _rt["error"] = str(e)[:200]
            _rt["last_run"] = time.time()
            first = _rt["kvs_bad"] is None
            if first:
                _rt["kvs_bad"] = time.monotonic()
        if first:
            _err("zendash kann die KVS nicht lesen (Netz zum Controller-Shelly gestoert?) - "
                 "Zeitplan wartet und schaltet nichts, bis die KVS wieder lesbar ist")
        return                                       # Flanke bleibt offen: naechster Takt
    except Exception as e:
        with _lock:
            _rt["error"] = str(e)[:200]
            _rt["last_run"] = time.time()
        _err("Shelly nicht erreichbar: {}".format(e))
        return                                       # Flanke bleibt offen: naechster Takt
    notes = []
    with _lock:
        bad, _rt["kvs_bad"] = _rt["kvs_bad"], None
        if bad is not None:
            _note("KVS wieder lesbar nach {:.0f} s - Zeitplan arbeitet weiter".format(time.monotonic() - bad))
        if edge:
            _note("{}: {} ({:s})".format("Wechsel" if not pj else "Strompreis" if pj["art"] == "preis"
                                         else "Strompreis, aufraeumen", mode_text(mode), _fmt(minute)))
            _rt["write_error"] = None
        now = time.monotonic()
        hand = set(i for i, t in _rt["hand_at"].items() if now - t < HAND_S)
        _rt["hand_at"] = {i: _rt["hand_at"][i] for i in hand}
        skip = set(_cal["run"]) | set(_cold["run"])  # Kalibrierung, Kaelte-Weckruf: fuer alle Plaene nicht vorhanden
        ein = None
        if pj:
            mode, hand = _preis_vor(pj, cfg, status, plan, mode, edge, skip, hand)
            ein = pj.get("ein")
            vor = {i: r["st"] for i, r in _rt["charge"].items()}
    if ein:                                          # Eingriff kurz vor dem Wechsel: pausieren statt ueberschreiben
        _preis_pause(cfg, pj["soll"], *ein)
        return tick()
    with _lock:
        back, _rt["calib_back"] = _rt["calib_back"], set()
        start, stop, reedge = evaluate_charge(cfg, status, mode, edge, restart,
                                              follow_ids(plan, cfg) - skip, _rt["charge"], notes, hand)
        reedge = set(reedge) | (back - skip)
        busy = set(i for i, r in _rt["charge"].items() if r["st"] in ("run", "stop"))
        writes = evaluate(plan, cfg, status, allowed, edge, _rt["devices"], reedge, notes, busy, hand, skip,
                          voll=not pj)
        follow_any = bool(_rt["devices"])            # leer, wenn Watchdog aus oder kein Geraet folgt
        fixed = None
        if follow_any and mode[0] == "fixed" and power_error(plan, cfg):
            # Fix-Leistung passt nicht (mehr) zum Regler: nicht schreiben, melden
            _rt["write_error"] = power_error(plan, cfg)
            _rt["fixed"]["want"] = None
        elif pj and pj["art"] == "raeum" and (_pr["pause"] or {}).get("art") == "fix":
            _rt["fixed"] = {"owned": True, "want": None}     # von Hand gesetzte Fix-Leistung bleibt stehen
        elif not _rt["write_error"]:
            fixed = evaluate_fixed(cfg, mode, edge, _rt["fixed"], follow_any)
        if _rt["write_error"]:
            writes = {}                              # abgelehnt: bis zum naechsten Wechsel nichts schreiben
        no_wd = not (cfg.get("watchdog") or {}).get("enabled")
        if no_wd and not _rt["no_watchdog"]:
            _err("Watchdog im zendash-Script ist aus - der Zeitplan schaltet nicht")
        _rt["no_watchdog"] = no_wd
        if pj and pj["art"] == "preis":
            ein = _preis_eingriff(cfg, status, notes, vor, _rt["devices"], _rt["charge"], _rt["fixed"], hand, _pr["cnt"])
            if not ein:
                _pr.update({"an": True, "mode": pj["mode"], "sb": pj["sb"], "nach_pause": False})
        elif pj and _pr["raeum"]:
            _pr["raeum"].pop("neu", None)
        _rt["hand_neu"] = False
        _rt["prev_key"] = key
        _rt["apply_now"] = False
        _rt["error"] = None
        _rt["last_run"] = time.time()
        _rt["last_check"] = time.monotonic()
    if ein:
        _preis_pause(cfg, pj["soll"], *ein)
        return tick()                                # gleich aufraeumen
    for i, kind, n in notes:
        _note(note_text(cfg, i, kind, n))
    if writes or fixed is not None or start or stop:
        _write(writes, fixed, cfg, start, stop)
    if pj:
        _preis_nach(pj, cfg, skip)


# ---------------------------------------------------------------
# Strompreis steuert (ab 8.8.0)
# ---------------------------------------------------------------
# preise.py entscheidet laden, entladen oder warten, geschaltet wird hier, mit
# demselben Ablauf wie fuer die Fenster: Bestaetigung, Wiederholung, Pausen
# zwischen den Aufrufen, Kalibrierung und Kaelte-Weckruf gehen vor.
# Unterschiede zum Zeitplan: Es gilt fuer alle Geraete, die der Watchdog
# ueberwacht ("ausgenommen" gilt nicht), die Ladeleistung wird aufgeteilt, und
# ein Eingriff von Hand pausiert den Preis fuer alle Geraete, bis der Preisplan
# das naechste Mal wechselt oder jemand ihn auf /preise fortsetzt.
def _preis_path():
    return os.path.join(_data_dir, PREIS_FILE)


def _preis_load():
    try:
        with open(_preis_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        ids = lambda v: [int(i) for i in (v or [])]
        p, ra = d.get("pause"), d.get("raeum")
        if isinstance(p, dict) and p.get("art") in PREIS_ART:
            _pr["pause"] = {"t": str(p.get("t")), "id": p.get("id") if isinstance(p.get("id"), int) else None,
                            "art": p["art"], "mode": p.get("mode") if p.get("mode") in MODES else None}
        _pr["laden"] = ids(d.get("laden"))
        if isinstance(ra, dict):
            _pr["raeum"] = {"keep": ids(ra.get("keep")), "neu": True}
        elif d.get("an") and not _pr["pause"]:
            _pr["war_an"] = True                     # Preis hat vor dem Neustart geschaltet
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError, TypeError) as e:
        _err("Strompreis: Zustandsdatei nicht lesbar ({}) - beginnt neu".format(e))


def _preis_save():
    with _lock:
        d = {"version": 1, "an": _pr["an"], "pause": _pr["pause"], "laden": _pr["laden"],
             "raeum": {"keep": _pr["raeum"]["keep"]} if _pr["raeum"] else None}
    try:
        tmp = _preis_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
        os.replace(tmp, _preis_path())
    except OSError as e:
        _err("Strompreis: Zustand nicht gespeichert ({})".format(e))


PREIS_ART = {"da": "Entladen von Hand geaendert", "laden": "von Hand geladen",
             "ladeende": "Laden von Hand beendet", "fix": "Fix-Leistung von Hand geaendert"}


def _preis_plan(keep=()):
    return {"enabled": True, "outside": "zero", "windows": [], "excluded": list(keep)}


def _preis_job():
    """Was tick() fuer den Strompreis tun soll. None = Zeitplan wie immer,
    sonst {"art": preis | raeum | ruhe, "plan", "mode", "edge", ...}.
    ruhe: pausiert bzw. noch keine Entscheidung - auch die Fenster ruhen."""
    ruhe = {"art": "ruhe", "plan": _preis_plan(), "mode": None, "edge": False}
    if _preis is None:
        pr = None
    else:
        try:
            pr = _preis()                            # ausserhalb des Locks: rechnet und fragt jetzt()
        except Exception as e:
            _err("Strompreis: keine Entscheidung ({})".format(e))
            return ruhe
    _d, minute, now = _now()
    txt = None
    try:
        with _lock:
            soll_vor, _pr["soll"] = _pr["soll"], pr is not None
            if pr is None:
                if _pr["pause"]:
                    txt = "Strompreis schaltet nicht mehr, Pause aufgehoben"
                    _pr.update({"pause": None, "an": False, "mode": None})
                    if not _pr["raeum"]:
                        _preis_zurueck()
                elif _pr["an"] or _pr.pop("war_an", False):
                    txt = "Strompreis schaltet nicht mehr - Laden beenden, Entladen freigeben"
                    _pr.update({"an": False, "mode": None, "raeum": {"keep": [], "neu": True}})
                elif soll_vor and not _pr["raeum"]:
                    _preis_zurueck()                 # an, aber nie zum Zug gekommen
                if not _pr["raeum"]:
                    return None
            _pr.pop("war_an", None)
            _pr["bis"] = pr.get("bis") if pr else None
            p = _pr["pause"]
            if p and pr.get("mode") and not pr.get("rueck"):
                # Wechsel des Preisplans beendet die Pause. Warten nur wegen fehlender Daten zaehlt nicht.
                if p["mode"] is None:
                    p["mode"] = pr["mode"][0]
                elif p["mode"] != pr["mode"][0]:
                    txt = "Preisplan wechselt zu {} - Pause beendet, der Preis schaltet wieder alle Geraete".format(
                        mode_text(pr["mode"]))
                    _preis_pause_ende()
            ra = _pr["raeum"]
            if ra and (pr is None or _pr["pause"]):
                if ra.get("neu"):
                    for i in _pr["laden"]:           # nach einem Neustart: was fuer den Preis laedt, beenden
                        if i not in ra["keep"]:
                            _rt["charge"].setdefault(i, {"st": "run"})
                return {"art": "raeum", "plan": _preis_plan(ra["keep"]), "mode": ("zero", 0),
                        "edge": bool(ra.get("neu"))}
            if _pr["pause"] or pr.get("mode") is None:
                return ruhe
            _pr["raeum"] = None
            neu = not _pr["an"]                      # eingeschaltet, fortgesetzt oder Proxy-Start
            soll, mode, sb, cur, jetzt_m = pr["mode"][0], pr["mode"], None, _pr["mode"], [now.date().isoformat(), minute]
            if neu:
                if _pr["nach_pause"] and _kind(mode) == "charge":
                    mode, sb = ("locked", 0), jetzt_m
            else:
                if _pr["sb"] is not None:
                    if _pr["sb"] == jetzt_m:
                        mode, sb = ("locked", 0), jetzt_m
                elif _kind(cur) and _kind(mode) and _kind(cur) != _kind(mode):
                    mode, sb = ("locked", 0), jetzt_m    # eine Minute Standby zwischen Laden und Entladen
            return {"art": "preis", "plan": _preis_plan(), "mode": mode, "sb": sb, "neu": neu, "soll": soll,
                    "edge": neu or mode_key(mode) != mode_key(cur)}
    finally:
        if txt:
            _note(txt)
            _preis_save()


def _preis_zurueck():
    """Zurueck zum Zeitplan: Er schaltet im naechsten Durchlauf wie an einer Planzeit."""
    _rt["prev_key"] = None
    _rt["apply_now"] = plan_active(PLAN)
    _rt["devices"] = {}
    _rt["fixed"] = {"owned": True, "want": None}


def preis_anteile(cfg, w):
    """Ladeleistung w (alle zusammen) im Verhaeltnis der Hoechstleistungen auf die
    ueberwachten Geraete verteilen. {} = jedes mit seinem Maximum."""
    ids = follow_ids(_preis_plan(), cfg)
    mx = {d["id"]: charge_power(d) or 0 for d in cfg.get("devices") or [] if d.get("id") in ids}
    s = sum(mx.values())
    if not w or w >= s:
        return {}
    return {i: min(m, max(CHARGE_MIN_W, int(w * m / s))) for i, m in mx.items() if m}


def _preis_vor(pj, cfg, status, plan, mode, edge, skip, hand):
    """Vor der Entscheidung, unter _lock. Gibt (mode, hand) zurueck; pj["ein"]
    ist ein Eingriff von Hand, den der anstehende Wechsel sonst ueberschriebe."""
    if pj["art"] != "preis":
        return mode, hand
    follow = follow_ids(plan, cfg) - skip
    if pj["neu"]:
        # Uebernahme aller Geraete: auch laufendes manuelles Laden gehoert jetzt dem Preis
        for d in cfg.get("devices") or []:
            if d.get("id") in follow and _manual(d):
                _rt["charge"][d["id"]] = {"st": "run"}
        _rt["hand_at"], _rt["hand_fix"], _pr["cnt"], hand = {}, None, {}, set()
    elif edge and (hand or _hand_fix()):
        alt, notes = _pr["mode"], []
        rc, devs, fx = json.loads(json.dumps([list(_rt["charge"].items()), list(_rt["devices"].items()), _rt["fixed"]]))
        rc, devs = {i: r for i, r in rc}, {i: r for i, r in devs}
        vor = {i: r["st"] for i, r in rc.items()}
        evaluate_charge(cfg, status, alt, False, False, follow, rc, notes, hand)
        busy = set(i for i, r in rc.items() if r["st"] in ("run", "stop"))
        evaluate(plan, cfg, status, alt[0] in DISCHARGE_MODES, False, devs, (), notes, busy, hand, skip, voll=False)
        evaluate_fixed(cfg, alt, False, fx, bool(devs))
        pj["ein"] = _preis_eingriff(cfg, status, notes, vor, devs, rc, fx, hand, dict(_pr["cnt"]), nur_sicher=True)
    if mode[0] == "charge":
        mode = tuple(mode[:3]) + (preis_anteile(cfg, _cpow(mode)),)
    return mode, hand


def _hand_fix():
    return _rt["hand_fix"] is not None and time.monotonic() - _rt["hand_fix"] < HAND_S


def _preis_eingriff(cfg, status, notes, vor, devs, rc, fx, hand, cnt, nur_sicher=False):
    """Hat jemand von Hand eingegriffen? (id, art) oder None. Nicht dazu zaehlen
    voller Akku, Spannungssperre, offline (wie beim Zeitplan). Ohne eindeutiges
    Signal aus dem Dashboard erst nach CONFIRM_N Pruefungen (cnt)."""
    hubs = {h.get("id"): h for h in ((status or {}).get("hubs") or []) if isinstance(h, dict)}
    cdev = {d.get("id"): d for d in cfg.get("devices") or []}
    for i, kind, _n in notes:
        if kind in ("hand1", "hand0"):
            return i, "da"
        if kind in ("byhand", "gone") and vor.get(i) == "run":
            s, mx = _soc(hubs.get(i)), (cdev.get(i) or {}).get("maxSoc")
            if kind == "byhand" or s is None or s < min(mx if isinstance(mx, (int, float)) else 100, 100) - 1:
                return i, "ladeende"                 # sonst: voll, zendash hat das Laden selbst beendet
    for i, r in devs.items():
        if r["owned"] or r["reason"] != "manual" or (rc.get(i) or {}).get("st") in ("wait", "run", "stop"):
            cnt.pop(i, None)
            continue
        cnt[i] = cnt.get(i, 0) + 1
        if i in hand or (cnt[i] >= CONFIRM_N and not nur_sicher):
            return i, "laden"
    if fx["owned"]:
        cnt.pop("fix", None)
    else:
        cnt["fix"] = cnt.get("fix", 0) + 1
        if _hand_fix() or (cnt["fix"] >= CONFIRM_N and not nur_sicher):
            return None, "fix"
    return None


def _preis_pause_ende():
    _pr.update({"pause": None, "raeum": None, "an": False, "mode": None, "sb": None, "cnt": {}, "nach_pause": True})
    _rt["hand_at"], _rt["hand_fix"] = {}, None


def _preis_pause(cfg, soll, i, art):
    """Eingriff von Hand: Preis fuer alle Geraete pausieren, bis der Preisplan etwas
    anderes will als jetzt (soll) oder jemand ihn auf /preise fortsetzt. Das geaenderte Geraet
    bleibt, wie es ist, die anderen werden aufgeraeumt (Laden beenden, Entladen frei).
    Ausnahme Laden beendet: Die Entladesperre danach stammt aus dem Vorzustand, also vom
    Preis und nicht von Hand. Sie bliebe sonst unbemerkt stehen, deshalb wird freigegeben."""
    with _lock:
        _pr.update({"pause": {"t": _now()[2].isoformat(timespec="seconds"), "id": i, "art": art, "mode": soll}, "an": False,
                    "mode": None, "sb": None, "cnt": {}, "raeum": {"keep": [] if i is None or art == "ladeende" else [i], "neu": True}})
        if i is not None:
            _rt["charge"].pop(i, None)
    lbl = next((d.get("label") for d in cfg.get("devices") or [] if d.get("id") == i), None)
    _note("{}{} - Preisplan pausiert fuer alle Geraete bis zum naechsten Wechsel, frueher mit \"Preisplan fortsetzen\" auf /preise".format(
        "{}: ".format(lbl or "dev%d" % i) if i is not None else "", PREIS_ART[art]))
    _preis_save()


def _preis_nach(pj, cfg, skip):
    """Nach dem Schreiben: merken, wer laedt, und das Aufraeumen abschliessen."""
    with _lock:
        alt = [_pr["laden"], bool(_pr["raeum"]), _pr["an"]]
        _pr["laden"] = sorted(i for i, r in _rt["charge"].items() if r["st"] in ("run", "stop") or "pre" in r)
        fertig = False
        if pj["art"] == "raeum" and _pr["raeum"]:
            offen = any(r["st"] in ("wait", "run", "stop", "ended", "fix") for r in _rt["charge"].values()) or \
                any(r["want"] is not None for r in _rt["devices"].values()) or _rt["fixed"]["want"] is not None
            if not (plan_active(PLAN) and not _pr["soll"]):
                # Ohne Zeitplan danach: auch auf die Zellspannung und auf das Ende einer
                # Kalibrierung warten, sonst bliebe das Geraet gesperrt
                offen = offen or any(r["pending"] is True for r in _rt["devices"].values()) or \
                    bool((follow_ids(_preis_plan(_pr["raeum"]["keep"]), cfg)) & skip)
            if not offen or _rt["write_error"]:
                fertig = True
                _pr["raeum"] = None
                _preis_zurueck()
                if _pr["soll"]:
                    _rt["apply_now"] = False
        neu = alt != [_pr["laden"], bool(_pr["raeum"]), _pr["an"]] or pj.get("neu")
    if fertig:
        _note("Strompreis: aufgeraeumt" + (", Zeitplan uebernimmt" if _rt["apply_now"] else ""))
    if neu:
        _preis_save()


def preis_weiter():
    """POST /prices/weiter: Knopf "Preisplan fortsetzen". Gibt (ok, fehler) zurueck."""
    with _lock:
        if not _pr["pause"]:
            return False, "Der Preisplan ist nicht pausiert"
        _preis_pause_ende()
    _note("Preisplan fortgesetzt - der Strompreis schaltet wieder alle Geraete")
    _preis_save()
    _wake.set()
    return True, None


def preis_stand():
    """Fuer /prices, /schedule und Diagnose: None (Strompreis schaltet nicht) oder
    {"an", "mode", "pause": {"t", "id", "label", "art"} | None, "raeum"}."""
    with _lock:
        if not _pr["soll"] and not _pr["raeum"]:
            return None
        p = dict(_pr["pause"]) if _pr["pause"] else None
        if p:
            p["label"] = next((d.get("label") for d in (_rt["cfg"] or {}).get("devices") or []
                               if d.get("id") == p["id"]), None) if p["id"] is not None else None
        m = _pr["mode"] if _pr["an"] else None
        return {"soll": _pr["soll"], "an": _pr["an"], "mode": m[0] if m else None, "pause": p,
                "raeum": bool(_pr["raeum"]), "bis": _pr["bis"], "error": _rt["error"] or _rt["write_error"],
                "noWd": _rt["no_watchdog"]}


def wecken():
    """Vom Strompreis nach geaenderten Einstellungen: gleich pruefen statt zur naechsten Minute."""
    _wake.set()


def _gilt(day, minute, d=None):
    """Betriebsart, die gerade geschaltet wird: Preis oder Fenster; None = keine."""
    if _pr["soll"] or _pr["raeum"]:
        return _pr["mode"] if _pr["an"] else None
    return effective_mode(PLAN, day, minute, d) if plan_active(PLAN) else None


def note_text(cfg, i, kind, n):
    """Protokollzeile zu evaluate/evaluate_charge (ab 6.6.1)."""
    lbl = next((d.get("label") for d in cfg.get("devices") or [] if d.get("id") == i), None) or "dev%d" % i
    t = {
        "gone?": "meldet kein manuelles Laden mehr ({n}/{N}) - Laden bleibt beim Plan, pruefe erneut",
        "gone": "kein manuelles Laden mehr ({N}x hintereinander) - Laden gilt als beendet (von Hand, nicht ueber das Dashboard)",
        "full": "Akku voll - Laden beendet, Plan gibt das Geraet ab",
        "byhand": "Laden im Dashboard beendet - Plan gibt das Geraet ab",
        "offline": "offline - Laden bleibt beim Plan",
        "back": "laedt wieder wie geplant - {n} Fehlmeldung(en) ignoriert",
        "hand?": "Entladen-Schalter weicht vom Plan ab ({n}/{N}) - pruefe erneut",
        "voltlock": "Spannungssperre des Watchdogs - kein Eingriff von Hand, Entladen bleibt gesperrt bis zur Freigabe von Hand oder zum naechsten Wechsel",
        "hand1": "Entladen von Hand freigegeben{w} - Plan haelt still bis zum naechsten Wechsel",
        "hand0": "Entladen von Hand gesperrt{w} - Plan haelt still bis zum naechsten Wechsel",
    }.get(kind, kind)
    w = " ({}x hintereinander)".format(CONFIRM_N) if n else " (Dashboard)"
    return "{}: {}".format(lbl, t.format(n=n, N=CONFIRM_N, w=w))


# ---------------------------------------------------------------
# minSoc-Reserve (minSoC je Monat)
# ---------------------------------------------------------------
def _ms_path():
    return os.path.join(_data_dir, MINSOC_STATE_FILE)


def _ms_load():
    try:
        with open(_ms_path(), encoding="utf-8") as fh:
            a = json.load(fh).get("applied")
        if isinstance(a, str) and re.match(r"^\d{4}-\d{2}$", a):
            _ms["applied"] = a
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError) as e:
        _err("minSoc-Reserve: Zustandsdatei nicht lesbar ({}) - Monat wird neu angewendet".format(e))


def _ms_save(applied):
    try:
        tmp = _ms_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"applied": applied}, fh)
        os.replace(tmp, _ms_path())
    except OSError as e:
        _err("minSoc-Reserve: Zustand nicht gespeichert ({})".format(e))


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def sunset_minute(day, lat, lon):
    return sun_minute(day, lat, lon)


def sun_minute(day, lat, lon, rise=False):
    """Sonnenuntergang bzw. mit rise Sonnenaufgang (Ortszeit des Rechners) als Minute des Tages, None bei
    Polartag/-nacht. Wie im Dashboard: Almanac for Computers, Zenit 90,833
    Grad, genau auf etwa 1-2 Minuten."""
    r = math.pi / 180
    n = day.timetuple().tm_yday
    t = n + ((6 if rise else 18) - lon / 15) / 24
    M = 0.9856 * t - 3.289
    L = (M + 1.916 * math.sin(M * r) + 0.020 * math.sin(2 * M * r) + 282.634) % 360
    RA = (math.atan(0.91764 * math.tan(L * r)) / r) % 360
    RA = (RA + math.floor(L / 90) * 90 - math.floor(RA / 90) * 90) / 15
    sin_dec = 0.39782 * math.sin(L * r)
    cos_dec = math.cos(math.asin(sin_dec))
    cos_h = (math.cos(90.833 * r) - sin_dec * math.sin(lat * r)) / (cos_dec * math.cos(lat * r))
    if cos_h > 1 or cos_h < -1:
        return None
    H = math.acos(cos_h) / r
    H = (360 - H if rise else H) / 15
    T = H + RA - 0.06571 * t - 6.622
    ut = (T - lon / 15) % 24
    utc = datetime.datetime(day.year, day.month, day.day, tzinfo=datetime.timezone.utc) + \
        datetime.timedelta(hours=ut)
    loc = utc.astimezone()
    return loc.hour * 60 + loc.minute


def _sunset_loc(today):
    """Sonnenuntergang heute aus dem Standort des Shellys (Minute), None ohne
    Standort. Der Proxy haelt den Standort einen Tag im Speicher (einen
    Fehlschlag 10 min); ein Fehlschlag wird im naechsten Takt neu versucht."""
    sun = _ms["sun"]
    if sun and sun[0] == today:
        return sun[1]
    lat = lon = None
    if _location is not None:
        try:
            loc = _location() or {}
            lat, lon = loc.get("lat"), loc.get("lon")
        except Exception:
            lat = lon = None
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        m = sunset_minute(today, lat, lon)
        if m is not None:
            _ms["sun"] = (today, m)
            return m
    return None


def sun_info(loc, today=None):
    """Sonnenzeiten heute fuer die Diagnose (ab 7.7.1): {"rise", "set" (HH:MM),
    "fromLocation"}. Ohne Standort bzw. bei Polartag/-nacht die Ersatzzeiten."""
    today = today or _now()[2].date()
    loc = loc or {}
    lat, lon = _num(loc.get("lat")), _num(loc.get("lon"))
    a = b = None
    if lat is not None and lon is not None:
        a, b = sun_minute(today, lat, lon, True), sun_minute(today, lat, lon)
    if a is None or b is None:
        return {"rise": _fmt(COLD_SUNRISE_FALLBACK_MIN), "set": _fmt(SUNSET_FALLBACK_MIN), "fromLocation": False}
    return {"rise": _fmt(a), "set": _fmt(b), "fromLocation": True}


def _sunset_today(today):
    """(Minute, aus Standort?) fuer heute, ohne Standort SUNSET_FALLBACK_MIN."""
    m = _sunset_loc(today)
    if m is not None:
        return m, True
    if _ms["sun_note"] != today:
        _ms["sun_note"] = today
        _log("minSoc-Reserve: kein Standort im Shelly - taeglicher Abgleich um {}".format(_fmt(SUNSET_FALLBACK_MIN)))
    return SUNSET_FALLBACK_MIN, False


def minsoc_tick(busy):
    """Ein Durchlauf der minSoc-Reserve, direkt nach tick() im selben Thread.
    busy = der Zeitplan hat in diesem Takt geschrieben -> erst im naechsten.
    Hoechstens EIN kvs_set_api-Aufruf (ein Geraet) je Takt."""
    _d, minute, now = _now()
    ym = "%04d-%02d" % (now.year, now.month)
    today = now.date()
    name = MONTHS[now.month - 1]
    with _lock:
        enabled = bool((PLAN.get("minSoc") or {}).get("enabled"))
        idle = _ms["flank"] is None and not _ms["apply_now"] and _ms["applied"] == ym
        due = enabled and idle and _ms["daily"] != today.isoformat()
    sun = _sunset_today(today)[0] if due else None   # ausserhalb des Locks (evtl. Netz)
    with _lock:
        ms = PLAN.get("minSoc") or {}
        if not ms.get("enabled"):
            _ms["flank"] = None
            _ms["apply_now"] = False
            _ms["error"] = None
            return                                   # aus: keine Anfrage
        target = ms["values"][now.month - 1]
        start = _ms["apply_now"] or (_ms["applied"] != ym and _ms["flank"] != ym)
        if start:
            why = ("nach dem Speichern" if _ms["apply_now"] else
                   "Monatswechsel" if (_ms["applied"] or _ms["flank"]) else "erster Durchlauf")
            _ms.update(flank=ym, apply_now=False, tries={}, skip=set(), error=None,
                       why=why, quiet=False, wrote=False)
        elif (_ms["flank"] is None and sun is not None and minute >= sun
              and _ms["daily"] != today.isoformat()):
            # Taeglicher Abgleich: nur Geraete schreiben, die abweichen
            _ms.update(flank=ym, tries={}, skip=set(), error=None,
                       why="taeglicher Abgleich", quiet=True, wrote=False,
                       daily=today.isoformat())
        if _ms["flank"] is None:
            return                                   # erledigt: bis zum naechsten Abgleich nichts
        quiet, why = _ms["quiet"], _ms["why"]
    if start:
        _note("minSoc-Reserve {}: Sollwert {} % fuer alle Geraete ({})".format(name, target, why))
    if busy:
        _log("minSoc-Reserve: Zeitplan hat gerade geschrieben - weiter im naechsten Takt")
        return
    try:
        cfg = _config(CACHE_EDGE_S)
    except Exception as e:
        with _lock:
            _ms["error"] = str(e)[:200]
        _err("minSoc-Reserve: Shelly nicht erreichbar ({}) - neuer Versuch im naechsten Takt".format(e))
        return
    todo = None
    with _lock:
        for d in sorted((d for d in cfg.get("devices") or [] if isinstance(d.get("id"), int)),
                        key=lambda d: d["id"]):
            i, lbl = d["id"], d.get("label") or "dev%d" % d["id"]
            if i in _ms["skip"]:
                continue
            cur = _num(d.get("minSoc"))
            if cur is not None and int(round(cur)) == target:
                continue
            mx = _num(d.get("maxSoc"))
            ceil = int(mx) - SOC_GAP if mx is not None else 100 - SOC_GAP
            if target > ceil:
                _ms["skip"].add(i)
                _err("minSoc-Reserve: {} kann {} % nicht uebernehmen (hoechstens {} %) - ausgelassen bis zum naechsten Wechsel".format(lbl, target, ceil))
                continue
            if _ms["tries"].get(i, 0) >= MINSOC_TRIES:
                _ms["skip"].add(i)
                _err("minSoc-Reserve: {} nach {} Versuchen nicht uebernommen - ausgelassen bis zum naechsten Wechsel".format(lbl, MINSOC_TRIES))
                continue
            _ms["tries"][i] = _ms["tries"].get(i, 0) + 1
            todo = (i, lbl, cur)
            break
        if todo is None:
            skipped = sorted(_ms["skip"])
            changed = _ms["applied"] != ym
            wrote = _ms["wrote"]
            _ms["applied"], _ms["flank"] = ym, None
            _ms["error"] = ("Ausgelassen: " + ", ".join("dev%d" % i for i in skipped)) if skipped else None
    if todo is None:
        if changed:
            _ms_save(ym)
        msg = "minSoc-Reserve {}: {} abgeschlossen, {} %{}".format(
            name, why, target, (" (ausgelassen: " + ", ".join("dev%d" % i for i in skipped) + ")") if skipped else "")
        if quiet and not wrote and not skipped:
            _log(msg + " - keine Abweichung")        # nichts geschrieben: nur im ausfuehrlichen Log
        else:
            _note(msg)
        return
    i, lbl, cur = todo
    ok, rejected = _send({"zdmc_dev%d_minSoc" % i: target})
    with _lock:
        if rejected:
            _ms["skip"].add(i)
            _ms["error"] = rejected
            _err("minSoc-Reserve: {} abgelehnt ({}) - ausgelassen bis zum naechsten Wechsel".format(lbl, rejected))
        elif ok:
            _ms["error"] = None
            _ms["wrote"] = True
            _cache_dev(i, {"minSoc": target})
            _note("minSoc-Reserve {}: {} Reserve {} -> {} % ({})".format(
                name, lbl, "?" if cur is None else "%g" % cur, target, why))
        else:
            _ms["error"] = "Schreiben fehlgeschlagen"


def _minsoc_state(cfg):
    _d, _m, now = _now()
    ym = "%04d-%02d" % (now.year, now.month)
    ms = PLAN.get("minSoc") or {}
    vals = ms.get("values") or MINSOC_DEFAULT
    ceil, who = minsoc_ceiling(cfg)
    sun = _ms["sun"]
    nxt = now.month % 12
    return {
        "month": now.month,
        "target": vals[now.month - 1],
        "nextMonth": nxt + 1,
        "nextTarget": vals[nxt],
        "applied": _ms["applied"] == ym and _ms["flank"] is None,
        "running": _ms["flank"] is not None,
        "error": _ms["error"],
        "ceiling": ceil, "ceilingBy": who,
        "checkAt": _fmt(sun[1] if sun and sun[0] == now.date() else SUNSET_FALLBACK_MIN),
        "checkBySun": bool(sun and sun[0] == now.date()),
        "devices": [{"id": d.get("id"), "label": d.get("label"), "minSoc": _num(d.get("minSoc"))}
                    for d in (cfg or {}).get("devices") or [] if isinstance(d.get("id"), int)],
    }


# ---------------------------------------------------------------
# Auto-Kalibrierung (ab 6.7.0)
# ---------------------------------------------------------------
# Je Geraet: liegt die letzte echte Vollladung (lastFull aus zendash) N Tage
# zurueck, wird ab der Startzeit aus dem Netz mit Max-Leistung bis 100 %
# geladen. Startzeit: fest (start) oder ab 7.7.0 mit sun der Sonnenuntergang
# am Standort des Shellys, ohne Standort dann start als Ersatzzeit.
# Solange das laeuft, ist das Geraet fuer alle anderen Plaene
# "nicht vorhanden" (wie ausgenommen). Der Zustand liegt in CALIB_FILE, damit
# ein Proxy-Neustart die Kalibrierung fortsetzt statt sie zu vergessen.
# Laeuft unabhaengig davon, ob der Zeitplan an ist.
def _cal_path():
    return os.path.join(_data_dir, CALIB_FILE)


def _cal_load():
    try:
        with open(_cal_path(), encoding="utf-8") as fh:
            data = json.load(fh)
        for k, r in (data.get("run") or {}).items():
            if isinstance(r, dict) and isinstance(r.get("since"), (int, float)):
                r["resumed"] = True
                r["tries"] = 0
                _cal["run"][int(k)] = r
        for name in ("tried", "act"):
            for k, v in (data.get(name) or {}).items():
                if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", v):
                    _cal[name][int(k)] = v
        for k, rows in (data.get("soc") or {}).items():
            if isinstance(rows, list):
                _cal["soc"][int(k)] = [r for r in rows if isinstance(r, list) and len(r) == 4
                                       and isinstance(r[0], str) and re.match(r"^\d{4}-\d{2}-\d{2}$", r[0])]
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError, TypeError) as e:
        _err("Kalibrierung: Zustandsdatei nicht lesbar ({}) - beginnt neu".format(e))


def _cal_save():
    try:
        run = {}
        for i, r in _cal["run"].items():
            run[str(i)] = {k: v for k, v in r.items() if k in ("since", "phase", "pre", "handover")}
            run[str(i)]["calib"] = True
        data = {"run": run,
                "tried": {str(i): v for i, v in _cal["tried"].items()},
                "act": {str(i): v for i, v in _cal["act"].items()},
                "soc": {str(i): v for i, v in _cal["soc"].items()}}
        tmp = _cal_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, _cal_path())
        return True
    except OSError as e:
        _err("Kalibrierung: Zustand nicht gespeichert ({})".format(e))
        return False


def calib_default():
    return {"enabled": False, "start": "01:00", "sun": False, "serial": False, "devices": []}


def calib_start(cb, today):
    """(Startminute, aus Sonnenuntergang?) der Kalibrierung fuer heute (ab 7.7.0).
    Mit sun der Sonnenuntergang, ohne Standort die eingestellte Zeit start.
    Ausserhalb des Locks aufrufen (evtl. Netz)."""
    if cb.get("sun") and cb.get("enabled"):
        m = _sunset_loc(today)
        if m is not None:
            return m, True
        if _cal_sun_note.get("d") != today:
            _cal_sun_note["d"] = today
            _log("Kalibrierung: kein Standort im Shelly - Start ab {} statt Sonnenuntergang".format(cb["start"]))
    return _to_min(cb["start"]), False


_cal_sun_note = {}   # Datum, an dem "ohne Standort" gemeldet wurde


def calib_ids():
    """Geraete, die gerade kalibrieren - fuer alle Plaene "nicht vorhanden"."""
    with _lock:
        return set(_cal["run"])


def _lf_date(v):
    """lastFull (JJJJMMTT) als date, sonst None."""
    try:
        v = int(v)
        return datetime.date(v // 10000, v // 100 % 100, v % 100) if v > 0 else None
    except (TypeError, ValueError):
        return None


def calib_due(days, last_full, act):
    """Faelligkeitsdatum: letzte echte Vollladung (bzw. ohne Erfassung das
    Einschalten) plus days Tage. None = unbekannt."""
    base = _lf_date(last_full)
    if base is None and act:
        try:
            base = datetime.date.fromisoformat(act)
        except ValueError:
            base = None
    return base + datetime.timedelta(days=days) if base else None


def calib_describe(plan=None):
    cb = (plan or PLAN).get("calib") or calib_default()
    if not cb["enabled"]:
        return "aus"
    on = ["dev{} alle {} Tage".format(x["id"], x["days"]) for x in cb["devices"] if x["on"]]
    at = "Sonnenuntergang (ohne Standort {})".format(cb["start"]) if cb.get("sun") else cb["start"]
    return "an, ab {}{} - {}".format(at, ", nacheinander" if cb["serial"] else "",
                                    ", ".join(on) if on else "kein Geraet")


def _cal_full(hub):
    if (hub or {}).get("online") is False:
        return False
    s = _soc(hub)
    return hub.get("socLimit") == 1 or (s is not None and s >= 100)


def calib_decide(cb, cfg, status, today, minute, hand, run, tried, act, rc, notes, noted=None,
                 start_min=None):
    """Reine Entscheidung (auch fuer Tests). Aendert run/tried (und rc bei der
    Uebergabe aus einem Ladefenster) und gibt Aufrufe zurueck.
    start_min: Startminute von calib_start() (ab 7.7.0), sonst cb["start"]:
    [(art, id, felder)], art "start" | "stop". notes: (id, art, info).
    Zurueck in den Plan: in notes mit art "back"."""
    calls = []
    noted = {} if noted is None else noted
    tiso = today.isoformat()
    on = {x["id"]: x["days"] for x in cb["devices"] if x["on"]} if cb["enabled"] else {}
    if start_min is None:
        start_min = _to_min(cb["start"])
    wd = bool((cfg.get("watchdog") or {}).get("enabled"))
    devs = {d.get("id"): d for d in cfg.get("devices") or [] if isinstance(d.get("id"), int)}
    hubs = {h.get("id"): h for h in ((status or {}).get("hubs") or []) if isinstance(h, dict)}
    now = time.time()

    def back(i, kind, info="", retry=True):
        run.pop(i, None)
        if retry:
            tried[i] = tiso
        notes.append((i, kind, info))
        notes.append((i, "back", ""))

    # 1) laufende Kalibrierungen
    for i in sorted(run):
        r = run[i]
        d, hub = devs.get(i), hubs.get(i) or {}
        if d is None:
            back(i, "gone_dev")
            continue
        man = _manual(d)
        if i not in on:
            if man:
                calls.append(("stop", i, {"inputLimit": 0}))
            back(i, "off", retry=False)
            continue
        if now - r["since"] > CALIB_MAX_H * 3600:
            if man:
                calls.append(("stop", i, {"inputLimit": 0}))
            back(i, "timeout")
            continue
        if man:
            r.pop("gone", None)
            if r.get("resumed"):
                notes.append((i, "resumed", r["since"]))
                r.pop("resumed", None)
            if r.get("phase") != "run":
                r["phase"] = "run"
            continue
        full = _cal_full(hub)
        if full:
            back(i, "done", r["since"])
            continue
        if r.get("resumed"):
            # Proxy-Neustart: laedt nicht mehr, ist aber nicht voll -> neu starten
            r.pop("resumed", None)
            r["phase"] = "start"
            r["tries"] = 0
            notes.append((i, "restart", r["since"]))
        if r.get("phase") == "start":
            if hub.get("online") is False:
                continue
            if r.get("tries", 0) >= CALIB_START_TRIES:
                back(i, "nostart")
                continue
            p = charge_power(d)
            if p is None:
                back(i, "nostart")
                continue
            r["tries"] = r.get("tries", 0) + 1
            calls.append(("start", i, start_fields(p)))
            continue
        if i in hand:
            back(i, "hand")
            continue
        if hub.get("online") is False:
            continue
        ok, n = _confirm(r, hub, "gone")
        if ok:
            back(i, "ended")
        else:
            notes.append((i, "gone?", n))

    # 2) neue Kalibrierungen
    if minute < start_min:
        return calls
    for i in sorted(on):
        if i in run or tried.get(i) == tiso:
            continue
        if cb["serial"] and run:
            break
        due = calib_due(on[i], (devs.get(i) or {}).get("lastFull"), act.get(i))
        if due is None or today < due:
            continue
        d, hub = devs.get(i), hubs.get(i) or {}
        if d is None:
            continue
        if not wd or not d.get("watch"):
            tried[i] = tiso
            notes.append((i, "nowatch", ""))
            continue
        ss = _num(hub.get("socSet"))
        if ss is not None and ss < 100:
            tried[i] = tiso
            notes.append((i, "socset", ss))
            continue
        if hub.get("online") is False:
            continue
        if _cal_full(hub):
            tried[i] = tiso
            notes.append((i, "already", ""))
            continue
        p = charge_power(d)
        if p is None:
            tried[i] = tiso
            notes.append((i, "nopower", ""))
            continue
        r_ch = rc.get(i)
        own = r_ch is not None and r_ch.get("st") in ("run", "stop", "wait")
        man = _manual(d)
        if man and not own:
            if noted.get(i) != tiso:
                noted[i] = tiso
                notes.append((i, "wait", ""))
            continue                                 # fremdes manuelles Laden: warten
        lf = _lf_date(d.get("lastFull"))
        info = (today - lf).days if lf else None
        pre = (r_ch or {}).get("pre") or {"da": bool(d.get("dischargeAllowed")), "rv": bool(d.get("reverse"))}
        rc.pop(i, None)                              # Ladefenster gibt still ab (kein Stopp)
        run[i] = {"since": now, "phase": "run" if man else "start", "pre": pre, "tries": 1 if not man else 0,
                  "handover": bool(man)}
        calls.append(("start", i, {"inputLimit": p} if man else start_fields(p)))
        notes.append((i, "handover" if man else "start", (info, p)))
    return calls


def calib_tick():
    """Ein Durchlauf der Auto-Kalibrierung, vor tick() im selben Thread."""
    _d, minute, now = _now()
    today = now.date()
    tiso = today.isoformat()
    with _lock:
        cb0 = PLAN.get("calib") or calib_default()
    start_min = calib_start(cb0, today)[0]           # ausserhalb des Locks (evtl. Netz)
    with _lock:
        cb = PLAN.get("calib") or calib_default()
        if cb is not cb0:
            return                                   # Plan eben geaendert: im naechsten Takt
        on = set(x["id"] for x in cb["devices"] if x["on"]) if cb["enabled"] else set()
        changed = False
        for i in on:
            if i not in _cal["act"]:
                _cal["act"][i] = tiso
                changed = True
        for i in list(_cal["act"]):
            if i not in on:
                del _cal["act"][i]
                changed = True
        busy = bool(_cal["run"])
        check = busy or (on and minute >= start_min and
                         any(_cal["tried"].get(i) != tiso for i in on))
    if changed:
        _cal_save()
    if not check:
        return
    try:
        cfg = _config()
        status = _status()
    except Exception:
        return                                       # tick() meldet den Fehler
    notes = []
    with _lock:
        nowm = time.monotonic()
        hand = set(i for i, t in _rt["hand_at"].items() if nowm - t < HAND_S)
        before = json.dumps([sorted(_cal["run"]), sorted(_cal["tried"].items())])
        calls = calib_decide(cb, cfg, status, today, minute, hand, _cal["run"], _cal["tried"],
                             _cal["act"], _rt["charge"], notes, _cal["noted"], start_min)
        for i, kind, _info in notes:
            if kind == "back":
                _rt["calib_back"].add(i)
        after = json.dumps([sorted(_cal["run"]), sorted(_cal["tried"].items())])
    if before != after or calls:
        _cal_save()                                  # erst sichern, dann schalten
    for i, kind, info in notes:
        if kind != "back":
            _note(calib_note(cfg, cb, i, kind, info))
    for k, (kind, i, fields) in enumerate(calls):
        if k:
            time.sleep(STEP_PAUSE_S)
        ok, _r = _send(dev_data(i, fields))
        if not ok:
            continue
        with _lock:
            _cache_dev(i, fields)
            r = _cal["run"].get(i)
            if kind == "start" and r is not None and r.get("phase") == "start":
                r["phase"] = "run"
                r["tries"] = 0
        if kind == "stop":
            _note(calib_note(cfg, cb, i, "stopped", ""))


# ---------------------------------------------------------------
# SoC-Aufzeichnung (ab 7.8.0)
# ---------------------------------------------------------------
# Je Geraet einmal am Tag zum Sonnenuntergang + SOCLOG_OFFSET_MIN der SoC,
# dazu die Tage seit der letzten Vollladung (lastFull) und ein Merker:
# "e" = Ersatzzeit (kein Standort), "k" = Kalibrierung, Kaelte-Weckruf oder
# manuelles Laden lief (SoC verfaelscht). Nur Aufzeichnung fuer eine spaetere
# Auswertung (Diagnose), steuert nichts. Liegt in CALIB_FILE, behalten werden
# SOCLOG_DAYS Tage; Luecken (Proxy aus, Geraet offline) bleiben Luecken.
def soclog_add(rows, today, soc, days, flag):
    """Wert von heute eintragen (hoechstens einer je Tag), Altes kuerzen."""
    tiso = today.isoformat()
    first = (today - datetime.timedelta(days=SOCLOG_DAYS - 1)).isoformat()
    out = [r for r in rows if first <= r[0] < tiso]
    out.append([tiso, soc, days, flag])
    return out


def soclog_tick():
    """Ein Durchlauf der SoC-Aufzeichnung, nach calib_tick() im selben Thread."""
    _d, minute, now = _now()
    today = now.date()
    tiso = today.isoformat()
    if minute < 12 * 60:
        return                                       # Sonnenuntergang nie vor Mittag: kein Netz noetig
    with _lock:
        if _cal.get("soc_day") == tiso:
            return
    sun = _sunset_loc(today)                         # ausserhalb des Locks (evtl. Netz)
    at = (sun if sun is not None else SUNSET_FALLBACK_MIN) + SOCLOG_OFFSET_MIN
    if minute < at:
        return
    if minute > at + SOCLOG_LATE_MIN:
        with _lock:
            _cal["soc_day"] = tiso                   # verpasst: heute keine Werte
        return
    try:
        cfg = _config()
        status = _status()
    except Exception:
        return                                       # naechster Takt
    hubs = {h.get("id"): h for h in ((status or {}).get("hubs") or []) if isinstance(h, dict)}
    with _lock:
        busy = set(_cal["run"]) | set(_cold["run"])
        n = 0
        for d in cfg.get("devices") or []:
            i = d.get("id")
            hub = hubs.get(i) or {}
            s = _soc(hub)
            if not isinstance(i, int) or hub.get("online") is False or s is None:
                continue
            rows = _cal["soc"].get(i) or []
            if rows and rows[-1][0] == tiso:
                continue                             # nach Neustart schon erfasst
            lf = _lf_date(d.get("lastFull"))
            flag = ("" if sun is not None else "e") + ("k" if i in busy or _manual(d) else "")
            _cal["soc"][i] = soclog_add(rows, today, s, (today - lf).days if lf else None, flag)
            n += 1
        _cal["soc_day"] = tiso
    if n:
        _cal_save()


def soclog_data():
    """{id: [[Datum, SoC, Tage seit voll, Merker], ...]} fuer die Diagnose."""
    with _lock:
        return {i: [list(r) for r in rows] for i, rows in _cal["soc"].items()}


def calib_note(cfg, cb, i, kind, info):
    lbl = next((d.get("label") for d in cfg.get("devices") or [] if d.get("id") == i), None) or "dev%d" % i

    def dur(since):
        m = int(max(0, time.time() - since) // 60)
        return "{} h {} min".format(m // 60, m % 60)

    def hhmm(since):
        return time.strftime("%H:%M", time.localtime(since))

    again = "neuer Versuch morgen ab {}".format(cb["start"])
    if kind in ("start", "handover"):
        age, p = info
        why = "zuletzt voll vor {} Tagen".format(age) if age is not None else "noch nie voll erfasst"
        how = "Ladefenster uebergeben, Laden mit {} W" if kind == "handover" else "Laden mit {} W"
        t = "Kalibrierung faellig ({}) - aus dem Plan genommen, {}".format(why, how.format(p))
    else:
        t = {
            "resumed": "Kalibrierung nach Neustart fortgesetzt (seit {})".format(hhmm(info) if info else "?"),
            "restart": "Kalibrierung nach Neustart neu gestartet (seit {}, lud nicht mehr)".format(hhmm(info) if info else "?"),
            "done": "Kalibrierung fertig (Akku voll nach {}) - zurueck im Plan".format(dur(info) if info else "?"),
            "hand": "Kalibrierung im Dashboard abgebrochen - zurueck im Plan, " + again,
            "ended": "Kalibrierung beendet, ohne voll zu sein ({}x geprueft, nicht ueber das Dashboard) - zurueck im Plan, {}".format(CONFIRM_N, again),
            "timeout": "Kalibrierung nach {} h abgebrochen (nicht voll geworden) - zurueck im Plan, {}".format(CALIB_MAX_H, again),
            "off": "Kalibrierung ausgeschaltet - zurueck im Plan",
            "gone_dev": "Kalibrierung beendet - Geraet nicht mehr in config_api",
            "nostart": "Kalibrierung: Start kam nicht an ({} Versuche) - zurueck im Plan, {}".format(CALIB_START_TRIES, again),
            "gone?": "Kalibrierung: meldet kein manuelles Laden mehr ({}/{}) - pruefe erneut".format(info, CONFIRM_N),
            "nowatch": "Kalibrierung faellig, aber nicht moeglich - Watchdog aus bzw. Geraet nicht ueberwacht (watch)",
            "socset": "Kalibrierung faellig, aber nicht moeglich - Ladegrenze am Geraet (socSet) {} % statt 100 %".format(
                "%g" % info if isinstance(info, (int, float)) else info),
            "already": "Kalibrierung faellig - Akku ist schon voll, nichts zu tun",
            "nopower": "Kalibrierung faellig, aber maxInputPower unbekannt - nicht gestartet",
            "wait": "Kalibrierung faellig - wartet, manuelles Laden laeuft",
            "stopped": "Kalibrierung: Laden beendet",
        }.get(kind, kind)
    return "{}: {}".format(lbl, t)


def _calib_state(cfg):
    _d, minute, now = _now()
    today = now.date()
    cb = PLAN.get("calib") or calib_default()
    hubs = {h.get("id"): h for h in ((_rt["status"] or {}).get("hubs") or []) if isinstance(h, dict)}
    conf = {x["id"]: x for x in cb["devices"]}
    out = []
    for d in (cfg or {}).get("devices") or []:
        i = d.get("id")
        if not isinstance(i, int):
            continue
        x = conf.get(i) or {"on": False, "days": 14}
        r = _cal["run"].get(i)
        lf = _lf_date(d.get("lastFull"))
        due = calib_due(x["days"], d.get("lastFull"), _cal["act"].get(i)) if x["on"] else None
        hub = hubs.get(i) or {}
        out.append({"id": i, "label": d.get("label"), "on": x["on"], "days": x["days"],
                    "lastFull": lf.isoformat() if lf else None,
                    "due": due.isoformat() if due else None,
                    "running": r is not None,
                    "since": time.strftime("%H:%M", time.localtime(r["since"])) if r else None,
                    "sinceDate": time.strftime("%Y-%m-%d", time.localtime(r["since"])) if r else None,
                    "soc": _soc(hub), "socSet": _num(hub.get("socSet")),
                    "triedToday": _cal["tried"].get(i) == today.isoformat()})
    sun = _ms["sun"]
    by_sun = bool(cb.get("sun") and sun and sun[0] == today)
    return {"enabled": cb["enabled"], "start": cb["start"], "sun": bool(cb.get("sun")),
            "startAt": _fmt(sun[1]) if by_sun else cb["start"], "startBySun": by_sun,
            "serial": cb["serial"], "maxHours": CALIB_MAX_H, "devices": out}



# ---------------------------------------------------------------
# Kaelte-Weckruf (ab 7.4.0)
# ---------------------------------------------------------------
def _cold_path():
    return os.path.join(_data_dir, COLD_FILE)


def _cold_load():
    try:
        with open(_cold_path(), encoding="utf-8") as fh:
            data = json.load(fh)
        for k, r in (data.get("run") or {}).items():
            if isinstance(r, dict) and isinstance(r.get("since"), (int, float)) and isinstance(r.get("pre"), dict):
                r.update({"resumed": True, "tries": 0})
                r["pre"] = {"da": bool(r["pre"].get("da")), "rv": bool(r["pre"].get("rv"))}
                _cold["run"][int(k)] = r
        for k, v in (data.get("days") or {}).items():
            if isinstance(v, dict) and isinstance(v.get("d"), str):
                _cold["days"][int(k)] = {"d": v["d"], "n": int(v.get("n") or 0),
                                         "end": float(v.get("end") or 0), "block": bool(v.get("block"))}
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError, TypeError) as e:
        _err("Kaelte-Weckruf: Zustandsdatei nicht lesbar ({}) - beginnt neu".format(e))


def _cold_save():
    try:
        keep = ("since", "phase", "pre", "why", "cw", "fixpre")
        data = {"run": {str(i): {k: r[k] for k in keep if k in r} for i, r in _cold["run"].items()},
                "days": {str(i): v for i, v in _cold["days"].items()}}
        tmp = _cold_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, _cold_path())
        return True
    except OSError as e:
        _err("Kaelte-Weckruf: Zustand nicht gespeichert ({})".format(e))
        return False


def cold_default():
    return {"enabled": False, "inputLimit": COLD_POWER_W, "maxHours": COLD_MAX_H,
            "sunOffset": COLD_SUN_OFFSET_MIN, "devices": []}


def cold_describe(plan=None):
    ck = (plan or PLAN).get("coldKick") or cold_default()
    if not ck["enabled"]:
        return "aus"
    return "an, {} W, hoechstens {} h, ab {} min nach Sonnenaufgang - {}".format(
        ck["inputLimit"], ck["maxHours"], ck["sunOffset"], ", ".join("dev%d" % i for i in ck["devices"]) or "kein Geraet")


def is_cold(hub):
    """Kaelteschutz: Geraet meldet Fehler (is_error 1) und das kuehlste Pack
    liegt unter COLD_TEMP_C. Gleiche Bedingung wie die Schneeflocke im
    Dashboard und der Befund der Diagnose."""
    t = _num((hub or {}).get("packTempLow"))
    return (hub or {}).get("isError") == 1 and t is not None and t < COLD_TEMP_C


def cold_window(today, offset):
    """(von, bis, aus Standort?) in Minuten: neuer Start nur zwischen
    Sonnenaufgang + offset und Sonnenuntergang. Gemerkt wird nur der
    Sonnenstand, ein geaenderter offset gilt also sofort."""
    sun = _cold["sun"]
    if sun and sun[0] == today:
        return (sun[1] + offset, sun[2], True)
    loc = {}
    if _location is not None:
        try:
            loc = _location() or {}
        except Exception:
            loc = {}
    lat, lon = _num(loc.get("lat")), _num(loc.get("lon"))
    if lat is not None and lon is not None:
        a, b = sun_minute(today, lat, lon, True), sun_minute(today, lat, lon)
        if a is not None and b is not None:
            _cold["sun"] = (today, a, b)
            return (a + offset, b, True)
    return (COLD_SUNRISE_FALLBACK_MIN + offset, SUNSET_FALLBACK_MIN, False)


def cold_stop_fields(d, r):
    """Felder zum Beenden. Kennt zendash den Grund einer Sperre noch (daBy),
    lief es seit dem Start durch und stellt den Vorzustand selbst her - auch
    eine Spannungssperre, die erst waehrend des Weckrufs dazukam. Sonst geht
    der gemerkte Vorzustand ausdruecklich mit: Nach einem Neustart gaebe
    zendash sonst Entladen und Netzladen frei."""
    if d.get("daBy"):
        return {"inputLimit": 0}
    return {"inputLimit": 0, "dischargeAllowed": 1 if r["pre"]["da"] else 0, "reverse": 1 if r["pre"]["rv"] else 0}


def cold_decide(ck, cfg, status, today, minute, hand, run, days, calib, charge, win, notes, why, cwkey=None):
    """Reine Entscheidung (auch fuer Tests). Aendert run und days, gibt Aufrufe
    [(art, id, felder)] zurueck, art "start" | "stop". notes: (id, art, info).
    win: (von, bis, _) fuer neue Starts. why: id -> Grund, warum trotz
    Kaelteschutz (noch) nicht gestartet wird (Anzeige). cwkey: Schluessel des
    laufenden Ladefensters oder None."""
    calls = []
    tiso = today.isoformat()
    on = set(ck["devices"]) if ck["enabled"] else set()
    wd = bool((cfg.get("watchdog") or {}).get("enabled"))
    devs = {d.get("id"): d for d in cfg.get("devices") or [] if isinstance(d.get("id"), int)}
    hubs = {h.get("id"): h for h in ((status or {}).get("hubs") or []) if isinstance(h, dict)}
    now = time.time()

    # 1) laufende Weckrufe
    for i in sorted(run):
        r = run[i]
        d, hub = devs.get(i), hubs.get(i) or {}
        if d is None:
            cold_finish(i, "gone_dev", run, days, notes, now)
            continue
        man = _manual(d)
        if d.get("daBy") == "volt":
            r["pre"]["da"] = False                   # Spannungssperre bleibt, auch nach einem Neustart von zendash
        if r.get("phase") != "stop":
            if i not in on:
                r.update({"phase": "stop", "why": "off"})
            elif now - r["since"] > ck["maxHours"] * 3600:
                r.update({"phase": "stop", "why": "timeout"})
            elif man:
                if r.pop("resumed", None):
                    notes.append((i, "resumed", r["since"]))
                r["phase"] = "run"
                r.pop("gone", None)
                if hub.get("online") is False or hub.get("isError") != 0 or hub.get("heatState") != 0:
                    r.pop("clear", None)
                elif "clear" not in r:
                    r["clear"] = now
                elif now - r["clear"] >= COLD_CLEAR_MIN * 60 - 5:
                    r.update({"phase": "stop", "why": "done"})
            elif r.pop("resumed", None):             # Proxy-Neustart, laedt nicht mehr
                r.update({"why": "restart", "fixpre": r.get("phase") == "start"})
                r["phase"] = "stop"
            elif r.get("phase") == "start":
                if r.get("tries", 0) >= CALIB_START_TRIES:
                    r.update({"phase": "stop", "why": "nostart", "fixpre": True})
                else:
                    r["tries"] = r.get("tries", 0) + 1
                    calls.append(("start", i, start_fields(charge_power(d, ck["inputLimit"]) or ck["inputLimit"])))
                    continue
            elif i in hand:
                cold_finish(i, "hand", run, days, notes, now)
                continue
            elif hub.get("online") is False:
                continue
            elif hub.get("socLimit") == 1:
                cold_finish(i, "full", run, days, notes, now)
                continue
            else:
                ok, _n = _confirm(r, hub, "gone")
                if ok:
                    cold_finish(i, "ended", run, days, notes, now)
                continue
        if r.get("phase") == "stop":
            if man:
                calls.append(("stop", i, cold_stop_fields(d, r)))
            elif r.get("fixpre") and _restore_fields(d, r["pre"], True):
                calls.append(("stop", i, _restore_fields(d, r["pre"], True)))   # Rest eines Teilerfolgs
            else:
                cold_finish(i, r.get("why") or "done", run, days, notes, now)

    # 2) neue Weckrufe
    why.clear()
    for i in sorted(on):
        d, hub = devs.get(i), hubs.get(i) or {}
        if d is None or i in run or hub.get("online") is False or not is_cold(hub):
            continue
        day = days.get(i)
        if day is None or day["d"] != tiso:
            day = {"d": tiso, "n": 0, "end": (day or {}).get("end", 0), "block": False}
        rc = charge.get(i)
        if not wd or not d.get("watch"):
            why[i] = "nowatch"
        elif day["block"]:
            why[i] = "block"
        elif day["n"] >= COLD_PER_DAY:
            why[i] = "max"
        elif win is None or minute < win[0]:
            why[i] = "early"
        elif minute >= win[1]:
            why[i] = "late"
        elif i in calib or _manual(d) or (rc is not None and rc.get("st") != "done"):
            why[i] = "busy"
        elif hub.get("socLimit") == 1:
            why[i] = "full"
        elif now - day["end"] < COLD_PAUSE_MIN * 60:
            why[i] = "pause"
        elif charge_power(d) is None:
            why[i] = "nopower"
        else:
            p = charge_power(d, ck["inputLimit"])
            day["n"] += 1
            days[i] = day
            run[i] = {"since": now, "phase": "start", "tries": 1,
                      "pre": {"da": bool(d.get("dischargeAllowed")), "rv": bool(d.get("reverse"))}}
            if rc is not None and cwkey:
                run[i]["cw"] = cwkey                 # in diesem Ladefenster schon fertig: danach nicht neu laden
            charge.pop(i, None)
            calls.append(("start", i, start_fields(p)))
            notes.append((i, "start", (day["n"], p, hub.get("packTempLow"))))
    return calls


def cold_finish(i, kind, run, days, notes, now):
    r = run.pop(i)
    day = days.setdefault(i, {"d": time.strftime("%Y-%m-%d", time.localtime(now)), "n": 1, "end": 0, "block": False})
    day["end"] = now
    if kind in ("hand", "ended"):
        day["block"] = True                          # von Hand bzw. von aussen beendet: heute nicht mehr
    notes.append((i, kind, r["since"]))
    notes.append((i, "back", r.get("cw")))


def cold_watch(on, hubs, seen, notes):
    """Zustandswechsel fuers Protokoll (auch ausserhalb eines Weckrufs)."""
    for i in list(seen):
        if i not in on:
            del seen[i]
    for i in sorted(on):
        hub = hubs.get(i) or {}
        if hub.get("online") is False or hub.get("isError") not in (0, 1):
            continue
        s = seen.setdefault(i, {"cold": False, "heat": False})
        t = hub.get("packTempLow")
        if is_cold(hub) and not s["cold"]:
            s["cold"] = True
            notes.append((i, "cold", t))
        heat = hub.get("heatState") == 1
        if heat and not s["heat"]:
            notes.append((i, "heat", t))
        s["heat"] = heat
        if s["cold"] and hub.get("isError") == 0 and not heat:
            s["cold"] = False
            notes.append((i, "warm", t))


def cold_tick():
    """Ein Durchlauf des Kaelte-Weckrufs, zwischen calib_tick() und tick()."""
    day, minute, now = _now()
    today = now.date()
    with _lock:
        ck = PLAN.get("coldKick") or cold_default()
        on = set(ck["devices"]) if ck["enabled"] else set()
        busy = bool(_cold["run"])
        if not on and not busy:
            _cold["seen"].clear()
            _cold["why"].clear()
            return
        if not busy and time.monotonic() - _cold["last"] < CHECK_S - 5:
            return
        _cold["last"] = time.monotonic()
    try:
        status = _status()
        hubs = {h.get("id"): h for h in (status.get("hubs") or []) if isinstance(h, dict)}
        hot = any(is_cold(hubs.get(i)) for i in on)
        cfg = _config(CACHE_CONFIG_S if busy or hot else CACHE_IDLE_S)
    except Exception as e:
        if not _cold["err"]:
            _cold["err"] = True
            _err("Kaelte-Weckruf wartet, Shelly liefert keine Daten: {}".format(e))
        return                                       # naechster Takt
    win = cold_window(today, ck["sunOffset"]) if hot else None        # ausserhalb des Locks (evtl. Netz)
    notes = []
    with _lock:
        _cold["err"] = False
        nowm = time.monotonic()
        hand = set(i for i, t in _rt["hand_at"].items() if nowm - t < HAND_S)
        mode = _gilt(day, minute)
        cwkey = mode_key(mode) if mode and mode[0] == "charge" else None
        before = json.dumps([_cold["run"], _cold["days"]], sort_keys=True)
        cold_watch(on, hubs, _cold["seen"], notes)
        calls = cold_decide(ck, cfg, status, today, minute, hand, _cold["run"], _cold["days"],
                            set(_cal["run"]), _rt["charge"], win, notes, _cold["why"], cwkey)
        for i, w in sorted(_cold["why"].items()):
            if w == "full" and _cold["noted"].get(i) != today.isoformat():
                _cold["noted"][i] = today.isoformat()
                notes.append((i, "isfull", hubs[i].get("packTempLow")))
        changed = before != json.dumps([_cold["run"], _cold["days"]], sort_keys=True)
        _cold_back(notes, cwkey)
    if changed:
        _cold_save()                                 # erst sichern, dann schalten
    _cold_log(cfg, ck, notes)
    for k, (kind, i, fields) in enumerate(calls):
        if k:
            time.sleep(STEP_PAUSE_S)
        ok, _r = _send(dev_data(i, fields))
        done = []
        with _lock:
            r = _cold["run"].get(i)
            if r is None:
                continue
            if ok:
                _cache_dev(i, fields)
                if kind == "start":
                    r.update({"phase": "run", "tries": 0})
                else:
                    cold_finish(i, r.get("why") or "done", _cold["run"], _cold["days"], done, time.time())
                    _cold_back(done, cwkey)
            elif kind == "stop":
                r["fixpre"] = True                   # kam evtl. nur teilweise an: Schalter nachziehen
        _cold_save()
        _cold_log(cfg, ck, done)


def _cold_back(notes, cwkey):
    """Weckruf vorbei: Der Plan schaltet das Geraet wie an einer Planzeit.
    Laeuft gerade ein Ladefenster, das der Weckruf verdraengt hat, laedt es
    jetzt (nicht nach einem Ende von Hand)."""
    hand = set(i for i, kind, _x in notes if kind in ("hand", "ended"))
    for i, kind, cw in notes:
        if kind == "back":
            _rt["calib_back"].add(i)
            if cwkey:
                _rt["charge"][i] = {"st": "done" if i in hand or cw == cwkey else "wait"}


def _cold_log(cfg, ck, notes):
    for i, kind, info in notes:
        if kind != "back":
            _note(cold_note(cfg, ck, i, kind, info))


def cold_note(cfg, ck, i, kind, info):
    lbl = next((d.get("label") for d in cfg.get("devices") or [] if d.get("id") == i), None) or "dev%d" % i
    if kind == "start":
        n, p, t = info
        txt = "gestartet ({}/{} heute), Laden mit {} W, kuehlstes Pack {} Grad - aus dem Plan genommen".format(
            n, COLD_PER_DAY, p, t)
    elif kind in ("cold", "heat", "warm", "isfull"):
        txt = {"cold": "Kaeltewarnung (kuehlstes Pack {} Grad)",
               "heat": "Heizung an (kuehlstes Pack {} Grad)",
               "warm": "Kaelteschutz vorbei (kuehlstes Pack {} Grad)",
               "isfull": "Akku voll - nicht gestartet (kuehlstes Pack {} Grad)"}[kind].format(info)
    elif kind == "resumed":
        txt = "nach Neustart fortgesetzt (seit {})".format(time.strftime("%H:%M", time.localtime(info)))
    else:
        why = {"done": "Kaelteschutz vorbei",
               "timeout": "Sicherheitsgrenze {} h".format(ck["maxHours"]),
               "hand": "von Hand im Dashboard, heute kein weiterer",
               "ended": "Laden von aussen beendet, heute kein weiterer",
               "full": "Akku voll",
               "off": "ausgeschaltet bzw. Geraet abgewaehlt",
               "restart": "laedt nach Proxy-Neustart nicht mehr",
               "nostart": "Start kam nicht an ({} Versuche)".format(CALIB_START_TRIES),
               "gone_dev": "Geraet nicht mehr in config_api"}.get(kind, kind)
        txt = "beendet nach {} min: {} - zurueck im Plan".format(int(max(0, time.time() - info) // 60), why)
    return "Kaelte-Weckruf {}: {}".format(lbl, txt)


def _cold_state(cfg):
    _d, _m, now = _now()
    ck = PLAN.get("coldKick") or cold_default()
    hubs = {h.get("id"): h for h in ((_rt["status"] or {}).get("hubs") or []) if isinstance(h, dict)}
    out = []
    for d in (cfg or {}).get("devices") or []:
        i = d.get("id")
        if not isinstance(i, int):
            continue
        r, hub, day = _cold["run"].get(i), hubs.get(i) or {}, _cold["days"].get(i) or {}
        out.append({"id": i, "label": d.get("label"), "on": i in ck["devices"], "running": r is not None,
                    "since": time.strftime("%H:%M", time.localtime(r["since"])) if r else None,
                    "cold": is_cold(hub) and hub.get("online") is not False, "temp": _num(hub.get("packTempLow")),
                    "supported": not hub or "isError" in hub,
                    "wait": _cold["why"].get(i),
                    "kicks": day.get("n", 0) if day.get("d") == now.date().isoformat() else 0})
    sun = _cold["sun"]
    rise = sun[1] if sun and sun[0] == now.date() else COLD_SUNRISE_FALLBACK_MIN
    return {"enabled": ck["enabled"], "perDay": COLD_PER_DAY, "pauseMin": COLD_PAUSE_MIN,
            "from": _fmt(rise + ck["sunOffset"]), "devices": out}


def _loop(stop):
    while not stop.is_set():
        with _lock:
            before = _rt["last_write_at"]
        try:
            calib_tick()
        except Exception as e:
            _err("Fehler in der Kalibrierung: {}".format(e))
        try:
            cold_tick()
        except Exception as e:
            _err("Fehler im Kaelte-Weckruf: {}".format(e))
        try:
            soclog_tick()
        except Exception as e:
            _err("Fehler in der SoC-Aufzeichnung: {}".format(e))
        try:
            wsun_tick()
        except Exception as e:
            _err("Fehler beim Sonnenfenster: {}".format(e))
        try:
            tick()
        except Exception as e:                       # nie den Thread verlieren
            _err("Fehler im Ablauf: {}".format(e))
        try:
            with _lock:
                busy = _rt["last_write_at"] != before
            minsoc_tick(busy)
        except Exception as e:
            _err("Fehler in der minSoc-Reserve: {}".format(e))
        now = time.time()
        nxt = (int(now // 60) + 1) * 60 + TICK_OFFSET_S
        _wake.clear()
        while not stop.is_set() and time.time() < nxt:
            if _wake.wait(min(5, max(0.1, nxt - time.time()))):
                break


def start(data_dir, get, say=print, location=None, preis=None):
    """Vom Proxy beim Start aufgerufen. get(endpoint, query, timeout) -> bytes,
    location() -> {"lat", "lon"} (Standort des Shellys, fuer den Sonnenuntergang),
    preis() -> Betriebsart des Strompreises (preise.steuerung, ab 8.8.0)."""
    global _data_dir, _get, _say, _thread, _location, _preis
    _preis = preis
    _data_dir, _get, _say, _location = data_dir, get, say, location
    _load()
    _ms_load()
    _cal_load()
    _cold_load()
    _preis_load()
    _note("Plan " + describe())
    if _pr["pause"]:
        _note("Preisplan pausiert seit {} ({})".format(_pr["pause"]["t"], PREIS_ART[_pr["pause"]["art"]]))
    _note("Kalibrierung " + calib_describe() +
          ("".join(" - dev{} lief vor dem Neustart (seit {})".format(
              i, time.strftime("%d.%m. %H:%M", time.localtime(r["since"]))) for i, r in sorted(_cal["run"].items()))))
    _note("Kaelte-Weckruf " + cold_describe() +
          "".join(" - dev{} lief vor dem Neustart (seit {})".format(
              i, time.strftime("%d.%m. %H:%M", time.localtime(r["since"]))) for i, r in sorted(_cold["run"].items())))
    _note("minSoc-Reserve " + minsoc_describe() +
          (" (zuletzt angewendet: {})".format(_ms["applied"]) if _ms["applied"] else ""))
    stop = threading.Event()
    _thread = threading.Thread(target=_loop, args=(stop,), name="zeitplan", daemon=True)
    _thread.start()


# ---------------------------------------------------------------
# GET /schedule
# ---------------------------------------------------------------
def state():
    day, minute, now = _now()
    _wsun_refresh()                                  # ausserhalb des Locks (evtl. Netz)
    with _lock:
        plan = json.loads(json.dumps(PLAN))
        preis = preis_stand()                        # der Strompreis schaltet, die Fenster ruhen (ab 8.8.0)
        active = plan_active(plan) if not preis else preis["an"]
        mode = _gilt(day, minute, now.date())
        allowed = (mode[0] in DISCHARGE_MODES) if mode else None
        nc = next_change(plan, day, minute, now.date()) if not preis else None
        cfg = _rt["cfg"] or {}
        wd_on = bool((cfg.get("watchdog") or {}).get("enabled")) if cfg else None
        # Erreichbarkeit nur zur Anzeige: Am Verhalten aendert "offline"
        # nichts (Sperren geht ueber die KVS, Freigeben wartet auf minVol).
        online = {h.get("id"): h.get("online") for h in ((_rt["status"] or {}).get("hubs") or [])
                  if isinstance(h, dict)}
        devices = []
        for d in cfg.get("devices") or []:
            i = d.get("id")
            if not isinstance(i, int):
                continue
            follows = i not in plan["excluded"]      # Zeitplan-Liste, gilt nicht fuer den Strompreis
            r = _rt["devices"].get(i)
            rc = _rt["charge"].get(i)
            if i in _cal["run"]:
                st = "calib"                         # ab 6.7.0: vor allem anderen
            elif i in _cold["run"]:
                st = "cold"                          # Kaelte-Weckruf (ab 7.4.0)
            elif preis and not preis["an"] and d.get("watch"):
                st = "pricepause"                    # Preisplan pausiert bzw. noch keine Entscheidung
            elif not preis and not plan["enabled"]:
                st = "off"
            elif not preis and not plan["windows"]:
                st = "empty"
            elif not preis and not follows:
                st = "excluded"
            elif wd_on is False:
                st = "nowd"
            elif not d.get("watch"):
                st = "nowatch"
            elif online.get(i) is False:
                st = "offline"
            elif rc is not None and rc["st"] in ("wait", "run", "stop") and mode and mode[0] == "charge":
                st = "charge"                        # Ladefenster: laedt (bzw. Start/Ende laeuft)
            elif r is None:
                st = "unknown"
            elif not r["owned"]:
                st = r["reason"] or "hand"
            elif allowed and r["pending"]:
                st = "voltlock" if r["pending"] == "lock" else "volt"
            else:
                st = "free" if allowed else "locked"
            devices.append({"id": i, "label": d.get("label"), "follows": follows, "state": st,
                            "dischargeAllowed": bool(d.get("dischargeAllowed")), "manual": _manual(d),
                            "daBy": d.get("daBy")})
        return {
            "version": 1,
            "plan": plan,
            "active": active,
            "allowed": allowed,
            "now": _fmt(minute), "weekday": day, "today": now.date().isoformat(),
            "next": ({"time": _fmt(nc[0]), "days": nc[1]} if nc else None),
            "mode": mode[0] if mode else None,
            "power": mode[1] if mode and mode[0] == "fixed" else None,
            "soc": (mode[1] or None) if mode and mode[0] == "charge" else None,
            "chargePower": (_cpow(mode) or None) if mode and mode[0] == "charge" else None,
            "fixed": _fixed_state(cfg, plan, active, mode),
            "limits": dict(zip(("startup", "max"), _limits(cfg)), chargeMin=CHARGE_MIN_W, chargeMax=charge_max(cfg)),
            "devices": devices,
            "error": _rt["error"] or _rt["write_error"],
            "watchdog": wd_on,
            "lastRun": (time.strftime("%H:%M:%S", time.localtime(_rt["last_run"])) if _rt["last_run"] else None),
            "minSoc": _minsoc_state(cfg),
            "calib": _calib_state(cfg),
            "coldKick": _cold_state(cfg),
            "sun": _sun_state(now.date()),
            "price": preis,
        }


def _aufgang_morgen(d):
    """Sonnenaufgang morgen als Minute des Tages (ab 8.10.1, fuer die Strompreis-
    Rechnung: nachts laedt keine Sonne nach). Ohne Standort bzw. bei Polartag/
    -nacht COLD_SUNRISE_FALLBACK_MIN. Der Proxy haelt den Standort einen Tag."""
    lat = lon = None
    if _location is not None:
        try:
            loc = _location() or {}
            lat, lon = _num(loc.get("lat")), _num(loc.get("lon"))
        except Exception:
            lat = lon = None
    m = sun_minute(d + datetime.timedelta(days=1), lat, lon, True) if lat is not None and lon is not None else None
    return m if m is not None else COLD_SUNRISE_FALLBACK_MIN


def jetzt():
    """Kurzer Stand fuer den Strompreis-Probelauf (ab 8.6.0), nur lesen:
    active (Plan an und mit Fenstern), window (ein Fenster laeuft gerade),
    mode/text (was der Plan jetzt schaltet), special (calib/cold laeuft),
    aufgang (ab 8.10.1: Sonnenaufgang morgen, Minute des Tages)."""
    day, minute, now = _now()
    with _lock:
        active = plan_active(PLAN)
        d = now.date()
        w = window_at(PLAN.get("windows"), day, minute, d) if active else None
        mode = effective_mode(PLAN, day, minute, d) if active else None
        special = "calib" if _cal["run"] else ("cold" if _cold["run"] else None)
    return {"active": active, "window": w is not None, "mode": mode[0] if mode else None,
            "text": mode_text(mode) if mode else None, "special": special, "aufgang": _aufgang_morgen(d)}


def _fixed_state(cfg, plan, active, mode):
    """Fix-Leistung fuer die Anzeige: value (aktueller KVS-Wert), state
    "plan" | "hand" | None (Plan aus / kein Geraet im Plan)."""
    cur = _cfg_fixed(cfg) if cfg else None
    if not active or not _rt["devices"] or cur is None:
        return {"value": cur, "state": None}
    fx = _rt["fixed"]
    return {"value": cur, "state": "plan" if fx["owned"] else "hand"}


# ---------------------------------------------------------------
# GET /zeitplan - die Seite
# ---------------------------------------------------------------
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
<title>Zendure Grid · Zeitplan</title>
<style>
  :root{ --amber:#F2A93B; --amber-deep:#C97C1D; --teal:#4FD1C5; --teal-deep:#1FA394; --alert:#E2574C;
    --radius-lg:1.25rem; --radius-md:.875rem; --radius-sm:.625rem; --tap:2.75rem; }
  html[data-theme="dark"]{ color-scheme:dark; --bg:#0B1220;
    --bg-glow:radial-gradient(circle at 15% -10%, rgba(79,209,197,0.14), transparent 42%),radial-gradient(circle at 92% 6%, rgba(242,169,59,0.11), transparent 38%);
    --surface:#141E33; --surface-2:#1B2740; --border:rgba(255,255,255,0.08); --text:#EAF0F6; --text-muted:#8B9BB4;
    --shadow:0 10px 30px rgba(0,0,0,0.35), 0 2px 8px rgba(0,0,0,0.25);
    --amber-text:#F2A93B; --teal-text:#4FD1C5; --alert-text:#F0776B;
    --win:rgba(79,209,197,0.30); --win-edge:#4FD1C5; --lock:rgba(139,155,180,0.14);
    --fix:rgba(242,169,59,0.38); --fix-edge:#F2A93B;
    --chg:rgba(108,182,255,0.34); --chg-edge:#6CB6FF; --blue-text:#8CC8FF; }
  html[data-theme="light"]{ color-scheme:light; --bg:#EEF3F1;
    --bg-glow:radial-gradient(circle at 12% -10%, rgba(79,209,197,0.20), transparent 42%),radial-gradient(circle at 92% 4%, rgba(242,169,59,0.18), transparent 38%);
    --surface:#FFFFFF; --surface-2:#F3F7F6; --border:rgba(15,23,32,0.08); --text:#10192B; --text-muted:#536379;
    --shadow:0 10px 24px rgba(20,30,45,0.10), 0 2px 6px rgba(20,30,45,0.06);
    --amber-text:#8A5608; --teal-text:#1B6F68; --alert-text:#CF2E22;
    --win:rgba(31,163,148,0.28); --win-edge:#1B6F68; --lock:rgba(83,99,121,0.10);
    --fix:rgba(201,124,29,0.30); --fix-edge:#8A5608;
    --chg:rgba(47,111,196,0.24); --chg-edge:#2F6FC4; --blue-text:#24589E; }
  *{box-sizing:border-box;} html,body{margin:0;padding:0;}
  html{ font-size:100%; background:var(--bg); }
  html[data-fontsize="large"]{ font-size:115%; } html[data-fontsize="xlarge"]{ font-size:130%; } html[data-fontsize="xxlarge"]{ font-size:150%; }
  body{ font-family:'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color:var(--text); background:var(--bg); }
  .app{ min-height:100vh; background-image:var(--bg-glow); padding:calc(1.25rem + env(safe-area-inset-top, 0px)) 20px 3.75rem; }
  .shell{ max-width:40rem; margin:0 auto; }
  .num{ font-family:'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace; font-feature-settings:'ss04' 1; font-variant-numeric:tabular-nums; }
  :focus-visible{ outline:2px solid var(--teal-text); outline-offset:3px; }
  h1,h2{ margin:0; font:inherit; }
  header{ display:flex; align-items:center; gap:.75rem; padding:.25rem .25rem 1.25rem; }
  .back{ display:inline-flex; align-items:center; justify-content:center; min-width:var(--tap); height:var(--tap); border-radius:999px;
    background:var(--surface); border:1px solid var(--border); box-shadow:var(--shadow); color:var(--text); text-decoration:none; font-size:1.1rem; }
  .title{ display:flex; flex-direction:column; gap:.15rem; min-width:0; }
  .title .word{ font-family:'IBM Plex Mono', monospace; font-feature-settings:'ss04' 1; font-weight:600; letter-spacing:.14em; text-transform:uppercase; font-size:1.1rem; }
  .title .word span{ color:var(--teal-text); }
  .title .sub{ font-size:.82rem; color:var(--text-muted); }
  .card{ background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow); padding:1rem 1.125rem; }
  .row{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; }
  .lbl{ font-size:.95rem; font-weight:600; }
  .hint{ display:block; font-size:.78rem; color:var(--text-muted); margin-top:.2rem; line-height:1.4; }
  .sw-btn{ position:relative; width:3.25rem; height:1.875rem; flex-shrink:0; padding:0; cursor:pointer; border-radius:999px; border:1px solid var(--border); background:var(--surface-2); }
  .sw-btn::after{ content:""; position:absolute; top:.1875rem; left:.1875rem; width:1.375rem; height:1.375rem; border-radius:50%; background:var(--text-muted); transition:transform .2s ease; }
  .sw-btn[aria-checked="true"]{ background:var(--teal-deep); border-color:transparent; }
  .sw-btn[aria-checked="true"]::after{ transform:translateX(1.375rem); background:#fff; }
  .banner{ margin-top:.875rem; padding:.75rem 1rem; border-radius:var(--radius-md); font-size:.84rem; line-height:1.45; background:var(--surface-2); border:1px solid var(--border); }
  .banner.warn{ color:var(--alert-text); }
  .banner[hidden]{ display:none; }
  .dev + .dev{ border-top:1px solid var(--border); margin-top:.875rem; padding-top:.875rem; }
  .dev-head{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; }
  .dev-name{ font-weight:600; font-size:.95rem; }
  .dev-state{ font-size:.82rem; margin-top:.15rem; }
  .st-ok{ color:var(--teal-text); } .st-lock{ color:var(--text-muted); } .st-pause{ color:var(--amber-text); } .st-warn{ color:var(--alert-text); }
  .tl{ position:relative; height:1.5rem; margin-top:.625rem; border-radius:.4rem; background:var(--lock); overflow:hidden; }
  .tl .seg{ position:absolute; top:0; bottom:0; background:var(--win); border-left:2px solid var(--win-edge); }
  .tl .seg.fixed{ background:var(--fix); border-left-color:var(--fix-edge); }
  .tl .seg.charge{ background:var(--chg); border-left-color:var(--chg-edge); }
  .tl .seg.locked{ background:transparent; border-left-color:var(--text-muted); }
  .st-fix{ color:var(--amber-text); } .st-chg{ color:var(--blue-text); }
  .tl .now{ position:absolute; top:-2px; bottom:-2px; width:2px; background:var(--alert-text); }
  .tl.off{ opacity:.35; }
  .ticks{ display:flex; justify-content:space-between; font-size:.68rem; color:var(--text-muted); margin-top:.2rem; }
  .follow{ display:flex; align-items:center; gap:.5rem; font-size:.78rem; color:var(--text-muted); }
  .follow .sw-btn{ transform:scale(.85); }
  .win{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; padding:.75rem 0; cursor:pointer; }
  .win + .win, .win + .edit, .edit + .win{ border-top:1px solid var(--border); }
  .win .t{ font-size:1.05rem; font-weight:600; }
  .win .d{ font-size:.8rem; color:var(--text-muted); margin-top:.1rem; }
  .win .chev{ color:var(--text-muted); font-size:1.1rem; }
  .badge{ display:inline-block; font-size:.72rem; font-weight:600; padding:.15rem .5rem; border-radius:999px; margin-top:.3rem; }
  .badge.zero{ background:var(--win); color:var(--teal-text); }
  .badge.fixed{ background:var(--fix); color:var(--amber-text); }
  .badge.charge{ background:var(--chg); color:var(--blue-text); }
  .badge.locked{ background:var(--lock); color:var(--text-muted); }
  .sublbl{ display:block; font-size:.72rem; color:var(--text-muted); margin-top:.875rem; }
  .seg-sw{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:.25rem; padding:.25rem; border-radius:var(--radius-md); background:var(--surface-2); border:1px solid var(--border); margin-top:.3rem; }
  .seg-sw button{ appearance:none; border:0; background:transparent; color:var(--text-muted); font:inherit; font-size:.82rem; font-weight:600; min-height:2.4rem; border-radius:var(--radius-sm); cursor:pointer; padding:0 .25rem; line-height:1.15; }
  .seg-sw button[aria-checked="true"][data-mode="zero"]{ background:var(--win); color:var(--text); box-shadow:inset 0 0 0 1px var(--win-edge); }
  .seg-sw button[aria-checked="true"][data-mode="fixed"]{ background:var(--fix); color:var(--text); box-shadow:inset 0 0 0 1px var(--fix-edge); }
  .seg-sw button[aria-checked="true"][data-mode="charge"]{ background:var(--chg); color:var(--text); box-shadow:inset 0 0 0 1px var(--chg-edge); }
  .seg-sw button[aria-checked="true"][data-mode="locked"], .seg-sw button[aria-checked="true"][data-out="locked"]{ background:var(--surface); color:var(--text); box-shadow:inset 0 0 0 1px var(--text-muted); }
  .seg-sw button[aria-checked="true"][data-out="zero"]{ background:var(--win); color:var(--text); box-shadow:inset 0 0 0 1px var(--win-edge); }
  .seg-sw.two{ grid-template-columns:repeat(2, minmax(0,1fr)); }
  @media (max-width:420px){ .seg-sw:not(.two){ grid-template-columns:repeat(2, minmax(0,1fr)); } }
  .pair{ display:flex; flex-wrap:wrap; column-gap:1.25rem; }
  .pair .power input{ width:6rem; }
  .power{ display:flex; align-items:center; gap:.5rem; margin-top:.625rem; }
  .power[hidden]{ display:none; }
  .power label{ font-size:.8rem; color:var(--text-muted); }
  .power input{ width:7rem; min-height:var(--tap); padding:0 .625rem; font:inherit; font-size:1rem; color:var(--text); background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); }
  .power .unit{ color:var(--text-muted); font-size:.9rem; }
  .empty{ font-size:.88rem; color:var(--text-muted); padding:.5rem 0; }
  .edit{ padding:.875rem 0 .375rem; }
  .times{ display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); gap:.5rem; align-items:start; }
  .times > div{ min-width:0; }
  .times label{ display:block; font-size:.72rem; color:var(--text-muted); margin-bottom:.2rem; }
  .times .sep{ color:var(--text-muted); align-self:center; padding-top:1rem; }
  .times select{ width:100%; min-height:var(--tap); padding:0 .5rem; margin-bottom:.35rem; font:inherit; font-size:.95rem; color:var(--text); background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); }
  .times select.off{ margin-bottom:0; }
  .seg-sw button:disabled{ opacity:.45; cursor:not-allowed; }
  input[type="time"]{ display:block; width:100%; min-width:0; max-width:100%; -webkit-appearance:none; appearance:none; text-align:left; min-height:var(--tap); padding:0 .625rem; font:inherit; font-size:1rem; color:var(--text); background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); }
  .chips{ display:flex; flex-wrap:wrap; gap:.375rem; margin-top:.75rem; }
  .chip{ appearance:none; min-width:2.6rem; min-height:2.4rem; padding:0 .7rem; border-radius:999px; cursor:pointer; font:inherit; font-size:.85rem; font-weight:600; color:var(--text-muted); background:var(--surface-2); border:1px solid var(--border); }
  /* ab 9.0.4: Flaeche teal-text, Schrift surface wie .wd (WCAG AA hell/dunkel) */
  .chip[aria-pressed="true"]{ background:var(--teal-text); color:var(--surface); border-color:transparent; }
  .presets{ display:flex; gap:.375rem; margin-top:.5rem; flex-wrap:wrap; }
  .preset{ appearance:none; background:none; border:0; padding:.3rem .1rem; cursor:pointer; font:inherit; font-size:.8rem; color:var(--teal-text); text-decoration:underline; text-underline-offset:3px; }
  .note{ font-size:.78rem; color:var(--text-muted); margin-top:.5rem; }
  .err{ font-size:.82rem; color:var(--alert-text); margin-top:.5rem; }
  .err:empty{ display:none; }
  .btns{ display:flex; gap:.5rem; margin-top:.875rem; }
  .btn{ font:inherit; font-size:.88rem; font-weight:600; color:var(--text); background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-sm); min-height:var(--tap); padding:.5rem .875rem; cursor:pointer; flex:1; }
  .btn:active{ transform:scale(.98); }
  .btn.ok{ background:var(--teal-text); color:var(--surface); border-color:transparent; }
  .btn.del{ flex:0 0 auto; color:var(--alert-text); }
  .btn.add{ width:100%; margin-top:.5rem; border-style:dashed; color:var(--teal-text); }
  .btn[hidden]{ display:none; }
  .rules{ margin:0; padding-left:1.1rem; font-size:.84rem; line-height:1.55; color:var(--text-muted); }
  .rules b{ color:var(--text); font-weight:600; }
  .foot{ margin-top:1.25rem; font-size:.75rem; color:var(--text-muted); text-align:center; }
  .savebar{ position:sticky; bottom:calc(.75rem + env(safe-area-inset-bottom, 0px)); margin-top:1.25rem; z-index:5; }
  .savebar .btn{ width:100%; box-shadow:var(--shadow); }
  .savebar[hidden]{ display:none; }
  .ms-grid{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:.5rem; margin-top:.875rem; }
  @media (max-width:26rem){ .ms-grid{ grid-template-columns:repeat(3, minmax(0,1fr)); } }
  .ms-cell label{ display:block; font-size:.72rem; color:var(--text-muted); margin-bottom:.2rem; }
  .ms-cell.cur label{ color:var(--teal-text); font-weight:600; }
  .ms-in{ display:flex; align-items:center; gap:.25rem; }
  .ms-in input{ width:100%; min-width:0; min-height:var(--tap); padding:0 .5rem; font:inherit; font-size:1rem; color:var(--text); background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); }
  .ms-cell.cur input{ border-color:var(--teal-text); }
  .ms-in input[aria-invalid="true"]{ border-color:var(--alert-text); }
  .ms-in .unit{ color:var(--text-muted); font-size:.85rem; }
  .ms-grid.off{ opacity:.5; }
  .cb-ctl{ display:flex; align-items:center; gap:.5rem; flex-shrink:0; }
  .cb-ctl select, .cb-time{ min-height:var(--tap); padding:0 .5rem; font:inherit; font-size:.95rem; color:var(--text); background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); }
  .power input.cb-time{ width:8.5rem; }
  .cb-chk{ display:flex; align-items:center; gap:.5rem; min-height:var(--tap); margin-top:.25rem; font-size:.9rem; cursor:pointer; }
  .cb-chk input{ width:1.15rem; height:1.15rem; margin:0; accent-color:var(--teal-deep); }
  .power label{ white-space:nowrap; }
  #ckOpts .power label{ flex:1; min-width:0; white-space:normal; }
  #ckOpts .power input{ width:5.5rem; flex:none; }
  #ckOpts .power .unit{ width:2rem; flex:none; }
  .cb-opts[hidden], #cbDevs[hidden]{ display:none; }
  .cb-run{ margin-top:.375rem; padding:.5rem .75rem; border-radius:var(--radius-sm); background:var(--chg); color:var(--text); font-weight:700; font-size:.88rem; box-shadow:inset 3px 0 0 var(--chg-edge); }
  .st-cal{ color:var(--blue-text); font-weight:700; }
  .toast{ position:fixed; left:50%; bottom:calc(1rem + env(safe-area-inset-bottom, 0px)); z-index:60; transform:translate(-50%, .75rem); max-width:calc(100vw - 32px);
    background:var(--text); color:var(--bg); border-radius:var(--radius-sm); box-shadow:var(--shadow); padding:.625rem 1rem; font-size:.86rem;
    opacity:0; pointer-events:none; transition:opacity .2s ease, transform .2s ease; }
  .toast.show{ opacity:1; transform:translate(-50%, 0); }
  /* ---- Klappbloecke, feststehende Zeitleiste, Monatsbalken (ab 8.1.0) ---- */
  dialog{ width:min(26rem,calc(100% - 32px)); padding:1.25rem; border:1px solid var(--border); border-radius:var(--radius-lg); background:var(--surface); color:var(--text); box-shadow:var(--shadow); }
  dialog::backdrop{ background:rgba(5,10,20,.55); }
  dialog h2{ margin:0; font-size:1.1rem; } dialog p{ margin:.5rem 0 1rem; font-size:.92rem; line-height:1.5; } dialog div{ display:flex; justify-content:flex-end; gap:.5rem; }
  .sec{ margin-top:.875rem; background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow); overflow:hidden; }
  .secs{ margin-top:1.5rem; }
  .sec.open{ border-color:var(--teal-text); }
  .sec.open .sec-h{ background:var(--surface-2); border-bottom:1px solid var(--border); }
  .sec.open > .card{ padding-top:1rem; }
  .sec h2{ margin:0; }
  .sec-h{ display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:center; gap:.75rem; width:100%; min-height:4rem; padding:.7rem 1.125rem; border:0; background:none; color:inherit; font:inherit; text-align:left; cursor:pointer; }
  .sec-h:focus-visible{ outline-offset:-3px; }
  .sec-h b{ display:block; font-size:1rem; font-weight:600; }
  .sec-h span span{ display:block; margin-top:.1rem; font-size:.82rem; line-height:1.4; color:var(--text-muted); }
  .sec-h span span:empty{ display:none; }
  .sec-h i{ font-style:normal; font-size:1.3rem; color:var(--text-muted); transition:transform .15s ease; }
  .sec-h[aria-expanded="true"] i{ transform:rotate(90deg); }
  .sec > .card{ border:0; border-radius:0; box-shadow:none; background:none; padding:.25rem 1.125rem 1.25rem; }
  .sec > .card[hidden]{ display:none; }
  /* Steht beim Blaettern fest, solange der Bereich Fenster offen ist; sonst nimmt .frei (fitToday) das zurueck */
  #today{ position:sticky; top:env(safe-area-inset-top, 0px); z-index:20; margin-top:.875rem; padding-bottom:.75rem; border-radius:var(--radius-lg) var(--radius-lg) 0 0; box-shadow:none; background:var(--surface); }
  #today.frei{ position:static; }
  #below{ margin-top:0; border-top:0; border-radius:0 0 var(--radius-lg) var(--radius-lg); }
  .today-h{ font-size:.95rem; font-weight:600; color:var(--text-muted); } .today-s{ font-size:1.2rem; font-weight:700; line-height:1.25; }
  #one .tl{ height:2.25rem; margin-top:.6rem; } #one .ticks{ font-size:.75rem; }
  .wd{ display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); gap:.25rem; margin-top:.6rem; }
  .wd button{ position:relative; min-height:var(--tap); padding:0; border:1px solid var(--border); border-radius:.5rem; background:none; color:inherit; font:inherit; font-size:.92rem; font-weight:600; cursor:pointer; }
  .wd button[aria-pressed="true"]{ background:var(--teal-text); border-color:var(--teal-text); color:var(--surface); }
  .wd button.td::after{ content:''; position:absolute; left:50%; bottom:.3rem; width:1rem; height:3px; margin-left:-.5rem; border-radius:2px; background:currentColor; }
  .dl{ list-style:none; margin:0; padding:0; font-size:.88rem; }
  #below .dev-head > div{ min-width:0; overflow-wrap:anywhere; } .follow{ flex:0 1 auto; text-align:right; } .follow .sw-btn{ flex:none; }
  @media (min-width:26rem){ .follow{ white-space:nowrap; } }
  .btns{ flex-wrap:wrap; }
  .dl[hidden]{ display:none; } .dl.off{ opacity:.5; }
  .dl li{ display:grid; grid-template-columns:.8rem 6.6rem minmax(0,1fr); gap:.5rem; align-items:center; padding:.22rem 0; }
  .dl li > span{ min-width:0; hyphens:auto; overflow-wrap:anywhere; } .dl .num{ white-space:nowrap; }
  @media (max-width:26rem){ .dl li{ grid-template-columns:.8rem 6.1rem minmax(0,1fr); gap:.4rem; } }
  .dl li.cur{ font-weight:700; }
  .dl .tl{ width:.8rem; height:.8rem; min-height:0; margin:0; border-radius:.2rem; overflow:hidden; }
  .dl .seg{ left:0; width:100%; }
  #devices{ margin-top:.75rem; border-top:1px solid var(--border); padding-top:.75rem; }
  .dl[hidden] + #devices{ margin-top:0; border-top:0; padding-top:0; }
  #devices .dev + .dev{ margin-top:.6rem; padding-top:.6rem; }
  .msb{ display:grid; grid-template-columns:repeat(12,minmax(0,1fr)); gap:.25rem; align-items:end; margin-top:1rem; }
  .msb.off{ opacity:.5; }
  .msb div{ display:flex; flex-direction:column; justify-content:flex-end; align-items:stretch; text-align:center; cursor:pointer; }
  .msb b{ font-size:.8rem; font-weight:600; line-height:1.3; }
  .msb i{ display:block; min-height:1px; border-radius:.2rem .2rem 0 0; background:var(--teal-text); opacity:.38; transition:height .15s ease; }
  .msb .cur i{ opacity:1; }
  .msb span{ padding-top:.2rem; border-top:1px solid var(--text-muted); font-size:.75rem; color:var(--text-muted); white-space:nowrap; overflow:hidden; }
  .msb u{ text-decoration:none; } @media (max-width:32rem){ .msb u{ display:none; } }
  .msb .cur span{ color:var(--text); font-weight:700; }
  .help{ margin-top:1rem; border:1px solid var(--border); border-radius:var(--radius-md); background:var(--surface-2); }
  .help summary{ display:flex; align-items:center; justify-content:space-between; min-height:var(--tap); padding:0 .9rem; font-size:.88rem; font-weight:600; cursor:pointer; list-style:none; }
  .help summary::-webkit-details-marker{ display:none; }
  .help summary::after{ content:'›'; font-size:1.2rem; color:var(--text-muted); transition:transform .15s ease; }
  .help[open] summary::after{ transform:rotate(90deg); }
  .help .note{ margin:0; padding:0 .9rem .8rem; font-size:.84rem; line-height:1.5; }
  /* Einstellungen einheitlich: Beschriftung links, Eingabe rechts am Rand */
  .cb-opts .power{ position:relative; justify-content:space-between; gap:.75rem; min-height:var(--tap); margin-top:.5rem; }
  .cb-opts .power label{ flex:1 1 0; min-width:0; white-space:normal; font-size:.9rem; line-height:1.35; color:var(--text); text-align:left; }
  .cb-opts .power input.cb-time{ flex:0 0 8.5rem; width:8.5rem; margin:0; text-align:left; }
  .cb-opts .power input[type="number"]{ padding-right:2.8rem; -moz-appearance:textfield; appearance:textfield; }
  .cb-opts .power input::-webkit-inner-spin-button{ display:none; }
  .cb-opts .power .unit{ position:absolute; right:.75rem; pointer-events:none; }
  .cb-chk{ flex-direction:row-reverse; justify-content:space-between; margin-top:.5rem; }
  #ckOpts .power input{ flex:0 0 8.5rem; width:8.5rem; } #ckOpts .power .unit{ width:auto; }
  #cbDevs, #ckDevs{ margin-top:.875rem; padding-top:.875rem; border-top:1px solid var(--border); }
  @media (max-width:32rem){
    #cbDevs .dev-head{ display:grid; grid-template-columns:minmax(0,1fr) auto; }
    #cbDevs .cb-ctl{ display:contents; }
    #cbDevs .cb-ctl select{ grid-column:1 / -1; grid-row:2; width:100%; }
  }
  @media (prefers-reduced-motion:reduce){ .sec-h i, .help summary::after, .msb i{ transition:none; } }
</style>
</head>
<body>
<dialog id="ask" aria-labelledby="askH" aria-describedby="askP"><h2 id="askH"></h2><p id="askP"></p><div><button type="button" class="btn" id="askNo" data-t="cancel"></button><button type="button" class="btn ok" id="askOk" data-t="askOk"></button></div></dialog>
<div class="app"><div class="shell">
  <header>
    <a class="back" href="./" id="back">←</a>
    <div class="title"><h1 class="word" id="ttl"></h1><div class="sub" data-t="sub"></div></div>
  </header>

  <div class="card">
    <div class="row">
      <span><span class="lbl" id="planLbl" data-t="active"></span></span>
      <button type="button" class="sw-btn" id="planSw" role="switch" aria-checked="false" aria-labelledby="planLbl"></button>
    </div>
    <div class="banner" id="priceBanner" hidden></div>
    <div class="banner warn" id="errBanner" hidden></div>
    <div class="banner" id="clockBanner" hidden></div>
    <div class="banner" id="fixBanner" hidden></div>
  </div>

  <div class="card" id="today"><h2 class="today-h" id="dayName"></h2><div class="today-s" id="sumToday" aria-live="polite"></div>
    <div class="wd" id="wd" role="group"></div>
    <div id="one"></div></div>
  <div class="card" id="below"><ul class="dl" id="dayList"></ul>
    <div id="devices"></div></div>

  <div class="secs">
  <section class="sec" id="sec-win"><h2><button type="button" class="sec-h" data-sec="win" aria-expanded="false"><span><b data-t="windows"></b><span id="sum-win"></span></span><i aria-hidden="true">›</i></button></h2>
  <div class="card" data-body hidden>
    <span class="sublbl" id="kindLbl" data-t="kindLbl"></span>
    <div class="seg-sw two" role="radiogroup" aria-labelledby="kindLbl" id="kindSw"><button type="button" role="radio" data-kind="fix" data-out="zero" data-t="kindFix"></button><button type="button" role="radio" data-kind="sun" data-out="zero" data-t="kindSun"></button></div>
    <div class="note" id="kindNote" hidden></div>
    <div id="windows"></div>
    <button type="button" class="btn add" id="addWin" data-t="add"></button>
    <span class="sublbl" id="outLbl" data-t="outLbl"></span>
    <div class="seg-sw two" role="radiogroup" aria-labelledby="outLbl" id="outSw"><button type="button" role="radio" data-out="locked" data-t="outLocked"></button><button type="button" role="radio" data-out="zero" data-t="outZero"></button></div>
    <details class="help"><summary data-t="help"></summary><p class="note" data-t="outNote"></p></details>
  </div></section>
  <section class="sec" id="sec-ms"><h2><button type="button" class="sec-h" data-sec="ms" aria-expanded="false"><span><b data-t="msTitle"></b><span id="sum-ms"></span></span><i aria-hidden="true">›</i></button></h2>
  <div class="card" data-body hidden id="msCard">
    <div class="row">
      <span><span class="lbl" id="msLbl" data-t="msActive"></span></span>
      <button type="button" class="sw-btn" id="msSw" role="switch" aria-checked="false" aria-labelledby="msLbl"></button>
    </div>
    <div class="dev-state" id="msState"></div>
    <div class="msb" id="msBars" aria-hidden="true"></div>
    <div class="ms-grid num" id="msGrid"></div>
    <div class="err" id="msErr"></div>
    <details class="help"><summary data-t="help"></summary><p class="note" data-t="msHint"></p><p class="note" id="msNote"></p></details>
  </div></section>
  <section class="sec" id="sec-cb"><h2><button type="button" class="sec-h" data-sec="cb" aria-expanded="false"><span><b data-t="cbTitle"></b><span id="sum-cb"></span></span><i aria-hidden="true">›</i></button></h2>
  <div class="card" data-body hidden id="cbCard">
    <div class="row">
      <span><span class="lbl" id="cbLbl" data-t="cbActive"></span></span>
      <button type="button" class="sw-btn" id="cbSw" role="switch" aria-checked="false" aria-labelledby="cbLbl"></button>
    </div>
    <div class="cb-opts" id="cbOpts">
      <div class="power"><label for="cbStart" id="cbStartLbl"></label><input type="time" id="cbStart" class="cb-time"></div>
      <label class="cb-chk"><input type="checkbox" id="cbSun"><span data-t="cbSun"></span></label>
      <div class="hint" id="cbSunInfo"></div>
      <span class="sublbl" id="cbSerLbl" data-t="cbSerLbl"></span>
      <div class="seg-sw two" role="radiogroup" aria-labelledby="cbSerLbl" id="cbSer"><button type="button" role="radio" data-ser="0" data-out="zero" data-t="cbPar"></button><button type="button" role="radio" data-ser="1" data-out="zero" data-t="cbSerial"></button></div>
    </div>
    <div id="cbDevs"></div>
    <div class="err" id="cbErr"></div>
    <details class="help"><summary data-t="help"></summary><p class="note" data-t="cbHint"></p><p class="note" data-t="cbNote"></p></details>
  </div></section>
  <section class="sec" id="sec-ck"><h2><button type="button" class="sec-h" data-sec="ck" aria-expanded="false"><span><b data-t="ckTitle"></b><span id="sum-ck"></span></span><i aria-hidden="true">›</i></button></h2>
  <div class="card" data-body hidden id="ckCard">
    <div class="row">
      <span><span class="lbl" id="ckLbl" data-t="ckActive"></span></span>
      <button type="button" class="sw-btn" id="ckSw" role="switch" aria-checked="false" aria-labelledby="ckLbl"></button>
    </div>
    <div class="cb-opts" id="ckOpts">
      <div class="power"><label for="ckPow" data-t="ckPow"></label><input type="number" inputmode="numeric" id="ckPow" class="cb-time" step="1"><span class="unit">W</span></div>
      <div class="power"><label for="ckHrs" data-t="ckHrs"></label><input type="number" inputmode="numeric" id="ckHrs" class="cb-time" min="1" max="8" step="1"><span class="unit">h</span></div>
      <div class="power"><label for="ckSun" data-t="ckSun"></label><input type="number" inputmode="numeric" id="ckSun" class="cb-time" min="0" max="60" step="5"><span class="unit">min</span></div>
    </div>
    <div id="ckDevs"></div>
    <div class="err" id="ckErr"></div>
    <details class="help"><summary data-t="help"></summary><p class="note" data-t="ckHint"></p><p class="note" data-t="ckNote"></p></details>
  </div></section>
  <section class="sec" id="sec-how"><h2><button type="button" class="sec-h" data-sec="how" aria-expanded="false"><span><b data-t="how"></b><span id="sum-how"></span></span><i aria-hidden="true">›</i></button></h2>
  <div class="card" data-body hidden><p class="note" data-t="activeHint" style="margin:0 0 .75rem"></p><ul class="rules" id="rules"></ul></div></section>
  </div>

  <div class="foot" id="foot"></div>
  <div class="savebar" id="saveBar" hidden><button type="button" class="btn ok" id="saveBtn" data-t="save"></button></div>
</div></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>
(function(){
  'use strict';
  var T = {
    de: { ttl:'Zeit|plan', sub:'Lade- und Entladefenster für alle Geräte', back:'Zurück zum Dashboard', active:'Zeitplan aktiv',
      activeHint:'In Entladefenstern wird entladen – nach Zähler (Nulleinspeisung) oder mit fester Leistung. In Ladefenstern wird aus dem Netz geladen. Was außerhalb der Fenster gilt, legst du unter der Fensterliste fest.',
      mLocked:'Gesperrt', outLbl:'Außerhalb der Fenster', outLocked:'Gesperrt', outZero:'Nulleinspeisung',
      outNote:'Gesperrt: kein Entladen außerhalb der Fenster (wie bisher). Nulleinspeisung: außerhalb der Fenster wird nach Zähler geregelt – Sperrzeiten legst du dann mit Fenstern der Betriebsart „Gesperrt“ fest.',
      mZero:'Nulleinspeisung', mFixed:'Entladen fix', mFixedW:'fix {p} W', modeLbl:'Betriebsart', daysLbl:'Wochentage', power:'Leistung',
      mCharge:'Laden', mChargeSoc:'Laden bis {s} %', socLbl:'bis', socNote:'Leer lassen: bis zum Fensterende oder bis der Akku voll ist.',
      errSoc:'Ziel zwischen 1 und 99 % angeben oder leer lassen.',
      mChargeW:'Laden mit {p} W', mChargeSocW:'Laden mit {p} W bis {s} %', stChargeW:'Plan · lädt mit {p} W {w}', stChargeSocW:'Plan · lädt mit {p} W bis {s} %, längstens {w}',
      chgNote:'Leistung je Gerät, {a} W bis Max. Leer lassen: Max (maxInputPower). Ein Gerät mit kleinerem Maximum lädt mit seinem Maximum.',
      errChg:'Ladeleistung zwischen {a} und {b} W angeben oder leer lassen.',
      stCharge:'Plan · lädt {w}', stChargeSoc:'Plan · lädt bis {s} %, längstens {w}',
      lgZero:'Nulleinspeisung', lgLocked:'gesperrt', pOff:'aus',
      errPow:'Leistung zwischen {a} und {b} W angeben.', errPowMin:'Leistung ab {a} W angeben (ganze Watt).', errOverlap:'Überschneidet sich mit {w}.',
      fixInfo:'Die Fix-Leistung gilt für alle Geräte, die entladen dürfen. Ist „Laden erlaubt“ an und gibt es Überschuss, lädt ein Gerät per AC und liefert in der Zeit keinen Fix-Anteil.',
      fixHand:'Fix-Leistung von Hand auf {v} gestellt (Plan: {p}) – gilt bis zum nächsten Wechsel.',
      windows:'Fenster', how:'So arbeitet der Plan', add:'+ Fenster hinzufügen', save:'Plan speichern',
      empty:'Noch kein Fenster. Ohne Fenster tut der Plan nichts.', from:'Von', to:'Bis', cancel:'Abbrechen', del:'Löschen', ok:'Übernehmen',
      daily:'täglich', wd:'Mo–Fr', we:'Sa, So', night:'über Mitternacht', nightNote:'Geht über Mitternacht und zählt zum Starttag.',
      days:['Mo','Di','Mi','Do','Fr','Sa','So'], daysAria:'Wochentage', follows:'folgt Plan', followsAria:'{d} folgt dem Plan',
      errTime:'Gib Start- und Endzeit ein.', errSame:'Start und Ende sind gleich. Wähle eine andere Endzeit.', errDays:'Wähle mindestens einen Wochentag.',
      stOff:'Zeitplan aus', stEmpty:'Kein Fenster angelegt', stExcluded:'Folgt dem Plan nicht', stUnknown:'Plan · greift ab {w}',
      stFree:'Plan · {m} {w}', stLocked:'Plan · gesperrt {w}', stManual:'Plan · pausiert {w} (manuelles Laden)', stFull:'Plan · pausiert {w} (Akku voll)',
      stVolt:'Plan · wartet auf Zellspannung über {v} V', stHand:'von Hand · {w}', stVoltLock:'Plan · Spannungssperre',
      stOffline:'Plan · Gerät offline', stNoWd:'Plan · schaltet nicht (Watchdog aus)', stNoWatch:'Folgt dem Plan nicht (Watchdog überwacht das Gerät nicht)',
      noWd:'Der Zeitplan braucht den Watchdog im zendash-Script (watchdog.enabled: true). Solange er aus ist, schaltet der Plan nicht.',
      until:'bis {t}', untilTomorrow:'bis morgen {t}', untilDay:'bis {d} {t}', always:'dauerhaft', next:'nächster Wechsel',
      saved:'Plan gespeichert', saveFail:'Nicht gespeichert: {e}', deleted:'Fenster gelöscht', loadFail:'Proxy nicht erreichbar: {e}',
      shelly:'Shelly nicht erreichbar – der Plan kann gerade nicht schalten ({e}).',
      clock:'Uhrzeit des Proxys: {p} – dieses Gerät zeigt {b}. Der Plan richtet sich nach dem Proxy.',
      leave:'Änderungen sind noch nicht gespeichert.',
      foot:'Proxy-Zeit {t} · letzter Durchlauf {r}',
      rules:['In jedem Fenster gilt eine Betriebsart: <b>Nulleinspeisung</b> regelt nach dem Zähler, <b>Entladen fix</b> speist die eingestellte Leistung ein – verteilt auf alle Geräte, die entladen dürfen, <b>Gesperrt</b> verbietet das Entladen. <b>Außerhalb der Fenster</b> gilt, was du unter der Fensterliste wählst: gesperrt (Standard) oder Nulleinspeisung.',
        '<b>Laden</b> lädt jedes Gerät, das dem Plan folgt, aus dem Netz – mit der eingestellten Leistung oder voll (Max), wie „Manuelles Laden“ im Dashboard. Schluss ist beim Ziel (<b>bis %</b>), bei vollem Akku oder am Fensterende. Danach gilt wieder der Zustand von vor dem Laden bzw. was außerhalb der Fenster eingestellt ist. Nicht gestartet wird, wenn das Gerät schon am Ziel, voll oder im manuellen Laden ist. Beendest du das Laden im Dashboard, startet der Plan es im selben Fenster nicht neu. Folgt ein Ladefenster direkt auf Entladen (auch Nulleinspeisung außerhalb der Fenster) oder umgekehrt, bleibt die <b>erste Minute gesperrt</b>: Erst wird das alte Fenster abgeschlossen, eine Minute später das neue begonnen.',
        'Geschaltet wird <b>nur zu den Planzeiten</b> – auch ein Wechsel der Betriebsart ist eine Planzeit. Was du dazwischen von Hand umstellst (Schalter oder Fix-Leistung), gilt bis zum nächsten Wechsel.',
        '<b>Sperren</b> klappt immer. <b>Freigeben</b> nur, wenn die schwächste Zelle über der Freigabeschwelle des Watchdogs liegt{v}, sonst wird alle zwei Minuten neu versucht.',
        'Der Plan braucht den <b>Watchdog</b> und schaltet nur Geräte, die er überwacht (<span class="num">watch: true</span>). Er nutzt dessen Messwerte und prüft zwischen den Planzeiten alle zwei Minuten.',
        '<b>Manuelles Laden</b> pausiert den Plan für dieses Gerät, solange es läuft. Danach übernimmt der Plan wieder, wenn der Schalter auf dem Planstand steht – sonst gilt „von Hand“ bis zum nächsten Wechsel. Sind <b>alle Speicher voll</b>, wird freigegeben, damit Solarstrom ins Haus kommt – sobald ein Akku danach selbst Strom abgibt, sperrt der Plan ihn wieder. Ist nur einer voll, bleibt er gesperrt: Sein Solarstrom lädt die anderen.',
        'Der Plan läuft im Proxy und richtet sich nach dessen Uhrzeit. Ist der Proxy aus, bleibt der letzte Zustand stehen. Nach einem Neustart greift er beim nächsten Wechsel; ein laufendes Laden beendet er wie geplant, startet aber keins mehr.',
        'Soll ohne Ausnahme immer nach Zähler geregelt werden, den Zeitplan einfach ausschalten.'] },
    en: { ttl:'Sche|dule', sub:'Charge and discharge windows for all devices', back:'Back to the dashboard', active:'Schedule active',
      activeHint:'Inside discharge windows the battery discharges – following the meter (zero feed-in) or at a fixed power. Inside charge windows it charges from the grid. What applies outside the windows is set below the window list.',
      mLocked:'Blocked', outLbl:'Outside the windows', outLocked:'Blocked', outZero:'Zero feed-in',
      outNote:'Blocked: no discharging outside the windows (as before). Zero feed-in: outside the windows the meter is followed – set blocked times with windows of mode “Blocked”.',
      mZero:'Zero feed-in', mFixed:'Fixed discharge', mFixedW:'fixed {p} W', modeLbl:'Mode', daysLbl:'Weekdays', power:'Power',
      mCharge:'Charge', mChargeSoc:'Charge to {s} %', socLbl:'to', socNote:'Leave empty: until the window ends or the battery is full.',
      errSoc:'Enter a target between 1 and 99 % or leave it empty.',
      mChargeW:'Charge at {p} W', mChargeSocW:'Charge at {p} W to {s} %', stChargeW:'Schedule · charging at {p} W {w}', stChargeSocW:'Schedule · charging at {p} W to {s} %, at most {w}',
      chgNote:'Power per device, {a} W up to max. Leave empty: max (maxInputPower). A device with a lower maximum charges at its maximum.',
      errChg:'Enter a charging power between {a} and {b} W or leave it empty.',
      stCharge:'Schedule · charging {w}', stChargeSoc:'Schedule · charging to {s} %, at most {w}',
      lgZero:'zero feed-in', lgLocked:'blocked', pOff:'off',
      errPow:'Enter a power between {a} and {b} W.', errPowMin:'Enter a power of at least {a} W (whole watts).', errOverlap:'Overlaps with {w}.',
      fixInfo:'The fixed power applies to all devices allowed to discharge. If “Charging allowed” is on and there is surplus, a device charges via AC and delivers no fixed share during that time.',
      fixHand:'Fixed power set to {v} by hand (schedule: {p}) – stays until the next change.',
      windows:'Windows', how:'How the schedule works', add:'+ Add window', save:'Save schedule',
      empty:'No window yet. Without a window the schedule does nothing.', from:'From', to:'To', cancel:'Cancel', del:'Delete', ok:'Apply',
      daily:'daily', wd:'Mon–Fri', we:'Sat, Sun', night:'past midnight', nightNote:'Runs past midnight and counts for the start day.',
      days:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], daysAria:'Weekdays', follows:'follows plan', followsAria:'{d} follows the schedule',
      errTime:'Enter a start and end time.', errSame:'Start and end are the same. Pick another end time.', errDays:'Pick at least one weekday.',
      stOff:'Schedule off', stEmpty:'No window yet', stExcluded:'Doesn’t follow the schedule', stUnknown:'Schedule · takes over {w}',
      stFree:'Schedule · {m} {w}', stLocked:'Schedule · blocked {w}', stManual:'Schedule · paused {w} (manual charging)', stFull:'Schedule · paused {w} (battery full)',
      stVolt:'Schedule · waiting for cell voltage above {v} V', stHand:'manual change · {w}', stVoltLock:'Schedule · voltage lock',
      stOffline:'Schedule · device offline', stNoWd:'Schedule · not switching (watchdog off)', stNoWatch:'Doesn’t follow the schedule (not monitored by the watchdog)',
      noWd:'The schedule needs the watchdog in the zendash script (watchdog.enabled: true). While it is off, the schedule doesn’t switch.',
      until:'until {t}', untilTomorrow:'until tomorrow {t}', untilDay:'until {d} {t}', always:'permanently', next:'next change',
      saved:'Schedule saved', saveFail:'Not saved: {e}', deleted:'Window deleted', loadFail:'Proxy not reachable: {e}',
      shelly:'Shelly not reachable – the schedule can’t switch right now ({e}).',
      clock:'Proxy time: {p} – this device shows {b}. The schedule follows the proxy.',
      leave:'Changes aren’t saved yet.',
      foot:'Proxy time {t} · last run {r}',
      rules:['Each window has a mode: <b>zero feed-in</b> follows the meter, <b>fixed discharge</b> feeds in the set power – shared by all devices allowed to discharge, <b>blocked</b> prevents discharging. <b>Outside the windows</b> applies what you choose below the window list: blocked (default) or zero feed-in.',
        '<b>Charge</b> charges every device that follows the schedule from the grid – at the set power or full (max), like “Manual charging” in the dashboard. It stops at the target (<b>to %</b>), with a full battery or when the window ends. Then the state from before charging applies again, or what is set for outside the windows. It doesn’t start if the device is already at the target, full or charging manually. If you stop charging in the dashboard, the schedule doesn’t restart it in the same window. If a charge window directly follows discharging (including zero feed-in outside the windows) or vice versa, the <b>first minute stays blocked</b>: the old window is closed first, the new one starts a minute later.',
        'Switching happens <b>only at the scheduled times</b> – a change of mode counts as one too. Anything you change by hand in between (switch or fixed power) stays until the next change.',
        '<b>Blocking</b> always works. <b>Releasing</b> only if the weakest cell is above the watchdog’s release threshold{v}; otherwise it retries every two minutes.',
        'The schedule needs the <b>watchdog</b> and only switches devices it monitors (<span class="num">watch: true</span>). It uses the watchdog’s readings and checks every two minutes between the scheduled times.',
        '<b>Manual charging</b> pauses the schedule for that device while it runs. Afterwards the schedule takes over again if the switch matches the schedule – otherwise it counts as a manual change until the next change. When <b>all storages are full</b>, it releases so solar power reaches the house – as soon as a battery then starts discharging, the schedule blocks it again. If only one is full, it stays blocked: its solar power charges the others.',
        'The schedule runs in the proxy and follows its clock. If the proxy is off, the last state stays. After a restart it takes over at the next change; a running charge is ended as planned, but no new one is started.',
        'To always follow the meter without exception, simply switch the schedule off.'] },
    fr: { ttl:'Plan|ning', sub:'Plages de charge et de décharge pour tous les appareils', back:'Retour au tableau de bord', active:'Planning actif',
      activeHint:'Dans les plages de décharge, la batterie se décharge – selon le compteur (injection zéro) ou à puissance fixe. Dans les plages de charge, elle se charge sur le réseau. Ce qui s’applique en dehors des plages se règle sous la liste des plages.',
      mLocked:'Bloqué', outLbl:'En dehors des plages', outLocked:'Bloqué', outZero:'Injection zéro',
      outNote:'Bloqué\u00a0: pas de décharge en dehors des plages (comme avant). Injection zéro\u00a0: en dehors des plages, la régulation suit le compteur – les périodes bloquées se définissent alors avec des plages en mode «\u00a0Bloqué\u00a0».',
      mZero:'Injection zéro', mFixed:'Décharge fixe', mFixedW:'fixe {p} W', modeLbl:'Mode', daysLbl:'Jours', power:'Puissance',
      mCharge:'Charge', mChargeSoc:'Charge jusqu’à {s} %', socLbl:'jusqu’à', socNote:'Laisser vide : jusqu’à la fin de la plage ou batterie pleine.',
      errSoc:'Indique un objectif entre 1 et 99 % ou laisse vide.',
      mChargeW:'Charge à {p} W', mChargeSocW:'Charge à {p} W jusqu’à {s} %', stChargeW:'Planning · charge à {p} W {w}', stChargeSocW:'Planning · charge à {p} W jusqu’à {s} %, au plus {w}',
      chgNote:'Puissance par appareil, de {a} W au max. Laisser vide : max (maxInputPower). Un appareil au maximum plus bas charge à son maximum.',
      errChg:'Indique une puissance de charge entre {a} et {b} W ou laisse vide.',
      stCharge:'Planning · charge {w}', stChargeSoc:'Planning · charge jusqu’à {s} %, au plus {w}',
      lgZero:'injection zéro', lgLocked:'bloqué', pOff:'arrêt',
      errPow:'Indique une puissance entre {a} et {b} W.', errPowMin:'Indique une puissance d’au moins {a} W (watts entiers).', errOverlap:'Chevauche {w}.',
      fixInfo:'La puissance fixe vaut pour tous les appareils autorisés à décharger. Si « Charge autorisée » est actif et qu’il y a un surplus, un appareil charge en AC et ne fournit pas de part fixe pendant ce temps.',
      fixHand:'Puissance fixe réglée à la main sur {v} (planning : {p}) – reste jusqu’au prochain changement.',
      windows:'Plages', how:'Fonctionnement du planning', add:'+ Ajouter une plage', save:'Enregistrer le planning',
      empty:'Aucune plage. Sans plage, le planning ne fait rien.', from:'De', to:'À', cancel:'Annuler', del:'Supprimer', ok:'Appliquer',
      daily:'tous les jours', wd:'lun–ven', we:'sam, dim', night:'après minuit', nightNote:'Dépasse minuit et compte pour le jour de début.',
      days:['lun','mar','mer','jeu','ven','sam','dim'], daysAria:'Jours de la semaine', follows:'suit le planning', followsAria:'{d} suit le planning',
      errTime:'Saisis une heure de début et de fin.', errSame:'Début et fin sont identiques. Choisis une autre heure de fin.', errDays:'Choisis au moins un jour.',
      stOff:'Planning arrêté', stEmpty:'Aucune plage', stExcluded:'Ne suit pas le planning', stUnknown:'Planning · actif {w}',
      stFree:'Planning · {m} {w}', stLocked:'Planning · bloqué {w}', stManual:'Planning · en pause {w} (charge manuelle)', stFull:'Planning · en pause {w} (batterie pleine)',
      stVolt:'Planning · attend une tension de cellule > {v} V', stHand:'modifié à la main · {w}', stVoltLock:'Planning · blocage tension',
      stOffline:'Planning · appareil hors ligne', stNoWd:'Planning · ne commute pas (watchdog arrêté)', stNoWatch:'Ne suit pas le planning (non surveillé par le watchdog)',
      noWd:'Le planning a besoin du watchdog du script zendash (watchdog.enabled: true). Tant qu’il est arrêté, le planning ne commute pas.',
      until:'jusqu’à {t}', untilTomorrow:'jusqu’à demain {t}', untilDay:'jusqu’à {d} {t}', always:'en permanence', next:'prochain changement',
      saved:'Planning enregistré', saveFail:'Non enregistré\u00a0: {e}', deleted:'Plage supprimée', loadFail:'Proxy injoignable\u00a0: {e}',
      shelly:'Shelly injoignable – le planning ne peut pas commuter ({e}).',
      clock:'Heure du proxy\u00a0: {p} – cet appareil affiche {b}. Le planning suit le proxy.',
      leave:'Les modifications ne sont pas encore enregistrées.',
      foot:'Heure du proxy {t} · dernier passage {r}',
      rules:['Chaque plage a un mode : <b>injection zéro</b> suit le compteur, <b>décharge fixe</b> injecte la puissance réglée – répartie sur tous les appareils autorisés à décharger, <b>bloqué</b> interdit la décharge. <b>En dehors des plages</b> s’applique ce que tu choisis sous la liste des plages\u00a0: bloqué (par défaut) ou injection zéro.',
        '<b>Charge</b> charge chaque appareil qui suit le planning sur le réseau – à la puissance réglée ou au max, comme « Charge manuelle » dans le tableau de bord. Elle s’arrête à l’objectif (<b>jusqu’à %</b>), batterie pleine ou en fin de plage. Ensuite, l’état d’avant la charge revient, ou ce qui est réglé pour l’extérieur des plages. Elle ne démarre pas si l’appareil est déjà à l’objectif, plein ou en charge manuelle. Si tu arrêtes la charge dans le tableau de bord, le planning ne la relance pas dans la même plage. Si une plage de charge suit directement une décharge (y compris l’injection zéro en dehors des plages) ou l’inverse, la <b>première minute reste bloquée</b> : l’ancienne plage est d’abord terminée, la nouvelle commence une minute plus tard.',
        'La commutation se fait <b>uniquement aux heures prévues</b> – un changement de mode en fait partie. Ce que tu modifies à la main entre-temps (interrupteur ou puissance fixe) reste jusqu’au prochain changement.',
        '<b>Bloquer</b> fonctionne toujours. <b>Libérer</b> seulement si la cellule la plus faible dépasse le seuil de libération du watchdog{v}, sinon nouvel essai toutes les deux minutes.',
        'Le planning a besoin du <b>watchdog</b> et ne commute que les appareils qu’il surveille (<span class="num">watch: true</span>). Il utilise ses mesures et contrôle toutes les deux minutes entre les heures prévues.',
        'La <b>charge manuelle</b> suspend le planning pour cet appareil tant qu’elle dure. Ensuite, le planning reprend si l’interrupteur correspond au planning – sinon cela compte comme modifié à la main jusqu’au prochain changement. Quand <b>tous les stockages sont pleins</b>, il libère pour que le solaire arrive dans la maison – dès qu’une batterie se décharge ensuite elle-même, le planning la bloque à nouveau. Si un seul est plein, il reste bloqué : son solaire charge les autres.',
        'Le planning tourne dans le proxy et suit son horloge. Si le proxy est arrêté, le dernier état reste. Après un redémarrage, il reprend au prochain changement ; une charge en cours est terminée comme prévu, mais aucune n’est lancée.',
        'Pour toujours suivre le compteur sans exception, il suffit d’arrêter le planning.'] }
  };
  var TM = {
    de: { msTitle:'minSoc-Reserve', msActive:'minSoc-Reserve aktiv',
      msHint:'Setzt zum Monatsbeginn die Reserve (minSoC) aller Geräte auf den Wert des Monats und gleicht sie täglich zum Sonnenuntergang ab.',
      months:['Jan','Feb','Mär','Apr','Mai','Jun','Jul','Aug','Sep','Okt','Nov','Dez'],
      monthsLong:['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'],
      msOff:'Aus – die Reserve wird nicht verändert.', msDone:'{m}: {v} % · an allen Geräten gesetzt',
      msRun:'{m}: {v} % · wird gesetzt – ein Gerät pro Minute', msWait:'{m}: {v} % · wird beim nächsten Durchlauf gesetzt',
      msNext:'ab 1. {m}: {v} %', msDirty:'Nach dem Speichern wird der Wert für {m} sofort gesetzt.',
      msRange:'Erlaubt {a} bis {b} % (Obergrenze: maxSoC {d} minus 5).', msRangeAll:'Erlaubt {a} bis {b} %.',
      msBad:'{m}: ganze Zahl von {a} bis {b} % eingeben.', msErrState:' · Hinweis: {e}',
      msDaily:' · Abgleich täglich {t} (Sonnenuntergang)', msDailyFix:' · Abgleich täglich {t} (kein Standort im Shelly)',
      msRule:'Geschrieben wird zum Monatswechsel, beim Einschalten, nach dem Speichern geänderter Werte und beim täglichen Abgleich zum Sonnenuntergang – dann nur bei Geräten, deren Reserve abweicht. Ein Gerät nach dem anderen im Minutenabstand, nie gleichzeitig. Eine Reserve, die du im Dashboard von Hand änderst, gilt bis zum nächsten Abgleich. Jeder Schreibvorgang steht im Proxy-Log.' },
    en: { msTitle:'minSoc reserve', msActive:'minSoc reserve active',
      msHint:'At the start of each month, sets the reserve (minSoC) of all devices to that month’s value and re-checks it daily at sunset.',
      months:['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],
      monthsLong:['January','February','March','April','May','June','July','August','September','October','November','December'],
      msOff:'Off – the reserve is not changed.', msDone:'{m}: {v} % · set on all devices',
      msRun:'{m}: {v} % · being set – one device per minute', msWait:'{m}: {v} % · will be set on the next run',
      msNext:'from 1 {m}: {v} %', msDirty:'After saving, the value for {m} is set right away.',
      msRange:'Allowed {a} to {b} % (upper limit: maxSoC of {d} minus 5).', msRangeAll:'Allowed {a} to {b} %.',
      msBad:'{m}: enter a whole number from {a} to {b} %.', msErrState:' · Note: {e}',
      msDaily:' · daily check {t} (sunset)', msDailyFix:' · daily check {t} (no location in the Shelly)',
      msRule:'Values are written at the change of month, when switched on, after saving changed values and at the daily check at sunset – then only for devices whose reserve differs. One device after the other, a minute apart, never at the same time. A reserve you change by hand in the dashboard applies until the next check. Every write is in the proxy log.' },
    fr: { msTitle:'Réserve minSoc', msActive:'Réserve minSoc active',
      msHint:'En début de mois, règle la réserve (minSoC) de tous les appareils sur la valeur du mois et la vérifie chaque jour au coucher du soleil.',
      months:['janv','févr','mars','avr','mai','juin','juil','août','sept','oct','nov','déc'],
      monthsLong:['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'],
      msOff:'Arrêt – la réserve n’est pas modifiée.', msDone:'{m}\u00a0: {v} % · réglée sur tous les appareils',
      msRun:'{m}\u00a0: {v} % · en cours – un appareil par minute', msWait:'{m}\u00a0: {v} % · réglée au prochain passage',
      msNext:'dès le 1er {m}\u00a0: {v} %', msDirty:'Après l’enregistrement, la valeur de {m} est réglée aussitôt.',
      msRange:'Autorisé de {a} à {b} % (limite\u00a0: maxSoC de {d} moins 5).', msRangeAll:'Autorisé de {a} à {b} %.',
      msBad:'{m}\u00a0: saisis un nombre entier de {a} à {b} %.', msErrState:' · Remarque\u00a0: {e}',
      msDaily:' · vérification quotidienne {t} (coucher du soleil)', msDailyFix:' · vérification quotidienne {t} (pas de position dans le Shelly)',
      msRule:'L’écriture a lieu au changement de mois, à l’activation, après l’enregistrement de valeurs modifiées et lors de la vérification quotidienne au coucher du soleil – alors seulement pour les appareils dont la réserve diffère. Un appareil après l’autre, à une minute d’intervalle, jamais en même temps. Une réserve modifiée à la main dans le tableau de bord vaut jusqu’à la prochaine vérification. Chaque écriture figure dans le journal du proxy.' }
  };
  var TC = {
    de: { cbTitle:'Auto-Kalibrierung', cbActive:'Auto-Kalibrierung aktiv',
      cbHint:'Lädt ein Gerät aus dem Netz auf 100 %, wenn es seit der gewählten Zahl von Tagen nicht mehr voll war. Läuft unabhängig vom Zeitplan und hat Vorrang.',
      cbStart:'Start ab', cbSun:'zum Sonnenuntergang', cbStartFix:'Ohne Standort ab', cbSunAt:'Heute ab {t} (Sonnenuntergang am Standort des Shellys).', cbSunFix:'Kein Standort im Shelly – Start ab {t}.', cbSerLbl:'Mehrere Geräte fällig', cbPar:'Gleichzeitig', cbSerial:'Nacheinander',
      cbDays:'alle {n} Tage', cbDaysAria:'Abstand für {d}', cbOnAria:'Auto-Kalibrierung für {d}',
      cbOff:'Aus', cbRun:'Kalibrierung läuft – lädt auf 100 % (seit {t}{s})', cbSoc:', jetzt {v} %',
      cbLast:'zuletzt voll {d}', cbNever:'noch nie voll erfasst – gezählt ab Einschalten', cbDue:'fällig am {d}',
      cbDueNow:'fällig – Start ab {t}', cbTried:'heute schon versucht – nächster Versuch morgen ab {t}',
      cbSocSet:'nicht möglich: Ladegrenze am Gerät (socSet) {v} % statt 100 %', cbDirty:'Wird nach dem Speichern übernommen.',
      cbErrStart:'Startzeit angeben (HH:MM).', stCalib:'Kalibrierung läuft – Pläne pausiert',
      cbNote:'Geladen wird mit voller Leistung (maxInputPower), bis zendash bei 100 % stoppt. Solange die Kalibrierung läuft, schalten Zeitplan, Ladefenster und Entladeplan das Gerät nicht – danach gilt sofort wieder der Plan. Gezählt wird ab der letzten echten Vollladung, auch per Solar. Abbrechen: im Dashboard „Manuelles Laden“ beenden, neuer Versuch am nächsten Tag. Nach 12 Stunden ohne 100 % bricht der Proxy ab. Läuft gerade ein manuelles Laden, wartet die Kalibrierung, bis es endet. Voraussetzung: Watchdog an, Gerät überwacht (watch: true), Ladegrenze 100 %. Zum Sonnenuntergang ist der Akku nach einem Sonnentag meist am vollsten und braucht am wenigsten Netzstrom – dafür entlädt das Gerät am Abend nicht, solange es kalibriert. Jeder Schritt steht im Proxy-Log.' },
    en: { cbTitle:'Auto calibration', cbActive:'Auto calibration active',
      cbHint:'Charges a device from the grid to 100 % if it hasn’t been full for the chosen number of days. Runs independently of the schedule and takes precedence.',
      cbStart:'Start from', cbSun:'at sunset', cbStartFix:'Without location from', cbSunAt:'Today from {t} (sunset at the Shelly’s location).', cbSunFix:'No location in the Shelly – starts from {t}.', cbSerLbl:'Several devices due', cbPar:'At the same time', cbSerial:'One after another',
      cbDays:'every {n} days', cbDaysAria:'Interval for {d}', cbOnAria:'Auto calibration for {d}',
      cbOff:'Off', cbRun:'Calibration running – charging to 100 % (since {t}{s})', cbSoc:', now {v} %',
      cbLast:'last full {d}', cbNever:'never recorded full – counted from switching on', cbDue:'due {d}',
      cbDueNow:'due – starts from {t}', cbTried:'already tried today – next try tomorrow from {t}',
      cbSocSet:'not possible: charge limit on the device (socSet) {v} % instead of 100 %', cbDirty:'Applied after saving.',
      cbErrStart:'Enter a start time (HH:MM).', stCalib:'Calibration running – schedules paused',
      cbNote:'Charging uses full power (maxInputPower) until zendash stops at 100 %. While calibration runs, the schedule, charge windows and discharge plan leave the device alone – afterwards the schedule applies again right away. The count starts at the last real full charge, solar included. To cancel: stop “Manual charging” in the dashboard; next try the following day. After 12 hours without 100 % the proxy cancels. If manual charging is running, calibration waits until it ends. Requires: watchdog on, device monitored (watch: true), charge limit 100 %. At sunset the battery is usually fullest after a sunny day and needs the least grid power – but the device does not discharge in the evening while it calibrates. Every step is in the proxy log.' },
    fr: { cbTitle:'Calibrage automatique', cbActive:'Calibrage automatique actif',
      cbHint:'Charge un appareil sur le réseau jusqu’à 100 % s’il n’a pas été plein depuis le nombre de jours choisi. Fonctionne indépendamment du planning et a la priorité.',
      cbStart:'Début à partir de', cbSun:'au coucher du soleil', cbStartFix:'Sans position, à partir de', cbSunAt:'Aujourd’hui à partir de {t} (coucher du soleil à la position du Shelly).', cbSunFix:'Pas de position dans le Shelly – début à partir de {t}.', cbSerLbl:'Plusieurs appareils à calibrer', cbPar:'En même temps', cbSerial:'L’un après l’autre',
      cbDays:'tous les {n} jours', cbDaysAria:'Intervalle pour {d}', cbOnAria:'Calibrage automatique pour {d}',
      cbOff:'Arrêt', cbRun:'Calibrage en cours – charge jusqu’à 100 % (depuis {t}{s})', cbSoc:', maintenant {v} %',
      cbLast:'plein le {d}', cbNever:'jamais plein enregistré – compté depuis l’activation', cbDue:'prévu le {d}',
      cbDueNow:'à faire – début à partir de {t}', cbTried:'déjà essayé aujourd’hui – nouvel essai demain à partir de {t}',
      cbSocSet:'impossible : limite de charge de l’appareil (socSet) {v} % au lieu de 100 %', cbDirty:'Appliqué après l’enregistrement.',
      cbErrStart:'Indique une heure de début (HH:MM).', stCalib:'Calibrage en cours – plannings en pause',
      cbNote:'La charge se fait à pleine puissance (maxInputPower) jusqu’à ce que zendash s’arrête à 100 %. Pendant le calibrage, le planning, les plages de charge et le plan de décharge ne commutent pas l’appareil – ensuite le planning s’applique à nouveau aussitôt. Le décompte part de la dernière vraie charge complète, solaire compris. Pour annuler : arrêter la « Charge manuelle » dans le tableau de bord, nouvel essai le lendemain. Après 12 heures sans 100 %, le proxy annule. Si une charge manuelle est en cours, le calibrage attend qu’elle se termine. Conditions : watchdog actif, appareil surveillé (watch: true), limite de charge 100 %. Au coucher du soleil, la batterie est en général la plus pleine après une journée ensoleillée et demande le moins d’électricité du réseau – en revanche, l’appareil ne se décharge pas le soir tant qu’il calibre. Chaque étape figure dans le journal du proxy.' }
  };
  var TK = {
    de: { ckTitle:'Kälte-Weckruf', ckActive:'Kälte-Weckruf aktiv',
      ckHint:'Für Geräte wie den SolarFlow 2400 Pro, die im Kälteschutz keinen Solarstrom annehmen und deshalb nicht heizen. Ein kurzes Laden aus dem Netz weckt Heizung und Solar.',
      ckPow:'Ladeleistung', ckHrs:'Höchstens', ckSun:'Kickstart nach Sonnenaufgang', ckOnAria:'Kälte-Weckruf für {d}', ckOff:'Aus', ckOk:'bereit – kein Kälteschutz{t}', ckTemp:' (kühlstes Akkupack {v} °C)',
      ckRun:'Kälte-Weckruf läuft (seit {t}{s})', ckSoc:', kühlstes Akkupack {v} °C', ckCold:'Kältewarnung', ckOld:'nicht möglich: braucht zendash 4.8.0 oder neuer',
      ckW_early:'Kickstart ab {f} ({o} min nach Sonnenaufgang)', ckW_late:'heute kein Kickstart mehr (nach Sonnenuntergang)', ckW_busy:'wartet – Gerät lädt schon', ckW_full:'kein Kickstart – Akku voll',
      ckW_pause:'zweiter Weckruf frühestens 30 min nach dem ersten', ckW_max:'heute schon {n}-mal gelaufen', ckW_block:'heute beendet – nächster Kickstart morgen', ckW_nowatch:'nicht möglich: Watchdog aus oder Gerät nicht überwacht (watch: true)', ckW_nopower:'nicht möglich: maxInputPower unbekannt',
      ckErrPow:'Ladeleistung: ganze Watt ab {a}.', ckErrHrs:'Höchstdauer: 1 bis 8 Stunden.', ckErrSun:'Kickstart nach Sonnenaufgang: 0 bis 60 Minuten.', stCold:'Kälte-Weckruf läuft – Pläne pausiert',
      ckNote:'Kickstart, wenn ein Gerät im Kälteschutz ist (es meldet einen Fehler und das kühlste Akkupack liegt unter 10 °C), frühestens zur eingestellten Zeit nach Sonnenaufgang (ohne Standort im Shelly: nach 08:00) und nur bis Sonnenuntergang. Endet, wenn Fehler und Heizung 2 min lang aus sind, spätestens nach der Höchstdauer. Höchstens zweimal am Tag je Gerät. Solange er läuft, schaltet kein Plan das Gerät, und es speist nichts ins Haus ein. Reicht die Sonne nicht, kommt der Strom bis zur eingestellten Leistung aus dem Netz. Bei vollem Akku kein Kickstart. Abbrechen: im Dashboard „Manuelles Laden“ beenden. Voraussetzung: zendash 4.8.0, Watchdog an, Gerät überwacht (watch: true). Jeder Schritt steht im Proxy-Log.' },
    en: { ckTitle:'Cold wake-up', ckActive:'Cold wake-up active',
      ckHint:'For devices like the SolarFlow 2400 Pro that accept no solar power in cold protection and therefore don’t heat. A short charge from the grid wakes heater and solar.',
      ckPow:'Charging power', ckHrs:'At most', ckSun:'Kickstart after sunrise', ckOnAria:'Cold wake-up for {d}', ckOff:'Off', ckOk:'ready – no cold protection{t}', ckTemp:' (coolest battery pack {v} °C)',
      ckRun:'Cold wake-up running (since {t}{s})', ckSoc:', coolest battery pack {v} °C', ckCold:'Cold warning', ckOld:'not possible: needs zendash 4.8.0 or newer',
      ckW_early:'kickstart from {f} ({o} min after sunrise)', ckW_late:'no kickstart any more today (after sunset)', ckW_busy:'waiting – device is already charging', ckW_full:'no kickstart – battery full',
      ckW_pause:'second wake-up at the earliest 30 min after the first', ckW_max:'already ran {n} times today', ckW_block:'stopped today – next kickstart tomorrow', ckW_nowatch:'not possible: watchdog off or device not monitored (watch: true)', ckW_nopower:'not possible: maxInputPower unknown',
      ckErrPow:'Charging power: whole watts from {a}.', ckErrHrs:'Maximum duration: 1 to 8 hours.', ckErrSun:'Kickstart after sunrise: 0 to 60 minutes.', stCold:'Cold wake-up running – schedules paused',
      ckNote:'Kickstart when a device is in cold protection (it reports an error and the coolest battery pack is below 10 °C), at the earliest the set time after sunrise (without a location in the Shelly: after 08:00) and only until sunset. Ends when error and heater have been off for 2 min, at the latest after the maximum duration. At most twice a day per device. While it runs, no schedule switches the device and it feeds nothing into the house. If there isn’t enough sun, power up to the set value comes from the grid. No kickstart with a full battery. To cancel: stop “Manual charging” in the dashboard. Requires: zendash 4.8.0, watchdog on, device monitored (watch: true). Every step is in the proxy log.' },
    fr: { ckTitle:'Réveil par grand froid', ckActive:'Réveil par grand froid actif',
      ckHint:'Pour les appareils comme le SolarFlow 2400 Pro qui n’acceptent pas de solaire en protection contre le froid et ne chauffent donc pas. Une courte charge sur le réseau réveille le chauffage et le solaire.',
      ckPow:'Puissance de charge', ckHrs:'Au plus', ckSun:'Kickstart après le lever du soleil', ckOnAria:'Réveil par grand froid pour {d}', ckOff:'Arrêt', ckOk:'prêt – pas de protection contre le froid{t}', ckTemp:' (pack le plus froid {v} °C)',
      ckRun:'Réveil par grand froid en cours (depuis {t}{s})', ckSoc:', pack le plus froid {v} °C', ckCold:'Alerte de froid', ckOld:'impossible\u00a0: nécessite zendash 4.8.0 ou plus récent',
      ckW_early:'kickstart à partir de {f} ({o} min après le lever du soleil)', ckW_late:'plus de kickstart aujourd’hui (après le coucher du soleil)', ckW_busy:'en attente – l’appareil charge déjà', ckW_full:'pas de kickstart – batterie pleine',
      ckW_pause:'deuxième réveil au plus tôt 30 min après le premier', ckW_max:'déjà exécuté {n} fois aujourd’hui', ckW_block:'arrêté aujourd’hui – prochain kickstart demain', ckW_nowatch:'impossible\u00a0: watchdog arrêté ou appareil non surveillé (watch: true)', ckW_nopower:'impossible\u00a0: maxInputPower inconnu',
      ckErrPow:'Puissance de charge\u00a0: watts entiers à partir de {a}.', ckErrHrs:'Durée maximale\u00a0: 1 à 8 heures.', ckErrSun:'Kickstart après le lever du soleil\u00a0: 0 à 60 minutes.', stCold:'Réveil par grand froid en cours – plannings en pause',
      ckNote:'Kickstart quand un appareil est en protection contre le froid (il signale une erreur et le pack le plus froid est sous 10 °C), au plus tôt après le délai réglé suivant le lever du soleil (sans position dans le Shelly\u00a0: après 08:00) et seulement jusqu’au coucher. S’arrête quand l’erreur et le chauffage sont absents depuis 2 min, au plus tard après la durée maximale. Au plus deux fois par jour et par appareil. Pendant ce temps, aucun planning ne commute l’appareil et il n’injecte rien dans la maison. Si le soleil ne suffit pas, le courant vient du réseau jusqu’à la puissance réglée. Pas de kickstart si la batterie est pleine. Pour annuler\u00a0: arrêter la «\u00a0Charge manuelle\u00a0» dans le tableau de bord. Conditions\u00a0: zendash 4.8.0, watchdog actif, appareil surveillé (watch: true). Chaque étape figure dans le journal du proxy.' }
  };
  Object.keys(TK).forEach(function(l){ Object.keys(TK[l]).forEach(function(k){ T[l][k] = TK[l][k]; }); });
  Object.keys(TC).forEach(function(l){ Object.keys(TC[l]).forEach(function(k){ T[l][k] = TC[l][k]; }); });
  Object.keys(TM).forEach(function(l){ Object.keys(TM[l]).forEach(function(k){ T[l][k] = TM[l][k]; }); });
  // Sonnenfenster (ab 8.0.0)
  var TS = {
    de: { kindLbl:'Wonach richten sich die Fenster?', kindFix:'Feste Uhrzeiten', kindSun:'Sonnenzeit',
      kindNoteSun:'Ein Fenster, das zu Sonnenaufgang oder Sonnenuntergang beginnt oder endet, wahlweise mit Versatz bis ±60 min. Heute: Aufgang {r}, Untergang {s}.',
      sunFbNote:'Kein Standort im Shelly – es gelten Ersatzzeiten: Aufgang {r}, Untergang {s}.',
      kindConfirm:'Die bisherigen Zeitfenster werden gelöscht. Weiter?',
      noLoc:'Sonnenzeit braucht den Standort des Shellys. Trag ihn in den Einstellungen des Shellys ein.',
      sunrise:'Sonnenaufgang', sunset:'Sonnenuntergang', tClock:'Uhrzeit', offLbl:'Versatz in Minuten', sunToday:'heute {f}–{t}', sunOff:'heute kein Fenster (Start {f} nicht vor Ende {t})', sunSkip:'entfällt an {n} Tagen im Jahr: {r}',
      sameNote:'Endet am selben Tag. An Tagen, an denen der Start nicht vor dem Ende liegt, entfällt das Fenster.',
      errOff:'Versatz von −60 bis +60 Minuten angeben.',
      errSunLocked:'„Gesperrt“ bewirkt nichts, wenn außerhalb der Fenster ebenfalls gesperrt ist.',
      ruleSun:'Mit <b>Sonnenzeit</b> gibt es genau ein Fenster, das zu Sonnenaufgang oder Sonnenuntergang beginnt oder endet (Standort des Shellys, Versatz bis ±60 min). Es wandert mit dem Sonnenstand, außerhalb gilt die Einstellung unter der Fensterliste. Am Folgetag endet es nur, wenn es ab Sonnenuntergang (oder ab 12:00) bis Sonnenaufgang (oder bis 12:00) läuft, sonst am selben Tag. Liegt der Start an einem Tag nicht vor dem Ende (z. B. Sonnenuntergang nach 22:00), gibt es an diesem Tag kein Fenster; die Fensterliste zeigt, an wie vielen Tagen im Jahr das vorkommt. Ist der Standort zeitweise nicht abrufbar, gilt der zuletzt bekannte; ohne Standort gelten 06:00 und 18:00.' },
    en: { kindLbl:'What do the windows follow?', kindFix:'Fixed times', kindSun:'Sun times',
      kindNoteSun:'One window that starts or ends at sunrise or sunset, optionally shifted by up to ±60 min. Today: sunrise {r}, sunset {s}.',
      sunFbNote:'No location in the Shelly – substitute times apply: sunrise {r}, sunset {s}.',
      kindConfirm:'The existing windows will be deleted. Continue?',
      noLoc:'Sun times need the Shelly’s location. Enter it in the Shelly’s settings.',
      sunrise:'Sunrise', sunset:'Sunset', tClock:'Time', offLbl:'Offset in minutes', sunToday:'today {f}–{t}', sunOff:'no window today (start {f} not before end {t})', sunSkip:'skipped on {n} days a year: {r}',
      sameNote:'Ends the same day. On days when the start is not before the end, the window is skipped.',
      errOff:'Enter an offset from −60 to +60 minutes.',
      errSunLocked:'“Blocked” has no effect if outside the windows is blocked as well.',
      ruleSun:'With <b>sun times</b> there is exactly one window that starts or ends at sunrise or sunset (the Shelly’s location, offset up to ±60 min). It moves with the sun; outside it, the setting below the window list applies. It only ends the next day if it runs from sunset (or from 12:00) until sunrise (or until 12:00), otherwise it ends the same day. If the start is not before the end on a given day (e.g. sunset after 22:00), there is no window that day; the window list shows how many days a year that happens. If the location can’t be read for a while, the last known one is used; without a location 06:00 and 18:00 apply.' },
    fr: { kindLbl:'Sur quoi se basent les plages ?', kindFix:'Heures fixes', kindSun:'Heure solaire',
      kindNoteSun:'Une plage qui commence ou se termine au lever ou au coucher du soleil, avec un décalage facultatif jusqu’à ±60 min. Aujourd’hui : lever {r}, coucher {s}.',
      sunFbNote:'Pas de position dans le Shelly – horaires de remplacement : lever {r}, coucher {s}.',
      kindConfirm:'Les plages existantes seront supprimées. Continuer ?',
      noLoc:'L’heure solaire nécessite la position du Shelly. Saisis-la dans les paramètres du Shelly.',
      sunrise:'Lever du soleil', sunset:'Coucher du soleil', tClock:'Heure', offLbl:'Décalage en minutes', sunToday:'aujourd’hui {f}–{t}', sunOff:'pas de plage aujourd’hui (début {f} pas avant la fin {t})', sunSkip:'supprimée {n} jours par an : {r}',
      sameNote:'Se termine le même jour. Les jours où le début n’est pas avant la fin, la plage est supprimée.',
      errOff:'Indique un décalage de −60 à +60 minutes.',
      errSunLocked:'« Bloqué » n’a aucun effet si l’extérieur des plages est également bloqué.',
      ruleSun:'Avec l’<b>heure solaire</b>, il y a exactement une plage qui commence ou se termine au lever ou au coucher du soleil (position du Shelly, décalage jusqu’à ±60 min). Elle suit le soleil ; en dehors, le réglage sous la liste des plages s’applique. Elle ne se termine le lendemain que si elle va du coucher (ou de 12:00) jusqu’au lever (ou jusqu’à 12:00), sinon le même jour. Si le début n’est pas avant la fin un jour donné (p. ex. coucher après 22:00), il n’y a pas de plage ce jour-là ; la liste des plages indique combien de jours par an cela arrive. Si la position n’est pas lisible un moment, la dernière connue est utilisée ; sans position, 06:00 et 18:00 s’appliquent.' }
  };
  Object.keys(TS).forEach(function(l){ Object.keys(TS[l]).forEach(function(k){ T[l][k] = TS[l][k]; }); });
  // Klappbloecke, Wochentage und Rueckfrage (ab 8.1.0)
  var TU = {
    de: { wdLong:['Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag'],
      prBis:' bis ca. {t}', prBisM:' bis ca. morgen {t}', prHead:'Der Strompreis steuert', prPause:'Preisplan pausiert, von Hand geändert', prCharge:'Strompreis · lädt', prFree:'Strompreis · Nulleinspeisung', prLocked:'Strompreis · wartet, Entladen gesperrt', prWait:'Strompreis · wird geprüft', prBan:'Der Strompreis steuert die Geräte, alle Fenster ruhen.', prBanP:'Der Preisplan ist pausiert, weil von Hand etwas geändert wurde. Beim nächsten Wechsel des Preisplans geht es von selbst weiter, früher mit dem Knopf dort. Die Fenster ruhen so lange.', prLink:'Zum Strompreis',
      dayToday:'Heute, {d}', dayPlan:'So ist es geplant', wdAria:'Wochentag der Zeitleiste', restOfDay:'übrige Zeit', allDay:'ganzer Tag', help:'Hilfe',
      sumOff:'Aus', sumNoDev:'An, aber kein Gerät gewählt', sumFor:'An für {d}', sumEvery:'{d} alle {n} Tage',
      sumFix1:'1 Fenster mit festen Uhrzeiten, außerhalb {o}', sumFixN:'{n} Fenster mit festen Uhrzeiten, außerhalb {o}', sumSun1:'1 Fenster nach Sonnenzeit, außerhalb {o}',
      askSun:'Auf Sonnenzeit umstellen?', askFix:'Auf feste Uhrzeiten umstellen?', askSunP:'Mit Sonnenzeit gibt es genau ein Fenster.',
      askDel1:'Das bisherige Fenster wird gelöscht.', askDelN:'Die bisherigen {n} Fenster werden gelöscht.', askSave:'Wirksam wird das erst mit „Plan speichern“.', askOk:'Umstellen' },
    en: { wdLong:['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],
      prBis:' until approx. {t}', prBisM:' until approx. {t} tomorrow', prHead:'The price is in control', prPause:'Price plan paused, changed by hand', prCharge:'Price · charging', prFree:'Price · zero feed-in', prLocked:'Price · waiting, discharging blocked', prWait:'Price · being checked', prBan:'The electricity price controls the devices, all windows rest.', prBanP:'The price plan is paused because something was changed by hand. It continues by itself at the next change of the price plan, or earlier with the button there. The windows rest until then.', prLink:'Go to electricity price',
      dayToday:'Today, {d}', dayPlan:'This is planned', wdAria:'Weekday of the timeline', restOfDay:'other times', allDay:'all day', help:'Help',
      sumOff:'Off', sumNoDev:'On, but no device selected', sumFor:'On for {d}', sumEvery:'{d} every {n} days',
      sumFix1:'1 window with fixed times, outside: {o}', sumFixN:'{n} windows with fixed times, outside: {o}', sumSun1:'1 window by sun times, outside: {o}',
      askSun:'Switch to sun times?', askFix:'Switch to fixed times?', askSunP:'With sun times there is exactly one window.',
      askDel1:'The existing window will be deleted.', askDelN:'The {n} existing windows will be deleted.', askSave:'This only takes effect with “Save schedule”.', askOk:'Switch' },
    fr: { wdLong:['lundi','mardi','mercredi','jeudi','vendredi','samedi','dimanche'],
      prBis:' jusqu’à env. {t}', prBisM:' jusqu’à env. {t} demain', prHead:'Le prix pilote', prPause:'Plan de prix en pause, modifié à la main', prCharge:'Prix · charge', prFree:'Prix · zéro injection', prLocked:'Prix · attente, décharge bloquée', prWait:'Prix · vérification', prBan:'Le prix de l’électricité pilote les appareils, toutes les fenêtres sont suspendues.', prBanP:'Le plan de prix est en pause car quelque chose a été modifié à la main. Il reprend de lui-même au prochain changement du plan de prix, ou plus tôt avec le bouton là-bas. D’ici là, les fenêtres restent suspendues.', prLink:'Vers le prix de l’électricité',
      dayToday:'Aujourd’hui, {d}', dayPlan:'Voici ce qui est prévu', wdAria:'Jour affiché sur la frise', restOfDay:'reste du temps', allDay:'toute la journée', help:'Aide',
      sumOff:'Désactivé', sumNoDev:'Activé, mais aucun appareil choisi', sumFor:'Activé pour {d}', sumEvery:'{d} tous les {n} jours',
      sumFix1:'1 plage à heures fixes, en dehors : {o}', sumFixN:'{n} plages à heures fixes, en dehors : {o}', sumSun1:'1 plage selon l’heure solaire, en dehors : {o}',
      askSun:'Passer à l’heure solaire ?', askFix:'Passer aux heures fixes ?', askSunP:'Avec l’heure solaire, il y a exactement une plage.',
      askDel1:'La plage existante sera supprimée.', askDelN:'Les {n} plages existantes seront supprimées.', askSave:'Cela ne prend effet qu’avec « Enregistrer le planning ».', askOk:'Changer' }
  };
  Object.keys(TU).forEach(function(l){ Object.keys(TU[l]).forEach(function(k){ T[l][k] = TU[l][k]; }); });
  var lang = 'en';
  try { var sv = localStorage.getItem('zendash_lang'); if (T[sv]) lang = sv; else throw 0; }
  catch (e) { var nl = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || ''];
    for (var li = 0; li < nl.length; li++) { var b = String(nl[li] || '').slice(0, 2).toLowerCase(); if (T[b]) { lang = b; break; } } }
  document.documentElement.setAttribute('lang', lang);
  var L = T[lang];
  function t(k, p){ var s = L[k] || T.de[k] || k; if (p) Object.keys(p).forEach(function(n){ s = s.split('{' + n + '}').join(p[n]); }); return s; }
  function $(id){ return document.getElementById(id); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function toMin(s){ var p = s.split(':'); return (+p[0]) * 60 + (+p[1]); }
  // Ende 00:00 = bis Tagesende: Anzeige 24:00, kein Hinweis "ueber Mitternacht"
  function endTxt(s){ return s === '00:00' ? '24:00' : s; }
  function isNight(f, to){ return f !== to && to !== '00:00' && toMin(to) <= toMin(f); }
  function prevDay(d){ return d === 1 ? 7 : d - 1; }
  function fmtV(v){ return String(v).replace('.', lang === 'en' ? '.' : ','); }

  var S = null;          // letzter Stand vom Proxy
  var plan = null;       // Arbeitskopie
  var dirty = false, editIdx = null, draft = null, minVoltReset = null;
  var sunKind = false;   // Fensterliste mit Sonnenzeit (ab 8.0.0): genau ein Fenster

  document.querySelectorAll('[data-t]').forEach(function(el){ el.textContent = t(el.getAttribute('data-t')); });
  // Ueberschrift und Seitentitel in der gewaehlten Sprache; "|" trennt die Farben (ab 8.2.0)
  var ttl = t('ttl').split('|');
  $('ttl').innerHTML = esc(ttl[0]) + '<span>' + esc(ttl[1]) + '</span>'; document.title = 'Zendure Grid · ' + ttl.join('');
  $('back').setAttribute('aria-label', t('back'));
  $('back').setAttribute('aria-keyshortcuts', 'Z'); $('back').title = t('back') + ' (Z)';

  // Sonnenfenster (ab 8.0.0): Start/Ende "sunrise"/"sunset" mit Versatz,
  // aufgeloest mit den heutigen Sonnenzeiten vom Proxy (wie zeitplan.py)
  var NOON = 720;
  function isSunT(v){ return v === 'sunrise' || v === 'sunset'; }
  function wSun(w){ return !!w && (isSunT(w.from) || isSunT(w.to)); }
  function planSun(p){ return !!p && p.windows.some(wSun); }
  function fmtM(m){ m = ((m % 1440) + 1440) % 1440; return ('0' + Math.floor(m / 60)).slice(-2) + ':' + ('0' + m % 60).slice(-2); }
  function sunBase(){
    var s = (S && S.sun) || {};
    return { r: s.rise ? toMin(s.rise) : 360, s: s.set ? toMin(s.set) : 1080 };
  }
  function wMin(w, k){
    var v = w[k]; if (!isSunT(v)) return toMin(v);
    var b = sunBase(), o = w[k + 'Offset'] || 0;
    return v === 'sunrise' ? Math.max(0, Math.min(NOON - 1, b.r + o)) : Math.max(NOON + 1, Math.min(1439, b.s + o));
  }
  function tLabel(w, k){
    var v = w[k]; if (!isSunT(v)) return k === 'to' ? endTxt(v) : v;
    var o = w[k + 'Offset'] || 0;
    return t(v) + (o ? ' ' + (o > 0 ? '+' : '−') + Math.abs(o) + ' min' : '');
  }
  // Sonnenfenster: Nachtfenster (Ende am Folgetag) wie win_night() in zeitplan.py,
  // alle anderen enden am selben Tag und entfallen, wenn der Start nicht davor liegt
  function sunNight(w){
    return (w.from === 'sunset' || (!isSunT(w.from) && toMin(w.from) >= NOON)) &&
      (w.to === 'sunrise' || (!isSunT(w.to) && toMin(w.to) <= NOON));
  }
  function sunToday(w){
    var f = wMin(w, 'from'), to = wMin(w, 'to'), n = sunNight(w);
    if (!n && w.to === '00:00') to = 1440;
    return { f:f, t:to, on: n || f < to, night:n };
  }
  function winNight(w){ return wSun(w) ? sunNight(w) : (w.to !== '00:00' && wMin(w, 'to') <= wMin(w, 'from')); }
  function dm(iso){ var p = iso.split('-'); return p[2] + '.' + p[1] + '.'; }
  function draftWin(){ return { from:draft.from, to:draft.to, fromOffset:draft.fo, toOffset:draft.too }; }
  function draftOk(){ return [draft.from, draft.to].every(function(v){ return isSunT(v) || /^\d\d:\d\d$/.test(v); }); }
  function sortKey(w){ return isSunT(w.from) ? 0 : toMin(w.from); }
  // Gueltiges Fenster (Index) oder -1; Fenster ueber Mitternacht zaehlen zum Starttag
  function windowAt(list, day, min, skip){
    for (var i = 0; i < list.length; i++){
      if (i === skip) continue;
      var w = list[i], f = wMin(w, 'from'), to = wMin(w, 'to');
      if (wSun(w) && !sunNight(w)){ var st = sunToday(w); if (st.on && w.days.indexOf(day) >= 0 && min >= st.f && min < st.t) return i; continue; }
      if (f < to){ if (w.days.indexOf(day) >= 0 && min >= f && min < to) return i; }
      else { if (w.days.indexOf(day) >= 0 && min >= f) return i; if (w.days.indexOf(prevDay(day)) >= 0 && min < to) return i; }
    }
    return -1;
  }
  function wMode(w){ return w && (w.mode === 'fixed' || w.mode === 'charge' || w.mode === 'locked') ? w.mode : 'zero'; }
  function modeText(w){
    var m = wMode(w);
    if (m === 'fixed') return t('mFixedW', { p:w.power });
    if (m === 'locked') return t('mLocked');
    if (m === 'charge') return w.chargePower ? (w.soc ? t('mChargeSocW', { s:w.soc, p:w.chargePower }) : t('mChargeW', { p:w.chargePower }))
      : (w.soc ? t('mChargeSoc', { s:w.soc }) : t('mCharge'));
    return t('mZero');
  }
  // Abschnitte des Tages [von, bis, Fenster]; Luecken nur bei
  // "ausserhalb: Nulleinspeisung" (als Nulleinspeisung)
  function segments(p, day){
    var segs = [], st = 0, cur = windowAt(p.windows, day, 0), out = p.outside === 'zero' ? { mode:'zero' } : null;
    for (var m = 1; m <= 1440; m++){
      var x = m < 1440 ? windowAt(p.windows, day, m) : -2;
      if (x !== cur){ var sw = cur >= 0 ? p.windows[cur] : out; if (sw) segs.push([st, m, sw]); st = m; cur = x; }
    }
    return segs;
  }
  function whenText(){
    var n = S && S.next;
    if (!n) return t('always');
    var nt = n.time, nd = n.days;
    if (nt === '00:00' && nd >= 1){ nt = '24:00'; nd--; }
    if (nd === 0) return t('until', { t:nt });
    if (nd === 1) return t('untilTomorrow', { t:nt });
    var d = ((S.weekday - 1 + nd) % 7);
    return t('untilDay', { d:L.days[d], t:nt });
  }
  // Naechster Wechsel des Preisplans, voraussichtlich (er rechnet jede Viertelstunde neu)
  function prBis(){
    var b = S && S.price && S.price.bis;
    return b ? t(b.slice(0, 10) === S.today ? 'prBis' : 'prBisM', { t:b.slice(11, 16) }) : '';
  }
  function stateLine(dv){
    var w = whenText(), st = dv.state;
    // "von Hand" erkennt der Proxy erst bei seiner Pruefung (alle 2 min) -
    // weicht der Schalter schon ab, gleich so anzeigen
    var cur = S && S.mode === 'fixed' ? { mode:'fixed', power:S.power } : { mode:'zero' };
    // Der Strompreis schaltet (ab 8.8.0): die Fenster ruhen, auch die Liste "folgt Plan"
    if (S && S.price && ['free', 'locked', 'charge', 'hand', 'manual', 'unknown', 'pricepause', 'full'].indexOf(st) >= 0)
      return S.price.pause ? ['st-pause', t('prPause') + prBis()] : st === 'charge' ? ['st-chg', t('prCharge') + prBis()] : st === 'free' ? ['st-ok', t('prFree') + prBis()]
        : st === 'locked' ? ['st-lock', t('prLocked') + prBis()] : ['st-pause', t('prWait')];
    if (typeof dv.dischargeAllowed === 'boolean' && S && typeof S.allowed === 'boolean') {
      if ((st === 'free' || st === 'locked') && dv.dischargeAllowed !== (st === 'free')) st = (dv.daBy === 'volt' && !dv.dischargeAllowed) ? 'voltlock' : 'hand';
      else if (st === 'hand' && dv.dischargeAllowed === S.allowed) st = S.allowed ? 'free' : 'locked';
      // Manuelles Laden schon beendet: Der Plan uebernimmt bei seiner naechsten Pruefung
      else if (st === 'manual' && dv.manual === false) st = dv.dischargeAllowed === S.allowed ? (S.allowed ? 'free' : 'locked') : 'hand';
    }
    switch (st){
      case 'calib': return ['st-cal', t('stCalib')];
      case 'cold': return ['st-cal', t('stCold')];
      case 'off': return ['st-lock', t('stOff')];
      case 'empty': return ['st-lock', t('stEmpty')];
      case 'excluded': return ['st-lock', t('stExcluded')];
      case 'free': return [cur.mode === 'fixed' ? 'st-fix' : 'st-ok', t('stFree', { m:modeText(cur), w:w })];
      case 'locked': return ['st-lock', t('stLocked', { w:w })];
      case 'charge': var cp = S && S.chargePower;
        return ['st-chg', cp ? (S.soc ? t('stChargeSocW', { s:S.soc, w:w, p:cp }) : t('stChargeW', { w:w, p:cp }))
          : (S && S.soc ? t('stChargeSoc', { s:S.soc, w:w }) : t('stCharge', { w:w }))];
      case 'manual': return ['st-pause', t('stManual', { w:w })];
      case 'full': return ['st-pause', t('stFull', { w:w })];
      case 'volt': return ['st-warn', t('stVolt', { v: minVoltReset != null ? fmtV(minVoltReset) : '–' })];
      case 'voltlock': return ['st-warn', t('stVoltLock')];
      case 'hand': return ['st-pause', t('stHand', { w:w })];
      case 'nowd': return ['st-warn', t('stNoWd')];
      case 'offline': return ['st-warn', t('stOffline')];
      case 'nowatch': return ['st-lock', t('stNoWatch')];
      default: return ['st-lock', t('stUnknown', { w: S && S.next ? S.next.time : '' })];
    }
  }
  function daysText(days){
    var s = days.slice().sort().join(',');
    if (s === '1,2,3,4,5,6,7') return t('daily');
    if (s === '1,2,3,4,5') return t('wd');
    if (s === '6,7') return t('we');
    return days.slice().sort().map(function(d){ return L.days[d - 1]; }).join(', ');
  }

  // Kalibrierung und Kaelte-Weckruf laufen unabhaengig vom Plan und haben Vorrang
  function busyState(dv){ return dv.state === 'calib' || dv.state === 'cold'; }
  function renderDevices(){
    if (!S) return;
    var nowMin = toMin(S.now), html = '';
    var devs = S.devices || [];
    devs.forEach(function(dv){
      var follows = plan.excluded.indexOf(dv.id) < 0;
      var keep = dv.state === 'nowd' || dv.state === 'nowatch' || dv.state === 'offline' || busyState(dv) || dv.state === 'voltlock';
      var shown = dirty && !S.price ? { state: busyState(dv) ? dv.state : !plan.enabled ? 'off' : (!plan.windows.length ? 'empty' : (!follows ? 'excluded' : (keep || dv.follows ? dv.state : 'unknown'))) } : dv;
      var st = stateLine(shown);
      html += '<div class="dev"><div class="dev-head"><div><div class="dev-name">' + esc(dv.label) + '</div>' +
        '<div class="dev-state ' + st[0] + '">' + esc(st[1]) + '</div></div>' +
        '<label class="follow">' + esc(t('follows')) + '<button type="button" class="sw-btn" role="switch" data-follow="' + dv.id + '" aria-checked="' + follows + '" aria-label="' + esc(t('followsAria', { d:dv.label })) + '"></button></label></div>' +
        '</div>';
    });
    $('devices').innerHTML = html || '<div class="empty">–</div>';
  }
  // Eine Zeitleiste fuer alle Geraete (ab 8.1.0): Mo bis So waehlbar, ohne
  // Auswahl immer heute. Zeigt die Fenster schon vor dem Speichern.
  var pick = null;
  function day(){ return pick || S.weekday; }
  function renderDay(){
    var isT = day() === S.weekday, nowMin = toMin(S.now), leer = !plan.windows.length;
    // Ohne Fenster tut der Plan nichts - dann auch nichts als gesperrt zeigen
    var segs = leer ? [] : segments(plan, day());
    $('dayName').textContent = isT ? t('dayToday', { d:L.wdLong[day() - 1] }) : L.wdLong[day() - 1].charAt(0).toUpperCase() + L.wdLong[day() - 1].slice(1);
    var m = S.mode, sp = S.plan, head;
    if (isT && S.price && S.price.soll) head = t(S.price.pause ? 'prPause' : 'prHead');
    else if (isT) head = !sp.enabled ? t('stOff') : !sp.windows.length ? t('stEmpty') : t(m === 'charge' ? 'mCharge' : m === 'fixed' ? 'mFixed' : m === 'zero' ? 'mZero' : 'mLocked') + ' ' + whenText();
    else head = !plan.enabled ? t('stOff') : leer ? t('stEmpty') : t('dayPlan');
    if ($('sumToday').textContent !== head) $('sumToday').textContent = head;
    var box = $('wd');
    if (!box.firstChild){
      box.setAttribute('aria-label', t('wdAria'));
      box.innerHTML = L.days.map(function(x, k){ return '<button type="button" data-wd="' + (k + 1) + '">' + esc(x) + '</button>'; }).join('');
    }
    box.querySelectorAll('[data-wd]').forEach(function(b){
      var k = +b.getAttribute('data-wd');
      b.setAttribute('aria-pressed', String(k === day())); b.classList.toggle('td', k === S.weekday);
      b.setAttribute('aria-label', k === S.weekday ? t('dayToday', { d:L.wdLong[k - 1] }) : L.wdLong[k - 1]);
    });
    $('one').innerHTML = '<div class="tl' + (plan.enabled && !leer ? '' : ' off') + '" aria-hidden="true">' + segs.map(function(s){
      return '<div class="seg ' + wMode(s[2]) + '" style="left:' + (s[0] / 14.4) + '%;width:' + ((s[1] - s[0]) / 14.4) + '%"></div>'; }).join('') +
      (isT ? '<div class="now" style="left:' + (nowMin / 14.4) + '%"></div>' : '') + '</div><div class="ticks num" aria-hidden="true"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div>';
    // Dieselben Zeiten als Text, zugleich Legende
    var rest = segs.reduce(function(a, s){ return a - (s[1] - s[0]); }, 1440);
    $('dayList').hidden = leer; $('dayList').classList.toggle('off', !plan.enabled);
    $('dayList').innerHTML = segs.map(function(s){
      return '<li' + (isT && plan.enabled && nowMin >= s[0] && nowMin < s[1] ? ' class="cur"' : '') + '><span class="tl"><i class="seg ' + wMode(s[2]) + '"></i></span><span class="num">' +
        fmtM(s[0]) + '–' + (s[1] === 1440 ? '24:00' : fmtM(s[1])) + '</span><span>' + esc(modeText(s[2])) + '</span></li>'; }).join('') +
      (rest ? '<li><span class="tl"></span><span>' + esc(t(segs.length ? 'restOfDay' : 'allDay')) + '</span><span>' + esc(t('lgLocked')) + '</span></li>' : '');
    fitToday();
  }
  // Zeitleiste nur feststellen, solange der Bereich Fenster offen ist (nur dort
  // aendert sich an ihr etwas, ab 8.2.0) und darunter genug Platz bleibt (kleiner
  // Bildschirm, grosse Schrift, offene Tastatur). Sprungziele liegen darunter.
  function fitToday(){
    var e = $('today'), h = e.offsetHeight, frei = openSec !== 'win' || h > window.innerHeight * .45;
    e.classList.toggle('frei', frei);
    document.documentElement.style.scrollPaddingTop = frei ? '' : (h + 4) + 'px';
  }
  window.addEventListener('resize', fitToday);
  $('wd').addEventListener('click', function(e){
    var b = e.target.closest('[data-wd]'); if (!b || !plan || !S) return;
    var k = +b.getAttribute('data-wd'); pick = k === S.weekday ? null : k; renderDay();
  });

  // Kurzstand je Bereich, damit man ihn zum Nachsehen nicht oeffnen muss
  function renderSums(){
    var dv = (S && S.devices) || [], set = function(i, x){ $('sum-' + i).textContent = x; };
    var names = function(ids){ return dv.filter(function(d){ return ids.indexOf(d.id) >= 0; }); };
    var n = plan.windows.length, o = t(plan.outside === 'zero' ? 'lgZero' : 'lgLocked');
    set('win', !n ? t('stEmpty') : sunKind ? t('sumSun1', { o:o }) : t(n === 1 ? 'sumFix1' : 'sumFixN', { n:n, o:o }));
    var ms = plan.minSoc, c = S && S.minSoc ? S.minSoc.month - 1 : new Date().getMonth(), v = ms && ms.values[c];
    set('ms', ms && ms.enabled ? L.monthsLong[c] + ' ' + (typeof v === 'number' ? v : '–') + ' %' : t('sumOff'));
    var cb = plan.calib, on = cb ? names(cb.devices.filter(function(d){ return d.on; }).map(function(d){ return d.id; })) : [];
    set('cb', !cb || !cb.enabled ? t('sumOff') : on.length ? on.map(function(d){ return t('sumEvery', { d:d.label, n:cbDev(d.id).days }); }).join(', ') : t('sumNoDev'));
    var ck = ckPlan(), an = names(ck.devices);
    set('ck', !ck.enabled ? t('sumOff') : an.length ? t('sumFor', { d:an.map(function(d){ return d.label; }).join(', ') }) : t('sumNoDev'));
  }
  // Bereiche auf der Seite auf- und zuklappen, hoechstens einer ist offen
  var openSec = null;
  function showSec(id){
    openSec = id;
    document.querySelectorAll('.sec').forEach(function(x){
      var on = x.id === 'sec-' + id;
      x.querySelector('[data-body]').hidden = !on; x.classList.toggle('open', on);
      x.querySelector('.sec-h').setAttribute('aria-expanded', String(on));
    });
    fitToday();
  }
  document.querySelector('.secs').addEventListener('click', function(e){
    var h = e.target.closest('[data-sec]'); if (!h) return;
    var id = h.getAttribute('data-sec'); showSec(openSec === id ? null : id);
    if (openSec) $('sec-' + id).scrollIntoView({ block:'start' });
  });

  function renderWindows(){
    var html = '';
    if (!plan.windows.length && editIdx === null) html = '<div class="empty">' + esc(t('empty')) + '</div>';
    plan.windows.forEach(function(w, i){
      if (i === editIdx) { html += editForm(); return; }
      var night = winNight(w), sw = wSun(w);
      html += '<div class="win" role="button" tabindex="0" data-edit="' + i + '"><div><div class="t num">' + esc(tLabel(w, 'from')) + ' – ' + esc(tLabel(w, 'to')) + '</div>' +
        '<div class="d">' + esc(daysText(w.days)) + (night ? ' · ' + esc(t('night')) : '') +
        (sw ? ' · ' + esc(sunLine(w)) : '') + '</div>' +
        '<span class="badge ' + wMode(w) + '">' + esc(modeText(w)) + '</span></div><span class="chev" aria-hidden="true">›</span></div>';
    });
    if (editIdx === plan.windows.length) html += editForm();
    $('windows').innerHTML = html;
    $('addWin').hidden = editIdx !== null || (sunKind && plan.windows.length >= 1);
  }
  function editForm(){
    var isNew = editIdx === plan.windows.length, chips = '';
    for (var d = 1; d <= 7; d++) chips += '<button type="button" class="chip" data-day="' + d + '" aria-pressed="' + (draft.days.indexOf(d) >= 0) + '">' + esc(L.days[d - 1]) + '</button>';
    var night = draftOk() && winNight(draftWin());
    return '<div class="edit">' +
      '<div class="times">' + timeField('from') + '<span class="sep">–</span>' + timeField('to') + '</div>' +
      '<div class="note" id="fNight"' + (night ? '' : ' hidden') + '>' + esc(t('nightNote')) + '</div>' +
      '<div class="note" id="fSame"' + (sameDay() ? '' : ' hidden') + '>' + esc(t('sameNote')) + '</div>' +
      '<span class="sublbl" id="fModeLbl">' + esc(t('modeLbl')) + '</span>' +
      '<div class="seg-sw" role="radiogroup" aria-labelledby="fModeLbl">' +
      [['zero', t('mZero')], ['fixed', t('mFixed')], ['charge', t('mCharge')], ['locked', t('mLocked')]].map(function(m){
        return '<button type="button" role="radio" data-mode="' + m[0] + '" aria-checked="' + (draft.mode === m[0]) + '">' + esc(m[1]) + '</button>'; }).join('') + '</div>' +
      '<div class="power" id="fPowerRow"' + (draft.mode === 'fixed' ? '' : ' hidden') + '><label for="fPower">' + esc(t('power')) + '</label>' +
      '<input type="number" id="fPower" inputmode="numeric" step="10" min="' + lim().a + '"' + (lim().b ? ' max="' + lim().b + '"' : '') + ' value="' + (draft.power || '') + '"><span class="unit">W</span></div>' +
      '<div id="fSocBox"' + (draft.mode === 'charge' ? '' : ' hidden') + '><div class="pair"><div class="power"><label for="fChg">' + esc(t('power')) + '</label>' +
      '<input type="number" id="fChg" inputmode="numeric" step="10" min="' + chgLim().a + '"' + (chgLim().b ? ' max="' + chgLim().b + '"' : '') + ' placeholder="Max" aria-describedby="fChgNote" value="' + (draft.cp || '') + '"><span class="unit">W</span></div>' +
      '<div class="power"><label for="fSoc">' + esc(t('socLbl')) + '</label>' +
      '<input type="number" id="fSoc" inputmode="numeric" step="1" min="1" max="99" aria-describedby="fSocNote" value="' + (draft.soc || '') + '"><span class="unit">%</span></div></div>' +
      '<div class="note" id="fChgNote">' + esc(t('chgNote', { a:chgLim().a })) + '</div>' +
      '<div class="note" id="fSocNote">' + esc(t('socNote')) + '</div></div>' +
      '<span class="sublbl">' + esc(t('daysLbl')) + '</span>' +
      '<div class="chips" role="group" aria-label="' + esc(t('daysAria')) + '">' + chips + '</div>' +
      '<div class="presets"><button type="button" class="preset" data-preset="all">' + esc(t('daily')) + '</button>' +
      '<button type="button" class="preset" data-preset="wd">' + esc(t('wd')) + '</button><button type="button" class="preset" data-preset="we">' + esc(t('we')) + '</button></div>' +
      '<div class="err" id="fErr"></div>' +
      '<div class="btns"><button type="button" class="btn" id="fCancel">' + esc(t('cancel')) + '</button>' +
      (isNew ? '' : '<button type="button" class="btn del" id="fDel">' + esc(t('del')) + '</button>') +
      '<button type="button" class="btn ok" id="fOk">' + esc(t('ok')) + '</button></div></div>';
  }
  // Start/Ende im Editor; mit Sonnenzeit Auswahl Sonnenaufgang/-untergang/Uhrzeit
  function sunLine(w){
    var st = sunToday(w), f = fmtM(st.f), to = endTxt(fmtM(st.t)), s = st.on ? t('sunToday', { f:f, t:to }) : t('sunOff', { f:f, t:to });
    var sk = !dirty && S && S.sun && S.sun.skip;
    if (sk && sk.days > 0) s += ' · ' + t('sunSkip', { n:sk.days, r:sk.ranges.map(function(r){ return dm(r[0]) + '–' + dm(r[1]); }).join(', ') });
    return s;
  }
  function timeField(k){
    var id = k === 'from' ? 'fFrom' : 'fTo', v = draft[k], o = k === 'from' ? draft.fo : draft.too;
    if (!sunKind) return '<div><label for="' + id + '">' + esc(t(k)) + '</label><input type="time" id="' + id + '" value="' + v + '"></div>';
    var kind = isSunT(v) ? v : 'clock';
    var sel = '<select id="' + id + 'K">' + ['sunrise', 'sunset', 'clock'].map(function(x){
      return '<option value="' + x + '"' + (x === kind ? ' selected' : '') + '>' + esc(t(x === 'clock' ? 'tClock' : x)) + '</option>'; }).join('') + '</select>';
    var inp = kind === 'clock' ? '<input type="time" id="' + id + '" aria-label="' + esc(t(k) + ' ' + t('tClock')) + '" value="' + v + '">'
      : offSelect(id + 'O', o || 0);
    return '<div><label for="' + id + 'K">' + esc(t(k)) + '</label>' + sel + inp + '</div>';
  }
  // Versatz als Auswahl -60 bis +60 in 5er-Schritten: geht auch dort, wo ein Zahlenfeld
  // keine Pfeile hat (HA-App, Handy), und laesst keine Werte ausserhalb zu. Ein
  // gespeicherter Wert ausserhalb des Rasters bleibt als eigene Zeile waehlbar.
  function offSelect(id, o){
    var vals = [];
    for (var v = -60; v <= 60; v += 5) vals.push(v);
    if (vals.indexOf(o) < 0 && Math.abs(o) <= 60) { vals.push(o); vals.sort(function(a, b){ return a - b; }); }
    return '<select class="off" id="' + id + '" aria-label="' + esc(t('offLbl')) + '" title="' + esc(t('offLbl')) + '">' +
      vals.map(function(v){ return '<option value="' + v + '"' + (v === o ? ' selected' : '') + '>' +
        (v > 0 ? '+' + v : v < 0 ? '\u2212' + (-v) : '\u00b10') + ' min</option>'; }).join('') + '</select>';
  }
  function sameDay(){ var w = draftWin(); return sunKind && draftOk() && wSun(w) && !sunNight(w); }
  // Wie _sun_error() in zeitplan.py
  function sunError(d){
    if (d.from === d.to) return t('errSame');
    if (d.mode === 'locked' && plan.outside !== 'zero') return t('errSunLocked');
    return '';
  }
  // Grenzen der Fix-Leistung aus config_api (ueber den Proxy): ab
  // dischargeStartupPower, hoechstens Summe maxOutput
  function lim(){ var l = (S && S.limits) || {}; return { a: l.startup || 1, b: l.max || 0 }; }
  // Ladeleistung je Geraet: ab chargeMin (50 W) bis zum groessten maxInputPower
  function chgLim(){ var l = (S && S.limits) || {}; return { a: l.chargeMin || 50, b: l.chargeMax || 0 }; }
  function chgError(p){
    var l = chgLim();
    if (!(p >= l.a) || Math.round(p) !== p || (l.b && p > l.b)) return t('errChg', { a:l.a, b:l.b || 'Max' });
    return '';
  }
  function powerError(p){
    var l = lim();
    if (!(p >= l.a) || Math.round(p) !== p || (l.b && p > l.b)) return l.b ? t('errPow', { a:l.a, b:l.b }) : t('errPowMin', { a:l.a });
    return '';
  }
  function overlap(d){
    var probe = [{ from:d.from, to:d.to, days:d.days }];
    for (var day = 1; day <= 7; day++){
      for (var m = 0; m < 1440; m++){
        if (windowAt(probe, day, m) < 0) continue;
        var j = windowAt(plan.windows, day, m, editIdx);
        if (j >= 0){ var w = plan.windows[j]; return t('errOverlap', { w: w.from + '–' + endTxt(w.to) + ' (' + daysText(w.days) + ')' }); }
      }
    }
    return '';
  }
  function validate(d){
    var sw = sunKind && (isSunT(d.from) || isSunT(d.to));
    if (sw){
      if (!draftOk()) return t('errTime');
      if ([d.fo, d.too].some(function(o){ return !(Math.abs(o || 0) <= 60 && Math.round(o || 0) === (o || 0)); })) return t('errOff');
    } else if (!/^\d\d:\d\d$/.test(d.from) || !/^\d\d:\d\d$/.test(d.to)) return t('errTime');
    if (d.from === d.to) return t('errSame');
    if (!d.days.length) return t('errDays');
    if (d.mode === 'fixed'){ var e = powerError(d.power); if (e) return e; }
    if (d.mode === 'charge' && d.cp != null){ var ec = chgError(d.cp); if (ec) return ec; }
    if (d.mode === 'charge' && d.soc != null && !(d.soc >= 1 && d.soc <= 99 && Math.round(d.soc) === d.soc)) return t('errSoc');
    if (sw) return sunError(d);
    return sunKind ? '' : overlap(d);
  }
  function renderRules(){
    var v = minVoltReset != null ? ' (<span class="num">' + fmtV(minVoltReset) + '</span> V)' : '';
    $('rules').innerHTML = L.rules.concat([t('ruleSun')]).map(function(r){ return '<li>' + r.replace('{v}', v) + '</li>'; }).join('');
  }
  function renderBanners(){
    var eb = $('errBanner');
    if (S && S.error && plan.enabled) { eb.textContent = t('shelly', { e:S.error }); eb.hidden = false; }
    else if (S && S.watchdog === false) { eb.textContent = t('noWd'); eb.hidden = false; }
    else eb.hidden = true;
    var pr = $('priceBanner');
    pr.hidden = !(S && S.price && S.price.soll);
    if (!pr.hidden) { pr.className = 'banner' + (S.price.pause ? ' warn' : '');
      pr.innerHTML = esc(t(S.price.pause ? 'prBanP' : 'prBan')) + ' <a href="preise">' + esc(t('prLink')) + '</a>'; }
    var cb = $('clockBanner');
    if (S) {
      var n = new Date(), b = n.getHours() * 60 + n.getMinutes(), p = toMin(S.now);
      var diff = Math.abs(b - p); diff = Math.min(diff, 1440 - diff);
      if (diff > 3) { cb.textContent = t('clock', { p:S.now, b:('0' + n.getHours()).slice(-2) + ':' + ('0' + n.getMinutes()).slice(-2) }); cb.hidden = false; }
      else cb.hidden = true;
    }
    $('foot').textContent = S ? t('foot', { t:S.now, r:S.lastRun || '–' }) : '';
    var fb = $('fixBanner'), fx = S && S.fixed, anyFix = plan.enabled && plan.windows.some(function(w){ return wMode(w) === 'fixed'; });
    if (!dirty && fx && fx.state === 'hand' && typeof fx.value === 'number') {
      fb.textContent = t('fixHand', { v: fx.value ? fx.value + ' W' : t('pOff'), p: S.mode === 'fixed' ? S.power + ' W' : t('pOff') });
      fb.className = 'banner warn'; fb.hidden = false;
    } else if (anyFix) { fb.textContent = t('fixInfo'); fb.className = 'banner'; fb.hidden = false; }
    else fb.hidden = true;
  }
  // ---- minSoc-Reserve ----
  var MS_MIN = 10;
  function msDefault(){ return { enabled:false, values:[15,15,15,15,15,15,15,15,15,15,15,15] }; }
  function msCeil(){ var m = S && S.minSoc; return m && typeof m.ceiling === 'number' ? m.ceiling : 95; }
  function msBad(){
    var c = msCeil(), v = plan.minSoc.values;
    for (var k = 0; k < 12; k++){ var x = v[k]; if (typeof x !== 'number' || x !== Math.round(x) || x < MS_MIN || x > c) return k; }
    return -1;
  }
  function buildMsGrid(){
    var html = '';
    for (var k = 0; k < 12; k++){
      html += '<div class="ms-cell" id="msC' + k + '"><label for="msV' + k + '" title="' + esc(L.monthsLong[k]) + '">' + esc(L.months[k]) + '</label>' +
        '<div class="ms-in"><input type="number" inputmode="numeric" min="' + MS_MIN + '" step="1" id="msV' + k + '" data-ms="' + k + '" aria-label="' + esc(L.monthsLong[k]) + '"><span class="unit">%</span></div></div>';
    }
    $('msGrid').innerHTML = html;
  }
  // Schlanke Monatsbalken ueber den Feldern. Skala 0-50 %, ab einem Wert ueber 50 % 0-100 %
  function renderBars(cm){
    var v = plan.minSoc.values, top = v.some(function(x){ return x > 50; }) ? 100 : 50;
    $('msBars').classList.toggle('off', !plan.minSoc.enabled);
    $('msBars').innerHTML = v.map(function(x, k){
      var good = typeof x === 'number' && x >= MS_MIN && x <= msCeil();
      return '<div data-bar="' + k + '"' + (k === cm ? ' class="cur"' : '') + '><b class="num">' + (good ? x : '–') + '</b><i style="height:' + (good ? x / top * 4 : 0) + 'rem"></i><span>' + esc(L.months[k].charAt(0)) + '<u>' + esc(L.months[k].slice(1)) + '</u></span></div>';
    }).join('');
  }
  $('msBars').addEventListener('click', function(e){ var b = e.target.closest('[data-bar]'); if (b){ var f = $('msV' + b.getAttribute('data-bar')); f.focus(); f.select(); } });
  function renderMinSoc(){
    if (!plan.minSoc) plan.minSoc = msDefault();
    var ms = plan.minSoc, st = S && S.minSoc, c = msCeil();
    var cm = st ? st.month - 1 : new Date().getMonth();
    $('msSw').setAttribute('aria-checked', String(!!ms.enabled));
    $('msGrid').classList.toggle('off', !ms.enabled);
    for (var k = 0; k < 12; k++){
      var inp = $('msV' + k), v = ms.values[k];
      inp.max = String(c);
      if (document.activeElement !== inp) inp.value = (typeof v === 'number' && !isNaN(v)) ? String(v) : '';
      var bad = typeof v !== 'number' || isNaN(v) || v !== Math.round(v) || v < MS_MIN || v > c;
      inp.setAttribute('aria-invalid', String(bad));
      $('msC' + k).classList.toggle('cur', k === cm);
    }
    renderBars(cm);
    var line = '', cls = 'st-lock';
    if (!ms.enabled) line = t('msOff');
    else if (dirty) { line = t('msDirty', { m:L.monthsLong[cm] }); cls = 'st-pause'; }
    else if (st) {
      var p = { m:L.monthsLong[cm], v:ms.values[cm] };
      if (st.applied) { line = t('msDone', p); cls = 'st-ok'; }
      else if (st.running) { line = t('msRun', p); cls = 'st-pause'; }
      else { line = t('msWait', p); cls = 'st-pause'; }
      if (st.checkAt) line += t(st.checkBySun ? 'msDaily' : 'msDailyFix', { t:st.checkAt });
      line += ' · ' + t('msNext', { m:L.monthsLong[st.nextMonth - 1], v:ms.values[st.nextMonth - 1] });
      if (st.error) { line += t('msErrState', { e:st.error }); cls = 'st-warn'; }
    }
    var se = $('msState'); se.textContent = line; se.className = 'dev-state ' + cls;
    var rng = st && st.ceilingBy ? t('msRange', { a:MS_MIN, b:c, d:st.ceilingBy }) : t('msRangeAll', { a:MS_MIN, b:c });
    $('msNote').textContent = rng + ' ' + t('msRule');
  }
  // ---- Auto-Kalibrierung (ab 6.7.0) ----
  function cbDefault(){ return { enabled:false, start:'01:00', sun:false, serial:false, devices:[] }; }
  function cbDev(id){
    if (!plan.calib) plan.calib = cbDefault();
    for (var k = 0; k < plan.calib.devices.length; k++) if (plan.calib.devices[k].id === id) return plan.calib.devices[k];
    var x = { id:id, on:false, days:14 }; plan.calib.devices.push(x);
    plan.calib.devices.sort(function(a, c){ return a.id - c.id; }); return x;
  }
  function dmy(iso){ if (!iso) return '–'; var p = iso.split('-'); return p[2] + '.' + p[1] + '.'; }
  function cbLine(x, st, cb){
    if (st && st.running) return ['cb-run', t('cbRun', { t: (st.sinceDate && S && st.sinceDate !== S.today ? dmy(st.sinceDate) + ' ' : '') + st.since, s: typeof st.soc === 'number' ? t('cbSoc', { v:st.soc }) : '' })];
    if (!cb.enabled || !x.on) return ['dev-state st-lock', t('cbOff')];
    if (dirty) return ['dev-state st-pause', t('cbDirty')];
    if (!st) return ['dev-state st-lock', ''];
    if (typeof st.socSet === 'number' && st.socSet < 100) return ['dev-state st-warn', t('cbSocSet', { v:st.socSet })];
    var last = st.lastFull ? t('cbLast', { d:dmy(st.lastFull) }) : t('cbNever');
    var today = S && S.today, due = st.due;
    var at = (S && S.calib && S.calib.startAt) || cb.start;
    if (due && today && due <= today) return ['dev-state st-pause', last + ' · ' + (st.triedToday ? t('cbTried', { t:at }) : t('cbDueNow', { t:at }))];
    return ['dev-state st-ok', last + (due ? ' · ' + t('cbDue', { d:dmy(due) }) : '')];
  }
  function renderCalib(){
    if (!plan.calib) plan.calib = cbDefault();
    var cb = plan.calib, stl = (S && S.calib && S.calib.devices) || [], html = '';
    $('cbSw').setAttribute('aria-checked', String(!!cb.enabled));
    $('cbOpts').hidden = !cb.enabled;
    if (document.activeElement !== $('cbStart')) $('cbStart').value = cb.start;
    $('cbSun').checked = !!cb.sun;
    $('cbStartLbl').textContent = t(cb.sun ? 'cbStartFix' : 'cbStart');
    var sc = S && S.calib, si = '';
    if (cb.sun && !dirty && sc && sc.sun && sc.startAt) si = t(sc.startBySun ? 'cbSunAt' : 'cbSunFix', { t:sc.startAt });
    $('cbSunInfo').textContent = si;
    document.querySelectorAll('#cbSer [data-ser]').forEach(function(b){ b.setAttribute('aria-checked', String((b.getAttribute('data-ser') === '1') === !!cb.serial)); });
    var box = $('cbDevs');
    if (box.contains(document.activeElement) && document.activeElement.tagName === 'SELECT') return;
    stl.forEach(function(st){
      var x = null;
      for (var k = 0; k < cb.devices.length; k++) if (cb.devices[k].id === st.id) x = cb.devices[k];
      x = x || { id:st.id, on:false, days:14 };
      var ln = cbLine(x, st, cb), opts = '';
      for (var n = 5; n <= 29; n++) opts += '<option value="' + n + '"' + (n === x.days ? ' selected' : '') + '>' + esc(t('cbDays', { n:n })) + '</option>';
      html += '<div class="dev"><div class="dev-head"><div><div class="dev-name">' + esc(st.label) + '</div>' +
        (ln[0] === 'cb-run' ? '' : '<div class="' + ln[0] + '">' + esc(ln[1]) + '</div>') + '</div>' +
        '<div class="cb-ctl"><select data-cbdays="' + st.id + '" aria-label="' + esc(t('cbDaysAria', { d:st.label })) + '"' + (cb.enabled ? '' : ' disabled') + '>' + opts + '</select>' +
        '<button type="button" class="sw-btn" role="switch" data-cbon="' + st.id + '" aria-checked="' + (!!x.on) + '" aria-label="' + esc(t('cbOnAria', { d:st.label })) + '"' + (cb.enabled ? '' : ' disabled') + '></button></div></div>' +
        (ln[0] === 'cb-run' ? '<div class="cb-run" role="status">' + esc(ln[1]) + '</div>' : '') + '</div>';
    });
    box.innerHTML = html || '<div class="empty">–</div>';
  }
  // ---- Kaelte-Weckruf (ab 7.4.0) ----
  function ckPlan(){
    if (!plan.coldKick) plan.coldKick = { enabled:false, inputLimit:50, maxHours:4, sunOffset:60, devices:[] };
    return plan.coldKick;
  }
  function ckMin(){ return ((S && S.limits) || {}).chargeMin || 50; }
  function ckBad(){
    var ck = ckPlan(), p = ck.inputLimit, h = ck.maxHours, o = ck.sunOffset, bad = null;
    if (typeof p !== 'number' || p !== Math.round(p) || p < ckMin()) { bad = ['ckPow', t('ckErrPow', { a:ckMin() })]; if (!ck.enabled) ck.inputLimit = 50; }
    if (typeof h !== 'number' || h !== Math.round(h) || h < 1 || h > 8) { bad = bad || ['ckHrs', t('ckErrHrs')]; if (!ck.enabled) ck.maxHours = 4; }
    if (typeof o !== 'number' || o !== Math.round(o) || o < 0 || o > 60) { bad = bad || ['ckSun', t('ckErrSun')]; if (!ck.enabled) ck.sunOffset = 60; }
    return ck.enabled ? bad : null;                  // aus: Felder sind verborgen, still auf die Vorgabe
  }
  function ckLine(on, st, ck){
    var tmp = typeof st.temp === 'number';
    if (st.running) return ['cb-run', t('ckRun', { t:st.since, s: tmp ? t('ckSoc', { v:st.temp }) : '' })];
    if (!ck.enabled || !on) return ['dev-state st-lock', t('ckOff')];
    if (dirty) return ['dev-state st-pause', t('cbDirty')];
    if (st.supported === false) return ['dev-state st-warn', t('ckOld')];
    if (st.cold) return ['dev-state st-pause', t('ckCold') + (tmp ? t('ckTemp', { v:st.temp }) : '') +
      (st.wait ? ' – ' + t('ckW_' + st.wait, { f:S.coldKick.from, o:ck.sunOffset, n:st.kicks }) : '')];
    return ['dev-state st-ok', t('ckOk', { t: tmp ? t('ckTemp', { v:st.temp }) : '' })];
  }
  function renderCold(){
    var ck = ckPlan(), stl = (S && S.coldKick && S.coldKick.devices) || [], html = '';
    $('ckSw').setAttribute('aria-checked', String(!!ck.enabled));
    $('ckOpts').hidden = !ck.enabled;
    $('ckPow').min = String(ckMin());
    if (document.activeElement !== $('ckPow')) $('ckPow').value = ck.inputLimit == null ? '' : ck.inputLimit;
    if (document.activeElement !== $('ckHrs')) $('ckHrs').value = ck.maxHours == null ? '' : ck.maxHours;
    if (document.activeElement !== $('ckSun')) $('ckSun').value = ck.sunOffset == null ? '' : ck.sunOffset;
    stl.forEach(function(st){
      var on = ck.devices.indexOf(st.id) >= 0, ln = ckLine(on, st, ck), run = ln[0] === 'cb-run';
      html += '<div class="dev"><div class="dev-head"><div><div class="dev-name">' + esc(st.label) + '</div>' +
        (run ? '' : '<div class="' + ln[0] + '">' + esc(ln[1]) + '</div>') + '</div>' +
        '<div class="cb-ctl"><button type="button" class="sw-btn" role="switch" data-ckon="' + st.id + '" aria-checked="' + on + '" aria-label="' + esc(t('ckOnAria', { d:st.label })) + '"' + (ck.enabled ? '' : ' disabled') + '></button></div></div>' +
        (run ? '<div class="cb-run" role="status">' + esc(ln[1]) + '</div>' : '') + '</div>';
    });
    $('ckDevs').innerHTML = html || '<div class="empty">–</div>';
  }
  function render(){
    $('planSw').setAttribute('aria-checked', String(!!plan.enabled));
    var out = plan.outside === 'zero' ? 'zero' : 'locked';
    document.querySelectorAll('#outSw [data-out]').forEach(function(b){ b.setAttribute('aria-checked', String(b.getAttribute('data-out') === out)); });
    renderKind();
    renderDay(); renderDevices();
    // Beim Abgleich alle 30 s nicht den Cursor aus dem offenen Fenster-Editor nehmen
    if (editIdx === null || !$('windows').contains(document.activeElement)) renderWindows();
    renderMinSoc(); renderCalib(); renderCold(); renderRules(); renderBanners(); renderSums();
  }
  function setDirty(v){ dirty = v; $('saveBar').hidden = !v; }
  // Feste Uhrzeiten / Sonnenzeit (ab 8.0.0). Ohne Standort nicht waehlbar,
  // ausser der gespeicherte Plan nutzt schon Sonnenzeit (dann Ersatzzeiten)
  function renderKind(){
    var sn = (S && S.sun) || {}, known = !!sn.known;
    document.querySelectorAll('#kindSw [data-kind]').forEach(function(b){
      var k = b.getAttribute('data-kind');
      b.setAttribute('aria-checked', String((k === 'sun') === sunKind));
      b.disabled = k === 'sun' && !known && !sunKind;
    });
    var n = $('kindNote'), txt = '';
    if (sunKind) txt = sn.fromLocation ? t('kindNoteSun', { r:sn.rise, s:sn.set })
      : t('sunFbNote', { r:(sn.fallback || {}).rise || '06:00', s:(sn.fallback || {}).set || '18:00' });
    else if (S && S.sun && !known) txt = t('noLoc');
    n.textContent = txt; n.hidden = !txt;
  }

  var toastTimer = null;
  function toast(msg){ var e = $('toast'); e.textContent = msg; e.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(function(){ e.classList.remove('show'); }, 2600); }

  function load(first){
    return fetch('schedule', { cache:'no-store' }).then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function(j){
        S = j;
        if (!dirty && editIdx === null){ plan = JSON.parse(JSON.stringify(j.plan)); sunKind = planSun(plan); }
        if (plan) render();
      }).catch(function(e){ if (first) toast(t('loadFail', { e:e.message })); });
  }
  function loadVolt(){
    return fetch('config_api', { cache:'no-store' }).then(function(r){ return r.ok ? r.json() : null; }).then(function(c){
      var w = c && c.watchdog;
      if (w && w.enabled && typeof w.minVoltReset === 'number') minVoltReset = w.minVoltReset;
      // Die Antwort laeuft durch den Proxy - danach kennt er die Geraete und
      // deren aktuellen Schalterstand sicher
      return load(false);
    }).catch(function(){});
  }

  $('planSw').addEventListener('click', function(){ if (!plan) return; plan.enabled = !plan.enabled; setDirty(true); render(); });
  $('kindSw').addEventListener('click', function(e){
    var b = e.target.closest('[data-kind]'); if (!b || !plan || b.disabled) return;
    var sun = b.getAttribute('data-kind') === 'sun'; if (sun === sunKind) return;
    if (sun && !(S && S.sun && S.sun.known)){ toast(t('noLoc')); return; }
    var go = function(){ plan.windows = []; sunKind = sun; editIdx = null; setDirty(true); render(); };
    var n = plan.windows.length, dlg = $('ask'); if (!n) return go();
    // Sehr alte Browser kennen <dialog> nicht
    if (!dlg.showModal){ if (window.confirm(t('kindConfirm'))) go(); return; }
    $('askH').textContent = t(sun ? 'askSun' : 'askFix');
    $('askP').textContent = (sun ? t('askSunP') + ' ' : '') + t(n === 1 ? 'askDel1' : 'askDelN', { n:n }) + ' ' + t('askSave');
    $('askOk').onclick = function(){ dlg.close(); go(); };
    $('askNo').onclick = function(){ dlg.close(); };
    dlg.showModal(); $('askNo').focus();
  });
  $('outSw').addEventListener('click', function(e){
    var b = e.target.closest('[data-out]'); if (!b || !plan) return;
    var v = b.getAttribute('data-out'); if ((plan.outside || 'locked') === v) return;
    plan.outside = v; setDirty(true); render();
  });
  buildMsGrid();
  $('msSw').addEventListener('click', function(){ if (!plan) return; if (!plan.minSoc) plan.minSoc = msDefault(); plan.minSoc.enabled = !plan.minSoc.enabled; $('msErr').textContent = ''; setDirty(true); render(); });
  $('msGrid').addEventListener('input', function(e){
    var k = e.target.getAttribute && e.target.getAttribute('data-ms'); if (k === null || !plan) return;
    if (!plan.minSoc) plan.minSoc = msDefault();
    plan.minSoc.values[+k] = e.target.value === '' ? null : +e.target.value;
    $('msErr').textContent = ''; setDirty(true); renderMinSoc(); renderSums();
  });
  $('cbSw').addEventListener('click', function(){ if (!plan) return; if (!plan.calib) plan.calib = cbDefault(); plan.calib.enabled = !plan.calib.enabled; $('cbErr').textContent = ''; setDirty(true); render(); });
  $('cbSun').addEventListener('change', function(e){ if (!plan) return; if (!plan.calib) plan.calib = cbDefault(); plan.calib.sun = e.target.checked; $('cbErr').textContent = ''; setDirty(true); render(); });
  $('cbStart').addEventListener('input', function(e){ if (!plan) return; if (!plan.calib) plan.calib = cbDefault(); plan.calib.start = e.target.value; $('cbErr').textContent = ''; setDirty(true); });
  $('cbSer').addEventListener('click', function(e){
    var b = e.target.closest('[data-ser]'); if (!b || !plan) return;
    if (!plan.calib) plan.calib = cbDefault(); plan.calib.serial = b.getAttribute('data-ser') === '1'; setDirty(true); render();
  });
  $('cbDevs').addEventListener('click', function(e){
    var b = e.target.closest('[data-cbon]'); if (!b || !plan || b.disabled) return;
    var x = cbDev(+b.getAttribute('data-cbon')); x.on = !x.on; setDirty(true); render();
  });
  $('cbDevs').addEventListener('change', function(e){
    var s = e.target.getAttribute && e.target.getAttribute('data-cbdays'); if (s === null || !plan) return;
    cbDev(+s).days = +e.target.value; setDirty(true); e.target.blur(); render();
  });
  $('ckSw').addEventListener('click', function(){ if (!plan) return; var ck = ckPlan(); ck.enabled = !ck.enabled; $('ckErr').textContent = ''; setDirty(true); render(); });
  $('ckOpts').addEventListener('input', function(e){
    if (!plan) return;
    ckPlan()[{ ckPow:'inputLimit', ckHrs:'maxHours', ckSun:'sunOffset' }[e.target.id]] = e.target.value === '' ? null : +e.target.value;
    $('ckErr').textContent = ''; setDirty(true);
  });
  $('ckDevs').addEventListener('click', function(e){
    var b = e.target.closest('[data-ckon]'); if (!b || !plan || b.disabled) return;
    var dl = ckPlan().devices, id = +b.getAttribute('data-ckon'), k = dl.indexOf(id);
    if (k >= 0) dl.splice(k, 1); else { dl.push(id); dl.sort(function(a, c){ return a - c; }); }
    setDirty(true); render();
  });
  $('devices').addEventListener('click', function(e){
    var b = e.target.closest('[data-follow]'); if (!b || !plan) return;
    var id = +b.getAttribute('data-follow'), i = plan.excluded.indexOf(id);
    if (i >= 0) plan.excluded.splice(i, 1); else { plan.excluded.push(id); plan.excluded.sort(function(a, c){ return a - c; }); }
    setDirty(true); render();
  });
  $('addWin').addEventListener('click', function(){
    if (!plan) return;
    editIdx = plan.windows.length;
    draft = { from:sunKind ? 'sunset' : '17:00', to:sunKind ? 'sunrise' : '22:00', fo:0, too:0, days:[1,2,3,4,5,6,7], mode:'zero', power:null, soc:null, cp:null };
    renderWindows(); ($('fFrom') || $('fFromK')).focus();
  });
  function openEdit(i){ var w = plan.windows[i]; editIdx = i; draft = { from:w.from, to:w.to, fo:w.fromOffset || 0, too:w.toOffset || 0, days:w.days.slice(), mode:wMode(w), power:w.power || null, soc:w.soc || null, cp:w.chargePower || null }; renderWindows(); }
  $('windows').addEventListener('click', function(e){
    var tg = e.target;
    var row = tg.closest('[data-edit]'); if (row && editIdx === null){ openEdit(+row.getAttribute('data-edit')); return; }
    var md = tg.closest('[data-mode]');
    if (md){ draft.mode = md.getAttribute('data-mode');
      document.querySelectorAll('#windows [data-mode]').forEach(function(b){ b.setAttribute('aria-checked', String(b === md)); });
      $('fPowerRow').hidden = draft.mode !== 'fixed'; $('fSocBox').hidden = draft.mode !== 'charge'; $('fErr').textContent = '';
      if (draft.mode === 'fixed') $('fPower').focus(); else if (draft.mode === 'charge') $('fChg').focus(); return; }
    var chip = tg.closest('[data-day]');
    if (chip){ var d = +chip.getAttribute('data-day'), k = draft.days.indexOf(d);
      if (k >= 0) draft.days.splice(k, 1); else draft.days.push(d);
      chip.setAttribute('aria-pressed', String(k < 0)); $('fErr').textContent = ''; return; }
    var pr = tg.closest('[data-preset]');
    if (pr){ var p = pr.getAttribute('data-preset'); draft.days = p === 'all' ? [1,2,3,4,5,6,7] : p === 'wd' ? [1,2,3,4,5] : [6,7]; renderWindows(); return; }
    if (tg.id === 'fCancel'){ editIdx = null; renderWindows(); return; }
    if (tg.id === 'fDel'){ plan.windows.splice(editIdx, 1); editIdx = null; setDirty(true); render(); toast(t('deleted')); return; }
    if (tg.id === 'fOk'){
      var err = validate(draft); if (err){ $('fErr').textContent = err; return; }
      var nw = { from:draft.from, to:draft.to, days:draft.days.slice().sort(), mode:draft.mode };
      if (isSunT(draft.from) && draft.fo) nw.fromOffset = draft.fo;
      if (isSunT(draft.to) && draft.too) nw.toOffset = draft.too;
      if (draft.mode === 'fixed') nw.power = draft.power;
      if (draft.mode === 'charge' && draft.soc != null) nw.soc = draft.soc;
      if (draft.mode === 'charge' && draft.cp != null) nw.chargePower = draft.cp;
      plan.windows[editIdx] = nw;
      plan.windows.sort(function(a, c){ return sortKey(a) - sortKey(c); });
      editIdx = null; setDirty(true); render();
    }
  });
  $('windows').addEventListener('keydown', function(e){
    var row = e.target.closest && e.target.closest('[data-edit]');
    if (row && (e.key === 'Enter' || e.key === ' ')){ e.preventDefault(); openEdit(+row.getAttribute('data-edit')); }
  });
  $('windows').addEventListener('input', function(e){
    if (e.target.id === 'fPower'){ draft.power = e.target.value === '' ? null : +e.target.value; $('fErr').textContent = ''; return; }
    if (e.target.id === 'fSoc'){ draft.soc = e.target.value === '' ? null : +e.target.value; $('fErr').textContent = ''; return; }
    if (e.target.id === 'fChg'){ draft.cp = e.target.value === '' ? null : +e.target.value; $('fErr').textContent = ''; return; }
    if (e.target.id === 'fFromK' || e.target.id === 'fToK'){
      var k = e.target.id === 'fFromK' ? 'from' : 'to', v = e.target.value;
      draft[k] = v === 'clock' ? '' : v; renderWindows(); return; }
    if (e.target.id === 'fFromO' || e.target.id === 'fToO'){
      var o = e.target.value === '' ? 0 : +e.target.value;
      if (e.target.id === 'fFromO') draft.fo = o; else draft.too = o;
      $('fErr').textContent = ''; return; }
    if (e.target.id !== 'fFrom' && e.target.id !== 'fTo') return;
    if (e.target.id === 'fFrom') draft.from = e.target.value; else draft.to = e.target.value;
    $('fErr').textContent = '';
    $('fNight').hidden = !(draft.from && draft.to && draftOk() && winNight(draftWin()));
    if ($('fSame')) $('fSame').hidden = !sameDay();
  });
  $('saveBtn').addEventListener('click', function(){
    if (plan && plan.minSoc){
      var bk = msBad();
      if (bk >= 0){ var m = t('msBad', { m:L.monthsLong[bk], a:MS_MIN, b:msCeil() }); $('msErr').textContent = m; toast(m); showSec('ms'); $('msV' + bk).focus(); return; }
    }
    if (plan && plan.calib && !/^\d\d:\d\d$/.test(plan.calib.start || '')){ var ce = t('cbErrStart'); $('cbErr').textContent = ce; toast(ce); showSec('cb'); $('cbStart').focus(); return; }
    var ckb = plan ? ckBad() : null;
    if (ckb){ $('ckErr').textContent = ckb[1]; toast(ckb[1]); showSec('ck'); $(ckb[0]).focus(); return; }
    var btn = $('saveBtn'); btn.disabled = true;
    fetch('schedule', { method:'POST', headers:{ 'Content-Type':'application/json' }, body: JSON.stringify(plan) })
      .then(function(r){ return r.json(); })
      .then(function(j){
        if (!j.ok) throw new Error(j.error || '?');
        setDirty(false); toast(t('saved'));
        setTimeout(function(){ load(false); }, 800);
      })
      .catch(function(e){ toast(t('saveFail', { e:e.message })); })
      .then(function(){ btn.disabled = false; });
  });
  window.addEventListener('beforeunload', function(e){ if (dirty){ e.preventDefault(); e.returnValue = t('leave'); } });
  // Taste Z: zurueck zum Dashboard (wie Z dort hierher). Nicht beim Tippen
  // in Eingabefeldern und nicht mit Strg/Alt/Cmd. Ungespeicherte
  // Aenderungen: Rueckfrage ueber beforeunload.
  document.addEventListener('keydown', function(e){
    if (e.ctrlKey || e.altKey || e.metaKey || e.repeat || e.isComposing) return;
    if ($('ask').open) return;
    var tg = e.target;
    if (tg && (tg.isContentEditable || (tg.closest && tg.closest('input, textarea, select')))) return;
    if ((e.key || '').toLowerCase() === 'z'){ e.preventDefault(); location.href = $('back').getAttribute('href'); }
  });

  load(true).then(loadVolt);
  setInterval(function(){ if (!document.hidden) load(false); }, 30000);
  document.addEventListener('visibilitychange', function(){ if (!document.hidden) load(false); });
})();
</script>
</body>
</html>
"""
