# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""Boersenstrompreise (EPEX Day-Ahead) fuer den Zendure-Proxy (ab 8.2.0).

Optionales Modul neben zendure_proxy.py (wie ts_bridge.py und zeitplan.py).
Holt die Day-Ahead-Preise der eingestellten Gebotszone von Energy-Charts
(Fraunhofer ISE, api.energy-charts.info, ohne Anmeldung), bei einem Ausfall
fuer DE-LU und AT von SMARD (Bundesnetzagentur, ab 8.3.1), und zeigt sie auf
/preise an. Ab Werk nur Anzeige und Vorschau. Geschaltet wird erst mit "Nach
Preis steuern" UND "Schalten" (ab 8.8.0), und auch dann nicht von hier aus:
steuerung() liefert zeitplan.py die Betriebsart, der schaltet.

- Standard aus: Solange es aus ist, geht keine Anfrage ins Internet.
- Ein Abruf holt heute und morgen (Viertelstunden, EUR/MWh). Morgen gibt es
  nach der Auktion, Versuche ab 13:30 alle 15 min, ab 20:00 stuendlich.
- Gespeichert in zendure_prices.json (gestern/heute/morgen), Einstellungen in
  zendure_preise_config.json - beides neben dem Proxy.
- Nur Gebotszonen, deren Preise unter CC BY 4.0 stehen (Bundesnetzagentur |
  SMARD.de); Quellenhinweis auf der Seite.
- Ladeleistung, Reserve und Ladegrenze je Geraet kommen aus config_api (ab
  8.3.0, nur gelesen). Mitgelesen wird, was Dashboard und Zeitplan ohnehin
  holen. Selbst gefragt wird nur bei offener Seite, hoechstens alle 5 min.
- Endpreis nur fuer die Anzeige: (Boerse + Aufschlag) x (1 + MwSt).
- Probelauf (ab 8.6.0): Bei "Nach Preis steuern" ermittelt der Proxy alle
  30 s, was er in der laufenden Viertelstunde tun wuerde (laden, entladen,
  warten, normal), gleicht das mit dem Zeitplan ab und schreibt jeden Wechsel
  mit Grund ins Log und nach zendure_preise_probelauf.json (14 Tage).
  Ohne "Schalten" wird dabei nichts geschaltet.
- Ab 8.7.0 rechnen Probelauf und Vorschau fuer heute mit dem echten Ladestand
  (status_api, nur gelesen) ab der laufenden Viertelstunde, bei vollstaendigen
  Preisen fuer morgen ueber Mitternacht bis morgen 24:00.

Alle Zeiten in der Zeitzone der Gebotszone (MEZ/MESZ, Europe/Berlin).
"""
import datetime
import json
import math
import os
import threading
import time
import urllib.error
import urllib.request

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Berlin")
except Exception:                      # ohne tzdata (z. B. Windows ohne Paket): Rechnerzeit
    TZ = None

VERSION = "9.5.1"

CONFIG_FILE = "zendure_preise_config.json"
CACHE_FILE = "zendure_prices.json"
PROBE_FILE = "zendure_preise_probelauf.json"   # Wechsel im Probelauf (ab 8.6.0)
PROBE_DAYS = 14             # so viele Tage behalten
PROBE_MAX = 2000            # hoechstens so viele Eintraege
PROBE_SHOW_H = 24           # so viele Stunden zeigt die Seite
API_URL = "https://api.energy-charts.info/price?bzn={bzn}&start={start}&end={end}"
SOURCE = "energy-charts"
# Ausweichquelle (ab 8.3.1): Adresse, mit der smard.de seine Diagramme laedt, nicht
# offiziell beschrieben. Nur geprueft zugeordnete Zonen: (Filter, Region).
SMARD_URL = "https://www.smard.de/app/chart_data/{f}/{r}/"
SMARD = {"DE-LU": (4169, "DE-LU"), "AT": (4170, "AT")}
LICENSE_DEFAULT = "CC BY 4.0 – Bundesnetzagentur | SMARD.de"

# Gebotszonen mit Preisen unter CC BY 4.0 (Energy-Charts). DE-AT-LU fehlt
# absichtlich: gemeinsame Zone nur bis Oktober 2018.
ZONES = ["DE-LU", "AT", "CH", "NL", "BE", "FR", "CZ", "PL", "DK1", "DK2",
         "HU", "SI", "IT-NORTH", "NO2", "SE4"]

TRY_FROM = 13 * 60 + 30     # ab 13:30 Preise fuer morgen versuchen
TRY_SLOW = 20 * 60          # ab 20:00 nur noch stuendlich (ab 8.3.0)
RETRY_S = 15 * 60           # Abstand zwischen zwei Versuchen
RETRY_SLOW_S = 60 * 60
TIMEOUT_S = 15
PRICE_MIN, PRICE_MAX = -500.0, 4000.0     # Preisgrenzen der Day-Ahead-Auktion (EUR/MWh)
SLOT_S = 900
DEV_MAX_S = 5 * 60          # Geraetedaten so lange verwenden, bevor neu gefragt wird
DEV_RETRY_S = 60            # nach einem Fehler fruehestens wieder
DEV_PROBE_S = 30 * 60       # Probelauf ohne offene Seite: Geraetedaten so lange verwenden (ab 8.6.1)
SOC_ASK_S = 2 * 60          # Ladestand (status_api) aelter als das: selbst fragen (ab 8.7.0)
SOC_OLD_S = 10 * 60         # Ladestand aelter als das: nicht mehr verwenden
PAGE_S = 150                # so lange nach GET /prices gilt die Seite als offen
CONFIG_TIMEOUT = 9

CONFIG_DEFAULT = {"enabled": False, "bzn": "DE-LU", "aufschlag_ct": None, "mwst": 19.0}

# Entscheidungen: gespeichert und als Vorschau auf der Seite gerechnet,
# geschaltet wird nur mit "schalten" (ab 8.8.0).
#   (Schluessel, Art, min, max, Standard)  Art: b = an/aus, n = Zahl, o = Zahl oder leer
PLAN_FIELDS = [
    ("aktiv", "b", None, None, False),       # nach Preis steuern
    ("kap_kwh", "n", 0.5, 100, 5.0),          # Akkukapazitaet gesamt (0-100 %), die Reserve zieht die Rechnung je Geraet ab
    ("netz_laden", "b", None, None, False),   # aus dem Netz laden, wenn es sich lohnt
    ("ziel_soc", "n", 20, 100, 90),           # bis dahin laden
    ("lade_w", "o", 100, 20000, None),        # Ladeleistung aus dem Netz, leer = Summe der Geraete
    ("lade_max_ct", "o", -50, 100, None),     # feste Grenze: laden, wenn Endpreis <= Wert (leer = Rechnung)
    ("wirkungsgrad", "o", 50, 100, None),     # Laden + Entladen zusammen, %; leer = ETA_DEFAULT (ab 8.7.0)
    ("verschleiss_ct", "n", 0, 30, 3.0),      # Akkuverschleiss je kWh
    ("sparen", "b", None, None, False),       # Akku fuer teure Stunden aufheben
    ("entlade_min_ct", "o", -50, 100, None),  # feste Grenze: entladen, wenn Endpreis >= Wert (leer = Rechnung)
    ("entlade_w", "n", 50, 4000, 600),        # mittlere Entladeleistung (fuer die Rechnung)
    ("schalten", "b", None, None, False),     # Entscheidungen umsetzen (ab 8.8.0, vorher ohne Funktion)
]
PLAN_DEFAULT = {k: d for k, _a, _lo, _hi, d in PLAN_FIELDS}
ETA_DEFAULT = 81            # Wirkungsgrad, wenn das Feld leer ist: 90 % Laden x 90 % Entladen
CONFIG_DEFAULT["plan"] = dict(PLAN_DEFAULT)


def validate_plan(data):
    if data is None:
        return dict(PLAN_DEFAULT), None
    if not isinstance(data, dict):
        return None, "Entscheidungen ungueltig"
    out = {}
    for k, art, lo, hi, d in PLAN_FIELDS:
        v = data.get(k, d)
        if art == "b":
            out[k] = v is True
            continue
        if v in (None, "") and art == "o":
            out[k] = None
            continue
        try:
            if isinstance(v, bool):
                raise ValueError
            v = float(v)
        except (TypeError, ValueError):
            return None, "{}: Zahl angeben".format(k)
        if not (lo <= v <= hi):
            return None, "{}: {} bis {}".format(k, lo, hi)
        out[k] = round(v, 2)
    return out, None

_lock = threading.Lock()
_wake = threading.Event()
_data_dir = "."
_say = print
_thread = None

CFG = dict(CONFIG_DEFAULT)
_cache = {"bzn": None, "license": None, "fetched_at": None, "source": None, "url": None, "days": {}}
_rt = {"next_try": 0.0, "error": None, "error_logged": False, "last_try": None}
_dev = {"list": None, "at": None, "try_at": None, "seen": None}     # Geraetedaten aus config_api
_soc = {"map": None, "at": None, "try_at": None}   # Ladestand je Geraete-id aus status_api (ab 8.7.0)
_get = None                 # liest einen API-Endpunkt des Shelly-Scripts (vom Proxy)
_zp = None                  # zeitplan.jetzt (vom Proxy), None ohne zeitplan.py
_stand = None               # zeitplan.preis_stand (ab 8.8.0): schaltet der Preis gerade, pausiert?
_wecken = None              # zeitplan.wecken (ab 8.8.0): nach geaenderten Einstellungen gleich pruefen
_plock = threading.RLock()  # eine Entscheidung zur Zeit (eigener Thread und Zeitplan)
_start = {"q": None, "ok": False}   # nach dem Einschalten bzw. Proxy-Start: schon mit Daten entschieden?
_probe = {"cur": None, "key": None, "log": [], "hold": None,  # Probelauf (ab 8.6.0), hold ab 8.7.2
          "fenster": None}                                   # festgehaltenes Ladefenster ab 9.0.0


# ---------------------------------------------------------------
# Zeit
# ---------------------------------------------------------------
def _now():
    """Jetzt als zeitzonenbehaftetes datetime (Tests ersetzen das)."""
    return datetime.datetime.now(TZ).astimezone(TZ) if TZ else datetime.datetime.now().astimezone()


def _tz():
    return TZ or _now().tzinfo


def _day_start(d):
    """Mitternacht des Datums d in der Zeitzone (beachtet die Zeitumstellung)."""
    if TZ:
        return datetime.datetime(d.year, d.month, d.day, tzinfo=TZ)
    return datetime.datetime(d.year, d.month, d.day).astimezone()


def slots_of_day(d):
    """Viertelstunden des Tages: 96, an Umstellungstagen 92 bzw. 100."""
    a = _day_start(d)
    b = _day_start(d + datetime.timedelta(days=1))
    return int(round((b.timestamp() - a.timestamp()) / SLOT_S))


def _local_date(ts):
    return datetime.datetime.fromtimestamp(ts, _tz()).date()


def _iso(ts):
    return datetime.datetime.fromtimestamp(ts, _tz()).isoformat(timespec="minutes")


# ---------------------------------------------------------------
# Einstellungen
# ---------------------------------------------------------------
def validate_config(data):
    """Gibt (config, fehler) zurueck."""
    if not isinstance(data, dict):
        return None, "Einstellungen ungueltig"
    cfg = dict(CONFIG_DEFAULT)
    plan, err = validate_plan(data.get("plan"))
    if plan is None:
        return None, err
    cfg["plan"] = plan
    cfg["enabled"] = data.get("enabled") is True
    bzn = str(data.get("bzn") or "DE-LU").upper()
    if bzn not in ZONES:
        return None, "Gebotszone unbekannt: {}".format(bzn)
    cfg["bzn"] = bzn
    a = data.get("aufschlag_ct")
    if a in (None, ""):
        cfg["aufschlag_ct"] = None
    else:
        try:
            a = float(a)
        except (TypeError, ValueError):
            return None, "Aufschlag: Zahl in ct/kWh angeben"
        if not (0 <= a <= 100):
            return None, "Aufschlag: 0 bis 100 ct/kWh"
        cfg["aufschlag_ct"] = round(a, 2)
    m = data.get("mwst", 19)
    try:
        m = float(m)
    except (TypeError, ValueError):
        return None, "MwSt: Zahl in Prozent angeben"
    if not (0 <= m <= 30):
        return None, "MwSt: 0 bis 30 %"
    cfg["mwst"] = round(m, 1)
    return cfg, None


def endpreis(boerse_ct, cfg=None):
    """Endpreis in ct/kWh aus Boersenpreis (ct/kWh); None ohne Aufschlag."""
    cfg = cfg or CFG
    a = cfg.get("aufschlag_ct")
    if a is None or boerse_ct is None:
        return None
    return round((boerse_ct + a) * (1 + cfg.get("mwst", 0) / 100.0), 2)


# ---------------------------------------------------------------
# Entscheidung je Tag (ab 8.5.0 hier statt im Browser, nur INFO)
# ---------------------------------------------------------------
# Rechnet Zahl fuer Zahl wie die bisherige Browser-Rechnung; der Test
# zeitplan_tests/test_preise_plan.py prueft das an festen Faellen. Deshalb:
# der Reihe nach addieren (sum() rechnet ab Python 3.12 genauer) und
# Math.round/Math.ceil nachbilden (round() rundet 2,5 auf 2).
def _avg(a):
    if not a:
        return None
    s = 0
    for x in a:
        s += x
    return s / len(a)


def _jround(x):
    return math.floor(x + 0.5)


def _ranges(cls, c):
    r, st = [], -1
    for i in range(len(cls) + 1):
        if i < len(cls) and cls[i] == c:
            if st < 0:
                st = i
        elif st >= 0:
            r.append([st, i])
            st = -1
    return r


def _eta(plan):
    w = plan.get("wirkungsgrad")
    return (ETA_DEFAULT if w is None else w) / 100


def geraete(plan, devices):
    """Ladeleistung und Hub aus den Geraeten (config_api); ohne Daten 1200 W und 10 % Reserve.
    Die Kapazitaet je Geraet ist nicht bekannt, deshalb zaehlt der mittlere Hub."""
    d = [x for x in (devices or []) if x.get("maxInputPower", 0) > 0]
    s = 0
    for x in d:
        s += x["maxInputPower"]
    lw = plan.get("lade_w")
    w = (s or 1200) if lw is None else (min(lw, s) if s else lw)
    z = plan["ziel_soc"]
    hub = _avg([max(0, min(z, x["maxSoc"]) - x["minSoc"]) for x in d]) if d else max(0, z - 10)
    return {"w": w, "sum": s, "hub": hub, "n": len(d)}


def plan_day(boerse, plan, aufschlag_ct, mwst, devices):
    """Was der Akku an einem Tag nach Preis tun wuerde.
    boerse: Boersenpreise des Tages in ct/kWh je Viertelstunde (wie GET /prices).
    Gibt None zurueck (aus, keine Preise, kein Aufschlag) oder ein dict mit
    cls (je Viertelstunde c laden, d entladen, h warten, '' nichts) und den
    Zwischenwerten fuer Anzeige und Erklaerung."""
    n = len(boerse)
    if not plan.get("aktiv") or not n or aufschlag_ct is None:
        return None
    f = 1 + (mwst or 0) / 100
    e = [(b + aufschlag_ct) * f for b in boerse]
    neg = [b < 0 for b in boerse]
    cls = [""] * n
    eta = _eta(plan)
    G = geraete(plan, devices)
    e_in = plan["kap_kwh"] * G["hub"] / 100
    nC = min(n, max(1, math.ceil(e_in / (G["w"] / 1000) * 4)))
    best, best_avg = 0, float("inf")
    for i in range(n - nC + 1):
        a = _avg(e[i:i + nC])
        if a < best_avg:
            best_avg, best = a, i
    nD = max(1, math.ceil(e_in * eta / (plan["entlade_w"] / 1000) * 4))
    # Ab 9.1.1: Mit "Akku aufheben" und fester Grenze "Entladen ab" zaehlen nur Viertelstunden ab
    # der Grenze, darunter wird nicht entladen (vorher zogen sie den Schnitt nach unten, #210)
    fest = bool(plan.get("sparen")) and plan.get("entlade_min_ct") is not None
    after = sorted((j for j in range(best + nC, n) if not neg[j] and not (fest and e[j] < plan["entlade_min_ct"])),
                   key=lambda k: -e[k])
    d_avg = _avg([e[k] for k in after[:nD]])
    # Der Abendpreis ist gegeben, entschieden wird uebers Laden:
    # hoechster sinnvoller Ladepreis = Entladepreis x Wirkungsgrad - Verschleiss
    max_lade = None if d_avg is None else d_avg * eta - plan["verschleiss_ct"]
    worth = max_lade is not None and best_avg < max_lade
    # Feste Grenzen: Feld leer = die Rechnung entscheidet, mit Wert gilt die
    # Grenze fuer jede einzelne Viertelstunde
    gL, gE = plan.get("lade_max_ct"), plan.get("entlade_min_ct")
    nG, verdict = 0, None
    if plan.get("netz_laden"):
        if not e_in:
            verdict = "vLeer"
        elif gL is not None:
            for g in range(n):
                if e[g] <= gL:
                    cls[g] = "c"
                    nG += 1
            verdict = "vGr" if nG else "vGr0"
        elif worth:
            verdict = "vOk"
            for k in range(best, best + nC):
                cls[k] = "c"
        else:
            verdict = "vNoD" if d_avg is None else "vNo"
    else:
        verdict = "vOffD" if d_avg is None else "vOff"
    n_half = max(1, _jround(nD / 2))
    if plan.get("sparen"):
        def ok(r):
            return not cls[r] and not neg[r]

        def top(a, b, cnt):
            for x in sorted((r for r in range(a, b) if ok(r)), key=lambda k: -e[k])[:cnt]:
                cls[x] = "d"
        cr = _ranges(cls, "c")
        if gE is not None:
            for r in range(n):
                if ok(r) and e[r] >= gE:
                    cls[r] = "d"
        elif not cr:
            top(0, n, n_half)
        else:                              # vor dem ersten Laden halb voll, nach jedem Laden voll
            top(0, cr[0][0], n_half)
            for i, q in enumerate(cr):
                top(q[1], cr[i + 1][0] if i + 1 < len(cr) else n, nD)
        for w in range(n):
            if not cls[w]:
                cls[w] = "h"
    warn = (bool(plan.get("netz_laden")) and bool(e_in) and gL is not None and gE is not None
            and gE * eta - plan["verschleiss_ct"] < gL)
    return {"cls": cls, "verdict": verdict, "warn": warn, "eIn": e_in, "nC": nC, "best": best, "bestAvg": best_avg,
            "nD": nD, "nHalf": n_half, "nAfter": min(nD, len(after)), "dAvg": d_avg, "maxLade": max_lade,
            "worth": worth, "nG": nG, "eta": eta, "w": G["w"], "sum": G["sum"], "hub": G["hub"]}


def soc_energie(plan, devices, socs):
    """Ladestand jetzt (ab 8.7.0): socs = Ladestand je Geraet in der Reihenfolge von
    devices (None = unbekannt). have = nutzbar ueber der Reserve, need = bis
    "Laden bis" fehlt, beides in kWh (Mittel der Geraete wie geraete())."""
    d = [(x, s) for x, s in zip(devices or [], socs or []) if x.get("maxInputPower", 0) > 0]
    if not d or len(socs or []) < len(devices or []) or any(s is None for _x, s in d):
        return None
    k, z = plan["kap_kwh"], plan["ziel_soc"]
    need = k * _avg([max(0, min(z, x["maxSoc"]) - s) for x, s in d]) / 100
    if need <= k * VOLL_ANTEIL:            # ab 9.2.1: am Ziel (wie "voll") - keine Mini-Ladung
        need = 0.0
    return {"have": k * _avg([max(0, s - x["minSoc"]) for x, s in d]) / 100,
            "need": need,
            "soc": _avg([s for _x, s in d]), "res": _avg([x["minSoc"] for x, _s in d])}


def _aufgang_idx(aufgang, n_m, ts_m=None):
    """Viertelstunde des Sonnenaufgangs morgen (Index im Tag, 0..n_m)."""
    m = aufgang if isinstance(aufgang, (int, float)) and not isinstance(aufgang, bool) else AUFGANG_ERSATZ_MIN
    if ts_m:
        for i, t in enumerate(ts_m):
            d = datetime.datetime.fromtimestamp(t, _tz())
            if d.hour * 60 + d.minute + 15 > m:     # Viertelstunde, in die der Aufgang faellt
                return i
        return n_m
    return max(0, min(n_m, int(m // 15)))


AUFGANG_ERSATZ_MIN = 8 * 60   # Sonnenaufgang morgen ohne zeitplan.py/Standort (wie COLD_SUNRISE_FALLBACK_MIN)


def plan_now(today, tomorrow, start, plan, aufschlag_ct, mwst, devices, socs, ts=None, aufgang=None):
    """Wie plan_day, aber ab der laufenden Viertelstunde (start) mit dem echten
    Ladestand (ab 8.7.0) und - wenn tomorrow die Preise fuer morgen enthaelt -
    ueber Mitternacht bis morgen 24:00 als eine Zeitreihe.
    today/tomorrow: Boersenpreise in ct je Viertelstunde (tomorrow [] = nur bis 24:00).
    ts: Zeitstempel zu today + tomorrow (nur fuer die Uhrzeiten in den Ergebnissen).
    aufgang (ab 8.10.1): Sonnenaufgang morgen, Minute des Tages; bis dahin zaehlt
    ohne Laden die Ladung von jetzt (nachts laedt keine Sonne), erst danach "halb voll".
    Gibt None zurueck (aus, kein Ladestand ...) oder {"today", "tomorrow", "cls",
    "segs"}: je Tag ein dict mit den Feldern von plan_day und mode "now" bzw. "next";
    cls ueber beide Tage, segs = Entlade-Abschnitte [a, b, Anzahl, Art]."""
    nT = len(today)
    if not plan.get("aktiv") or not nT or aufschlag_ct is None or not 0 <= start < nT:
        return None
    S = soc_energie(plan, devices, socs)
    if S is None:
        return None
    b = list(today) + list(tomorrow or [])
    n = len(b)
    nM = n - nT
    f = 1 + (mwst or 0) / 100
    e = [(x + aufschlag_ct) * f for x in b]
    neg = [x < 0 for x in b]
    cls = [""] * n
    eta = _eta(plan)
    G = geraete(plan, devices)
    kw, ew = G["w"] / 1000, plan["entlade_w"] / 1000
    e_in = plan["kap_kwh"] * G["hub"] / 100
    nD = max(1, math.ceil(e_in * eta / ew * 4))
    n_half = max(1, _jround(nD / 2))
    n_real = max(0, math.ceil(S["have"] * eta / ew * 4 - 1e-9))   # 0 = leer bis zur Reserve
    gL, gE = plan.get("lade_max_ct"), plan.get("entlade_min_ct")
    rechnen = plan.get("netz_laden") and e_in and gL is None
    fest = bool(plan.get("sparen")) and gE is not None     # ab 9.1.1, wie plan_day

    pre = [0.0]
    for x in e:
        pre.append(pre[-1] + x)

    def fenster(a, z, k, smax=None):       # billigster zusammenhaengender Zeitraum
        """smax (ab 8.7.3): Beginn spaetestens vor smax, das Ende darf darueber hinaus
        (Laden von heute ueber Mitternacht)."""
        k = min(k, z - a)
        best, ba = a, float("inf")
        last = z - k if smax is None else min(z - k, smax - 1)
        for i in range(a, last + 1):
            v = round((pre[i + k] - pre[i]) / k, 9)
            if v < ba:
                ba, best = v, i
        return best, k, ba

    def n_ent(kwh):                        # so viele Viertelstunden reicht eine Ladung
        return max(1, math.ceil(kwh * eta / ew * 4 - 1e-9))

    def danach(a, z, cnt):                 # die cnt teuersten nach dem Laden, ohne negative
        """Ab 9.1.1 mit fester Grenze und "Akku aufheben" nur Viertelstunden ab der Grenze.
        Reicht die Ladung laenger, zaehlt der Rest mit dem Schnitt dieser Viertelstunden."""
        after = sorted((j for j in range(a, z) if not neg[j] and not (fest and e[j] < gE)), key=lambda k: -e[k])
        d_avg = _avg([e[k] for k in after[:cnt]])
        ml = None if d_avg is None else d_avg * eta - plan["verschleiss_ct"]
        return d_avg, min(cnt, len(after)), ml, z

    def laden(a, z, k_full, cap, ende, smax=None):
        """Ladung mit dem groessten Gewinn (Teilladung ab 8.7.1): fuer jede Laenge bis
        k_full der billigste Zeitraum; Gewinn = geladene kWh x (lohnt bis - Ladepreis).
        Lohnt keine Laenge, gilt die volle Menge (fuer die Anzeige)."""
        voll, gut, g_max = None, None, 0
        for k in range(k_full, 0, -1):
            best, kk, ba = fenster(a, z, k, smax)
            ek = min(kk * kw / 4, cap)
            nd = n_ent(ek)
            da = danach(best + kk, ende(), nd)
            r = (best, kk, ba, da, nd, ek)
            if voll is None:
                voll = r
            if da[2] is not None and ba < da[2] and ek * (da[2] - ba) > g_max + 1e-9:
                gut, g_max = r, ek * (da[2] - ba)
        return (gut, True, voll[1]) if gut else (voll, False, voll[1])

    def tag(mode, L, a):
        if L is None:
            return {"mode": mode, "verdict": None, "eIn": e_in, "nC": 0, "best": start - a, "bestAvg": None,
                    "nD": nD, "nHalf": n_half, "nAfter": 0, "dAvg": None, "maxLade": None, "worth": False,
                    "nG": 0, "eta": eta, "w": G["w"], "sum": G["sum"], "hub": G["hub"], "dEnd": None,
                    "nFull": 0, "part": False, "eK": 0, "nDk": 0}
        (best, nC, ba, da, nd, ek), worth, k_full = L
        d_avg, n_after, ml, d_end = da
        return {"mode": mode, "verdict": None, "eIn": e_in, "nC": nC, "best": best - a, "bestAvg": ba,
                "nD": nD, "nHalf": n_half, "nAfter": n_after, "dAvg": d_avg, "maxLade": ml,
                "worth": worth, "nG": 0, "eta": eta, "w": G["w"], "sum": G["sum"], "hub": G["hub"],
                "dEnd": d_end, "nFull": k_full, "part": worth and nC < k_full, "eK": ek, "nDk": nd}

    # Morgen: von der Reserve bis "Laden bis", "lohnt" bis morgen 24:00
    M = None
    if nM:
        M = tag("next", laden(nT, n, min(nM, max(1, math.ceil(e_in / kw * 4))), e_in, lambda: n), nT)
    # Heute: nur so lange, wie bis "Laden bis" fehlt; "lohnt" bis zum Laden morgen.
    # Ab 8.7.3: Liegen die Preise fuer morgen vor, beginnt das Laden heute, darf aber
    # ueber Mitternacht laufen (bis zum Laden morgen). Vorher wurde es um 24:00
    # abgeschnitten: um 23:45 blieb eine Viertelstunde statt der noetigen vier.
    nCt = math.ceil(S["need"] / kw * 4 - 1e-9)
    if nCt > 0:
        ende = M["best"] + nT if M and rechnen and M["worth"] else n
        T = tag("now", laden(start, ende if nM else nT, nCt, S["need"], lambda: ende, nT if nM else None), 0)
    else:
        T = tag("now", None, 0)
    if plan.get("netz_laden") and e_in and gL is not None:
        for g in range(start, n):
            if e[g] <= gL and not (g == start and nCt <= 0):   # jetzt schon voll: nicht laden
                cls[g] = "c"
    for D, a in ((T, 0), (M, nT)):
        if D is None:
            continue
        if not plan.get("netz_laden"):
            D["verdict"] = "vVoll" if D["nC"] <= 0 else "vOffD" if D["dAvg"] is None else "vOff"
        elif not e_in:
            D["verdict"] = "vLeer"
        elif gL is not None:
            D["verdict"] = "vGr" if "c" in cls[a:a + (nT if a == 0 else nM)] else "vGr0"
        elif D["nC"] <= 0:
            D["verdict"] = "vVoll"
        elif D["worth"]:
            D["verdict"] = "vTeil" if D["part"] else "vOk"
            for k in range(D["best"] + a, D["best"] + a + D["nC"]):
                cls[k] = "c"
        else:
            D["verdict"] = "vNoD" if D["dAvg"] is None else "vNo"
    # Ab 8.7.3: Beginnt das Laden von morgen um 00:00 und laedt heute nichts, rueckt der
    # Block in den heutigen Tag, solange die Viertelstunde davor billiger ist als seine
    # letzte. Menge und Laenge bleiben gleich, nur die Lage aendert sich. Sonst bliebe
    # billiger Strom vor Mitternacht ungenutzt ("lohnt" von heute endet am Laden morgen).
    sh = 0
    if M and rechnen and M["worth"] and M["best"] == 0 and T["verdict"] not in ("vOk", "vTeil"):
        k = M["nC"]
        while True:
            j, z = nT - sh - 1, nT - sh + k - 1
            if j < start or (j == start and nCt <= 0) or cls[j] or not e[j] < e[z] - 1e-9:
                break
            cls[j], cls[z] = "c", ""
            sh += 1
        if sh:
            bs = nT - sh
            d_avg, n_after, ml, _z = danach(bs + k, n, M["nDk"])
            M.update({"best": -sh, "vorN": sh, "bestAvg": round((pre[bs + k] - pre[bs]) / k, 9),
                      "dAvg": d_avg, "nAfter": n_after, "maxLade": ml})
            T.update({"verdict": "vVorM", "mAb": bs, "mBis": bs + k, "mAvg": M["bestAvg"]})
    segs = []
    vor = {}                               # ab 8.7.2: Abschnittsbeginn -> [Schwelle, Ladepreis] vor einem Laden
    if plan.get("sparen"):
        def ok(r):
            return not cls[r] and not neg[r]

        def top(a, z, cnt, thr=None):
            w = sorted((r for r in range(a, z) if ok(r) and (thr is None or e[r] >= thr - 1e-9)),
                       key=lambda k: -e[k])[:cnt]
            for x in w:
                cls[x] = "d"
            return len(w)
        cr = _ranges(cls[start:], "c")
        cr = [[q[0] + start, q[1] + start] for q in cr]

        def vor_laden(q):
            """Ab 8.7.2: Vor einem Laden nur entladen, wenn der Preis ueber
            Ladepreis / Wirkungsgrad + Verschleiss liegt. Sonst muesste die
            abgegebene Energie danach teurer nachgeladen werden; der Akku wartet,
            die Ladung bleibt als Rest fuer die Zeit nach dem Laden."""
            c = _avg(e[q[0]:q[1]])
            return [c / eta + plan["verschleiss_ct"], c]
        if gE is not None:
            for r in range(start, n):
                if ok(r) and e[r] >= gE and not (r == start and not n_real):   # leer: jetzt nicht
                    cls[r] = "d"
        else:
            z0 = cr[0][0] if cr else n
            # Die Ladung von jetzt reicht bis zum naechsten Laden, auch ueber Mitternacht
            # (nachts laedt keine Sonne nach). Nur ganz ohne Laden: Schnitt um Mitternacht,
            # morgen gilt der Akku dann wie bei plan_day als halb voll (Solar unbekannt).
            if nM and not cr:
                # Ab 8.10.1 erst ab Sonnenaufgang morgen: bis 8.10.0 galt der Akku schon ab
                # 00:00 als halb voll, obwohl er leer sein kann und nachts nichts nachlaedt.
                zs = nT + _aufgang_idx(aufgang, nM, ts[nT:] if ts and len(ts) == n else None)
                segs += [[start, zs, n_real, "real"], [zs, z0, n_half, "half"]]
                for a, z, cnt, _k in segs:
                    top(a, z, cnt)
            else:
                segs.append([start, z0, n_real, "real"])
                if cr:
                    vor[start] = vor_laden(cr[0])
                left = n_real - top(start, z0, n_real, vor[start][0] if cr else None)
                for i, q in enumerate(cr):
                    # nach dem Laden: geladene Menge plus Rest von vorher, hoechstens voll (ab 8.7.1)
                    # Laden von heute (auch ueber Mitternacht): bis "Laden bis" fehlt; schliesst
                    # das Laden von morgen direkt an, zaehlt fuer den ganzen Block die volle Menge
                    t_end = T["best"] + T["nC"] if T.get("nC") else None
                    cap = (S["need"] if i == 0 and q[0] < nT and not sh and (t_end is None or q[1] <= t_end)
                           else e_in)                   # vorgezogener Block von morgen: volle Menge
                    cnt = min(nD, n_ent(min((q[1] - q[0]) * kw / 4, cap)) + max(0, left))
                    z = cr[i + 1][0] if i + 1 < len(cr) else n
                    segs.append([q[1], z, cnt, "full"])
                    if i + 1 < len(cr):
                        vor[q[1]] = vor_laden(cr[i + 1])
                    left = cnt - top(q[1], z, cnt, vor[q[1]][0] if i + 1 < len(cr) else None)
        for w in range(start, n):
            if not cls[w]:
                cls[w] = "h"
    warn = (bool(plan.get("netz_laden")) and bool(e_in) and gL is not None and gE is not None
            and gE * eta - plan["verschleiss_ct"] < gL)

    def uhr(i):                            # Ende als "HH:MM" und ob morgen
        if i is None or i >= n:
            return ("24:00", nM > 0)
        if i == nT:                        # Schnitt um Mitternacht: heute 24:00
            return ("24:00", False)
        return (_iso(ts[i])[11:16] if ts else "%02d:%02d" % divmod((i % nT if i < nT else i - nT) * 15, 60),
                i >= nT)
    for D, a, z in ((T, 0, nT), (M, nT, n)):
        if D is None:
            continue
        D["cls"] = cls[a:z]
        D["warn"] = warn
        D["nG"] = sum(1 for c in cls[a:z] if c == "c") if gL is not None else 0
        D["dBis"], D["dBisM"] = uhr(D.pop("dEnd"))
    T.update({"start": start, "soc": S["soc"], "res": S["res"], "eNow": S["have"], "eNeed": S["need"],
              "nReal": n_real, "cut": len(segs) > 1 and segs[1][3] == "half", "next": nM > 0,
              "aufgang": uhr(segs[1][0])[0] if len(segs) > 1 and segs[1][3] == "half" else None,
              "vorL": vor[start][0] if start in vor else None, "vorC": vor[start][1] if start in vor else None})
    if M is not None:
        # morgen vor dem ersten Laden: Ladung von heute (jetzt oder nach dem Laden) oder halb voll (Schnitt)
        M["carry"] = (any(s[3] in ("full", "real") and s[0] <= nT < s[1] for s in segs)
                      or (cls[nT - 1] == "c" and cls[nT] == "c"))    # Laden von heute laeuft ueber Mitternacht
        M["aufgang"] = T.get("aufgang")    # ab 8.10.1: ohne Laden bis dahin die Ladung von heute
    return {"today": T, "tomorrow": M, "cls": cls, "segs": segs, "e": e, "uhr": uhr, "vor": vor}


def _read_json(name):
    try:
        with open(os.path.join(_data_dir, name), encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        _say("[preise] {} nicht lesbar ({})".format(name, e))
        return None


def _write_json(name, obj):
    path = os.path.join(_data_dir, name)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _load():
    global CFG, _cache
    raw = _read_json(CONFIG_FILE)
    if raw is not None:
        cfg, err = validate_config(raw)
        if cfg:
            if cfg["plan"]["schalten"] and raw.get("schaltet") is not True:
                # Bis 8.7.5 hatte der Schalter keine Funktion. Ein damals gesetztes "an"
                # soll nach dem Update nicht ungefragt schalten.
                cfg["plan"]["schalten"] = False
                _say("[preise] \"Schalten\" war vor 8.8.0 ohne Funktion an und ist jetzt aus - bei Bedarf neu einschalten")
            CFG = cfg
        else:
            _say("[preise] Einstellungen ungueltig ({}) - Strompreis aus".format(err))
    c = _read_json(CACHE_FILE)
    if isinstance(c, dict) and isinstance(c.get("days"), dict):
        days = {}
        for k, v in c["days"].items():
            try:
                datetime.date.fromisoformat(k)
                days[k] = [(int(ts), float(p)) for ts, p in v]
            except (TypeError, ValueError):
                continue
        _cache = {"bzn": c.get("bzn"), "license": c.get("license"), "fetched_at": c.get("fetched_at"),
                  "source": c.get("source"), "url": c.get("url"), "days": days}


def _save_cache():
    try:
        _write_json(CACHE_FILE, {"bzn": _cache["bzn"], "source": _cache.get("source"), "url": _cache.get("url"), "license": _cache["license"],
                                 "fetched_at": _cache["fetched_at"],
                                 "days": {k: [[ts, p] for ts, p in v] for k, v in sorted(_cache["days"].items())}})
    except OSError as e:
        _say("[preise] Preise nicht speicherbar ({})".format(e))


def handle_config(data):
    """POST /prices/config. Gibt (ok, fehler) zurueck."""
    global CFG
    cfg, err = validate_config(data)
    if cfg is None:
        return False, err
    try:
        _write_json(CONFIG_FILE, dict(cfg, schaltet=True))     # schaltet: siehe _load (ab 8.8.0)
    except OSError as e:
        return False, "Speichern fehlgeschlagen: {}".format(e)
    with _lock:
        old = CFG
        CFG = cfg
        if cfg["bzn"] != _cache["bzn"]:
            _cache.update({"bzn": None, "license": None, "fetched_at": None, "source": None, "url": None, "days": {}})
        if cfg["enabled"] and (not old["enabled"] or cfg["bzn"] != old["bzn"]):
            _rt["next_try"] = 0.0          # sofort abrufen
        _rt["error"] = None
        _rt["error_logged"] = False
    diff = _einst_diff(old, cfg)
    if diff:
        _probe_set(diff, _now())
    _say("[preise] Einstellungen gespeichert: {}, Zone {}{}{}".format(
        "an" if cfg["enabled"] else "aus", cfg["bzn"],
        "" if cfg["aufschlag_ct"] is None else ", Aufschlag {} ct, MwSt {} %".format(cfg["aufschlag_ct"], cfg["mwst"]),
        "" if not cfg["plan"]["aktiv"] else ", Preis schaltet" if cfg["plan"]["schalten"]
        else ", Entscheidungen als Vorschau und Probelauf"))
    _wake.set()
    if _wecken is not None:
        _wecken()                              # Schalten an/aus gilt gleich, nicht erst zur naechsten Minute
    return True, None


# ---------------------------------------------------------------
# Abruf und Pruefung
# ---------------------------------------------------------------
class RateLimited(Exception):
    def __init__(self, wait):
        Exception.__init__(self, "zu viele Anfragen (HTTP 429)")
        self.wait = wait


def _http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "zendure-proxy/" + VERSION, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 429:
            try:
                wait = max(60, min(3600, int(e.headers.get("Retry-After") or 0)))
            except (TypeError, ValueError):
                wait = RETRY_S
            raise RateLimited(wait)
        raise


def parse(body):
    """Antwort von /price (v1: unix_seconds + price) -> ({datum: [(ts, eur_mwh)]}, lizenz, fehler).
    Werte mit null fehlen in der Liste (Tag dann unvollstaendig)."""
    try:
        j = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
    except (ValueError, UnicodeDecodeError):
        return {}, None, "Antwort ist kein JSON"
    if not isinstance(j, dict):
        return {}, None, "Antwort unerwartet"
    ts, pr = j.get("unix_seconds"), j.get("price")
    if not isinstance(ts, list) or not isinstance(pr, list) or len(ts) != len(pr):
        return {}, None, "Antwort ohne Preisliste"
    lic = j.get("license_info") if isinstance(j.get("license_info"), str) else None
    days = {}
    for t, p in zip(ts, pr):
        if not isinstance(t, (int, float)) or isinstance(t, bool):
            continue
        if p is None:
            continue
        if not isinstance(p, (int, float)) or isinstance(p, bool) or not (PRICE_MIN <= p <= PRICE_MAX):
            return {}, lic, "unplausibler Preis {} um {}".format(p, _iso(int(t)))
        t = int(t)
        days.setdefault(_local_date(t).isoformat(), []).append((t, float(p)))
    for v in days.values():
        v.sort()
    return days, lic, None


def complete(d, entries):
    """Hat der Tag alle Viertelstunden (lueckenlos ab Mitternacht)?"""
    if not entries:
        return False
    n = slots_of_day(d)
    if len(entries) != n:
        return False
    t0 = int(_day_start(d).timestamp())
    return all(ts == t0 + i * SLOT_S for i, (ts, _p) in enumerate(entries))


def _have(d):
    return complete(d, _cache["days"].get(d.isoformat()))


def wanted(now):
    """Welche Tage fehlen und sollen jetzt geholt werden? -> (heute_fehlt, morgen_fehlt_und_faellig)."""
    today = now.date()
    m = now.hour * 60 + now.minute
    need_today = not _have(today)
    need_tomorrow = m >= TRY_FROM and not _have(today + datetime.timedelta(days=1))
    return need_today, need_tomorrow


def _pause(now):
    """Abstand bis zum naechsten Versuch: 15 min. Ab 20:00 eine Stunde, wenn nur
    noch morgen fehlt, aber nicht ueber Mitternacht hinaus (dann fehlt heute)."""
    m = now.hour * 60 + now.minute
    if m < TRY_SLOW or not _have(now.date()):
        return RETRY_S
    return min(RETRY_SLOW_S, (24 * 60 - m) * 60)


def _prune(today):
    keep = {(today + datetime.timedelta(days=k)).isoformat() for k in (-1, 0, 1)}
    for k in list(_cache["days"]):
        if k not in keep:
            del _cache["days"][k]


def _summary(d):
    v = _cache["days"].get(d.isoformat()) or []
    if not v:
        return None
    lo = min(v, key=lambda e: e[1])
    hi = max(v, key=lambda e: e[1])
    neg = sum(1 for _t, p in v if p < 0)
    return "Preise fuer {} geladen: min {:.1f} ct ({}), max {:.1f} ct ({}), {} negative Viertelstunden".format(
        d.strftime("%d.%m."), lo[1] / 10, _iso(lo[0])[11:16], hi[1] / 10, _iso(hi[0])[11:16], neg)


def _url(bzn, today):
    return API_URL.format(bzn=bzn, start=today.isoformat(), end=(today + datetime.timedelta(days=1)).isoformat())


def _smard(bzn, today):
    """Preise von SMARD: (url, tage, lizenz). Je Woche (ab Montag) eine Datei, morgen
    kann schon in der naechsten liegen. Fehler werden geworfen."""
    f, reg = SMARD[bzn]
    base = SMARD_URL.format(f=f, r=reg)
    a, e = (int(_day_start(today + datetime.timedelta(days=k)).timestamp()) for k in (0, 2))
    wochen = sorted(int(t) for t in json.loads(_http_get(base + "index_quarterhour.json").decode("utf-8"))["timestamps"])
    wochen = [t for t in wochen if t // 1000 <= a][-1:] + [t for t in wochen if a < t // 1000 < e]
    url, werte = None, []
    for t in wochen:
        url = "{}{}_{}_quarterhour_{}.json".format(base, f, reg, t)
        werte += [(int(x[0]) // 1000, x[1]) for x in json.loads(_http_get(url).decode("utf-8"))["series"]]
    werte = [w for w in werte if a <= w[0] < e]
    days, lic, err = parse(json.dumps({"license_info": LICENSE_DEFAULT, "unix_seconds": [w[0] for w in werte],
                                       "price": [w[1] for w in werte]}))
    if err or not days:
        raise ValueError(err or "keine Preise")
    return url, days, lic


def fetch_once(now=None):
    """Ein Abruf (heute bis morgen), bei einem Fehler von SMARD. Gibt True zurueck, wenn etwas Neues da ist."""
    now = now or _now()
    today = now.date()
    tomorrow = today + datetime.timedelta(days=1)
    with _lock:
        bzn = CFG["bzn"]
        _rt["last_try"] = time.time()
    url, quelle, grund, wait = _url(bzn, today), SOURCE, None, 0
    days, lic = {}, None
    try:
        days, lic, err = parse(_http_get(url))
        if err:
            grund = "Energy-Charts: {}".format(err)
    except RateLimited as e:
        grund, wait = "Energy-Charts: {}".format(e), e.wait
    except Exception as e:
        code = getattr(e, "code", None) or 0
        grund = "Energy-Charts ist gerade gestört (HTTP {})".format(code) if code >= 500 else \
                "Energy-Charts nicht erreichbar ({})".format(e)
    zusatz = ""
    if grund and bzn in SMARD:
        quelle = "smard"
        try:
            url, days, lic = _smard(bzn, today)
            zusatz = ", SMARD hat noch nicht alle Preise"
        except Exception:
            days, zusatz = {}, ", SMARD auch nicht erreichbar"
    with _lock:
        if CFG["bzn"] != bzn:
            return False                   # Zone waehrend des Abrufs gewechselt
        new = []
        for d in (today, tomorrow):
            k = d.isoformat()
            got = days.get(k) or []
            if complete(d, got) and not complete(d, _cache["days"].get(k)):
                _cache["days"][k] = got
                new.append(d)
            elif complete(d, got):
                _cache["days"][k] = got
        need_today, need_tomorrow = wanted(now)
        offen = need_today or need_tomorrow
        wait = (wait or _pause(now)) if offen else 0
        _rt["next_try"] = time.monotonic() + wait if offen else 0.0
        if new or not grund:
            _cache.update({"bzn": bzn, "license": lic or LICENSE_DEFAULT, "source": quelle, "url": url,
                           "fetched_at": now.isoformat(timespec="seconds")})
            _prune(today)
            _save_cache()
        if grund and offen:
            _fail("{}{}{} - nächster Versuch in {} min".format(
                grund, zusatz, ", gespeicherte Preise gelten weiter" if _have(today) else "", wait // 60))
        else:
            if grund:
                _say("[preise] {} - Preise von SMARD geholt".format(grund))
            elif _rt["error"]:
                _say("[preise] Energy-Charts wieder erreichbar")
            _rt["error"], _rt["error_logged"] = None, False
        for d in new:
            _say("[preise] " + _summary(d))
    return bool(new)


def _fail(msg):
    _rt["error"] = msg
    if not _rt["error_logged"]:
        _say("[preise] " + msg)
        _rt["error_logged"] = True


def tick(now=None):
    """Ein Durchlauf: abrufen, wenn noetig und faellig. Aus = nichts."""
    now = now or _now()
    with _lock:
        if not CFG["enabled"]:
            return False
        if _cache["bzn"] not in (None, CFG["bzn"]):
            _cache.update({"bzn": None, "license": None, "fetched_at": None, "source": None, "url": None, "days": {}})
        _prune(now.date())
        need_today, need_tomorrow = wanted(now)
        due = time.monotonic() >= _rt["next_try"]
    if (need_today or need_tomorrow) and due:
        fetch_once(now)
        return True
    return False


# ---------------------------------------------------------------
# Geraetedaten (config_api) - nur lesen
# ---------------------------------------------------------------
def feed_config(body):
    """Antwort von config_api uebernehmen. kvs:false = nur CONFIG-Vorgaben,
    nicht der echte Stand -> nicht verwenden."""
    try:
        data = json.loads(body.decode("utf-8"))
        if data.get("kvs") is False:
            return
        # Nur Geraete, die der Watchdog ueberwacht: nur die werden geschaltet (ab 8.8.0).
        # Ist keins ueberwacht, zeigt die Vorschau trotzdem alle.
        wahl = [(i, d) for i, d in enumerate(data["devices"]) if d.get("watch") is not False]
        devs = [{"id": int(d.get("id", i)), "label": str(d.get("label") or "Gerät {}".format(i + 1)),
                 "minSoc": float(d["minSoc"]), "maxSoc": float(d["maxSoc"]), "maxInputPower": int(d["maxInputPower"])}
                for i, d in wahl or enumerate(data["devices"])]
    except (ValueError, TypeError, KeyError, AttributeError):
        return
    with _lock:
        _dev["list"], _dev["at"] = devs, time.monotonic()


def feed_status(body):
    """Antwort von status_api uebernehmen (ab 8.7.0): Ladestand je Geraet.
    Ein Hub, der offline ist, hat keinen Ladestand."""
    try:
        data = json.loads(body.decode("utf-8"))
        m = {}
        for i, h in enumerate(data["hubs"]):
            v = h.get("soc")
            m[int(h.get("id", i))] = float(v) if h.get("online") is not False and v is not None \
                and not isinstance(v, bool) else None
    except (ValueError, TypeError, KeyError, AttributeError):
        return
    with _lock:
        _soc["map"], _soc["at"] = m, time.monotonic()


def _socs(devices, now=None):
    """Ladestand in der Reihenfolge von devices; None, wenn keiner da oder zu alt.
    Nur unter _lock aufrufen."""
    now = time.monotonic() if now is None else now
    if not devices or _soc["at"] is None or now - _soc["at"] > SOC_OLD_S:
        return None
    return [_soc["map"].get(d.get("id", i)) for i, d in enumerate(devices)]


def soc_tick():
    """Ladestand selbst lesen (status_api?bg=read: kein zusaetzlicher Poll der
    Speicher), wenn Probelauf oder Seite ihn brauchen und er aelter als 2 min ist.
    Meist liest der Proxy ihn beim Dashboard oder Zeitplan mit (ab 8.7.0)."""
    now = time.monotonic()
    with _lock:
        if _get is None or not CFG["enabled"] or _dev["list"] is None:
            return False
        page = _dev["seen"] is not None and now - _dev["seen"] <= PAGE_S
        if not page and not CFG["plan"].get("aktiv"):
            return False
        if _soc["at"] is not None and now - _soc["at"] < SOC_ASK_S:
            return False
        if _soc["try_at"] is not None and now - _soc["try_at"] < DEV_RETRY_S:
            return False
        _soc["try_at"] = now
    try:
        feed_status(_get("status_api", "bg=read", CONFIG_TIMEOUT))
    except Exception:                      # der Proxy zaehlt den Fehler schon
        pass
    return True


def dev_tick():
    """Selbst fragen, wenn die Daten veraltet sind: bei offener Seite nach 5 min,
    im Probelauf (ab 8.6.1) sofort, wenn noch keine da sind, sonst nach 30 min.
    Meist liefern Dashboard und Zeitplan sie ohnehin mit."""
    now = time.monotonic()
    with _lock:
        if _get is None or not CFG["enabled"]:
            return False
        page = _dev["seen"] is not None and now - _dev["seen"] <= PAGE_S
        if not page and not CFG["plan"].get("aktiv"):
            return False
        if _dev["at"] is not None and now - _dev["at"] < (DEV_MAX_S if page else DEV_PROBE_S):
            return False
        if _dev["try_at"] is not None and now - _dev["try_at"] < DEV_RETRY_S:
            return False
        _dev["try_at"] = now
    try:
        feed_config(_get("config_api", "", CONFIG_TIMEOUT))
    except Exception:                      # der Proxy zaehlt den Fehler schon
        pass
    return True


def _loop():
    while True:
        try:
            dev_tick()
            soc_tick()
            tick()
            probe_tick()
        except Exception as e:             # nie den Thread verlieren
            _say("[preise] Fehler im Ablauf: {}".format(e))
        _wake.wait(30)
        _wake.clear()


def laden(data_dir, say=print):
    """Einstellungen schon vor dem Start des Zeitplans lesen (ab 8.8.0), damit er
    gleich weiss, ob der Preis schaltet."""
    global _data_dir, _say
    _data_dir, _say = data_dir, say
    _load()


def start(data_dir, say=print, get=None, zeitplan_jetzt=None, stand=None, wecken=None):
    global _data_dir, _say, _thread, _get, _zp, _stand, _wecken
    _get = get
    _zp = zeitplan_jetzt
    _stand, _wecken = stand, wecken
    _data_dir = data_dir
    _say = say
    _load()
    _probe_load()
    if _thread is None:
        _thread = threading.Thread(target=_loop, name="preise", daemon=True)
        _thread.start()
    if CFG["enabled"]:
        _say("[preise] Strompreis an: Zone {}".format(CFG["bzn"]))


# ---------------------------------------------------------------
# Vorschau je Tag: gespeicherte Werte (GET /prices) oder Formular (POST /prices/plan)
# ---------------------------------------------------------------
def _jetzt(now, plan, aufschlag_ct, mwst):
    """plan_now fuer jetzt mit dem gespeicherten Ladestand; None ohne Ladestand,
    Geraetedaten oder Preis fuer jetzt. Zweiter Wert: Zeitstempel heute + morgen."""
    days = [now.date() + datetime.timedelta(days=k) for k in (0, 1)]
    with _lock:
        devices = _dev["list"]
        socs = _socs(devices)
        lt = list(_cache["days"].get(days[0].isoformat()) or [])
        lm = list(_cache["days"].get(days[1].isoformat()) or []) if _have(days[1]) else []
    t = now.timestamp()
    idx = next((i for i, (ts, _p) in enumerate(lt) if ts <= t < ts + SLOT_S), None)
    if idx is None or socs is None:
        return None, idx, lt
    auf = None
    if _zp is not None:
        try:
            auf = (_zp() or {}).get("aufgang")
        except Exception:
            auf = None
    r = plan_now([round(p / 10.0, 3) for _ts, p in lt], [round(p / 10.0, 3) for _ts, p in lm], idx, plan,
                 aufschlag_ct, mwst, devices, socs, [ts for ts, _p in lt + lm], auf)
    return r, idx, lt


def _plans(plan, aufschlag_ct, mwst, now=None):
    """Vorschau je Tag. Heute (und morgen, wenn die Preise da sind) ab 8.7.0 ab jetzt
    mit dem echten Ladestand; ohne Ladestand wie bisher der ganze Tag (plan_day)."""
    now = now or _now()
    days = [now.date() + datetime.timedelta(days=k) for k in (0, 1)]
    with _lock:
        devices = _dev["list"]
        prices = [[p for _t, p in _ct_list(d)] for d in days]
    res = {d.isoformat(): plan_day(b, plan, aufschlag_ct, mwst, devices) for d, b in zip(days, prices)}
    r = _jetzt(now, plan, aufschlag_ct, mwst)[0]
    if r:
        res[days[0].isoformat()] = r["today"]
        if r["tomorrow"]:
            res[days[1].isoformat()] = r["tomorrow"]
    return res


def handle_plan(data):
    """POST /prices/plan: rechnet die Vorschau mit noch nicht gespeicherten Werten.
    Gibt (plans, fehler) zurueck. Speichert nichts."""
    if not isinstance(data, dict):
        return None, "Daten ungueltig"
    plan, err = validate_plan(data.get("plan"))
    if plan is None:
        return None, err
    cfg, err = validate_config({"enabled": False, "bzn": CFG["bzn"], "aufschlag_ct": data.get("aufschlag_ct"),
                                "mwst": data.get("mwst") or 0, "plan": plan})
    if cfg is None:
        return None, err
    return _plans(plan, cfg["aufschlag_ct"], cfg["mwst"]), None


# ---------------------------------------------------------------
# Probelauf (ab 8.6.0): was der Proxy jetzt tun wuerde. Mit "Schalten" (ab 8.8.0)
# setzt der Zeitplan genau diese Entscheidung um (steuerung()).
# ---------------------------------------------------------------
# act: c laden, d entladen, h warten, n normal (Nulleinspeisung, wie ohne Preis).
# Vorrang (ab 8.7.3): Preis ODER Zeitplan. Sind "Nach Preis steuern" und "Schalten" an, ruhen
# die Zeitplan-Fenster, nur Kalibrierung und Kaelte-Weckruf gehen vor.
ACT_DE = {"c": "wuerde laden", "d": "wuerde entladen", "h": "wuerde warten", "n": "normal"}
ACT_AN = {"c": "laden", "d": "entladen", "h": "warten", "n": "normal"}      # Schalten an
# Was eine Zeitplan-Betriebsart fuer den Akku heisst (Vergleich mit dem Preis)
ZP_ACT = {"charge": "c", "zero": "d", "fixed": "d", "locked": "h"}


def _r2(v):
    return None if v is None else round(v, 2)


def _seg(R, idx):
    """Entlade-Abschnitt um idx (ab 8.7.0 aus plan_now): n = entladene Viertelstunden
    darin, p = Endpreis der guenstigsten davon, bis = Ende (HH:MM), bisM = morgen,
    art = real (Ladestand jetzt), half (morgen vor dem ersten Laden), full (nach dem Laden)."""
    for a, z, _cnt, art in R["segs"]:
        if a <= idx < z:
            ds = [R["e"][k] for k in range(a, z) if R["cls"][k] == "d"]
            bis, m = R["uhr"](z)
            v = (R.get("vor") or {}).get(a)
            return {"n": len(ds), "p": _r2(min(ds)) if ds else None, "bis": bis, "bisM": m, "art": art,
                    "l": _r2(v[0]) if v else None, "c": _r2(v[1]) if v else None}
    return {"n": 0, "p": None, "bis": None, "bisM": False, "art": None, "l": None, "c": None}


def probe_decide(now=None):
    """Entscheidung fuer die laufende Viertelstunde. None = Probelauf aus
    (Strompreis aus oder "Nach Preis steuern" aus). Ab 8.7.0 mit dem echten
    Ladestand ab jetzt (plan_now), ueber Mitternacht, wenn die Preise fuer morgen da sind."""
    now = now or _now()
    with _lock:
        if not CFG["enabled"] or not CFG["plan"].get("aktiv"):
            return None
        plan, auf, mwst = dict(CFG["plan"]), CFG["aufschlag_ct"], CFG["mwst"]
        devices = _dev["list"]
    _probe["folge"] = None
    R, idx, lst = _jetzt(now, plan, auf, mwst)
    r = {"t": now.isoformat(timespec="seconds"), "slot": None, "act": "n", "why": None, "b": None, "e": None,
         "x": {}, "schalten": bool(plan.get("schalten"))}
    if idx is not None:
        r["slot"] = _iso(lst[idx][0])
        r["b"] = round(lst[idx][1] / 10.0, 3)
    # Ab 8.7.3 kennt der Preismodus nur laden, entladen, warten. Rueckfall (fehlende Daten)
    # ist warten: ohne Preis oder Ladestand ist keine wirtschaftliche Entscheidung moeglich.
    if auf is None:
        r["why"] = "noAuf"                 # Rueckfall: ohne Endpreis warten
    elif idx is None:
        r["why"] = "noPrice"               # Rueckfall: ohne Preis warten
    elif devices is None:
        r["why"] = "noDev"                 # ab 8.6.1: ohne Reserve/Ladegrenze nicht mit Ersatzwerten raten
    elif R is None:
        r["why"] = "noSoc"                 # ab 8.7.0: ohne Ladestand nicht raten
    else:
        T = R["today"]
        r["e"] = _r2(endpreis(r["b"], {"aufschlag_ct": auf, "mwst": mwst}))
        r["soc"] = _r2(T["soc"])
        # ab 9.0.0: "Laden bis" (bzw. Ladegrenze) erreicht - beendet ein festgehaltenes Ladefenster
        r["voll"] = T["eNeed"] <= plan["kap_kwh"] * VOLL_ANTEIL
        c = R["cls"][idx]
        # fuer "bis ca." (ab 8.8.0): Handlung je kommender Viertelstunde, '' = keine Preisregel = entladen
        _probe["folge"] = (lst[idx][0], [x or "d" for x in R["cls"][idx + 1:]])
        gL, gE = plan.get("lade_max_ct"), plan.get("entlade_min_ct")
        if c == "c":
            r["act"] = "c"
            if gL is not None:
                r["why"], r["x"] = "gL", {"g": gL}
            else:
                D = R["tomorrow"] if T.get("mAb") is not None else T     # ab 8.7.3: Block von morgen ab heute
                b0 = lst[T["mAb"] if D is not T else T["best"]][0]
                r["why"], r["x"] = "calc", {"f": _iso(b0), "t": _iso(b0 + D["nC"] * SLOT_S),
                                            "c": _r2(D["bestAvg"]), "m": _r2(D["maxLade"])}
        elif c == "d":
            r["act"] = "d"
            r["why"], r["x"] = ("gE", {"g": gE}) if gE is not None else ("top", _seg(R, idx))
        elif c == "h":
            r["act"] = "h"
            x = _seg(R, idx) if gE is None else {}
            if r["b"] < 0:
                r["why"] = "neg"
            elif not T["nReal"] and (gE is not None and r["e"] >= gE or x.get("art") == "real"):
                # bis zur Reserve leer. Ab 8.10.1 nicht extra sperren: das Geraet stoppt an
                # der Reserve ohnehin, Nulleinspeisung bleibt (kein Schaltvorgang ohne Nutzen)
                r["act"] = "d"
                r["why"], r["x"] = "leer", {"s": r["soc"], "r": _r2(T["res"])}
            elif gE is not None:
                r["why"], r["x"] = "holdG", {"g": gE}
            elif x.get("l") is not None and r["e"] < x["l"] - 1e-9:
                # ab 8.7.2: vor einem Laden lohnt Entladen erst ab Ladepreis / Wirkungsgrad + Verschleiss
                r["why"], r["x"] = "holdL", x
            elif x["n"] and r["e"] >= x["p"] - VORTEIL_CT - 1e-9:
                # ab 9.0.1: Aufheben braechte weniger als VORTEIL_CT - jetzt entladen (Nulleinspeisung)
                r["act"] = "d"
                r["why"], r["x"] = "knapp", dict(x, v=VORTEIL_CT)
            else:
                # holdT: gleich teure Viertelstunden gibt es mehr, als die Ladung reicht (die frueheren gewinnen)
                r["why"], r["x"] = (("holdT" if r["e"] >= x["p"] else "hold"), x) if x["n"] else ("hold0", {})
        else:
            r["act"], r["why"] = "d", "free"    # keine Preisregel: Nulleinspeisung wie gewohnt (= entladen)
    if r["why"] in RUECK:
        r["act"] = "h"
    zp = None
    if _zp is not None:
        try:
            zp = _zp()
        except Exception:                  # Zeitplan nicht lesbar: so tun, als gaebe es keinen
            zp = None
    r["zp"] = zp
    st = _schaltstand() if r["schalten"] else None
    if st:                                 # ab 8.8.0: an = wird geschaltet, pause = von Hand angehalten
        r["scharf"] = "pause" if st["pause"] else "an"
    _vorrang(r)
    return r


def _schaltstand():
    """Stand des Schaltens aus zeitplan.py; None ohne (aelteres) zeitplan.py."""
    if _stand is None:
        return None
    try:
        return _stand() or {"soll": True, "an": False, "mode": None, "pause": None, "raeum": False}
    except Exception:
        return None


def _vorrang(r):
    """Ab 8.7.3: Preis ODER Zeitplan. Mit "Nach Preis steuern" ruhen alle Zeitplan-Fenster,
    nur Kalibrierung und Kaelte-Weckruf (Schutz der Akkus) gehen vor.
    abw: Preis und laufendes Zeitplan-Fenster wollen Verschiedenes (zum Vergleich).
    Im Probelauf (ohne "scharf") schaltet der Zeitplan weiter, erst mit Schalten ruht er."""
    zp = r.get("zp") or {}
    if zp.get("special"):
        r["wirkt"] = "special"
    else:
        r["wirkt"] = "preis" if r["act"] != "n" else None
    # ab 8.10.1: mit Schalten gibt es keinen Zeitplan zum Vergleichen
    r["abw"] = bool(not r.get("scharf") and r["wirkt"] != "special" and zp.get("active") and zp.get("window")
                    and ZP_ACT.get(zp.get("mode")) != r["act"])


def _ct_de(v):
    return "-" if v is None else ("%.1f ct" % (0 if abs(v) < 0.05 else v)).replace(".", ",")


def _pct(v):
    return "-" if v is None else "%d" % math.floor(v + 0.5)


def _einst_wert(v):
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else str(v).replace(".", ",")
    return "an" if v is True else "aus" if v is False else "leer" if v is None else str(v)


def probe_text(r):
    """Eine Zeile fuers Log (Deutsch, ohne Umlaute wie die anderen Proxy-Meldungen)."""
    if r is not None and r.get("why") == "set":     # ab 9.0.4: Einstellung geaendert
        d = r.get("set") or {}
        return "geaendert: " + ", ".join("{} {} -> {}".format(l, _einst_wert(d[k][0]), _einst_wert(d[k][1]))
                                         for k, l in EINST_LBL if k in d)
    if r is None or r.get("act") is None:
        return "aus"
    x = dict(r.get("x") or {})
    if x.get("bisM"):
        x["bis"] = "morgen " + str(x.get("bis"))
    why = {
        "noAuf": "kein Aufschlag eingetragen, ohne Endpreis warten",
        "noPrice": "kein Preis fuer jetzt, deshalb warten",
        "noDev": "Geraetedaten (Reserve, Ladegrenze) fehlen noch, deshalb warten",
        "noSoc": "Ladestand der Geraete fehlt noch, deshalb warten",
        "leer": "Akku an der Reserve (Ladestand {} %, Reserve {} %), nichts zu entladen - Nulleinspeisung bleibt, gesperrt wird nicht".format(
            _pct(x.get("s")), _pct(x.get("r"))),
        "gL": "Endpreis {} <= Grenze {}".format(_ct_de(r["e"]), _ct_de(x.get("g"))),
        "calc": "billigster Zeitraum {}-{}, Schnitt {} < hoechster sinnvoller Ladepreis {}".format(
            str(x.get("f"))[11:16], str(x.get("t"))[11:16], _ct_de(x.get("c")), _ct_de(x.get("m"))),
        "gE": "Endpreis {} >= Grenze {}".format(_ct_de(r["e"]), _ct_de(x.get("g"))),
        "top": ("eine der {} teuersten Viertelstunden bis {}, fuer die die Akkuladung reicht ({})".format(
            x["n"], x.get("bis"), _ct_de(r["e"])) if x.get("n") else
                "eine der teuersten Viertelstunden ({})".format(_ct_de(r["e"]))),
        "neg": "Boersenpreis negativ ({}), nicht entladen".format(_ct_de(r["b"])),
        "holdG": "Endpreis {} unter Grenze {}, Akku wartet".format(_ct_de(r["e"]), _ct_de(x.get("g"))),
        "hold": ("{} reicht nicht: Akkuladung reicht bis {} nur fuer die {} teuersten Viertelstunden, "
                 "die guenstigste davon {}".format(_ct_de(r["e"]), x.get("bis"), x["n"], _ct_de(x.get("p")))
                 if x.get("n") else "Akku fuer teurere Viertelstunden aufgehoben ({})".format(_ct_de(r["e"]))),
        "hold0": "Akku fuer teurere Viertelstunden aufgehoben ({})".format(_ct_de(r["e"])),
        "knapp": ("{} - Aufheben lohnt nicht: die {} teuersten Viertelstunden bis {} kosten ab {}, "
                  "weniger als {} mehr".format(_ct_de(r["e"]), x.get("n"), x.get("bis"), _ct_de(x.get("p")), _ct_de(x.get("v")))),
        "holdL": ("{} lohnt vor dem Laden nicht: Nachladen kostet {} ({} / Wirkungsgrad + Verschleiss), "
                  "die Ladung bleibt fuer spaeter".format(_ct_de(r["e"]), _ct_de(x.get("l")), _ct_de(x.get("c")))),
        "holdT": "Akkuladung reicht bis {} nur fuer die {} teuersten Viertelstunden, es gibt mehr zu {}, "
                 "gewaehlt sind die frueheren".format(x.get("bis"), x.get("n"), _ct_de(r["e"])),
        "free": "keine Preisregel, Akku versorgt das Haus wie gewohnt (Nulleinspeisung)",
    }.get(r.get("why"), r.get("why") or "?")
    zp = r.get("zp") or {}
    zt = zp.get("text") or zp.get("mode") or "?"
    sch = r.get("scharf")
    if r.get("wirkt") == "special" and sch:
        z = "{} laeuft und geht auf diesem Geraet vor".format(
            "Kalibrierung" if zp.get("special") == "calib" else "Kaelte-Weckruf")
    elif sch:
        z = None                           # ab 8.10.1: mit Schalten kein Zeitplan im Text
    elif r.get("wirkt") == "special":
        z = "{} laeuft, hat Vorrang - Preisentscheidung wuerde nicht umgesetzt".format(
            "Kalibrierung" if zp.get("special") == "calib" else "Kaelte-Weckruf")
    elif zp.get("active") and zp.get("window"):
        z = "Fenster {} laeuft und schaltet, der Preis noch nicht{}".format(zt, ", Preis haette anders entschieden" if r.get("abw") else "")
    elif zp.get("active"):
        z = "an, kein Fenster, es gilt: {} (der Preis schaltet noch nicht)".format(zt)
    elif r["act"] != "n":
        z = "aus - mit Schalten wuerde die Preisentscheidung umgesetzt"
    else:
        z = "aus"
    # ab 8.11.1: an der Reserve vorne "Nulleinspeisung" statt "entladen" (es gibt nichts zu entladen)
    act = "Nulleinspeisung" if r.get("why") == "leer" else (ACT_AN if sch == "an" else ACT_DE).get(r["act"], r["act"])
    s = "{}: {} - {}".format((r.get("slot") or r["t"])[11:16], act, why)
    if z is not None:
        s += " | Zeitplan: " + z
    if sch:
        s += " | Schalten an" + (", pausiert (von Hand geaendert)" if sch == "pause" else "")
    return s


def _probe_key(r):
    if r is None:
        return None
    zp = r.get("zp") or {}
    # Ab 8.7.3 nur bei anderer Handlung ins Log, nicht schon bei anderem Grund
    # (der aktuelle Grund steht weiter auf der Seite). Beim Rueckfall zaehlt der Grund
    # (kein Aufschlag, kein Preis, kein Ladestand ... ist jeweils eine eigene Meldung).
    if r.get("scharf"):                    # ab 8.10.1: Zeitplan-Fenster spielen mit Schalten keine Rolle
        zp = {"special": zp.get("special")}
    return (r["act"], r["why"] if r["why"] in RUECK else None, r["wirkt"], r["abw"], r["schalten"], r.get("scharf"),
            zp.get("active"), zp.get("window"), zp.get("mode"), zp.get("special"))


RUECK = ("noAuf", "noPrice", "noDev", "noSoc")    # ab 8.7.3: Rueckfall = warten
PROBE_SOFORT = tuple(w for w in RUECK if w != "noSoc") + ("leer", "neg")
# noSoc fehlt ab 8.8.0: Kommt der Ladestand mitten in der Viertelstunde nicht an, gilt die
# Entscheidung bis zur naechsten. Sonst braeche eine verlorene Antwort das Laden ab.


def _probe_sig():
    """Was eine neue Entscheidung innerhalb der Viertelstunde rechtfertigt:
    Einstellungen, Preise, Geraetedaten (nicht der Ladestand)."""
    with _lock:
        return json.dumps([CFG.get("plan"), CFG.get("aufschlag_ct"), CFG.get("mwst"), CFG.get("bzn"),
                           _cache.get("fetched_at"), _dev.get("list")], sort_keys=True, default=str)


VORTEIL_CT = 1.0      # ab 9.0.1: fuer spaeter aufheben erst, wenn es mindestens so viel mehr bringt (Endpreis)
VOLL_ANTEIL = 0.005   # ab 9.0.0: fehlen weniger als 0,5 % der Kapazitaet, ist der Akku am Ziel


def _fenster_sig():
    """Einstellungen, die ein festgehaltenes Ladefenster beenden (nicht Preisabruf, nicht Geraetedaten)."""
    with _lock:
        return json.dumps([CFG.get("enabled"), CFG.get("plan"), CFG.get("aufschlag_ct"), CFG.get("mwst"),
                           CFG.get("bzn")], sort_keys=True, default=str)


def probe_fenster(r, sig, now):
    """Ab 9.0.0: Ein begonnenes Ladefenster laeuft bis zu seinem geplanten Ende.
    Ohne das rechnete die Vorschau alle 30 s mit dem steigenden Ladestand neu: Die
    fehlende Menge schrumpft, das Fenster wird kuerzer, und bei fast gleichen
    Nachtpreisen ist dann oft ein spaeteres Fenster billiger - das Laden stoppte
    und begann mehrmals (Tester 24.12.: 4 Starts in 4 Stunden).
    Beendet wird das Fenster an seinem Ende, wenn der Akku am Ziel ist, wenn sich
    Einstellungen aendern oder wenn Preis bzw. Aufschlag fehlen. Fehlen nur kurz
    Ladestand oder Geraetedaten, laeuft es weiter."""
    F = _probe.get("fenster")
    if F is not None:
        try:
            ende = datetime.datetime.fromisoformat(F["x"]["t"])
        except (TypeError, ValueError, KeyError):
            ende = None
        if (ende is None or now >= ende or F.get("sig") != sig or r is None
                or r.get("voll") or r.get("why") in ("noAuf", "noPrice")):
            F = None
    if F is None and r is not None and r["act"] == "c" and r.get("why") == "calc" and r.get("x", {}).get("t"):
        F = {"sig": sig, "x": dict(r["x"])}
    _probe["fenster"] = F
    if F is not None and (r["act"] != "c" or r.get("why") != "calc" or r.get("x") != F["x"]):
        fest = r["act"] != "c"             # die Rechnung von jetzt wuerde nicht (mehr) laden
        r = dict(r, act="c", why="calc", x=dict(F["x"]))
        if fest:
            r["fest"] = True
        _vorrang(r)
    return r


def probe_hold(r, sig):
    """Ab 8.7.2: Die Entscheidung gilt fuer die ganze Viertelstunde. Schwankt nur
    der Ladestand um ein Prozent, kippte eine knappe Rechnung sonst innerhalb von
    Minuten hin und her (z. B. 22:51 entladen, 22:52 warten, 22:52 entladen).
    Sofort neu entschieden wird bei neuer Viertelstunde, geaenderten Einstellungen,
    Preisen oder Geraetedaten, bei fehlendem Preis oder Aufschlag, leerem Akku (Reserve),
    negativem Preis und wenn ein Laden das Ziel erreicht hat."""
    h = _probe.get("hold")
    if r is None or r.get("slot") is None:
        _probe["hold"] = None
        return r
    # ab 9.0.0: nur wirklich am Ziel (Ladestand), nicht schon bei jedem Wechsel weg vom Laden
    voll = h is not None and h["act"] == "c" and r["act"] != "c" and bool(r.get("voll"))
    if (h is not None and h["slot"] == r["slot"] and h["sig"] == sig and h["act"] != r["act"]
            and r.get("why") not in PROBE_SOFORT and not voll):
        r = dict(r, act=h["act"], why=h["why"], x=h["x"], held=True)
        _vorrang(r)                        # Vorrang wie in probe_decide, mit der gehaltenen Entscheidung
        return r
    _probe["hold"] = {"slot": r["slot"], "sig": sig, "act": r["act"], "why": r.get("why"), "x": r.get("x")}
    return r


def probe_tick(now=None):
    """Entscheidung neu ermitteln; bei einem Wechsel ins Log und in die Datei.
    Gibt True zurueck, wenn sich etwas geaendert hat."""
    with _plock:                           # auch der Zeitplan ruft das auf (steuerung)
        return _probe_tick(now or _now())


def steuerung(now=None):
    """Betriebsart fuer zeitplan.py (ab 8.8.0). None = der Preis schaltet nicht, der
    Zeitplan gilt wie immer. {"mode": None} = noch keine Entscheidung (Daten fehlen
    kurz nach dem Start), alles bleibt, wie es ist. Sonst dieselbe Entscheidung,
    die die Seite zeigt: laden, Nulleinspeisung (entladen) oder gesperrt (warten)."""
    now = now or _now()
    with _lock:
        plan = dict(CFG["plan"])
        if not (CFG["enabled"] and plan.get("aktiv") and plan.get("schalten")):
            _start.update({"q": None, "ok": False})
            return None
    probe_tick(now)
    with _lock:
        r = _probe["cur"]
    if r is None:
        return {"mode": None}
    if not _start["ok"]:
        q = int(now.timestamp() // SLOT_S)
        if _start["q"] is None:
            _start["q"] = q
        # Fehlt nach dem Start noch etwas, bis zur naechsten Viertelstunde nichts umschalten
        if r.get("why") in RUECK and q == _start["q"]:
            return {"mode": None}
        _start["ok"] = True
    if r["act"] == "c":
        z = int(plan["ziel_soc"])
        return {"mode": ("charge", 0 if z >= 100 else z, int(plan.get("lade_w") or 0)), "bis": r.get("bis")}
    # rueck: Warten nur, weil Daten fehlen - beendet keine Pause nach einem Eingriff von Hand
    return {"mode": ("zero", 0) if r["act"] in ("d", "n") else ("locked", 0), "bis": r.get("bis"),
            "rueck": r.get("why") in RUECK}


def _bis(act, folge):
    """Voraussichtlich naechster Wechsel der Handlung (ISO); None ohne Wechsel in den bekannten Preisen."""
    if not folge:
        return None
    k = next((i for i, a in enumerate(folge[1]) if a != act), None)
    return None if k is None else _iso(folge[0] + (k + 1) * SLOT_S)


# ab 9.0.4: Einstellungen, deren Aenderung beim Speichern ins Log kommt (Reihenfolge = im Text)
EINST_LBL = [("enabled", "Strompreis"), ("bzn", "Zone"), ("aufschlag_ct", "Aufschlag"), ("mwst", "MwSt"),
             ("aktiv", "Nach Preis steuern"), ("kap_kwh", "Kapazitaet"), ("netz_laden", "Aus dem Netz laden"),
             ("ziel_soc", "Laden bis"), ("lade_w", "Ladeleistung"), ("lade_max_ct", "Laden bei hoechstens"),
             ("wirkungsgrad", "Wirkungsgrad"), ("verschleiss_ct", "Verschleiss"), ("sparen", "Akku aufheben"),
             ("entlade_min_ct", "Entladen ab"), ("entlade_w", "Entladeleistung"), ("schalten", "Schalten")]
# ab 9.1.1: Einheiten fuer die Zeile "Einstellungen" der Diagnose
EINST_EINHEIT = {"kap_kwh": "kWh", "ziel_soc": "%", "lade_w": "W", "lade_max_ct": "ct", "wirkungsgrad": "%",
                 "verschleiss_ct": "ct/kWh", "entlade_min_ct": "ct", "entlade_w": "W"}
EINST_LEER = {"lade_w": "leer (Summe der Geraete)", "lade_max_ct": "leer (Rechnung)",
              "wirkungsgrad": "leer ({} %)".format(ETA_DEFAULT), "entlade_min_ct": "leer (Rechnung)"}


def einst_zeile(plan):
    """ab 9.1.1: Einstellungen der Rechnung als eine Zeile fuer die Diagnose (ohne "Nach Preis
    steuern" und "Schalten", die stehen in der Zeile davor)."""
    teile = []
    for k, l in EINST_LBL:
        if k not in PLAN_DEFAULT or k in ("aktiv", "schalten"):
            continue
        v = plan.get(k)
        if v is None:
            w = EINST_LEER.get(k, "leer")
        else:
            w = _einst_wert(v) + (" " + EINST_EINHEIT[k] if k in EINST_EINHEIT else "")
        teile.append("{} {}".format(l, w))
    return ", ".join(teile)


def _einst_diff(alt, neu):
    """Geaenderte Einstellungen als {Schluessel: [alt, neu]} (ab 9.0.4)."""
    a = dict(alt, **(alt.get("plan") or {}))
    n = dict(neu, **(neu.get("plan") or {}))
    return {k: [a.get(k), n.get(k)] for k, _l in EINST_LBL if a.get(k) != n.get(k)}


def _probe_set(diff, now):
    """ab 9.0.4: Beim Speichern geaenderte Einstellungen als eigener Eintrag ins Log, damit sich
    aeltere Eintraege nachrechnen lassen (der Export nennt nur den Stand von jetzt)."""
    e = {"t": now.isoformat(timespec="seconds"), "act": None, "why": "set", "set": diff}
    with _plock:
        with _lock:
            _probe["log"] = (_probe["log"] + [e])[-PROBE_MAX:]
            snap = list(_probe["log"])
        try:
            _write_json(PROBE_FILE, {"version": 1, "log": snap, "fenster": _probe.get("fenster")})
        except OSError as ex:
            _say("[preise] Probelauf nicht speicherbar ({})".format(ex))
    _say("[preise] Einstellung " + probe_text(e))


def _probe_tick(now):
    r = probe_hold(probe_fenster(probe_decide(now), _fenster_sig(), now), _probe_sig())
    if r is not None:
        F = _probe.get("fenster")
        r["bis"] = F["x"]["t"] if F is not None and r["act"] == "c" else _bis(r["act"], _probe.get("folge"))
    key = _probe_key(r)
    with _lock:
        _probe["cur"] = r
        if key == _probe["key"]:
            return False
        _probe["key"] = key
        e = r if r is not None else {"t": now.isoformat(timespec="seconds"), "act": None, "why": "off"}
        grenze = (now - datetime.timedelta(days=PROBE_DAYS)).isoformat(timespec="seconds")
        log = [x for x in _probe["log"] if str(x.get("t", "")) >= grenze] + [e]
        _probe["log"] = log[-PROBE_MAX:]
        snap = list(_probe["log"])
    _say("[preise] {} {}".format("Schalten" if r and r.get("scharf") else "Probelauf", probe_text(r)))
    try:
        _write_json(PROBE_FILE, {"version": 1, "log": snap, "fenster": _probe.get("fenster")})
    except OSError as ex:
        _say("[preise] Probelauf nicht speicherbar ({})".format(ex))
    return True


def _probe_load():
    raw = _read_json(PROBE_FILE)
    if isinstance(raw, dict) and isinstance(raw.get("log"), list):
        _probe["log"] = [x for x in raw["log"] if isinstance(x, dict) and isinstance(x.get("t"), str)][-PROBE_MAX:]
        F = raw.get("fenster")             # ab 9.0.0: ein laufendes Ladefenster ueberlebt einen Neustart
        if isinstance(F, dict) and isinstance(F.get("x"), dict) and isinstance(F.get("sig"), str):
            _probe["fenster"] = F


def probe_state(now=None):
    """Fuer GET /prices: aktuelle Entscheidung und die Wechsel der letzten PROBE_SHOW_H Stunden."""
    now = now or _now()
    grenze = (now - datetime.timedelta(hours=PROBE_SHOW_H)).isoformat(timespec="seconds")
    with _lock:
        an = CFG["enabled"] and CFG["plan"].get("aktiv") and CFG["plan"].get("schalten")
    stand = _schaltstand() if an else None     # ausserhalb des Locks (Lock des Zeitplans)
    with _lock:
        return {"cur": _probe["cur"], "log": [x for x in _probe["log"] if x["t"] >= grenze][-100:],
                "zeitplan": _zp is not None, "stand": stand}


def probe_export(now=None):
    """GET /prices/probelauf (ab 8.7.5): alle gespeicherten Wechsel als Datei, je Eintrag eine
    Zeile mit lesbarem "text", dazu Einstellungen. Keine Adressen, keine Schluessel."""
    now = now or _now()
    with _lock:
        log = list(_probe["log"])
        kopf = {"version": 1, "proxy": VERSION, "export": now.isoformat(timespec="seconds"), "tage": PROBE_DAYS,
                "bzn": CFG["bzn"], "aufschlag_ct": CFG["aufschlag_ct"], "mwst": CFG["mwst"], "plan": dict(CFG["plan"])}
    zeilen = []
    for r in log:
        try:
            text = probe_text(r)
        except Exception:                  # Eintrag einer aelteren Version: Rohdaten genuegen
            text = None
        zeilen.append(json.dumps(dict(r, text=text), ensure_ascii=False))
    s = json.dumps(kopf, ensure_ascii=False)[:-1] + ', "log": [' + ("\n" + ",\n".join(zeilen) + "\n" if zeilen else "") + "]}\n"
    return "zendure_preise_probelauf_{}.json".format(now.date().isoformat()), s.encode("utf-8")


def describe():
    """Zeilen fuer die Diagnose des Proxys (ohne Adressen und Namen)."""
    with _lock:
        cfg = dict(CFG)
        plan = dict(CFG["plan"])
        cur = _probe["cur"]
        n = len([x for x in _probe["log"] if x.get("why") != "set"
                 and x["t"] >= (_now() - datetime.timedelta(hours=24)).isoformat(timespec="seconds")])
    if not cfg["enabled"]:
        return ["Strompreis: aus"]
    z = ["Strompreis: an, Zone {}, Aufschlag {}, MwSt {} %".format(
        cfg["bzn"], "-" if cfg["aufschlag_ct"] is None else "%s ct" % cfg["aufschlag_ct"], cfg["mwst"]),
         "Nach Preis steuern: {}, Schalten: {}".format(
             "an" if plan.get("aktiv") else "aus", "an" if plan.get("schalten") else "aus"),
         # ab 9.1.1: alle Einstellungen der Rechnung, damit sie sich nachvollziehen laesst
         "Einstellungen: " + einst_zeile(plan)]
    st = _schaltstand() if plan.get("aktiv") and plan.get("schalten") else None
    if st and st["pause"]:
        z.append("Preisplan pausiert seit {} (von Hand geaendert: {}), bis ca. {}".format(
                st["pause"]["t"], st["pause"]["art"], st.get("bis") or "zum naechsten Wechsel"))
    elif st:
        z.append("Der Preis schaltet, Betriebsart: {}".format(st["mode"] or "noch keine Entscheidung"))
    if plan.get("aktiv"):
        z.append(("Jetzt: " if st else "Probelauf jetzt: ") + probe_text(cur))
        z.append("Wechsel in den letzten 24 h: {}".format(n))
    return z


# ---------------------------------------------------------------
# GET /prices
# ---------------------------------------------------------------
def _ct_list(d):
    return [[_iso(ts), round(p / 10.0, 3)] for ts, p in (_cache["days"].get(d.isoformat()) or [])]


def _stats(d):
    v = _cache["days"].get(d.isoformat()) or []
    if not v:
        return None
    lo = min(v, key=lambda e: e[1])
    hi = max(v, key=lambda e: e[1])
    return {"min": round(lo[1] / 10, 3), "minAt": _iso(lo[0]), "max": round(hi[1] / 10, 3), "maxAt": _iso(hi[0]),
            "avg": round(sum(p for _t, p in v) / len(v) / 10, 3), "negative": sum(1 for _t, p in v if p < 0)}


def state(now=None):
    now = now or _now()
    today = now.date()
    tomorrow = today + datetime.timedelta(days=1)
    with _lock:
        _dev["seen"] = time.monotonic()
        if CFG["enabled"] and _dev["list"] is None:
            _wake.set()                    # erste Anzeige: gleich holen
        cur = None
        t = now.timestamp()
        for ts, p in _cache["days"].get(today.isoformat()) or []:
            if ts <= t < ts + SLOT_S:
                b = round(p / 10.0, 3)
                cur = {"from": _iso(ts), "to": _iso(ts + SLOT_S), "boerse": b, "endpreis": endpreis(b)}
                break
        nt = _rt["next_try"]
        wait = max(0, int(nt - time.monotonic())) if nt else 0
        res = {
            "version": VERSION,
            "enabled": CFG["enabled"], "bzn": CFG["bzn"], "zones": ZONES,
            "aufschlag_ct": CFG["aufschlag_ct"], "mwst": CFG["mwst"], "plan": dict(CFG["plan"]),
            "devices": _dev["list"],
            "source": _cache.get("source") or SOURCE, "url": _cache.get("url") or _url(CFG["bzn"], today), "license": _cache["license"] or LICENSE_DEFAULT, "unit": "ct/kWh",
            "now": now.isoformat(timespec="minutes"), "current": cur,
            "today": {"date": today.isoformat(), "prices": _ct_list(today), "stats": _stats(today),
                      "complete": _have(today)},
            "tomorrow": {"date": tomorrow.isoformat(), "prices": _ct_list(tomorrow), "stats": _stats(tomorrow),
                         "complete": _have(tomorrow)},
            "fetched_at": _cache["fetched_at"],
            "next_try_s": wait if CFG["enabled"] and (wait or not _have(today)) else None,
            "try_from": "13:30",
            "error": _rt["error"],
        }
    res["plans"] = _plans(res["plan"], res["aufschlag_ct"], res["mwst"], now)
    res["probe"] = probe_state(now)
    return res


# ---------------------------------------------------------------
# GET /preise - die Seite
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
<title>Zendure Grid · Strompreis</title>
<style>
  :root{ --amber:#F2A93B; --teal:#4FD1C5; --teal-deep:#1FA394; --alert:#E2574C;
    --radius-lg:1.25rem; --radius-md:.875rem; --radius-sm:.625rem; --tap:2.75rem; }
  html[data-theme="dark"]{ color-scheme:dark; --bg:#0B1220;
    --bg-glow:radial-gradient(circle at 15% -10%, rgba(79,209,197,0.14), transparent 42%),radial-gradient(circle at 92% 6%, rgba(242,169,59,0.11), transparent 38%);
    --surface:#141E33; --surface-2:#1B2740; --border:rgba(255,255,255,0.08); --text:#EAF0F6; --text-muted:#8B9BB4;
    --shadow:0 10px 30px rgba(0,0,0,0.35), 0 2px 8px rgba(0,0,0,0.25);
    --amber-text:#F2A93B; --teal-text:#4FD1C5; --alert-text:#F0776B; --blue-text:#8CC8FF;
    --p-lo:#4FD1C5; --p-mid:#F2A93B; --p-hi:#F0776B; --p-neg:#6CB6FF; --grid:rgba(255,255,255,0.06); }
  html[data-theme="light"]{ color-scheme:light; --bg:#EEF3F1;
    --bg-glow:radial-gradient(circle at 12% -10%, rgba(79,209,197,0.20), transparent 42%),radial-gradient(circle at 92% 4%, rgba(242,169,59,0.18), transparent 38%);
    --surface:#FFFFFF; --surface-2:#F3F7F6; --border:rgba(15,23,32,0.08); --text:#10192B; --text-muted:#536379;
    --shadow:0 10px 24px rgba(20,30,45,0.10), 0 2px 6px rgba(20,30,45,0.06);
    --amber-text:#8A5608; --teal-text:#1B6F68; --alert-text:#CF2E22; --blue-text:#24589E;
    --p-lo:#1FA394; --p-mid:#D08A1F; --p-hi:#D2463B; --p-neg:#2F6FC4; --grid:rgba(15,23,32,0.06); }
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
  .section-title{ font-size:.8rem; color:var(--text-muted); letter-spacing:.08em; text-transform:uppercase; margin:1.75rem .25rem .75rem; }
  .card{ background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow); padding:1rem 1.125rem; }
  .row{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; }
  .lbl{ font-size:.95rem; font-weight:600; }
  .hint{ display:block; font-size:.78rem; color:var(--text-muted); margin-top:.2rem; line-height:1.4; }
  .banner{ margin-top:.875rem; padding:.75rem 1rem; border-radius:var(--radius-md); font-size:.84rem; line-height:1.45; background:var(--surface-2); border:1px solid var(--border); }
  .banner.warn{ color:var(--alert-text); }
  [hidden]{ display:none !important; }
  /* Jetzt */
  .now{ display:grid; grid-template-columns:1fr 1fr; gap:.75rem; }
  .now .k{ font-size:.78rem; color:var(--text-muted); }
  .now .v{ font-size:2rem; font-weight:600; line-height:1.15; margin-top:.15rem; }
  .now .v small{ font-size:.9rem; font-weight:400; color:var(--text-muted); margin-left:.25rem; }
  .now .v.muted{ font-size:1rem; font-weight:400; color:var(--text-muted); }
  .valid{ font-size:.8rem; color:var(--text-muted); margin-top:.625rem; }
  /* Umschalter */
  .seg{ display:inline-grid; grid-auto-flow:column; gap:.25rem; padding:.25rem; border-radius:var(--radius-md); background:var(--surface-2); border:1px solid var(--border); }
  .seg button{ appearance:none; border:0; background:transparent; color:var(--text-muted); font:inherit; font-size:.82rem; font-weight:600; min-height:2.1rem; padding:0 .8rem; border-radius:var(--radius-sm); cursor:pointer; }
  /* ab 9.0.4: Flaeche teal-text, Schrift surface (WCAG AA hell/dunkel, wie Berichtsstatistik 9.0.3) */
  .seg button[aria-pressed="true"]{ background:var(--teal-text); color:var(--surface); }
  .seg button:disabled{ opacity:.45; cursor:not-allowed; }
  /* Preisleiste */
  .day-head{ display:flex; align-items:baseline; justify-content:space-between; gap:.5rem; }
  .day-head .d{ font-weight:600; }
  .chart{ position:relative; margin-top:.75rem; height:9rem; display:flex; align-items:stretch; gap:1px; }
  /* Preislinien liegen ueber den Balken, die Zahlen rechts daneben (ab 8.3.0) */
  .chart, .strip, .axis{ margin-right:1.9rem; }
  .chart .gl{ position:absolute; left:0; right:0; z-index:1; height:1px; pointer-events:none; }
  .chart .gl::before{ content:""; position:absolute; inset:0; background:var(--text); opacity:.22; }
  .chart .gl.z::before{ opacity:.6; }
  .chart .gl span{ position:absolute; left:calc(100% + .35rem); top:-.5rem; line-height:1rem; font-size:.66rem; color:var(--text-muted); }
  .bar{ flex:1 1 0; position:relative; cursor:pointer; min-width:0; }
  .bar i{ position:absolute; left:0; right:0; border-radius:1px; }
  .bar.sel i{ outline:2px solid var(--text); outline-offset:0; }
  .bar.past i{ opacity:.45; }
  .nowline{ position:absolute; top:-.25rem; bottom:-.25rem; width:2px; background:var(--alert); border-radius:1px; pointer-events:none; }
  .axis{ display:flex; justify-content:space-between; font-size:.72rem; color:var(--text-muted); margin-top:.35rem; }
  .pick{ font-size:.84rem; margin-top:.625rem; min-height:1.3em; }
  .stats{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:.5rem; margin-top:.875rem; }
  .stats > div{ background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); padding:.5rem .6rem; min-width:0; }
  .stats .k{ font-size:.7rem; color:var(--text-muted); }
  .stats .v{ font-size:.95rem; font-weight:600; margin-top:.1rem; white-space:nowrap; }
  .stats .t{ font-size:.7rem; color:var(--text-muted); }
  .empty{ color:var(--text-muted); font-size:.88rem; padding:.5rem 0; }
  .legend{ display:flex; flex-wrap:wrap; gap:.875rem; font-size:.75rem; color:var(--text-muted); margin-top:.875rem; }
  .legend span{ display:inline-flex; align-items:center; gap:.35rem; }
  .legend i{ display:inline-block; width:.9rem; height:.6rem; border-radius:2px; }
  /* Einstellungen */
  .sw-btn{ position:relative; width:3.25rem; height:1.875rem; flex-shrink:0; padding:0; cursor:pointer; border-radius:999px; border:1px solid var(--border); background:var(--surface-2); }
  .sw-btn::after{ content:""; position:absolute; top:.1875rem; left:.1875rem; width:1.375rem; height:1.375rem; border-radius:50%; background:var(--text-muted); transition:transform .2s ease; }
  .sw-btn[aria-checked="true"]{ background:var(--teal-deep); border-color:transparent; }
  .sw-btn[aria-checked="true"]::after{ transform:translateX(1.375rem); background:#fff; }
  .field{ margin-top:1rem; }
  .field label{ display:inline-block; font-size:.82rem; color:var(--text-muted); margin-bottom:.35rem; }
  .field .in{ display:flex; align-items:center; gap:.5rem; }
  select, input[type="number"]{ display:block; width:100%; min-width:0; min-height:var(--tap); padding:0 .625rem; font:inherit; font-size:1rem; color:var(--text);
    background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); }
  .field .unit{ color:var(--text-muted); font-size:.9rem; white-space:nowrap; }
  .two{ display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:.75rem; align-items:end; }
  .formula{ font-size:.78rem; color:var(--text-muted); margin-top:.5rem; line-height:1.4; }
  .actions{ display:flex; gap:.75rem; margin-top:1.25rem; align-items:center; }
  .btn{ appearance:none; border:0; min-height:var(--tap); padding:0 1.25rem; border-radius:var(--radius-md); font:inherit; font-weight:600; cursor:pointer;
    background:var(--teal-text); color:var(--surface); }
  .btn:disabled{ opacity:.5; cursor:default; }
  .btn.sec{ background:var(--surface); color:var(--teal-text); border:1px solid var(--border); box-shadow:var(--shadow); }
  /* Probelauf (ab 8.6.0) */
  .pb-act{ display:flex; align-items:center; gap:.55rem; font-size:1.15rem; font-weight:600; }
  .pb-act i{ flex-shrink:0; display:inline-block; width:.85rem; height:.85rem; border-radius:2px; }
  .pb-act i.n{ background:transparent; border:1px solid var(--text-muted); }
  .pb-slot{ font-size:.8rem; font-weight:400; color:var(--text-muted); margin-left:auto; }
  .pb-abw{ color:var(--amber-text); }
  #pbLog{ font-size:.8rem; line-height:1.45; } #pbLog div{ margin-top:.4rem; } #pbLog .num{ color:var(--text-muted); margin-right:.4rem; }
  .dg-row{ margin-top:.875rem; } #dgBox{ margin-top:.75rem; } #dgBox .hint{ margin-top:0; } #dgBox .actions{ margin-top:.75rem; }
  #dgText{ margin-top:.75rem; padding:.75rem .875rem; border-radius:var(--radius-sm); background:var(--surface-2); border:1px solid var(--border);
    font-size:.82rem; line-height:1.5; white-space:pre-wrap; overflow-wrap:anywhere; user-select:text; -webkit-user-select:text; }
  .msg{ font-size:.84rem; }
  .msg.err{ color:var(--alert-text); } .msg.ok{ color:var(--teal-text); }
  .strip{ position:relative; display:flex; gap:1px; height:.55rem; margin-top:.3rem; }
  .strip b{ flex:1 1 0; border-radius:1px; background:transparent; }
  .strip b.c{ background:var(--p-lo); } .strip b.d{ background:var(--p-mid); } .strip b.h{ background:var(--text-muted); opacity:.45; }
  .plan{ margin-top:.875rem; padding-top:.75rem; border-top:1px solid var(--border); font-size:.84rem; line-height:1.5; }
  .plan .pl{ display:flex; gap:.5rem; align-items:baseline; }
  .plan .pl i{ flex-shrink:0; display:inline-block; width:.7rem; height:.7rem; border-radius:2px; transform:translateY(.05rem); }
  .plan .verdict{ margin-top:.5rem; padding:.5rem .7rem; border-radius:var(--radius-sm); background:var(--surface-2); border:1px solid var(--border); font-size:.8rem; }
  .plan .verdict.ok{ color:var(--teal-text); } .plan .verdict.no{ color:var(--amber-text); }
  .sub-h{ font-size:.78rem; color:var(--text-muted); letter-spacing:.06em; text-transform:uppercase; margin:1.4rem 0 .2rem; padding-top:1rem; border-top:1px solid var(--border); }
  .sw-row{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; margin-top:1rem; }
  .preview-tag{ display:inline-block; font-size:.68rem; font-weight:600; letter-spacing:.04em; text-transform:none; padding:.1rem .45rem; border-radius:999px; background:var(--surface-2); border:1px solid var(--border); color:var(--amber-text); margin-left:.4rem; vertical-align:middle; }
  .preview-tag.an{ color:var(--teal-text); }
  #pauseBox b, #pauseBox .hint{ display:block; } #pauseBox .btn{ margin-top:.75rem; }
  .dis{ opacity:.45; pointer-events:none; }
  /* Hilfe je Einstellung: Maus, Tastatur oder Antippen. Auch bei ausgegrauten Feldern lesbar */
  .q{ position:relative; appearance:none; display:inline-flex; align-items:center; justify-content:center; width:1.15rem; height:1.15rem; margin-left:.4rem; padding:0; border-radius:50%;
    border:1px solid var(--text-muted); background:transparent; color:var(--text-muted); font:inherit; font-size:.72rem; font-weight:600; line-height:1; vertical-align:middle; cursor:help; flex-shrink:0; pointer-events:auto; }
  .lb{ display:flex; align-items:center; margin-bottom:.35rem; } .field .lb label{ margin-bottom:0; }
  .q::after{ content:""; position:absolute; inset:-.55rem; }
  .q:hover, .q[aria-describedby]{ color:var(--teal-text); border-color:var(--teal-text); }
  .hilfe{ margin-top:1rem; font-size:.84rem; line-height:1.5; pointer-events:auto; }
  .hilfe summary{ cursor:pointer; color:var(--teal-text); padding:.5rem 0; }
  .hilfe ol{ margin:.25rem 0 0; padding-left:1.25rem; } .hilfe li{ margin-top:.4rem; } .hilfe p{ margin:.6rem 0 0; color:var(--text-muted); }
  .card.hilfe{ padding-top:.35rem; padding-bottom:.35rem; margin-top:.875rem; } .card.hilfe[open]{ padding-bottom:1rem; }
  /* Einstellungen zum Wegklappen, Laden und Entladen als eigene Karten (ab 8.3.0) */
  .fold{ margin-top:1.75rem; }
  .fold > summary{ display:flex; align-items:center; justify-content:space-between; gap:.75rem; min-height:var(--tap); cursor:pointer; list-style:none; }
  .fold > summary::-webkit-details-marker{ display:none; }
  .fold > summary::after{ content:"›"; font-size:1.4rem; color:var(--text-muted); }
  .fold[open] > summary::after{ transform:rotate(90deg); }
  .fold[open] > summary{ margin-bottom:.75rem; padding-bottom:.75rem; border-bottom:1px solid var(--border); }
  .blk{ margin-top:.875rem; border-left:.3rem solid var(--p-lo); } .blk.d{ border-left-color:var(--p-mid); }
  .blk-h{ font-size:1.05rem; font-weight:600; }
  #saveBar.offen{ position:sticky; bottom:.75rem; z-index:5; padding:.6rem .75rem; background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow); }
  #tip{ position:fixed; z-index:30; width:max-content; max-width:min(20rem, calc(100% - 24px)); padding:.6rem .75rem; border-radius:var(--radius-sm); font-size:.82rem; line-height:1.45;
    background:var(--surface-2); color:var(--text); border:1px solid var(--text-muted); box-shadow:var(--shadow); }
  .links{ display:flex; flex-wrap:wrap; gap:.25rem 1.25rem; margin-top:.5rem; font-size:.84rem; } .links a{ padding:.35rem 0; }
  .links a, .foot a{ color:var(--teal-text); text-underline-offset:.2em; }
  .foot{ font-size:.74rem; color:var(--text-muted); margin-top:1.5rem; line-height:1.5; padding:0 .25rem; }
  @media (max-width:26rem){ .stats{ grid-template-columns:repeat(2, minmax(0,1fr)); } .now .v{ font-size:1.6rem; } }
</style>
</head>
<body>
<div class="app"><div class="shell">
  <header>
    <a class="back" href="./" id="back">←</a>
    <div class="title"><h1 class="word"><b id="ttl" style="font-weight:inherit"></b> <span class="preview-tag" id="infoTag"></span></h1><div class="sub" id="sub"></div></div>
  </header>

  <div id="offCard" class="card" hidden>
    <div class="lbl" data-t="offTitle"></div>
    <span class="hint" data-t="offText"></span>
  </div>

  <div id="main" hidden>
    <div class="banner warn" id="pauseBox" role="status" hidden><b data-t="pauseT"></b><span class="hint" id="pauseWer"></span><span class="hint" id="pauseH"></span>
      <button type="button" class="btn" id="weiter" data-t="weiter"></button> <span class="msg" id="weiterMsg"></span></div>
    <div class="section-title" data-t="secNow"></div>
    <div class="card">
      <div class="now">
        <div><div class="k" data-t="boerse"></div><div class="v num" id="nowB">–</div></div>
        <div><div class="k" data-t="endpreis"></div><div class="v num" id="nowE">–</div></div>
      </div>
      <div class="valid" id="nowValid"></div>
      <div class="banner warn" id="errBanner" hidden></div>
    </div>

    <div id="pbWrap" hidden>
      <div class="section-title"><span id="pbSec"></span><span class="preview-tag" id="pbTag"></span></div>
      <div class="card">
        <div class="pb-act"><i id="pbDot"></i><span id="pbAct"></span><span class="pb-slot num" id="pbSlot"></span></div>
        <span class="hint" id="pbWhy"></span>
        <span class="hint" id="pbZp"></span>
        <span class="hint" id="pbSw"></span>
        <details class="hilfe" id="pbLogBox"><summary id="pbLogT"></summary><div id="pbLog"></div></details>
        <div class="links"><a href="prices/probelauf" download data-t="pbDl"></a></div>
        <span class="hint" id="pbHint"></span>
      </div>
    </div>

    <div class="section-title row"><span data-t="secDays"></span>
      <span class="seg" role="group" id="modeSeg">
        <button type="button" data-m="b" aria-pressed="false" data-t="segB"></button>
        <button type="button" data-m="e" aria-pressed="true" data-t="segE"></button>
      </span></div>
    <div class="card" id="dayToday"></div>
    <div class="card" id="dayTomorrow" style="margin-top:.875rem"></div>
    <div class="legend">
      <span><i style="background:var(--p-lo)"></i><b data-t="lgLo" style="font-weight:400"></b></span>
      <span><i style="background:var(--p-mid)"></i><b data-t="lgMid" style="font-weight:400"></b></span>
      <span><i style="background:var(--p-hi)"></i><b data-t="lgHi" style="font-weight:400"></b></span>
      <span><i style="background:var(--p-neg)"></i><b data-t="lgNeg" style="font-weight:400"></b></span>
    </div>
    <div class="legend" id="planLegend" hidden>
      <span><i style="background:var(--p-lo)"></i><b data-t="lgC" style="font-weight:400"></b></span>
      <span><i style="background:var(--p-mid)"></i><b data-t="lgD" style="font-weight:400"></b></span>
      <span><i style="background:var(--text-muted);opacity:.45"></i><b data-t="lgH" style="font-weight:400"></b></span>
    </div>
    <div class="dg-row"><button type="button" class="btn sec" id="dgBtn" aria-expanded="false" aria-controls="dgBox" data-t="dgBtn"></button></div>
    <div class="card" id="dgBox" hidden>
      <span class="hint" data-t="dgHint"></span>
      <div class="actions"><button type="button" class="btn" id="dgCopy" data-t="dgCopy"></button><span class="msg ok" id="dgMsg" role="status"></span></div>
      <div id="dgText" tabindex="0"></div>
    </div>
    <details class="card hilfe" id="rangBox" hidden><summary data-t="hRang"></summary>
      <ol><li data-t="ra1"></li><li data-t="ra2"></li><li data-t="ra3"></li></ol><p data-t="ra4"></p></details>
  </div>

  <details class="card fold" id="setBox">
    <summary><span><span class="lbl" data-t="secSet"></span><span class="hint" id="setKurz"></span></span></summary>
    <div class="row">
      <span><span class="lbl" id="enLbl" data-t="enLbl"></span><span class="hint" data-t="enHint"></span></span>
      <button type="button" class="sw-btn" id="en" role="switch" aria-checked="false" aria-labelledby="enLbl"></button>
    </div>
    <div class="links"><a href="https://www.energy-charts.info/" target="_blank" rel="noopener noreferrer" data-t="lkWeb"></a>
      <a id="lkApi" target="_blank" rel="noopener noreferrer" data-t="lkApi"></a></div>
    <div class="field">
      <label for="bzn" data-t="zone"></label>
      <select id="bzn"></select>
      <span class="hint" id="curNote" hidden data-t="curNote"></span>
    </div>
    <div class="two">
      <div class="field">
        <label for="auf" data-t="auf"></label>
        <div class="in"><input type="number" id="auf" inputmode="decimal" step="0.1" min="0" max="100"><span class="unit">ct/kWh</span></div>
      </div>
      <div class="field">
        <label for="mwst" data-t="mwst"></label>
        <div class="in"><input type="number" id="mwst" inputmode="decimal" step="0.1" min="0" max="30"><span class="unit">%</span></div>
      </div>
    </div>
    <div class="formula" data-t="formula"></div>
    <div class="sub-h" data-t="hAkku"></div>
    <div class="field"><label for="p_kap_kwh" data-t="kap"></label><div class="in"><input type="number" id="p_kap_kwh" step="0.1" min="0.5" max="100" inputmode="decimal"><span class="unit">kWh</span></div></div>
    <div class="two">
      <div class="field"><label for="p_wirkungsgrad" data-t="eff"></label><div class="in"><input type="number" id="p_wirkungsgrad" step="1" min="50" max="100" inputmode="numeric" placeholder="81"><span class="unit">%</span></div></div>
      <div class="field"><label for="p_verschleiss_ct" data-t="wear"></label><div class="in"><input type="number" id="p_verschleiss_ct" step="0.5" min="0" max="30" inputmode="decimal"><span class="unit">ct/kWh</span></div></div>
    </div>
    <div class="formula" id="spanFormula"></div>
    <span class="hint" id="gerSoc"></span>
  </details>

  <div class="section-title"><span data-t="secPlan"></span><span class="preview-tag" id="previewTag"></span></div>
  <div class="card">
    <div class="row">
      <span><span class="lbl" id="paLbl" data-t="paLbl"></span><span class="hint" data-t="paHint"></span></span>
      <button type="button" class="sw-btn" id="p_aktiv" role="switch" aria-checked="false" aria-labelledby="paLbl"></button>
    </div>
    <div class="sw-row" id="swRow"><span><span class="lbl" id="swLbl" data-t="swLbl"></span><span class="hint" data-t="swHint"></span></span>
      <button type="button" class="sw-btn" id="p_schalten" role="switch" aria-checked="false" aria-labelledby="swLbl"></button></div>
    <div class="banner warn" id="needAuf" hidden data-t="needAuf"></div>
  </div>
  <div id="planSet">
    <div class="card blk c">
      <h2 class="blk-h" data-t="hLaden"></h2>
      <div class="sw-row"><span><span class="lbl" id="nlLbl" data-t="nlLbl"></span><span class="hint" data-t="nlHint"></span></span>
        <button type="button" class="sw-btn" id="p_netz_laden" role="switch" aria-checked="false" aria-labelledby="nlLbl"></button></div>
      <div id="ladeSet">
        <div class="two">
          <div class="field"><label for="p_ziel_soc" data-t="ziel"></label><div class="in"><input type="number" id="p_ziel_soc" step="1" min="20" max="100" inputmode="numeric"><span class="unit">%</span></div></div>
          <div class="field"><label for="p_lade_w" data-t="ladeW"></label><div class="in"><input type="number" id="p_lade_w" step="50" min="100" max="20000" inputmode="numeric"><span class="unit">W</span></div></div>
        </div>
        <span class="hint" id="gerW"></span>
        <div class="field"><label for="p_lade_max_ct" data-t="ladeMax"></label><div class="in"><input type="number" id="p_lade_max_ct" step="0.5" min="-50" max="100" inputmode="decimal"><span class="unit">ct/kWh</span></div>
          <span class="hint" data-t="ladeMaxHint"></span></div>
      </div>

      <details class="hilfe"><summary data-t="hiT"></summary>
        <ol><li data-t="hi1"></li><li data-t="hi2"></li><li data-t="hi3"></li><li data-t="hi4"></li></ol>
        <p id="hiBsp"></p></details>
    </div>
    <div class="card blk d">
      <h2 class="blk-h" data-t="hEntladen"></h2>
      <div class="sw-row"><span><span class="lbl" id="spLbl" data-t="spLbl"></span><span class="hint" data-t="spHint"></span></span>
        <button type="button" class="sw-btn" id="p_sparen" role="switch" aria-checked="false" aria-labelledby="spLbl"></button></div>
      <div class="field" id="emField"><label for="p_entlade_min_ct" data-t="entMin"></label><div class="in"><input type="number" id="p_entlade_min_ct" step="0.5" min="-50" max="100" inputmode="decimal"><span class="unit">ct/kWh</span></div>
        <span class="hint" data-t="entMinHint"></span></div>
      <div class="field"><label for="p_entlade_w" data-t="entW"></label><div class="in"><input type="number" id="p_entlade_w" step="50" min="50" max="4000" inputmode="numeric"><span class="unit">W</span></div>
        <span class="hint" data-t="entWHint"></span></div>
      <details class="hilfe"><summary data-t="eiT"></summary>
        <ol><li data-t="ei1"></li><li data-t="ei2"></li><li data-t="ei3"></li></ol>
        <p id="eiBsp"></p></details>
    </div>
  </div>
  <div class="actions" id="saveBar"><button type="button" class="btn" id="save" data-t="save"></button><span class="msg" id="msg"></span></div>

  <div class="foot" id="foot"></div>
</div></div>
<div id="tip" role="tooltip" hidden></div>
<script>
(function(){
  var T = {
    de: { infoTagAn:'schaltet', infoTagPause:'pausiert', subAn:'Börsenpreis Day-Ahead · steuert den Akku', x1An:'„Schalten“ ist an: Der Proxy setzt die Entscheidungen um.', pauseT:'Preisplan pausiert, von Hand geändert', pauseWer:'{d}{w}, {s}.', pauseH:'Solange er pausiert, schaltet der Preis kein Gerät, auch die Zeitplan-Fenster ruhen. Beim nächsten Wechsel des Preisplans geht es von selbst weiter, früher mit dem Knopf.',
      bisH:'Nächster Wechsel ca. {t}.', bisM:'Nächster Wechsel morgen ca. {t}.', pauseG:'Das geänderte Gerät bleibt, wie es ist. Bei den anderen ist Laden beendet und Entladen freigegeben.', pauseE:'Laden ist auf allen Geräten beendet, Entladen freigegeben.', weiter:'Preisplan fortsetzen', ppDa:'Entladen gesperrt oder freigegeben', ppLaden:'von Hand geladen', ppEnde:'Laden beendet', ppFix:'Fix-Leistung geändert', pbSecAn:'Steuerung', bC:'laden', bD:'entladen (Nulleinspeisung)', bH:'warten (Entladen gesperrt)', zSpAn:'{s} läuft und geht auf diesem Gerät vor, die anderen folgen dem Preis.', zOutAn:'Zeitplan ruht, der Preis hat Vorrang.', pbSwAlt:'„Schalten“ ist an, wirkt aber nicht: zeitplan.py fehlt neben dem Proxy oder ist älter.', pbSwPause:'Pausiert, es wird nichts geschaltet.', pbSwWd:'Der Watchdog im zendash-Script ist aus, deshalb wird nichts geschaltet.', pbSwWart:'„Schalten“ ist an, der Proxy wartet noch auf Daten.', pbHintAn:'Der Proxy prüft die Entscheidung jede Minute und schaltet alle Geräte, die der Watchdog überwacht, nacheinander. Jeder Wechsel steht mit Grund im Log.',
      ttl:'Strom|preis', infoTag:'nur INFO', sub:'Börsenpreis Day-Ahead · nur INFO, schaltet nichts',
      offTitle:'Strompreis ist aus', offText:'Einschalten, um die Börsenpreise für heute und morgen zu sehen. Solange es aus ist, fragt der Proxy nichts im Internet ab.',
      secNow:'Jetzt', boerse:'Börsenpreis', endpreis:'Endpreis', noEnd:'Aufschlag unter „Einstellungen“ eintragen',
      validTo:'gilt {f}–{t}', noNow:'Für jetzt liegt noch kein Preis vor.',
      secDays:'Heute und morgen', segB:'Börse', segE:'Endpreis', today:'Heute', tomorrow:'Morgen',
      tomorrowWait:'Preise für morgen gibt es nach der Auktion, der Proxy fragt ab {f} alle 15 min, ab 20:00 stündlich.',
      tomorrowNext:'Nächster Versuch in {m} min.', noData:'Noch keine Preise.',
      sMin:'Min', sMax:'Max', sAvg:'Mittel', sNeg:'negativ', sNegN:'{n} × ¼ h',
      pick:'{f}–{t}: Börse {b}', pickE:' · Endpreis {e}',
      lgLo:'günstig', lgMid:'mittel', lgHi:'teuer', lgNeg:'negativ',
      secSet:'Einstellungen', enLbl:'Strompreis abrufen', enHint:'Holt die Preise bei Energy-Charts (Fraunhofer ISE), ohne Anmeldung. Bei einem Ausfall kommen sie für DE-LU und AT von SMARD (Bundesnetzagentur).',
      lkWeb:'Webseite energy-charts.info ↗', lkApi:'Abgerufene Preise (Rohdaten) ↗',
      zone:'Gebotszone', auf:'Aufschlag (netto)', mwst:'MwSt',
      curNote:'Energy-Charts liefert alle Zonen in Euro, auch wo die Landeswährung eine andere ist.',
      formula:'Endpreis = (Börsenpreis + Aufschlag) × (1 + MwSt). Aufschlag: alles, was dein Tarif auf den Börsenpreis legt – Netzentgelt, Umlagen, Stromsteuer, Marge –, netto in ct/kWh. Ohne Aufschlag zeigt die Seite nur den Börsenpreis.',
      save:'Speichern', saved:'Gespeichert', saving:'Speichere …',
      foot:'Day-Ahead-Preise: {lic}, über {q}. Stand {s}.', footNone:'Day-Ahead-Preise: {lic}, über {q}.',
      ct:'ct', perKwh:'ct/kWh', err:'Fehler: {e}',
      secPlan:'Entscheidungen', previewTag:'nur INFO – schaltet nichts',
      paLbl:'Nach Preis steuern', paHint:'Rechnet aus den Preisen, wann der Akku lädt, entlädt oder wartet. Ohne „Schalten“ nur als Vorschau und Probelauf.',
      dgBtn:'Entscheidung erklären', dgZu:'Erklärung schließen', dgHint:'Erklärt Schritt für Schritt, wie die Lade- und Entladefenster entstehen. Der Text enthält keine Adressen und keine Gerätenamen, du kannst ihn z. B. in ein GitHub-Issue einfügen.',
      dgCopy:'Kopieren', dgCopied:'Kopiert', dgSel:'Text ist markiert, bitte von Hand kopieren',
      x0:'Strompreis-Diagnose, Proxy {v}, {s}', x1:'Nur Vorschau, es wird nichts geschaltet.', xDirty:'Achtung: enthält noch nicht gespeicherte Änderungen.',
      xOn:'an', xOff:'aus', xNone:'leer, die Rechnung entscheidet', xQs:'Summe der Geräte', xQl:'von dir begrenzt', xQn:'Annahme, keine Gerätedaten',
      xTar:'Zone {z}, Aufschlag {a}, MwSt {m} %. Preise von {q}, Stand {s}', xSw:'{PA}: {a}. {NL}: {b}. {SP}: {c}',
      xLad:'{LB}: {z} %. Ladeleistung: {w} W ({q}). {LM}: {x}', xEff:'Kapazität {k} kWh, Wirkungsgrad {e} %, Verschleiß {w} ct',
      xEnt:'{EM}: {x}. Mittlere Entladeleistung: {w} W', xDev:'Gerät {n}: lädt mit bis zu {w} W, Reserve {a} %, Ladegrenze {b} %', xNoDev:'Keine Gerätedaten, gerechnet wird mit 10 % Reserve',
      xAkt:'„{PA}“ ist aus. Deshalb gibt es keine Lade- und Entladefenster.', xNoAuf:'Der Aufschlag fehlt. Ohne Endpreis lässt sich nicht rechnen, ob sich Laden lohnt.',
      xPr:'Endpreise: {a} bis {b} ct, Mittel {m} ct. Negative Viertelstunden (Börse): {n}',
      xL1:'Menge: {k} kWh × {h} % = {e} kWh (von der Reserve bis „{LB}“, Mittel der Geräte)', xL1m:'Vorläufig: Morgen früh steht der Akku meist über der Reserve. Nach Mitternacht rechnet der Proxy mit dem echten Ladestand neu und lädt nur, was bis „{LB}“ fehlt', xL2:'Dauer: {e} kWh mit {w} W = {n} Viertelstunden',
      xL3:'Billigster zusammenhängender Zeitraum dieser Länge: {f}–{t}, im Schnitt {c} ct', xL7:'Feste Grenze „{LM}“ {x} ct: geladen wird in jeder Viertelstunde, die höchstens so viel kostet ({n} Viertelstunden), solange der Akku Platz hat. Die Rechnung oben entscheidet nicht mit', xRg:'Ergebnis: Laden {r}', xGg:'Keine Viertelstunde kostet höchstens {x} ct', xL4:'Danach kosten die {n} teuersten Viertelstunden im Schnitt {d} ct', xL4n:'Danach kommen an diesem Tag keine nutzbaren Viertelstunden mehr', xL4g:'Gezählt werden nur Viertelstunden ab „{EM}“ {g} ct, darunter entlädt der Akku nicht („{SP}“ ist an)',
      xL5j:'Laden lohnt also bis höchstens {r} ct ({d} × {e} % − {w}). Der Zeitraum kostet {c} ct: Laden lohnt sich', xL5n:'Laden lohnt also bis höchstens {r} ct ({d} × {e} % − {w}). Der Zeitraum kostet {c} ct: Laden lohnt sich nicht',
      
      xRj:'Ergebnis: Laden von {f} bis {t}', xRn:'Ergebnis: kein Laden aus dem Netz. Grund: {g}', xGl:'„{LB}“ liegt nicht über der Reserve', xGn:'Es lohnt sich nicht, Laden lohnt nur bis höchstens {m} ct', xGo:'„{NL}“ ist aus',
      xE1:'Menge: {e} kWh × {y} % Wirkungsgrad = {k} kWh. Bei {w} W reicht das für {n} Viertelstunden', xE2:'Vor dem Laden gilt der Akku als halb voll: höchstens {n} Viertelstunden', xE2b:'Ohne Laden aus dem Netz gilt der Akku als halb voll: höchstens {n} Viertelstunden am ganzen Tag', xE3:'Nach dem Laden reicht die geladene Menge für höchstens {n} Viertelstunden',
      xE4:'Gewählt werden immer die teuersten, Viertelstunden mit negativem Börsenpreis nie', xE6:'Feste Grenze „{EM}“ {x} ct: entladen wird in jeder Viertelstunde, die mindestens so viel kostet, bis die Reserve (minSoc) erreicht ist. Viertelstunden mit negativem Börsenpreis nie', 
      xEj:'Ergebnis: Entladen {r}. Die billigste gewählte Viertelstunde kostet {p} ct', xEn:'Ergebnis: Keine Viertelstunde passt, der Akku wartet', xEo:'„{SP}“ ist aus. Der Akku entlädt wie gewohnt, sobald das Haus Strom braucht',
      xNow:'Ladestand jetzt: Ø {s} %, Reserve Ø {r} %. Nutzbar über der Reserve: {e} kWh, bis „{LB}“ fehlen {f} kWh', xH0:'Gerechnet wird ab {t} bis 24:00, die Preise für morgen fehlen noch', xH1:'Gerechnet wird ab {t} über Mitternacht bis morgen 24:00', xHm:'Gerechnet zusammen mit heute ab {t}, über Mitternacht',
      xL1r:'Menge: bis „{LB}“ fehlen {e} kWh (Ladestand jetzt, Mittel der Geräte)', xL1v:'Der Akku steht schon bei „{LB}“, heute wird nichts mehr geladen', xL4r:'Danach kosten bis {b} die {n} teuersten Viertelstunden im Schnitt {d} ct', mU:'morgen {u}', hU:'heute {u}', vVorM:'Laden lohnt: Das Laden für morgen beginnt schon heute um {f} (bis {u}, Ø {c}). Diese Viertelstunden sind billiger als das Ende des Blocks von morgen.', xL8:'Laden für morgen beginnt schon heute: {f}–{t}, Ø {c} ct. Die Viertelstunden vor Mitternacht sind billiger als das Ende des Blocks von morgen, die Menge bleibt gleich', xL9:'Davon {n} Viertelstunden schon heute vor Mitternacht: billiger als das Ende des Blocks, die Menge bleibt gleich', xGv:'„{LB}“ ist schon erreicht',
      xE2r:'Jetzt nutzbar: {e} kWh × {y} % = {k} kWh. Bei {w} W reicht das bis zum nächsten Laden für {n} Viertelstunden', xE2v:'Vor dem Laden wird nur entladen, wenn der Preis über {c} ÷ {y} % + {v} = {l} liegt. Billiger müsste die Energie danach teurer nachgeladen werden, die Ladung bleibt dann für die Zeit nach dem Laden', xE2c:'Bis morgen 24:00 wird nicht geladen. Die Ladung von jetzt reicht bis zum Sonnenaufgang morgen (ca. {a}), nachts lädt keine Sonne nach. Ab dann gilt der Akku als halb voll, weil der Solarstrom von morgen nicht bekannt ist: höchstens {n} Viertelstunden', xE2h:'Vor dem ersten Laden zählt die Ladung von heute, nachts lädt keine Sonne nach (siehe heute)', xE2s:'Bis zum Sonnenaufgang (ca. {a}) zählt die Ladung von heute, nachts lädt keine Sonne nach. Ab dann gilt der Akku als halb voll, weil der Solarstrom nicht bekannt ist: höchstens {n} Viertelstunden',
      xG1r:'Solarstrom und Schutzfunktionen. Den Zeitplan beachtet nur der Probelauf', xG2r:'Solarstrom lädt den Akku tagsüber nach. Die Rechnung kennt ihn nicht, abends ist deshalb oft mehr Ladung da als gerechnet', xNoSoc:'Kein aktueller Ladestand: Gerechnet wird wie bisher der ganze Tag, vor dem ersten Laden gilt der Akku als halb voll',
      vVorl:'Vorläufig ab der Reserve gerechnet: Nach Mitternacht rechnet der Proxy mit dem echten Ladestand neu und lädt nur, was bis {z} fehlt.', vTeil:'Teilweise laden lohnt: {k} von {m} Viertelstunden. Bei Ø {d} beim Entladen lohnt Laden bis höchstens {x}, dieser Zeitraum kostet Ø {c}.', xL6:'Die volle Menge lohnt sich nicht. Den größten Gewinn bringen {n} von {m} Viertelstunden ({e} kWh)', vVoll:'Nichts mehr zu laden: Der Akku steht schon bei „Laden bis“ {z}.', wnoSoc:'Der Ladestand der Geräte fehlt noch, deshalb warten (keine wirtschaftliche Entscheidung möglich). Der Proxy fragt ihn beim Shelly ab.', wleer:'Der Akku ist an der Reserve (Ladestand {s} %, Reserve {r} %), es gibt nichts zu entladen. Es bleibt bei Nulleinspeisung, gesperrt wird nicht.',
      xW:'Warten: {h} h. In dieser Zeit kommt der Strom aus dem Netz', xG:'Nicht berücksichtigt', xG1:'Echter Ladestand, Solarstrom und Schutzfunktionen. Den Zeitplan beachtet nur der Probelauf', xG2:'Gerechnet wird immer der ganze Tag ab 00:00, auch wenn ein Teil schon vorbei ist',
      needAuf:'Entscheidungen brauchen den Endpreis: unter „Einstellungen“ einen Aufschlag eintragen. Sonst lohnt sich auf dem Papier fast alles.',
      hAkku:'Akku', kap:'Kapazität aller Akkus (gesamt, 0–100 %)',
      gerS:'Reserve und Ladegrenze kommen aus den Geräten: {d}.', gerSNo:'Noch keine Gerätedaten. Gerechnet wird mit 10 % Reserve.',
      gerW:'Ladeleistung leer = Summe der Geräte, {w} W ({d}). Ein Wert begrenzt die Summe.', gerWNo:'Ladeleistung leer = Summe der Geräte. Noch keine Gerätedaten, gerechnet wird mit 1200 W.',
      kurz:'Zone {z} · Aufschlag {a} · Akku {k} kWh · {e} %', kurzAus:'Strompreis aus', vLeer:'Nichts zu laden: „Laden bis“ {z} liegt nicht über der Reserve der Geräte.', vGr:'Feste Grenze: {n} Viertelstunden kosten höchstens {x}, dort wird geladen, solange der Akku Platz hat.', vGr0:'Feste Grenze: Keine Viertelstunde kostet höchstens {x}, es wird nicht geladen.', vWarn:'Achtung: Wenn du ab {e} entlädst, darfst du höchstens für {r} laden ({e} × {y} % − {v}), sonst entstehen Mehrkosten. „Laden bei höchstens“ steht auf {x}.',
      hLaden:'Laden aus dem Netz', nlLbl:'Aus dem Netz laden, wenn es sich lohnt', nlHint:'Lädt in den billigsten Stunden des Tages, wenn der Preisunterschied zum Abend Verluste und Verschleiß deckt, oder unter deiner festen Preisgrenze.',
      ziel:'Laden bis', ladeW:'Ladeleistung', ladeMax:'Laden bei höchstens (Endpreis)', ladeMaxHint:'Leer = die Rechnung wählt den günstigsten Zeitraum und lädt nur, wenn es sich lohnt. Mit Wert = feste Grenze: geladen wird in jeder Viertelstunde, die höchstens so viel kostet, bis „Laden bis“ oder die Ladegrenze (maxSoc) erreicht ist.',
      hLohnt:'Lohnt es sich?', eff:'Wirkungsgrad (Laden + Entladen)', wear:'Verschleiß',
      spanF:'Laden lohnt bis höchstens Entladepreis × {e} % − {w} ct. Beispiel: Kostet der Strom beim Entladen 40 ct, lohnt Laden bis höchstens {m} ct.',
      hEntladen:'Entladen', spLbl:'Akku für teure Stunden aufheben', spHint:'Entlädt nur in den teuersten Viertelstunden oder ab deiner festen Preisgrenze, sonst wartet der Akku (Netzbezug).',
      entMin:'Entladen ab (Endpreis)', entW:'Mittlere Entladeleistung',
      entMinHint:'Leer = die Rechnung wählt die teuersten Viertelstunden, so viele, wie der Akku reicht. Mit Wert = feste Grenze: entladen wird in jeder Viertelstunde, die mindestens so viel kostet, bis die Reserve (minSoc) erreicht ist.',
      entWHint:'Was dein Haus in den teuren Stunden im Schnitt verbraucht. Daraus ergibt sich, wie lange der Akku reicht.',
      eiT:'Hilfe: Wann wird entladen?',
      ei1:'Die Seite nimmt die teuersten Viertelstunden des Tages, so viele, wie der Akku hergibt. Bei der Reserve (minSoc) ist Schluss.',
      ei2:'„Entladen ab“ mit Wert: Statt der Rechnung gilt die feste Grenze. Entladen wird in jeder Viertelstunde, die mindestens so viel kostet, bis die Reserve (minSoc) erreicht ist, sonst wartet der Akku.',
      ei3:'Annahme der Vorschau: Um Mitternacht ist der Akku halb voll. Erst nach dem Laden aus dem Netz zählt die ganze Menge. Solarstrom ist nicht eingerechnet.',
      eiB:'Beispiel mit deinen Werten: Nach dem Laden gibt der Akku etwa {k} kWh ab. Bei {p} W reicht das rund {h} Stunden, also für die {n} teuersten Viertelstunden.',
      hRang:'Hilfe: Was hat Vorrang?', ra1:'Schutz: Reserve, Kältewarnung, Spannungssperre, voller Akku.', ra2:'Kalibrierung und Kälte-Weckruf.', ra3:'Preis oder Zeitplan, nie beides: Sind „Nach Preis steuern“ und „Schalten“ an, ruhen alle Zeitplan-Fenster, der Preis entscheidet den ganzen Tag. Ohne „Schalten“ läuft nur der Probelauf, und der Zeitplan schaltet wie gewohnt.', ra4:'Geschaltet wird nur mit „Schalten“, sonst ist alles Vorschau. Im Preismodus gibt es nur laden, entladen, warten. Fehlen Preis, Aufschlag oder Ladestand, gilt warten. Ein Eingriff von Hand pausiert den Preis für alle Geräte bis zum nächsten Wechsel des Preisplans oder bis du ihn hier fortsetzt.',
      lgC:'laden', lgD:'entladen', lgH:'warten',
      plC:'{f}–{t} aus dem Netz laden · Ø {p}', plD:'{f}–{t} entladen · Ø {p}', plH:'Akku wartet {h} h', plD1:'dazu {n} einzelne Viertelstunden entladen',
      plNone:'Keine Aktion nach Preis – Akku läuft wie gewohnt.',
      pbSec:'Probelauf', pbTag:'schaltet nichts', pbAct:'Jetzt: {a}',
      aC:'würde laden', aD:'würde entladen', aL:'Nulleinspeisung', aH:'würde warten', aN:'normal, wie ohne Preis', aOff:'Probelauf aus',
      wnoDev:'Gerätedaten (Reserve, Ladegrenze) fehlen noch, deshalb warten (keine wirtschaftliche Entscheidung möglich). Der Proxy fragt sie beim Shelly ab.', wtop0:'Eine der teuersten Viertelstunden des Tages ({e} ct).', whold0:'Der Akku wird für teurere Viertelstunden aufgehoben ({e} ct).', wholdT:'Die Akkuladung reicht bis {bis} nur für die {n} teuersten Viertelstunden. Zu {e} ct gibt es mehr davon, gewählt sind die früheren.', wnoAuf:'Kein Aufschlag eingetragen. Ohne Endpreis keine wirtschaftliche Entscheidung, deshalb warten.', wnoPrice:'Für jetzt liegt kein Preis vor, deshalb warten (keine wirtschaftliche Entscheidung möglich).',
      wgL:'Endpreis {e} ct liegt bei höchstens {g} ct („{LM}“).', wcalc:'Billigster Zeitraum {f}–{t}, im Schnitt {c} ct, liegt unter dem höchsten sinnvollen Ladepreis von {m} ct.',
      wgE:'Endpreis {e} ct liegt bei mindestens {g} ct („{EM}“).', wtop:'Eine der {n} teuersten Viertelstunden bis {bis}, für die die Akkuladung reicht ({e} ct).',
      wneg:'Börsenpreis negativ ({b} ct), deshalb nicht entladen.', wholdG:'Endpreis {e} ct liegt unter {g} ct („{EM}“), der Akku wartet.',
      wknapp:'{e} ct: Aufheben lohnt sich nicht. Die {n} teuersten Viertelstunden bis {bis} kosten ab {p} ct, das sind weniger als {v} ct mehr. Der Akku versorgt das Haus (Nulleinspeisung).', whold:'{e} ct reicht nicht: Die Akkuladung reicht bis {bis} nur für die {n} teuersten Viertelstunden, die günstigste davon kostet {p} ct.', wholdL:'{e} ct lohnt vor dem Laden nicht: Was jetzt entladen wird, müsste danach für {l} ct nachgeladen werden (Ladepreis {c} ct ÷ Wirkungsgrad + Verschleiß). Die Ladung bleibt für später.', wfree:'Keine Preisregel für jetzt, der Akku versorgt das Haus wie gewohnt (Nulleinspeisung).',
      zOff:'Kein Zeitplan aktiv. Mit „Schalten“ würde diese Preisentscheidung umgesetzt.', zOffN:'Kein Zeitplan aktiv.', zSp:'{s} läuft und hat Vorrang, die Preisentscheidung würde nicht umgesetzt.',
      zWin:'Zeitplan-Fenster „{m}“ ruht, der Preis hat Vorrang (Preis oder Zeitplan).', zWinA:'Zeitplan-Fenster „{m}“ läuft und hat Vorrang, die Preisentscheidung würde nicht umgesetzt.', zAbwA:'Der Preis hätte anders entschieden.', zAbw:'Das Fenster hätte anders entschieden.',
      zOutN:'Zeitplan: gerade kein Fenster, es gilt „{m}“.', zWinP:'Zeitplan-Fenster „{m}“ läuft und schaltet. Mit „Schalten“ würde es ruhen und die Preisentscheidung gelten.', zOut:'Zeitplan schaltet weiter: gerade kein Fenster, es gilt „{m}“. Mit „Schalten“ würde stattdessen die Preisentscheidung gelten.',
      mzero:'Nulleinspeisung', mfixed:'Entladen fix', mcharge:'Laden', mlocked:'Gesperrt', spcalib:'Auto-Kalibrierung', spcold:'Kälte-Weckruf',
      swLbl:'Schalten', swHint:'Testmodus (experimentell), bitte beobachten. Der Proxy setzt die Entscheidungen um: Er lädt, gibt das Entladen frei oder sperrt es, bei allen Geräten, die der Watchdog überwacht. Die Zeitplan-Fenster ruhen. Aus: nur Probelauf.',
      pbSwOn:'„Schalten“ ist an, es gilt: {m}.', pbSwOff:'„Schalten“ ist aus.',
      pbLogT:'Wechsel der letzten 24 h ({n})', pbSet:'Einstellung geändert: {l}', pbLogNone:'Noch keine Wechsel.', pbDl:'Entscheidungslog herunterladen (14 Tage) ↓',
      pbHint:'Der Proxy prüft alle 30 s, was er nach Preis jetzt tun würde, und schreibt jeden Wechsel mit Grund ins Log. Geschaltet wird nichts.',
      xPbH:'Probelauf (gespeicherte Einstellungen)', xPbN:'Noch keine Entscheidung, der Proxy prüft alle 30 s.',
      vOk:'Laden lohnt: Bei Ø {d} beim Entladen lohnt Laden bis höchstens {x}. Der günstigste Zeitraum kostet Ø {c}.', vNo:'Laden lohnt nicht: Bei Ø {d} beim Entladen lohnt Laden bis höchstens {x}. Der günstigste Zeitraum kostet Ø {c}.',
      vNoD:'Laden lohnt nicht: Nach dem günstigsten Zeitraum (Ø {c}) bleibt keine Viertelstunde zum Entladen.', vOffD:'Rechnung: Nach dem günstigsten Zeitraum (Ø {c}) bleibt keine Viertelstunde zum Entladen.', xGd:'Nach dem günstigsten Zeitraum bleibt keine Viertelstunde zum Entladen', vOff:'Rechnung: Bei Ø {d} beim Entladen lohnt Laden bis höchstens {x}. Der günstigste Zeitraum kostet Ø {c}.', },
    en: { infoTagAn:'switching', infoTagPause:'paused', subAn:'Day-ahead exchange price · controls the battery', x1An:'“Switch” is on: the proxy carries out the decisions.', pauseT:'Price plan paused, changed by hand', pauseWer:'{d}{w}, {s}.', pauseH:'While it is paused, the price switches no device and the schedule windows rest too. It continues by itself at the next change of the price plan, or earlier with the button.',
      bisH:'Next change approx. {t}.', bisM:'Next change tomorrow approx. {t}.', pauseG:'The changed device stays as it is. On the others charging is stopped and discharging is allowed.', pauseE:'Charging is stopped on all devices, discharging is allowed.', weiter:'Resume price plan', ppDa:'discharging blocked or allowed', ppLaden:'charged by hand', ppEnde:'charging stopped', ppFix:'fixed power changed', pbSecAn:'Control', bC:'charging', bD:'discharging (zero feed-in)', bH:'waiting (discharging blocked)', zSpAn:'{s} is running and takes priority on that device, the others follow the price.', zOutAn:'Schedule is paused, the price takes priority.', pbSwAlt:'“Switch” is on but has no effect: zeitplan.py is missing next to the proxy or is older.', pbSwPause:'Paused, nothing is switched.', pbSwWd:'The watchdog in the zendash script is off, so nothing is switched.', pbSwWart:'“Switch” is on, the proxy is still waiting for data.', pbHintAn:'The proxy checks the decision every minute and switches all devices monitored by the watchdog, one after the other. Every change is logged with its reason.',
      ttl:'Power |price', infoTag:'info only', sub:'Day-ahead exchange price · info only, switches nothing',
      offTitle:'Electricity price is off', offText:'Switch it on to see the exchange prices for today and tomorrow. While it is off, the proxy queries nothing on the internet.',
      secNow:'Now', boerse:'Exchange price', endpreis:'Final price', noEnd:'Enter a surcharge under “Settings”',
      validTo:'valid {f}–{t}', noNow:'No price for now yet.',
      secDays:'Today and tomorrow', segB:'Exchange', segE:'Final', today:'Today', tomorrow:'Tomorrow',
      tomorrowWait:'Prices for tomorrow come after the auction; the proxy asks from {f} every 15 min, from 20:00 every hour.',
      tomorrowNext:'Next attempt in {m} min.', noData:'No prices yet.',
      sMin:'Min', sMax:'Max', sAvg:'Average', sNeg:'negative', sNegN:'{n} × ¼ h',
      pick:'{f}–{t}: exchange {b}', pickE:' · final {e}',
      lgLo:'cheap', lgMid:'medium', lgHi:'expensive', lgNeg:'negative',
      secSet:'Settings', enLbl:'Fetch electricity price', enHint:'Gets the prices from Energy-Charts (Fraunhofer ISE), no sign-up. If it is down, prices for DE-LU and AT come from SMARD (Bundesnetzagentur).',
      lkWeb:'Website energy-charts.info ↗', lkApi:'Fetched prices (raw data) ↗',
      zone:'Bidding zone', auf:'Surcharge (net)', mwst:'VAT',
      curNote:'Energy-Charts returns every zone in euro, even where the local currency is different.',
      formula:'Final price = (exchange price + surcharge) × (1 + VAT). Surcharge: everything your tariff adds to the exchange price – grid fees, levies, electricity tax, margin – net in ct/kWh. Without a surcharge the page shows only the exchange price.',
      save:'Save', saved:'Saved', saving:'Saving …',
      foot:'Day-ahead prices: {lic}, via {q}. As of {s}.', footNone:'Day-ahead prices: {lic}, via {q}.',
      ct:'ct', perKwh:'ct/kWh', err:'Error: {e}',
      secPlan:'Decisions', previewTag:'info only – switches nothing',
      paLbl:'Control by price', paHint:'Works out from the prices when the battery charges, discharges or waits. Without “Switch” only as a preview and trial run.',
      dgBtn:'Explain the decision', dgZu:'Close explanation', dgHint:'Explains step by step how the charging and discharging windows come about. The text contains no addresses and no device names, you can paste it into a GitHub issue, for example.',
      dgCopy:'Copy', dgCopied:'Copied', dgSel:'Text is selected, please copy it by hand',
      x0:'Electricity price diagnostics, proxy {v}, {s}', x1:'Preview only, nothing is switched.', xDirty:'Note: contains changes that are not saved yet.',
      xOn:'on', xOff:'off', xNone:'empty, the calculation decides', xQs:'sum of the devices', xQl:'limited by you', xQn:'assumption, no device data',
      xTar:'Zone {z}, surcharge {a}, VAT {m} %. Prices from {q}, as of {s}', xSw:'{PA}: {a}. {NL}: {b}. {SP}: {c}',
      xLad:'{LB}: {z} %. Charging power: {w} W ({q}). {LM}: {x}', xEff:'Capacity {k} kWh, efficiency {e} %, wear {w} ct',
      xEnt:'{EM}: {x}. Average discharge power: {w} W', xDev:'Device {n}: charges with up to {w} W, reserve {a} %, charge limit {b} %', xNoDev:'No device data, calculated with 10 % reserve',
      xAkt:'“{PA}” is off. That is why there are no charging and discharging windows.', xNoAuf:'The surcharge is missing. Without the final price it cannot be calculated whether charging pays off.',
      xPr:'Final prices: {a} to {b} ct, average {m} ct. Negative quarter hours (exchange): {n}',
      xL1:'Amount: {k} kWh × {h} % = {e} kWh (from the reserve to “{LB}”, average of the devices)', xL1m:'Provisional: tomorrow morning the battery is usually above the reserve. After midnight the proxy recalculates with the real state of charge and only charges what is missing up to “{LB}”', xL2:'Duration: {e} kWh at {w} W = {n} quarter hours',
      xL3:'Cheapest continuous period of this length: {f}–{t}, {c} ct on average', xL7:'Fixed limit “{LM}” {x} ct: charging in every quarter hour that costs at most this much ({n} quarter hours), as long as the battery has room. The calculation above does not decide', xRg:'Result: charging {r}', xGg:'No quarter hour costs at most {x} ct', xL4:'After that, the {n} most expensive quarter hours cost {d} ct on average', xL4n:'After that, there are no usable quarter hours left on this day', xL4g:'Only quarter hours from “{EM}” {g} ct count, below that the battery does not discharge (“{SP}” is on)',
      xL5j:'So charging pays up to at most {r} ct ({d} × {e} % − {w}). The period costs {c} ct: charging pays off', xL5n:'So charging pays up to at most {r} ct ({d} × {e} % − {w}). The period costs {c} ct: charging does not pay off',
      
      xRj:'Result: charging from {f} to {t}', xRn:'Result: no charging from the grid. Reason: {g}', xGl:'“{LB}” is not above the reserve', xGn:'It does not pay off, charging only pays up to at most {m} ct', xGo:'“{NL}” is off',
      xE1:'Amount: {e} kWh × {y} % efficiency = {k} kWh. At {w} W this is enough for {n} quarter hours', xE2:'Before charging, the battery counts as half full: at most {n} quarter hours', xE2b:'Without charging from the grid, the battery counts as half full: at most {n} quarter hours on the whole day', xE3:'After charging, the charged amount is enough for at most {n} quarter hours',
      xE4:'The most expensive ones are always chosen, quarter hours with a negative exchange price never', xE6:'Fixed limit “{EM}” {x} ct: discharging in every quarter hour that costs at least this much, until the reserve (minSoc) is reached. Quarter hours with a negative exchange price never', 
      xEj:'Result: discharging {r}. The cheapest chosen quarter hour costs {p} ct', xEn:'Result: no quarter hour fits, the battery waits', xEo:'“{SP}” is off. The battery discharges as usual whenever the house needs power',
      xNow:'Charge level now: avg {s} %, reserve avg {r} %. Usable above the reserve: {e} kWh, {f} kWh missing to “{LB}”', xH0:'Calculated from {t} to 24:00, the prices for tomorrow are not there yet', xH1:'Calculated from {t} across midnight to tomorrow 24:00', xHm:'Calculated together with today from {t}, across midnight',
      xL1r:'Amount: {e} kWh missing to “{LB}” (charge level now, average of the devices)', xL1v:'The battery is already at “{LB}”, no more charging today', xL4r:'After that, until {b} the {n} most expensive quarter hours cost {d} ct on average', mU:'tomorrow {u}', hU:'today {u}', vVorM:'Charging pays: charging for tomorrow already starts today at {f} (until {u}, avg {c}). These quarter hours are cheaper than the end of tomorrow’s block.', xL8:'Charging for tomorrow already starts today: {f}–{t}, avg {c} ct. The quarter hours before midnight are cheaper than the end of tomorrow’s block, the amount stays the same', xL9:'Of these, {n} quarter hours already today before midnight: cheaper than the end of the block, the amount stays the same', xGv:'“{LB}” is already reached',
      xE2r:'Usable now: {e} kWh × {y} % = {k} kWh. At {w} W this is enough for {n} quarter hours until the next charging', xE2v:'Before charging, it only discharges if the price is above {c} ÷ {y} % + {v} = {l}. Below that, the energy would have to be recharged at a higher cost afterwards, so the charge is kept for after charging', xE2c:'There is no charging until tomorrow 24:00. The charge from now lasts until sunrise tomorrow (approx. {a}), no sun recharges at night. From then on the battery counts as half full, because tomorrow’s solar power is unknown: at most {n} quarter hours', xE2h:'Before the first charging, today’s charge counts, no sun recharges at night (see today)', xE2s:'Until sunrise (approx. {a}) today’s charge counts, no sun recharges at night. From then on the battery counts as half full, because solar power is unknown: at most {n} quarter hours',
      xG1r:'Solar power and protection functions. Only the trial run takes the schedule into account', xG2r:'Solar power recharges the battery during the day. The calculation does not know it, so in the evening there is often more charge than calculated', xNoSoc:'No current charge level: the whole day is calculated as before, before the first charging the battery counts as half full',
      vVorl:'Provisional, calculated from the reserve: after midnight the proxy recalculates with the real state of charge and only charges what is missing up to {z}.', vTeil:'Partial charging pays: {k} of {m} quarter hours. At avg {d} when discharging, charging pays up to at most {x}, this period costs avg {c}.', xL6:'The full amount does not pay off. {n} of {m} quarter hours ({e} kWh) bring the largest gain', vVoll:'Nothing left to charge: the battery is already at “Charge to” {z}.', wnoSoc:'The charge level of the devices is still missing, so wait (no economic decision possible). The proxy is asking the Shelly.', wleer:'The battery is at the reserve (charge level {s} %, reserve {r} %), there is nothing to discharge. Zero feed-in stays on, nothing is blocked.',
      xW:'Waiting: {h} h. During this time the power comes from the grid', xG:'Not taken into account', xG1:'Actual charge level, solar power and protection functions. Only the trial run takes the schedule into account', xG2:'The whole day from 00:00 is always calculated, even if part of it has already passed',
      needAuf:'Decisions need the final price: enter a surcharge under “Settings”. Otherwise almost everything pays off on paper.',
      hAkku:'Battery', kap:'Capacity of all batteries (total, 0–100 %)',
      gerS:'Reserve and charge limit come from the devices: {d}.', gerSNo:'No device data yet. Calculated with 10 % reserve.',
      gerW:'Charging power empty = sum of the devices, {w} W ({d}). A value limits the sum.', gerWNo:'Charging power empty = sum of the devices. No device data yet, calculated with 1200 W.',
      kurz:'Zone {z} · surcharge {a} · battery {k} kWh · {e} %', kurzAus:'Electricity price off', vLeer:'Nothing to charge: “Charge to” {z} is not above the reserve of the devices.', vGr:'Fixed limit: {n} quarter hours cost at most {x}, charging there as long as the battery has room.', vGr0:'Fixed limit: no quarter hour costs at most {x}, no charging.', vWarn:'Note: if you discharge from {e}, you may charge for at most {r} ({e} × {y} % − {v}), otherwise it costs extra. “Charge at or below” is set to {x}.',
      hLaden:'Charging from the grid', nlLbl:'Charge from the grid when it pays off', nlHint:'Charges in the cheapest hours of the day if the price difference to the evening covers losses and wear, or below your fixed price limit.',
      ziel:'Charge to', ladeW:'Charging power', ladeMax:'Charge at or below (final price)', ladeMaxHint:'Empty = the calculation picks the cheapest period and only charges if it pays off. With a value = fixed limit: charging in every quarter hour that costs at most this much, until “Charge to” or the charge limit (maxSoc) is reached.',
      hLohnt:'Does it pay off?', eff:'Efficiency (charge + discharge)', wear:'Wear',
      spanF:'Charging pays up to at most discharge price × {e} % − {w} ct. Example: if power costs 40 ct when discharging, charging pays up to at most {m} ct.',
      hEntladen:'Discharging', spLbl:'Save the battery for expensive hours', spHint:'Discharges only in the most expensive quarter hours or from your fixed price limit, otherwise the battery waits (grid supply).',
      entMin:'Discharge at or above (final price)', entW:'Average discharge power',
      entMinHint:'Empty = the calculation picks the most expensive quarter hours, as many as the battery lasts. With a value = fixed limit: discharging in every quarter hour that costs at least this much, until the reserve (minSoc) is reached.',
      entWHint:'What your house uses on average in the expensive hours. This determines how long the battery lasts.',
      eiT:'Help: When does it discharge?',
      ei1:'The page takes the most expensive quarter hours of the day, as many as the battery can supply. It stops at the reserve (minSoc).',
      ei2:'“Discharge at or above” with a value: the fixed limit applies instead of the calculation. Discharging in every quarter hour that costs at least this much, until the reserve (minSoc) is reached, otherwise the battery waits.',
      ei3:'Assumption of the preview: the battery is half full at midnight. The full amount only counts after charging from the grid. Solar power is not included.',
      eiB:'Example with your values: after charging, the battery supplies about {k} kWh. At {p} W this lasts around {h} hours, so for the {n} most expensive quarter hours.',
      hRang:'Help: What has priority?', ra1:'Protection: reserve, cold warning, voltage lock, full battery.', ra2:'Calibration and cold wake-up.', ra3:'Price or schedule, never both: with “Control by price” and “Switch” on, all schedule windows are paused and the price decides all day. Without “Switch” only the trial run runs and the schedule switches as usual.', ra4:'Switching only happens with “Switch” on, otherwise everything is a preview. In price mode there is only charge, discharge, wait. If price, surcharge or charge level is missing, wait applies. A change by hand pauses the price for all devices until the next change of the price plan or until you resume it here.',
      lgC:'charge', lgD:'discharge', lgH:'wait',
      plC:'{f}–{t} charge from grid · avg {p}', plD:'{f}–{t} discharge · avg {p}', plH:'Battery waits {h} h', plD1:'plus {n} single quarter hours discharging',
      plNone:'No price action – the battery runs as usual.',
      pbSec:'Trial run', pbTag:'switches nothing', pbAct:'Now: {a}',
      aC:'would charge', aD:'would discharge', aL:'zero feed-in', aH:'would wait', aN:'normal, as without price', aOff:'trial run off',
      wnoDev:'Device data (reserve, charge limit) still missing, so wait (no economic decision possible). The proxy is asking the Shelly.', wtop0:'One of the most expensive quarter hours of the day ({e} ct).', whold0:'The battery is saved for more expensive quarter hours ({e} ct).', wholdT:'Until {bis} the battery charge only covers the {n} most expensive quarter hours. There are more at {e} ct, the earlier ones are chosen.', wnoAuf:'No surcharge entered. Without the final price no economic decision, so wait.', wnoPrice:'No price for now, so wait (no economic decision possible).',
      wgL:'Final price {e} ct is at most {g} ct (“{LM}”).', wcalc:'Cheapest period {f}–{t}, on average {c} ct, is below the highest sensible charging price of {m} ct.',
      wgE:'Final price {e} ct is at least {g} ct (“{EM}”).', wtop:'One of the {n} most expensive quarter hours until {bis} that the battery charge covers ({e} ct).',
      wneg:'Exchange price negative ({b} ct), so no discharging.', wholdG:'Final price {e} ct is below {g} ct (“{EM}”), the battery waits.',
      wknapp:'{e} ct: saving is not worth it. The {n} most expensive quarter hours until {bis} cost from {p} ct, less than {v} ct more. The battery supplies the house (zero feed-in).', whold:'{e} ct is not enough: until {bis} the battery charge only covers the {n} most expensive quarter hours, the cheapest of them costs {p} ct.', wholdL:'{e} ct does not pay before charging: what is discharged now would have to be recharged afterwards for {l} ct (charge price {c} ct ÷ efficiency + wear). The charge is kept for later.', wfree:'No price rule for now, the battery supplies the house as usual (zero feed-in).',
      zOff:'No schedule active. With “Switch” this price decision would be carried out.', zOffN:'No schedule active.', zSp:'{s} is running and takes priority, the price decision would not be carried out.',
      zWin:'Schedule window “{m}” is paused, the price takes priority (price or schedule).', zWinA:'Schedule window “{m}” is running and takes priority, the price decision would not be carried out.', zAbwA:'The price would have decided differently.', zAbw:'The window would have decided differently.',
      zOutN:'Schedule: no window right now, “{m}” applies.', zWinP:'Schedule window “{m}” is running and in control. With “Switch” it would be paused and the price decision would apply.', zOut:'The schedule stays in control: no window right now, “{m}” applies. With “Switch” the price decision would apply instead.',
      mzero:'Zero feed-in', mfixed:'Fixed discharge', mcharge:'Charge', mlocked:'Blocked', spcalib:'Auto calibration', spcold:'Cold wake-up',
      swLbl:'Switch', swHint:'Test mode (experimental), please keep an eye on it. The proxy carries out the decisions: it charges, allows or blocks discharging, on all devices monitored by the watchdog. The schedule windows rest. Off: trial run only.',
      pbSwOn:'“Switch” is on, now applies: {m}.', pbSwOff:'“Switch” is off.',
      pbLogT:'Changes in the last 24 h ({n})', pbSet:'Setting changed: {l}', pbLogNone:'No changes yet.', pbDl:'Download decision log (14 days) ↓',
      pbHint:'Every 30 s the proxy checks what it would do now based on the price and logs each change with its reason. Nothing is switched.',
      xPbH:'Trial run (saved settings)', xPbN:'No decision yet, the proxy checks every 30 s.',
      vOk:'Charging pays: at avg {d} when discharging, charging pays up to at most {x}. The cheapest period costs avg {c}.', vNo:'Charging does not pay: at avg {d} when discharging, charging pays up to at most {x}. The cheapest period costs avg {c}.',
      vNoD:'Charging does not pay: after the cheapest period (avg {c}) no quarter hour is left for discharging.', vOffD:'Calculation: after the cheapest period (avg {c}) no quarter hour is left for discharging.', xGd:'After the cheapest period no quarter hour is left for discharging', vOff:'Calculation: at avg {d} when discharging, charging pays up to at most {x}. The cheapest period costs avg {c}.', },
    fr: { infoTagAn:'commute', infoTagPause:'en pause', subAn:'Prix de bourse day-ahead · pilote la batterie', x1An:'« Commuter » est activé : le proxy applique les décisions.', pauseT:'Plan de prix en pause, modifié à la main', pauseWer:'{d}{w}, {s}.', pauseH:'Pendant la pause, le prix ne commute aucun appareil et les fenêtres du planning restent suspendues. Il reprend de lui-même au prochain changement du plan de prix, ou plus tôt avec le bouton.',
      bisH:'Prochain changement vers {t}.', bisM:'Prochain changement demain vers {t}.', pauseG:'L’appareil modifié reste tel quel. Pour les autres, la charge est arrêtée et la décharge autorisée.', pauseE:'La charge est arrêtée sur tous les appareils, la décharge est autorisée.', weiter:'Reprendre le plan de prix', ppDa:'décharge bloquée ou autorisée', ppLaden:'chargé à la main', ppEnde:'charge arrêtée', ppFix:'puissance fixe modifiée', pbSecAn:'Pilotage', bC:'charge', bD:'décharge (zéro injection)', bH:'attente (décharge bloquée)', zSpAn:'{s} en cours et prioritaire sur cet appareil, les autres suivent le prix.', zOutAn:'Le planning est suspendu, le prix est prioritaire.', pbSwAlt:'« Commuter » est activé mais sans effet : zeitplan.py manque à côté du proxy ou est plus ancien.', pbSwPause:'En pause, rien n’est commuté.', pbSwWd:'Le watchdog du script zendash est arrêté, rien n’est donc commuté.', pbSwWart:'« Commuter » est activé, le proxy attend encore des données.', pbHintAn:'Le proxy vérifie la décision chaque minute et commute l’un après l’autre tous les appareils surveillés par le watchdog. Chaque changement est noté dans le journal avec sa raison.',
      ttl:'Prix |élec.', infoTag:'info seulement', sub:'Prix de bourse day-ahead · info seulement, ne commute rien',
      offTitle:'Prix de l’électricité désactivé', offText:'Active-le pour voir les prix de bourse d’aujourd’hui et de demain. Tant qu’il est désactivé, le proxy n’interroge rien sur Internet.',
      secNow:'Maintenant', boerse:'Prix de bourse', endpreis:'Prix final', noEnd:'Saisir un supplément sous « Réglages »',
      validTo:'valable {f}–{t}', noNow:'Pas encore de prix pour maintenant.',
      secDays:'Aujourd’hui et demain', segB:'Bourse', segE:'Final', today:'Aujourd’hui', tomorrow:'Demain',
      tomorrowWait:'Les prix de demain arrivent après l’enchère ; le proxy interroge à partir de {f} toutes les 15 min, dès 20:00 toutes les heures.',
      tomorrowNext:'Prochain essai dans {m} min.', noData:'Pas encore de prix.',
      sMin:'Min', sMax:'Max', sAvg:'Moyenne', sNeg:'négatif', sNegN:'{n} × ¼ h',
      pick:'{f}–{t} : bourse {b}', pickE:' · final {e}',
      lgLo:'bon marché', lgMid:'moyen', lgHi:'cher', lgNeg:'négatif',
      secSet:'Réglages', enLbl:'Récupérer le prix', enHint:'Récupère les prix chez Energy-Charts (Fraunhofer ISE), sans inscription. En cas de panne, les prix DE-LU et AT viennent de SMARD (Bundesnetzagentur).',
      lkWeb:'Site energy-charts.info ↗', lkApi:'Prix récupérés (données brutes) ↗',
      zone:'Zone de dépôt des offres', auf:'Supplément (HT)', mwst:'TVA',
      curNote:'Energy-Charts fournit toutes les zones en euros, même là où la monnaie locale est différente.',
      formula:'Prix final = (prix de bourse + supplément) × (1 + TVA). Supplément : tout ce que ton tarif ajoute au prix de bourse – réseau, taxes, marge –, HT en ct/kWh. Sans supplément, la page n’affiche que le prix de bourse.',
      save:'Enregistrer', saved:'Enregistré', saving:'Enregistrement …',
      foot:'Prix day-ahead : {lic}, via {q}. État {s}.', footNone:'Prix day-ahead : {lic}, via {q}.',
      ct:'ct', perKwh:'ct/kWh', err:'Erreur : {e}',
      secPlan:'Décisions', previewTag:'info seulement – ne commute rien',
      paLbl:'Piloter selon le prix', paHint:'Calcule à partir des prix quand la batterie charge, décharge ou attend. Sans « Commuter », seulement en aperçu et essai à blanc.',
      dgBtn:'Expliquer la décision', dgZu:'Fermer l’explication', dgHint:'Explique pas à pas comment naissent les fenêtres de charge et de décharge. Le texte ne contient ni adresses ni noms d’appareils, tu peux par exemple le coller dans une issue GitHub.',
      dgCopy:'Copier', dgCopied:'Copié', dgSel:'Le texte est sélectionné, copie-le à la main',
      x0:'Diagnostic prix de l’électricité, proxy {v}, {s}', x1:'Aperçu seulement, rien n’est commuté.', xDirty:'Attention : contient des modifications non enregistrées.',
      xOn:'activé', xOff:'désactivé', xNone:'vide, le calcul décide', xQs:'somme des appareils', xQl:'limitée par toi', xQn:'hypothèse, pas de données des appareils',
      xTar:'Zone {z}, supplément {a}, TVA {m} %. Prix de {q}, état {s}', xSw:'{PA} : {a}. {NL} : {b}. {SP} : {c}',
      xLad:'{LB} : {z} %. Puissance de charge : {w} W ({q}). {LM} : {x}', xEff:'Capacité {k} kWh, rendement {e} %, usure {w} ct',
      xEnt:'{EM} : {x}. Puissance moyenne de décharge : {w} W', xDev:'Appareil {n} : charge jusqu’à {w} W, réserve {a} %, limite de charge {b} %', xNoDev:'Pas de données des appareils, calcul avec 10 % de réserve',
      xAkt:'« {PA} » est désactivé. Il n’y a donc pas de fenêtres de charge ni de décharge.', xNoAuf:'Le supplément manque. Sans prix final, impossible de calculer si la charge est rentable.',
      xPr:'Prix finaux : {a} à {b} ct, moyenne {m} ct. Quarts d’heure négatifs (bourse) : {n}',
      xL1:'Quantité : {k} kWh × {h} % = {e} kWh (de la réserve à « {LB} », moyenne des appareils)', xL1m:'Provisoire : demain matin, la batterie est en général au-dessus de la réserve. Après minuit, le proxy recalcule avec l’état de charge réel et ne charge que ce qui manque jusqu’à « {LB} »', xL2:'Durée : {e} kWh à {w} W = {n} quarts d’heure',
      xL3:'Période continue la moins chère de cette durée : {f}–{t}, {c} ct en moyenne', xL7:'Limite fixe « {LM} » {x} ct : charge à chaque quart d’heure qui coûte au plus ce prix ({n} quarts d’heure), tant que la batterie a de la place. Le calcul ci-dessus ne décide pas', xRg:'Résultat : charge {r}', xGg:'Aucun quart d’heure ne coûte au plus {x} ct', xL4:'Ensuite, les {n} quarts d’heure les plus chers coûtent {d} ct en moyenne', xL4n:'Ensuite, il ne reste aucun quart d’heure utilisable ce jour-là', xL4g:'Seuls comptent les quarts d’heure à partir de « {EM} » {g} ct, en dessous la batterie ne décharge pas (« {SP} » activé)',
      xL5j:'Charger est donc rentable jusqu’à {r} ct au plus ({d} × {e} % − {w}). La période coûte {c} ct : la charge est rentable', xL5n:'Charger est donc rentable jusqu’à {r} ct au plus ({d} × {e} % − {w}). La période coûte {c} ct : la charge n’est pas rentable',
      
      xRj:'Résultat : charge de {f} à {t}', xRn:'Résultat : pas de charge depuis le réseau. Raison : {g}', xGl:'« {LB} » n’est pas au-dessus de la réserve', xGn:'Ce n’est pas rentable, charger n’est rentable que jusqu’à {m} ct au plus', xGo:'« {NL} » est désactivé',
      xE1:'Quantité : {e} kWh × {y} % de rendement = {k} kWh. À {w} W, cela suffit pour {n} quarts d’heure', xE2:'Avant la charge, la batterie est supposée à moitié pleine : au plus {n} quarts d’heure', xE2b:'Sans charge depuis le réseau, la batterie est supposée à moitié pleine : au plus {n} quarts d’heure sur toute la journée', xE3:'Après la charge, la quantité chargée suffit pour au plus {n} quarts d’heure',
      xE4:'Les plus chers sont toujours choisis, les quarts d’heure à prix de bourse négatif jamais', xE6:'Limite fixe « {EM} » {x} ct : décharge à chaque quart d’heure qui coûte au moins ce prix, jusqu’à la réserve (minSoc). Jamais aux quarts d’heure à prix de bourse négatif', 
      xEj:'Résultat : décharge {r}. Le quart d’heure choisi le moins cher coûte {p} ct', xEn:'Résultat : aucun quart d’heure ne convient, la batterie attend', xEo:'« {SP} » est désactivé. La batterie décharge comme d’habitude dès que la maison a besoin de courant',
      xNow:'Niveau de charge actuel : moy. {s} %, réserve moy. {r} %. Utilisable au-dessus de la réserve : {e} kWh, il manque {f} kWh jusqu’à « {LB} »', xH0:'Calcul de {t} à 24:00, les prix de demain manquent encore', xH1:'Calcul de {t} au-delà de minuit jusqu’à demain 24:00', xHm:'Calcul avec aujourd’hui dès {t}, au-delà de minuit',
      xL1r:'Quantité : il manque {e} kWh jusqu’à « {LB} » (niveau de charge actuel, moyenne des appareils)', xL1v:'La batterie est déjà à « {LB} », plus de charge aujourd’hui', xL4r:'Ensuite, jusqu’à {b}, les {n} quarts d’heure les plus chers coûtent {d} ct en moyenne', mU:'demain {u}', hU:'aujourd’hui {u}', vVorM:'Charger est rentable : la charge pour demain commence dès aujourd’hui à {f} (jusqu’à {u}, moy. {c}). Ces quarts d’heure sont moins chers que la fin du bloc de demain.', xL8:'La charge pour demain commence dès aujourd’hui : {f}–{t}, moy. {c} ct. Les quarts d’heure avant minuit sont moins chers que la fin du bloc de demain, la quantité reste la même', xL9:'Dont {n} quarts d’heure dès aujourd’hui avant minuit : moins chers que la fin du bloc, la quantité reste la même', xGv:'« {LB} » est déjà atteint',
      xE2r:'Utilisable maintenant : {e} kWh × {y} % = {k} kWh. À {w} W, cela suffit pour {n} quarts d’heure jusqu’à la prochaine charge', xE2v:'Avant la charge, la décharge n’a lieu que si le prix dépasse {c} ÷ {y} % + {v} = {l}. En dessous, l’énergie devrait ensuite être rechargée plus cher, la charge est donc gardée pour après la charge', xE2c:'Pas de charge jusqu’à demain 24:00. La charge actuelle vaut jusqu’au lever du soleil demain (vers {a}), pas de solaire la nuit. Ensuite, la batterie est supposée à moitié pleine, car le solaire de demain est inconnu : au plus {n} quarts d’heure', xE2h:'Avant la première charge, c’est la charge d’aujourd’hui qui compte, pas de solaire la nuit (voir aujourd’hui)', xE2s:'Jusqu’au lever du soleil (vers {a}), c’est la charge d’aujourd’hui qui compte, pas de solaire la nuit. Ensuite, la batterie est supposée à moitié pleine, car le solaire est inconnu : au plus {n} quarts d’heure',
      xG1r:'Solaire et fonctions de protection. Seul l’essai à blanc tient compte du planning', xG2r:'Le solaire recharge la batterie pendant la journée. Le calcul ne le connaît pas, le soir il y a donc souvent plus de charge que prévu', xNoSoc:'Pas de niveau de charge actuel : la journée entière est calculée comme avant, avant la première charge la batterie est supposée à moitié pleine',
      vVorl:'Provisoire, calculé depuis la réserve : après minuit, le proxy recalcule avec l’état de charge réel et ne charge que ce qui manque jusqu’à {z}.', vTeil:'Charger en partie est rentable : {k} quarts d’heure sur {m}. À {d} en moyenne à la décharge, charger est rentable jusqu’à {x} au plus, cette période coûte {c} en moyenne.', xL6:'La quantité complète n’est pas rentable. {n} quarts d’heure sur {m} ({e} kWh) rapportent le plus', vVoll:'Plus rien à charger : la batterie est déjà à « Charger jusqu’à » {z}.', wnoSoc:'Le niveau de charge des appareils manque encore, donc attendre (aucune décision économique possible). Le proxy le demande au Shelly.', wleer:'La batterie est à la réserve (niveau {s} %, réserve {r} %), rien à décharger. La zéro injection reste active, rien n’est bloqué.',
      xW:'Attente : {h} h. Pendant ce temps, le courant vient du réseau', xG:'Non pris en compte', xG1:'Niveau de charge réel, solaire et fonctions de protection. Seul l’essai à blanc tient compte du planning', xG2:'Le calcul porte toujours sur la journée entière dès 00:00, même si une partie est déjà passée',
      needAuf:'Les décisions ont besoin du prix final : saisir un supplément sous « Réglages ». Sinon presque tout est rentable sur le papier.',
      hAkku:'Batterie', kap:'Capacité de toutes les batteries (totale, 0–100 %)',
      gerS:'La réserve et la limite de charge viennent des appareils : {d}.', gerSNo:'Pas encore de données des appareils. Calcul avec 10 % de réserve.',
      gerW:'Puissance de charge vide = somme des appareils, {w} W ({d}). Une valeur limite la somme.', gerWNo:'Puissance de charge vide = somme des appareils. Pas encore de données, calcul avec 1200 W.',
      kurz:'Zone {z} · supplément {a} · batterie {k} kWh · {e} %', kurzAus:'Prix de l’électricité désactivé', vLeer:'Rien à charger : « Charger jusqu’à » {z} n’est pas au-dessus de la réserve des appareils.', vGr:'Limite fixe : {n} quarts d’heure coûtent au plus {x}, la charge y a lieu tant que la batterie a de la place.', vGr0:'Limite fixe : aucun quart d’heure ne coûte au plus {x}, pas de charge.', vWarn:'Attention : si tu décharges dès {e}, tu peux charger au plus à {r} ({e} × {y} % − {v}), sinon cela coûte plus cher. « Charger si prix ≤ » est réglé sur {x}.',
      hLaden:'Charge depuis le réseau', nlLbl:'Charger depuis le réseau si rentable', nlHint:'Charge aux heures les moins chères de la journée si l’écart de prix avec le soir couvre les pertes et l’usure, ou sous ta limite de prix fixe.',
      ziel:'Charger jusqu’à', ladeW:'Puissance de charge', ladeMax:'Charger si prix ≤ (prix final)', ladeMaxHint:'Vide = le calcul choisit la période la moins chère et ne charge que si c’est rentable. Avec une valeur = limite fixe : charge à chaque quart d’heure qui coûte au plus ce prix, jusqu’à « Charger jusqu’à » ou la limite de charge (maxSoc).',
      hLohnt:'Est-ce rentable ?', eff:'Rendement (charge + décharge)', wear:'Usure',
      spanF:'Charger est rentable jusqu’à prix de décharge × {e} % − {w} ct au plus. Exemple : si le courant coûte 40 ct à la décharge, charger est rentable jusqu’à {m} ct au plus.',
      hEntladen:'Décharge', spLbl:'Garder la batterie pour les heures chères', spHint:'Décharge seulement aux quarts d’heure les plus chers ou à partir de ta limite de prix fixe, sinon la batterie attend (réseau).',
      entMin:'Décharger si prix ≥ (prix final)', entW:'Puissance moyenne de décharge',
      entMinHint:'Vide = le calcul choisit les quarts d’heure les plus chers, autant que la batterie le permet. Avec une valeur = limite fixe : décharge à chaque quart d’heure qui coûte au moins ce prix, jusqu’à la réserve (minSoc).',
      entWHint:'Ce que ta maison consomme en moyenne aux heures chères. Cela détermine combien de temps la batterie tient.',
      eiT:'Aide : quand la décharge a-t-elle lieu ?',
      ei1:'La page prend les quarts d’heure les plus chers du jour, autant que la batterie peut en fournir. Elle s’arrête à la réserve (minSoc).',
      ei2:'« Décharger si prix ≥ » avec une valeur : la limite fixe s’applique à la place du calcul. Décharge à chaque quart d’heure qui coûte au moins ce prix, jusqu’à la réserve (minSoc), sinon la batterie attend.',
      ei3:'Hypothèse de l’aperçu : à minuit, la batterie est à moitié pleine. La quantité entière ne compte qu’après la charge depuis le réseau. Le solaire n’est pas compté.',
      eiB:'Exemple avec tes valeurs : après la charge, la batterie fournit environ {k} kWh. À {p} W, cela dure environ {h} heures, donc pour les {n} quarts d’heure les plus chers.',
      hRang:'Aide : qu’est-ce qui a priorité ?', ra1:'Protection : réserve, alerte froid, blocage tension, batterie pleine.', ra2:'Calibrage et réveil par grand froid.', ra3:'Prix ou planning, jamais les deux : avec « Piloter selon le prix » et « Commuter » activés, toutes les fenêtres du planning sont suspendues et le prix décide toute la journée. Sans « Commuter », seul l’essai à blanc tourne et le planning commute comme d’habitude.', ra4:'La commutation n’a lieu qu’avec « Commuter », sinon tout n’est qu’un aperçu. En mode prix, il n’y a que charger, décharger, attendre. S’il manque le prix, le supplément ou le niveau de charge, c’est attendre. Une modification à la main met le prix en pause pour tous les appareils, jusqu’au prochain changement du plan de prix ou jusqu’à la reprise ici.',
      lgC:'charger', lgD:'décharger', lgH:'attendre',
      plC:'{f}–{t} charge réseau · moy. {p}', plD:'{f}–{t} décharge · moy. {p}', plH:'La batterie attend {h} h', plD1:'plus {n} quarts d’heure isolés en décharge',
      plNone:'Aucune action selon le prix – la batterie fonctionne comme d’habitude.',
      pbSec:'Essai à blanc', pbTag:'ne commute rien', pbAct:'Maintenant : {a}',
      aC:'chargerait', aD:'déchargerait', aL:'zéro injection', aH:'attendrait', aN:'normal, comme sans prix', aOff:'essai désactivé',
      wnoDev:'Données des appareils (réserve, limite de charge) encore manquantes, donc attendre (aucune décision économique possible). Le proxy les demande au Shelly.', wtop0:'Un des quarts d’heure les plus chers de la journée ({e} ct).', whold0:'La batterie est gardée pour des quarts d’heure plus chers ({e} ct).', wholdT:'Jusqu’à {bis}, la charge de la batterie ne couvre que les {n} quarts d’heure les plus chers. Il y en a plus à {e} ct, les plus tôt sont choisis.', wnoAuf:'Aucun supplément saisi. Sans prix final, aucune décision économique, donc attendre.', wnoPrice:'Pas de prix pour maintenant, donc attendre (aucune décision économique possible).',
      wgL:'Le prix final {e} ct est au plus de {g} ct (« {LM} »).', wcalc:'La période la moins chère {f}–{t}, en moyenne {c} ct, est sous le prix de charge maximal utile de {m} ct.',
      wgE:'Le prix final {e} ct est d’au moins {g} ct (« {EM} »).', wtop:'Un des {n} quarts d’heure les plus chers jusqu’à {bis} que la charge de la batterie couvre ({e} ct).',
      wneg:'Prix de bourse négatif ({b} ct), donc pas de décharge.', wholdG:'Le prix final {e} ct est sous {g} ct (« {EM} »), la batterie attend.',
      wknapp:'{e} ct : garder ne vaut pas la peine. Les {n} quarts d’heure les plus chers jusqu’à {bis} coûtent à partir de {p} ct, moins de {v} ct de plus. La batterie alimente la maison (injection zéro).', whold:'{e} ct ne suffit pas : jusqu’à {bis}, la charge de la batterie ne couvre que les {n} quarts d’heure les plus chers, le moins cher coûte {p} ct.', wholdL:'{e} ct n’est pas rentable avant la charge : ce qui est déchargé maintenant devrait être rechargé ensuite pour {l} ct (prix de charge {c} ct ÷ rendement + usure). La charge est gardée pour plus tard.', wfree:'Pas de règle de prix pour maintenant, la batterie alimente la maison comme d’habitude (injection zéro).',
      zOff:'Aucun planning actif. Avec « Commuter », cette décision de prix serait appliquée.', zOffN:'Aucun planning actif.', zSp:'{s} en cours et prioritaire, la décision de prix ne serait pas appliquée.',
      zWin:'La fenêtre du planning « {m} » est suspendue, le prix est prioritaire (prix ou planning).', zWinA:'La fenêtre du planning « {m} » est en cours et prioritaire, la décision de prix ne serait pas appliquée.', zAbwA:'Le prix aurait décidé autrement.', zAbw:'La fenêtre aurait décidé autrement.',
      zOutN:'Planning : pas de fenêtre en ce moment, « {m} » s’applique.', zWinP:'La fenêtre du planning « {m} » est en cours et commande. Avec « Commuter », elle serait suspendue et la décision de prix s’appliquerait.', zOut:'Le planning continue de commander : pas de fenêtre en ce moment, « {m} » s’applique. Avec « Commuter », la décision de prix s’appliquerait à la place.',
      mzero:'Injection zéro', mfixed:'Décharge fixe', mcharge:'Charge', mlocked:'Bloqué', spcalib:'Calibrage automatique', spcold:'Réveil par grand froid',
      swLbl:'Commuter', swHint:'Mode test (expérimental), à surveiller. Le proxy applique les décisions : il charge, autorise ou bloque la décharge, pour tous les appareils surveillés par le watchdog. Les fenêtres du planning sont suspendues. Désactivé : essai à blanc seulement.',
      pbSwOn:'« Commuter » est activé, en vigueur : {m}.', pbSwOff:'« Commuter » est désactivé.',
      pbLogT:'Changements des dernières 24 h ({n})', pbSet:'Réglage modifié : {l}', pbLogNone:'Pas encore de changement.', pbDl:'Télécharger le journal des décisions (14 jours) ↓',
      pbHint:'Toutes les 30 s, le proxy vérifie ce qu’il ferait maintenant selon le prix et note chaque changement avec sa raison. Rien n’est commuté.',
      xPbH:'Essai à blanc (réglages enregistrés)', xPbN:'Pas encore de décision, le proxy vérifie toutes les 30 s.',
      vOk:'Charger est rentable : à {d} en moyenne à la décharge, charger est rentable jusqu’à {x} au plus. La période la moins chère coûte {c} en moyenne.', vNo:'Charger n’est pas rentable : à {d} en moyenne à la décharge, charger est rentable jusqu’à {x} au plus. La période la moins chère coûte {c} en moyenne.',
      vNoD:'Charger n’est pas rentable : après la période la moins chère (moy. {c}), il ne reste aucun quart d’heure pour décharger.', vOffD:'Calcul : après la période la moins chère (moy. {c}), il ne reste aucun quart d’heure pour décharger.', xGd:'Après la période la moins chère, il ne reste aucun quart d’heure pour décharger', vOff:'Calcul : à {d} en moyenne à la décharge, charger est rentable jusqu’à {x} au plus. La période la moins chère coûte {c} en moyenne.', }
  };
  // Hilfe je Einstellung: Schluessel = q_ + Feld-ID ohne p_
  var TQ = {
    de: { help:'Hilfe: {f}',
      q_en:'Schaltet den Abruf der Börsenpreise ein. Aus: Der Proxy fragt nichts im Internet ab, und die Seite zeigt keine Preise.',
      hiT:'Hilfe: Wann wird geladen?',
      hi1:'Die Seite sucht den billigsten zusammenhängenden Zeitraum ab jetzt, mit den Preisen für morgen auch über Mitternacht. Er ist so lang, dass der Akku vom jetzigen Ladestand bis „Laden bis“ kommt (morgen: von der Reserve).',
      hi2:'Aus den teuersten Stunden danach ergibt sich, bis zu welchem Preis Laden lohnt: ihr Preis abzüglich Verluste und Verschleiß. Kostet der Zeitraum höchstens so viel, wird geladen. Lohnt die volle Menge nicht, wird die Teilmenge mit dem größten Gewinn geladen.',
      hi3:'„Laden bei höchstens“ leer: Es zählt nur diese Rechnung. Mit Wert gilt stattdessen die feste Grenze, die Rechnung steht dann nur noch zur Information da.',
      hi4:'Empfehlung Wirkungsgrad: 81 % (90 % beim Laden × 90 % beim Entladen). Besser geht es kaum. Feld leer = 81 %.',
      hiB:'Beispiel mit {e} % Wirkungsgrad und {w} ct Verschleiß: Kostet der Strom später 40 ct, lohnt Laden bis höchstens {m} ct. Steht „Laden bei höchstens“ auf 30 ct, gilt stattdessen diese feste Grenze: Geladen wird in jeder Viertelstunde bis 30 ct.',
      q_lohnt:'Gerechnet mit deinen Werten: {e} % Wirkungsgrad und {w} ct Verschleiß, beides änderbar unter „{h}“. Akkugröße, Lade- und Entladeleistung bestimmen, wie viele Viertelstunden zählen. Alle Preise sind Endpreise.',
      q_bzn:'Das Marktgebiet, für das die Börse den Preis festlegt. Wähle das Land, in dem dein Stromzähler hängt. Beim Wechsel holt der Proxy die Preise neu.',
      q_auf:'Alles, was dein Tarif zum Börsenpreis dazurechnet, ohne MwSt. Höherer Aufschlag = höherer Endpreis. Leer = nur Börsenpreis, dann gibt es auch keine Entscheidungen.',
      q_mwst:'Kommt auf Börsenpreis und Aufschlag obendrauf. Deutschland 19 %, Österreich 20 %.',
      q_aktiv:'Ein: Die Seite zeigt unter jedem Tag, wann der Akku laden, entladen oder warten würde, und der Probelauf meldet, was der Proxy jetzt tun würde. Geschaltet wird erst mit „Schalten“. Aus: keine Vorschau, kein Probelauf.',
      q_schalten:'Ein: Der Proxy schaltet nach Preis. Laden mit der eingestellten Leistung, auf die Geräte im Verhältnis ihrer Höchstleistung verteilt. Warten sperrt das Entladen, der Strom kommt dann aus dem Netz. Änderst du etwas von Hand, pausiert der Preis für alle Geräte bis zum nächsten Wechsel des Preisplans oder bis du ihn hier fortsetzt. Aus: Laden wird beendet, Entladen freigegeben, danach gilt wieder der Zeitplan.',
      q_kap_kwh:'Wie viel Energie alle Akkus zusammen speichern, von 0 bis 100 % (z. B. 2 Akkus mit je 1,92 kWh = 3,84 kWh). Nicht nur den nutzbaren Teil eintragen: Die Rechnung zieht die Reserve (minSoc) je Gerät selbst ab. Größer = die Rechnung plant mehr Viertelstunden zum Laden und Entladen ein.',
      q_netz_laden:'Ein: Die Vorschau plant Laden aus dem Netz, wenn es sich rechnet oder der Preis unter deiner festen Grenze liegt. Aus: Geladen wird nur mit Solarstrom. Die Rechnung siehst du trotzdem.',
      q_ziel_soc:'Bis zu diesem Ladestand wird aus dem Netz geladen. Niedriger = kürzer laden, und es bleibt Platz für Solarstrom.',
      q_lade_w:'Leistung aller Geräte zusammen beim Laden aus dem Netz. Leer = jedes Gerät lädt mit seiner Max-Leistung. Höher = kürzer laden und die billigsten Viertelstunden besser treffen. Niedriger = längeres Laden, oft zu einem höheren Durchschnittspreis.',
      q_lade_max_ct:'Feste Preisgrenze fürs Laden aus dem Netz: Jede Viertelstunde, die höchstens so viel kostet, wird zum Laden genutzt, ob sich das rechnet oder nicht. Leer = die Rechnung entscheidet.',
      q_wirkungsgrad:'Was nach Laden und Entladen übrig bleibt: Bei 81 % werden aus 1 kWh noch 0,81 kWh. Leer = 81 % (90 % × 90 %). Niedriger = der Preisunterschied muss größer sein, damit sich Laden lohnt.',
      q_verschleiss_ct:'Was jede kWh den Akku an Lebensdauer kostet. Faustregel: Akkupreis ÷ (Kapazität × Ladezyklen), z. B. 600 € ÷ (2 kWh × 6000) = 5 ct. Höher = es wird seltener geladen. 0 = nicht mitrechnen.',
      q_sparen:'Ein: Der Akku entlädt nur in den teuersten Viertelstunden oder ab deiner festen Preisgrenze, sonst kommt der Strom aus dem Netz. Aus: Er entlädt wie gewohnt, sobald das Haus Strom braucht.',
      q_entlade_min_ct:'Feste Preisgrenze fürs Entladen: In jeder Viertelstunde, die mindestens so viel kostet, entlädt der Akku, sonst wartet er. Leer = die Rechnung wählt die teuersten Viertelstunden. Wirkt nur mit „Akku für teure Stunden aufheben“.',
      q_entlade_w:'Was dein Haus in den teuren Stunden im Schnitt aus dem Akku zieht. Daraus rechnet die Seite, wie lange er reicht. Niedriger = mehr Viertelstunden zum Entladen. Die Geräte werden dadurch nicht begrenzt.' },
    en: { help:'Help: {f}',
      q_en:'Switches on fetching the exchange prices. Off: the proxy queries nothing on the internet and the page shows no prices.',
      hiT:'Help: When does it charge?',
      hi1:'The page looks for the cheapest continuous period from now, with tomorrow’s prices also across midnight. It is long enough to charge the battery from the current charge level to “Charge to” (tomorrow: from the reserve).',
      hi2:'The most expensive hours after it determine up to which price charging pays: their price minus losses and wear. If the period costs at most that much, it charges. If the full amount does not pay off, the part with the largest gain is charged.',
      hi3:'“Charge at or below” empty: only this calculation counts. With a value the fixed limit applies instead, the calculation is then only shown for information.',
      hi4:'Recommended efficiency: 81 % (90 % when charging × 90 % when discharging). It hardly gets better. Empty field = 81 %.',
      hiB:'Example with {e} % efficiency and {w} ct wear: if power later costs 40 ct, charging pays up to at most {m} ct. If “Charge at or below” is set to 30 ct, this fixed limit applies instead: charging in every quarter hour up to 30 ct.',
      q_lohnt:'Calculated with your values: {e} % efficiency and {w} ct wear, both can be changed under “{h}”. Battery size, charging and discharge power determine how many quarter hours count. All prices are final prices.',
      q_bzn:'The market area for which the exchange sets the price. Choose the country your electricity meter is in. After a change the proxy fetches the prices again.',
      q_auf:'Everything your tariff adds to the exchange price, without VAT. Higher surcharge = higher final price. Empty = exchange price only, and then there are no decisions either.',
      q_mwst:'Added on top of exchange price and surcharge. Germany 19 %, Austria 20 %.',
      q_aktiv:'On: below each day the page shows when the battery would charge, discharge or wait, and the trial run reports what the proxy would do now. Switching only starts with “Switch”. Off: no preview, no trial run.',
      q_schalten:'On: the proxy switches by price. It charges with the power you set, shared between the devices in proportion to their maximum power. Waiting blocks discharging, the power then comes from the grid. If you change something by hand, the price pauses for all devices until the next change of the price plan or until you resume it here. Off: charging is stopped, discharging is allowed, then the schedule applies again.',
      q_kap_kwh:'How much energy all batteries store together, from 0 to 100 % (e.g. 2 batteries with 1.92 kWh each = 3.84 kWh). Do not enter only the usable part: the calculation subtracts the reserve (minSoc) of each device itself. Larger = the calculation plans more quarter hours for charging and discharging.',
      q_netz_laden:'On: the preview plans charging from the grid when it pays off or the price is below your fixed limit. Off: only solar power charges the battery. You still see the calculation.',
      q_ziel_soc:'Charging from the grid goes up to this level. Lower = shorter charging, and room remains for solar power.',
      q_lade_w:'Power of all devices together when charging from the grid. Empty = each device charges with its maximum power. Higher = shorter charging that hits the cheapest quarter hours better. Lower = longer charging, often at a higher average price.',
      q_lade_max_ct:'Fixed price limit for charging from the grid: every quarter hour that costs at most this much is used for charging, whether it pays off or not. Empty = the calculation decides.',
      q_wirkungsgrad:'What is left after charging and discharging: at 81 %, 1 kWh becomes 0.81 kWh. Empty = 81 % (90 % × 90 %). Lower = the price difference must be larger for charging to pay off.',
      q_verschleiss_ct:'What each kWh costs in battery life. Rule of thumb: battery price ÷ (capacity × charge cycles), e.g. €600 ÷ (2 kWh × 6000) = 5 ct. Higher = charging happens less often. 0 = not included.',
      q_sparen:'On: the battery discharges only in the most expensive quarter hours or from your fixed price limit, otherwise power comes from the grid. Off: it discharges as usual whenever the house needs power.',
      q_entlade_min_ct:'Fixed price limit for discharging: in every quarter hour that costs at least this much the battery discharges, otherwise it waits. Empty = the calculation picks the most expensive quarter hours. Only works with “Save the battery for expensive hours”.',
      q_entlade_w:'What your house draws from the battery on average in the expensive hours. From this the page works out how long it lasts. Lower = more quarter hours of discharging. It does not limit the devices.' },
    fr: { help:'Aide : {f}',
      q_en:'Active la récupération des prix de bourse. Désactivé : le proxy n’interroge rien sur Internet et la page n’affiche aucun prix.',
      hiT:'Aide : quand la charge a-t-elle lieu ?',
      hi1:'La page cherche la période continue la moins chère à partir de maintenant, avec les prix de demain aussi au-delà de minuit. Elle est assez longue pour charger la batterie du niveau actuel jusqu’à « Charger jusqu’à » (demain : depuis la réserve).',
      hi2:'Les heures les plus chères qui suivent déterminent jusqu’à quel prix charger est rentable : leur prix moins les pertes et l’usure. Si la période coûte au plus autant, la charge a lieu. Si la quantité complète n’est pas rentable, la partie au gain le plus élevé est chargée.',
      hi3:'« Charger si prix ≤ » vide : seul ce calcul compte. Avec une valeur, la limite fixe s’applique à la place, le calcul n’est plus affiché qu’à titre d’information.',
      hi4:'Rendement recommandé : 81 % (90 % à la charge × 90 % à la décharge). On peut difficilement faire mieux. Champ vide = 81 %.',
      hiB:'Exemple avec {e} % de rendement et {w} ct d’usure : si le courant coûte ensuite 40 ct, charger est rentable jusqu’à {m} ct au plus. Si « Charger si prix ≤ » est réglé sur 30 ct, cette limite fixe s’applique à la place : charge à chaque quart d’heure jusqu’à 30 ct.',
      q_lohnt:'Calculé avec tes valeurs : {e} % de rendement et {w} ct d’usure, modifiables sous « {h} ». La taille de la batterie et les puissances de charge et de décharge déterminent combien de quarts d’heure comptent. Tous les prix sont des prix finaux.',
      q_bzn:'La zone de marché pour laquelle la bourse fixe le prix. Choisis le pays où se trouve ton compteur. Après un changement, le proxy récupère à nouveau les prix.',
      q_auf:'Tout ce que ton tarif ajoute au prix de bourse, hors TVA. Supplément plus élevé = prix final plus élevé. Vide = prix de bourse seul, et donc aucune décision.',
      q_mwst:'S’ajoute au prix de bourse et au supplément. Allemagne 19 %, Autriche 20 %.',
      q_aktiv:'Activé : la page montre sous chaque jour quand la batterie chargerait, déchargerait ou attendrait, et l’essai à blanc indique ce que le proxy ferait maintenant. La commutation ne commence qu’avec « Commuter ». Désactivé : ni aperçu, ni essai à blanc.',
      q_schalten:'Activé : le proxy commute selon le prix. Il charge avec la puissance réglée, répartie entre les appareils en proportion de leur puissance maximale. Attendre bloque la décharge, l’électricité vient alors du réseau. Si vous modifiez quelque chose à la main, le prix est en pause pour tous les appareils, jusqu’au prochain changement du plan de prix ou jusqu’à la reprise ici. Désactivé : la charge est arrêtée, la décharge autorisée, puis le planning s’applique de nouveau.',
      q_kap_kwh:'L’énergie que toutes les batteries stockent ensemble, de 0 à 100 % (p. ex. 2 batteries de 1,92 kWh = 3,84 kWh). Ne pas saisir seulement la partie utile : le calcul déduit lui-même la réserve (minSoc) de chaque appareil. Plus grand = le calcul prévoit plus de quarts d’heure de charge et de décharge.',
      q_netz_laden:'Activé : l’aperçu prévoit une charge depuis le réseau si elle est rentable ou si le prix est sous ta limite fixe. Désactivé : seul le solaire charge la batterie. Le calcul reste affiché.',
      q_ziel_soc:'La charge depuis le réseau va jusqu’à ce niveau. Plus bas = charge plus courte, et il reste de la place pour le solaire.',
      q_lade_w:'Puissance de tous les appareils ensemble pendant la charge depuis le réseau. Vide = chaque appareil charge à sa puissance maximale. Plus haut = charge plus courte, mieux placée sur les quarts d’heure les moins chers. Plus bas = charge plus longue, souvent à un prix moyen plus élevé.',
      q_lade_max_ct:'Limite de prix fixe pour la charge depuis le réseau : chaque quart d’heure qui coûte au plus ce prix sert à charger, rentable ou non. Vide = le calcul décide.',
      q_wirkungsgrad:'Ce qui reste après charge et décharge : à 81 %, 1 kWh devient 0,81 kWh. Vide = 81 % (90 % × 90 %). Plus bas = l’écart de prix doit être plus grand pour que la charge soit rentable.',
      q_verschleiss_ct:'Ce que chaque kWh coûte en durée de vie de la batterie. Règle simple : prix de la batterie ÷ (capacité × cycles), p. ex. 600 € ÷ (2 kWh × 6000) = 5 ct. Plus haut = charge moins fréquente. 0 = non compté.',
      q_sparen:'Activé : la batterie décharge seulement aux quarts d’heure les plus chers ou à partir de ta limite de prix fixe, sinon le courant vient du réseau. Désactivé : elle décharge comme d’habitude dès que la maison a besoin de courant.',
      q_entlade_min_ct:'Limite de prix fixe pour la décharge : à chaque quart d’heure qui coûte au moins ce prix, la batterie décharge, sinon elle attend. Vide = le calcul choisit les quarts d’heure les plus chers. Agit seulement avec « Garder la batterie pour les heures chères ».',
      q_entlade_w:'Ce que ta maison tire en moyenne de la batterie aux heures chères. La page en déduit combien de temps elle tient. Plus bas = plus de quarts d’heure de décharge. Les appareils ne sont pas limités.' }
  };
  Object.keys(TQ).forEach(function(l){ Object.keys(TQ[l]).forEach(function(k){ T[l][k] = TQ[l][k]; }); });
  var ZN = { 'DE-LU':'Deutschland/Luxemburg', 'AT':'Österreich', 'CH':'Schweiz', 'NL':'Niederlande', 'BE':'Belgien', 'FR':'Frankreich',
    'CZ':'Tschechien', 'PL':'Polen', 'DK1':'Dänemark West', 'DK2':'Dänemark Ost', 'HU':'Ungarn', 'SI':'Slowenien',
    'IT-NORTH':'Norditalien', 'NO2':'Norwegen Süd', 'SE4':'Schweden Süd' };
  var EUR = { 'DE-LU':1, 'AT':1, 'NL':1, 'BE':1, 'FR':1, 'SI':1, 'IT-NORTH':1 };
  var lang = 'en';
  try { var sv = localStorage.getItem('zendash_lang'); if (T[sv]) lang = sv; else throw 0; }
  catch (e) { var nl = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || ''];
    for (var li = 0; li < nl.length; li++) { var b = String(nl[li] || '').slice(0, 2).toLowerCase(); if (T[b]) { lang = b; break; } } }
  document.documentElement.setAttribute('lang', lang);
  var L = T[lang];
  function t(k, p){ var s = L[k] || T.de[k] || k; if (p) Object.keys(p).forEach(function(n){ s = s.split('{' + n + '}').join(p[n]); }); return s; }
  function $(id){ return document.getElementById(id); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  document.querySelectorAll('[data-t]').forEach(function(el){ el.textContent = t(el.getAttribute('data-t')); });
  // Ueberschrift und Seitentitel in der gewaehlten Sprache; "|" trennt die Farben (ab 8.2.0)
  var ttl = t('ttl').split('|');
  $('ttl').innerHTML = esc(ttl[0]) + '<span>' + esc(ttl[1]) + '</span>'; document.title = 'Zendure Grid · ' + ttl.join('');
  // "?" neben jede Einstellung setzen; ein gemeinsamer Hinweis fuer alle
  var tip = $('tip'), tipBtn = null, tipFest = false, tipWeg = null, werte = {};
  function tipZu(){ clearTimeout(tipWeg); if (tipBtn) tipBtn.removeAttribute('aria-describedby'); tipBtn = null; tipFest = false; tip.hidden = true; }
  function tipOrt(){
    var r = tipBtn.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight, W = document.documentElement.clientWidth;
    if (r.bottom < 0 || r.top > window.innerHeight) return tipZu();
    tip.style.left = Math.max(12, Math.min(r.left + r.width / 2 - w / 2, W - w - 12)) + 'px';
    tip.style.top = Math.max(8, r.bottom + 8 + h > window.innerHeight && r.top - 8 - h >= 0 ? r.top - 8 - h : r.bottom + 8) + 'px';
  }
  function tipAuf(b, fest){
    clearTimeout(tipWeg);
    if (tipBtn !== b) { tipZu(); tipBtn = b; b.setAttribute('aria-describedby', 'tip'); tip.textContent = t(b.getAttribute('data-q'), werte); tip.style.left = tip.style.top = '0'; tip.hidden = false; tipOrt(); }
    tipFest = !!fest;
  }
  function tipGleichZu(){ if (tipFest) return; clearTimeout(tipWeg); tipWeg = setTimeout(tipZu, 200); }
  function tipAn(lab, id){
    var b = document.createElement('button'); b.type = 'button'; b.className = 'q'; b.textContent = '?';
    b.setAttribute('data-q', 'q_' + id.replace(/^p_/, '')); b.setAttribute('aria-label', t('help', { f:lab.textContent }));
    if (lab.tagName === 'LABEL') { var z = document.createElement('div'); z.className = 'lb'; lab.parentNode.insertBefore(z, lab); z.appendChild(lab); }
    lab.insertAdjacentElement('afterend', b);
    tipHoert(b, [lab, b]);
  }
  function tipHoert(b, els){
    els.forEach(function(x){
      x.addEventListener('pointerenter', function(e){ if (e.pointerType === 'mouse' && !tipFest) tipAuf(b); });
      x.addEventListener('pointerleave', function(e){ if (e.pointerType === 'mouse') tipGleichZu(); }); });
    b.addEventListener('focus', function(){ if (b.matches(':focus-visible')) tipAuf(b); });
    b.addEventListener('blur', function(){ if (tipBtn === b) tipZu(); });
    b.addEventListener('click', function(){ if (tipBtn === b && tipFest) tipZu(); else tipAuf(b, true); });
  }
  document.querySelectorAll('label[for]').forEach(function(x){ tipAn(x, x.getAttribute('for')); });
  document.querySelectorAll('.sw-btn').forEach(function(x){ tipAn($(x.getAttribute('aria-labelledby')), x.id); });
  tip.addEventListener('pointerenter', function(){ clearTimeout(tipWeg); });
  tip.addEventListener('pointerleave', tipGleichZu);
  document.addEventListener('keydown', function(e){ if (e.key === 'Escape') tipZu(); });
  // P zurueck zum Dashboard (wie das Dashboard mit P hierher, ab 8.10.0). Nicht beim Tippen, nicht mit Strg/Alt/Cmd
  document.addEventListener('keydown', function(e){
    if (e.ctrlKey || e.altKey || e.metaKey || e.repeat || e.isComposing) return;
    var tg = e.target;
    if (tg && (tg.isContentEditable || (tg.closest && tg.closest('input, textarea, select')))) return;
    if ((e.key || '').toLowerCase() === 'p') { e.preventDefault(); location.href = $('back').href; }
  });
  document.addEventListener('pointerdown', function(e){ if (tipBtn && !e.target.closest('.q, #tip')) tipZu(); });
  ['scroll', 'resize'].forEach(function(x){ window.addEventListener(x, function(){ if (tipBtn) tipOrt(); }, { passive:true }); });
  var nf = new Intl.NumberFormat(lang, { minimumFractionDigits:1, maximumFractionDigits:1 });
  var nf0 = new Intl.NumberFormat(lang, { maximumFractionDigits:1 });
  function ct(v){ return v == null ? '–' : nf.format(Math.abs(v) < 0.05 ? 0 : v); }   // nie „-0,0“
  function hm(iso){ return String(iso || '').slice(11, 16); }
  function plus15(iso){ var h = +iso.slice(11, 13), m = +iso.slice(14, 16) + 15; if (m >= 60) { m -= 60; h = (h + 1) % 24; }
    return (h < 10 ? '0' : '') + h + ':' + (m < 10 ? '0' : '') + m; }

  var S = null, nach = 0, mode = 'e', sel = { day:null, i:-1 }, dirty = false;
  // Gewünschte Ansicht: letzte Auswahl im Browser, sonst Endpreis. Ohne Aufschlag zeigt render() trotzdem Börse.
  var wahl = 'e';
  try { if (localStorage.getItem('zendash_preis_modus') === 'b') wahl = 'b'; } catch(e){}
  function endp(b){ if (!S || S.aufschlag_ct == null || b == null) return null; return (b + S.aufschlag_ct) * (1 + S.mwst / 100); }
  function val(b){ return mode === 'e' ? endp(b) : b; }

  function color(p, lo, hi){
    if (p < 0) return 'var(--p-neg)';
    var f = hi > lo ? (p - lo) / (hi - lo) : 0;
    return f < 1/3 ? 'var(--p-lo)' : f < 2/3 ? 'var(--p-mid)' : 'var(--p-hi)';
  }

  function renderDay(key, box){
    // offener Hinweis uebersteht das Neuzeichnen
    var war = tipBtn && box.contains(tipBtn), fest = tipFest, fokus = war && document.activeElement === tipBtn;
    if (war) tipZu();
    var D = S[key], title = t(key === 'today' ? 'today' : 'tomorrow');
    var dstr = new Date(D.date + 'T12:00:00').toLocaleDateString(lang, { weekday:'short', day:'numeric', month:'short' });
    var head = '<div class="day-head"><span class="d">' + esc(title) + ' <span class="hint" style="display:inline">' + esc(dstr) + '</span></span><span class="hint">' + esc(t('perKwh')) + '</span></div>';
    if (!D.prices.length) {
      var msg = key === 'today' ? t('noData') : t('tomorrowWait', { f:S.try_from });
      if (S.next_try_s != null && S.next_try_s > 0) msg += ' ' + t('tomorrowNext', { m:Math.ceil(S.next_try_s / 60) });
      box.innerHTML = head + '<div class="empty">' + esc(msg) + '</div>';
      return;
    }
    var vals = D.prices.map(function(e){ return val(e[1]); });
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
    var top = Math.max(hi, 0), bot = Math.min(lo, 0), span = (top - bot) || 1;
    var nowIso = S.now, html = head + '<div class="chart" id="ch_' + key + '">';
    var step = span > 100 ? 50 : span > 20 ? 10 : span > 8 ? 5 : 2;   // ct
    for (var g = Math.ceil(bot / step) * step; g <= top; g += step) {
      html += '<div class="gl' + (g === 0 ? ' z' : '') + '" style="bottom:' + ((g - bot) / span * 100) + '%"><span class="num">' + g + '</span></div>';
    }
    D.prices.forEach(function(e, i){
      var v = vals[i], y0 = (0 - bot) / span * 100, h = Math.abs(v) / span * 100;
      var st = v >= 0 ? 'bottom:' + y0 + '%;height:' + Math.max(h, 0.8) + '%' : 'bottom:' + (y0 - h) + '%;height:' + h + '%';
      var past = key === 'today' && plus15(e[0]) <= hm(nowIso) && plus15(e[0]) !== '00:00';
      html += '<div class="bar' + (past ? ' past' : '') + (sel.day === key && sel.i === i ? ' sel' : '') + '" data-d="' + key + '" data-i="' + i + '">' +
        '<i style="' + st + ';background:' + color(v, lo, hi) + '"></i></div>';
    });
    if (key === 'today' && S.current) {
      var idx = -1; D.prices.forEach(function(e, i){ if (e[0] === S.current.from) idx = i; });
      if (idx >= 0) html += '<div class="nowline" style="left:calc(' + ((idx + 0.5) / D.prices.length * 100) + '% - 1px)"></div>';
    }
    var pl = planDay(D);
    html += '</div>' + (pl ? '<div class="strip">' + pl.cls.map(function(c){ return '<b class="' + c + '"></b>'; }).join('') + '</div>' : '') + '<div class="axis num"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div>';
    var pk = '';
    if (sel.day === key && sel.i >= 0 && D.prices[sel.i]) {
      var e = D.prices[sel.i];
      pk = t('pick', { f:hm(e[0]), t:plus15(e[0]), b:ct(e[1]) + ' ' + t('perKwh') }) + (endp(e[1]) != null ? t('pickE', { e:ct(endp(e[1])) + ' ' + t('perKwh') }) : '');
    }
    html += '<div class="pick">' + esc(pk) + '</div>';
    var s = D.stats, avg = mode === 'e' ? endp(s.avg) : s.avg;
    html += '<div class="stats">' +
      '<div><div class="k">' + esc(t('sMin')) + '</div><div class="v num">' + ct(val(s.min)) + '</div><div class="t num">' + hm(s.minAt) + '</div></div>' +
      '<div><div class="k">' + esc(t('sMax')) + '</div><div class="v num">' + ct(val(s.max)) + '</div><div class="t num">' + hm(s.maxAt) + '</div></div>' +
      '<div><div class="k">' + esc(t('sAvg')) + '</div><div class="v num">' + ct(avg) + '</div><div class="t">' + esc(t('perKwh')) + '</div></div>' +
      '<div><div class="k">' + esc(t('sNeg')) + '</div><div class="v num">' + s.negative + '</div><div class="t">' + esc(t('sNegN', { n:'' }).trim()) + '</div></div>' +
      '</div>';
    if (pl) html += planHtml(pl);
    box.innerHTML = html;
    var qb = box.querySelector('.q');
    if (qb) { tipHoert(qb, [qb]); if (fokus) qb.focus(); if (war) tipAuf(qb, fest); }
  }


  var PB = ['aktiv','netz_laden','sparen','schalten'];
  var PN = ['kap_kwh','ziel_soc','lade_w','lade_max_ct','wirkungsgrad','verschleiss_ct','entlade_min_ct','entlade_w'];
  var PO = { lade_w:1, lade_max_ct:1, entlade_min_ct:1, wirkungsgrad:1 };
  function wg(P){ return P.wirkungsgrad == null ? 81 : P.wirkungsgrad; }   // leer = 81 % (ab 8.7.0)
  function formPlan(){
    var P = {};
    PB.forEach(function(k){ P[k] = $('p_' + k).getAttribute('aria-checked') === 'true'; });
    PN.forEach(function(k){ var v = $('p_' + k).value.trim().replace(',', '.'); P[k] = v === '' ? (PO[k] ? null : (S.plan || {})[k]) : Number(v); });
    return P;
  }
  function formAuf(){ var a = $('auf').value.trim().replace(',', '.'); return a === '' ? null : Number(a); }
  function formMwst(){ var m = $('mwst').value.trim().replace(',', '.'); return m === '' ? 0 : Number(m); }
  function ep(b){ var a = formAuf(); return a == null || isNaN(a) ? null : (b + a) * (1 + formMwst() / 100); }
  function hmOf(D, i){ return i >= D.prices.length ? '24:00' : hm(D.prices[i][0]); }
  // ab 8.7.3: Ende hinter Mitternacht (Laden von heute laeuft in den naechsten Tag)
  function hmX(D, i){
    var L = D.prices.length, M2 = S && S.tomorrow && D === S.today ? S.tomorrow.prices : null;
    if (i > L && M2 && M2.length) { var k = i - L; return t('mU', { u:k < M2.length ? hm(M2[k][0]) : '24:00' }); }
    return hmOf(D, i);
  }
  function ranges(cls, c){ var r = [], st = -1;
    for (var i = 0; i <= cls.length; i++) { if (cls[i] === c) { if (st < 0) st = i; } else if (st >= 0) { r.push([st, i]); st = -1; } } return r; }
  function avg(a){ return a.length ? a.reduce(function(x, y){ return x + y; }, 0) / a.length : null; }

  // Ladeleistung und Hub aus den Geraeten (config_api); ohne Daten 1200 W und 10 % Reserve.
  // Die Kapazitaet je Geraet ist nicht bekannt, deshalb zaehlt der mittlere Hub.
  function geraete(P){
    var d = (S.devices || []).filter(function(x){ return x.maxInputPower > 0; });
    var sum = d.reduce(function(a, x){ return a + x.maxInputPower; }, 0);
    return { d:d, sum:sum, w:P.lade_w == null ? (sum || 1200) : (sum ? Math.min(P.lade_w, sum) : P.lade_w),
      hub:d.length ? avg(d.map(function(x){ return Math.max(0, Math.min(P.ziel_soc, x.maxSoc) - x.minSoc); })) : Math.max(0, P.ziel_soc - 10) };
  }

  function nEntladen(kwh, P){ return Math.max(1, Math.ceil(kwh / (P.entlade_w / 1000) * 4)); }

  // Vorschau: was der Akku an diesem Tag nach Preis tun wuerde. Gerechnet wird
  // im Proxy (plan_day in preise.py, ab 8.5.0), hier entstehen nur die Texte.
  var PL = {}, plT = null, plN = 0;
  function requestPlan(){
    clearTimeout(plT);
    plT = setTimeout(function(){
      var nr = ++plN;
      fetch('prices/plan', { method:'POST', headers:{ 'Content-Type':'application/json' },
        body:JSON.stringify({ plan:formPlan(), aufschlag_ct:formAuf(), mwst:formMwst() }) })
        .then(function(r){ return r.json(); })
        .then(function(j){ if (nr !== plN || !j) return;
          if (j.ok) { PL = j.plans || {}; render(); } else { $('msg').className = 'msg err'; $('msg').textContent = j.error || '?'; } })
        .catch(function(){});
    }, 150);
  }
  function planDay(D){
    var R = PL[D.date], n = D.prices.length;
    if (!R || R.cls.length !== n) return null;
    var P = formPlan(), cls = R.cls, e = D.prices.map(function(x){ return ep(x[1]); });
    var c = function(v){ return ct(v) + ' ct'; }, v = R.verdict;
    var verdict = [v === 'vGr' || v === 'vOk' || v === 'vTeil' || v === 'vVorM' ? 'ok' : v === 'vOff' || v === 'vOffD' || v === 'vVoll' ? '' : 'no',
      t(v, { z:nf0.format(P.ziel_soc) + ' %', n:R.nG, k:R.nC, m:R.nFull, x:c(v === 'vGr' || v === 'vGr0' ? P.lade_max_ct : R.maxLade), c:c(v === 'vVorM' ? R.mAvg : R.bestAvg), d:c(R.dAvg),
      f:R.mAb != null ? hmOf(D, R.mAb) : '', u:R.mAb != null ? hmX(D, R.mBis) : '' })];
    // Ab 9.1.2: Die Menge fuer morgen ist ab der Reserve geschaetzt, nachts gilt der echte Ladestand
    if (R.mode === 'next' && R.nC > 0 && (v === 'vOk' || v === 'vTeil')) verdict[1] += ' ' + t('vVorl', { z:nf0.format(P.ziel_soc) + ' %' });
    if (R.warn) verdict[1] += ' ' + t('vWarn', { e:c(P.entlade_min_ct), r:c(P.entlade_min_ct * R.eta - P.verschleiss_ct), x:c(P.lade_max_ct),
      y:nf0.format(wg(P)), v:nf.format(P.verschleiss_ct) + ' ct' });
    var items = [];
    ranges(cls, 'c').forEach(function(g){ items.push(['c', g[0], t('plC', { f:hmOf(D, g[0]), t:hmOf(D, g[1]), p:ct(avg(e.slice(g[0], g[1]))) + ' ct' })]); });
    var dr = ranges(cls, 'd').filter(function(g){ return g[1] - g[0] >= 2; });
    dr.forEach(function(g){ items.push(['d', g[0], t('plD', { f:hmOf(D, g[0]), t:hmOf(D, g[1]), p:ct(avg(e.slice(g[0], g[1]))) + ' ct' })]); });
    var nd1 = cls.filter(function(q){ return q === 'd'; }).length - dr.reduce(function(a, g){ return a + g[1] - g[0]; }, 0);
    if (nd1) items.push(['d', n, t('plD1', { n:nd1 })]);
    items.sort(function(x, y){ return x[1] - y[1]; });
    var nh = cls.filter(function(q){ return q === 'h'; }).length;
    if (nh) items.push(['h', n, t('plH', { h:nf.format(nh / 4) })]);
    return { cls:cls, items:items, verdict:verdict, x:{ P:P, e:e, eIn:R.eIn, nC:R.nC, best:R.best, bestAvg:R.bestAvg, nD:R.nD, nHalf:R.nHalf,
      nAfter:R.nAfter, dAvg:R.dAvg, maxLade:R.maxLade, worth:R.worth, gL:P.lade_max_ct, gE:P.entlade_min_ct, nG:R.nG, eta:R.eta, R:R } };
  }
  var PCOL = { c:'var(--p-lo)', d:'var(--p-mid)', h:'var(--text-muted)' };

  // Probelauf (ab 8.6.0): Texte zu dem, was der Proxy jetzt tun wuerde (GET /prices -> probe)
  var PLBL = function(){ return { LM:t('ladeMax'), EM:t('entMin') }; };
  var PW = { noAuf:'wnoAuf', noPrice:'wnoPrice', noDev:'wnoDev', noSoc:'wnoSoc', leer:'wleer', hold0:'whold0', holdT:'wholdT', gL:'wgL', calc:'wcalc', gE:'wgE', top:'wtop', neg:'wneg', holdG:'wholdG', hold:'whold', knapp:'wknapp', holdL:'wholdL', free:'wfree' };
  var PM = { zero:'mzero', fixed:'mfixed', charge:'mcharge', locked:'mlocked' }, PS = { calib:'spcalib', cold:'spcold' };
  // scharf (ab 8.8.0): "an" = wird geschaltet, "pause" = von Hand angehalten, fehlt = nur Probelauf
  function pbAct(r){ if (r && r.why === 'leer') return t('aL'); return r && r.act ? t((r.scharf === 'an' ? { c:'bC', d:'bD', h:'bH', n:'bD' } : { c:'aC', d:'aD', h:'aH', n:'aN' })[r.act]) : t('aOff'); }
  function pbWhy(r){
    if (!r || !r.act) return '';
    var x = r.x || {}, p = PLBL();
    p.e = ct(r.e); p.b = ct(r.b); p.g = ct(x.g); p.c = ct(x.c); p.m = ct(x.m); p.f = hm(x.f); p.t = hm(x.t);
    p.n = x.n; p.bis = x.bisM ? t('mU', { u:x.bis }) : x.bis; p.p = ct(x.p); p.l = ct(x.l); p.v = ct(x.v); p.s = nf0.format(x.s); p.r = nf0.format(x.r);
    var k = PW[r.why];
    if ((r.why === 'top' || r.why === 'hold') && !x.n) k = r.why === 'top' ? 'wtop0' : 'whold0';   // Eintraege von 8.6.0
    return k ? t(k, p) : String(r.why);
  }
  function pbZp(r){
    if (!r || !r.act) return '';
    var z = r.zp || {}, m = PM[z.mode] ? t(PM[z.mode]) : '?';
    if (r.wirkt === 'special' && r.scharf) return t('zSpAn', { s:PS[z.special] ? t(PS[z.special]) : '?' });
    if (r.wirkt === 'special') return t('zSp', { s:PS[z.special] ? t(PS[z.special]) : '?' });
    if (r.wirkt === 'zeitplan' && z.window) return t('zWinA', { m:m }) + (r.abw ? ' ' + t('zAbwA') : '');   // Eintraege bis 8.7.2
    if (r.wirkt === 'zeitplan') return t('zOutN', { m:m });
    // ab 8.10.1: Mit „Schalten“ gibt es keinen Zeitplan, der Preis entscheidet allein -
    // kein Vergleich mit Zeitplan-Fenstern (verwirrte: „Fenster ruht … hätte anders entschieden“)
    if (r.scharf) return '';
    // ab 8.7.3: Preis ODER Zeitplan, die Fenster ruhen
    if (z.active && z.window) return r.scharf ? t('zWin', { m:m }) + (r.abw ? ' ' + t('zAbw') : '') : t('zWinP', { m:m }) + (r.abw ? ' ' + t('zAbwA') : '');
    if (z.active) return r.scharf ? t('zOutAn') : t('zOut', { m:m });
    if (r.scharf) return t('zOffN');
    return t(r.act === 'n' ? 'zOffN' : 'zOff');
  }
  // Stand des Schaltens (ab 8.8.0): schaltet der Preis wirklich, ist er pausiert?
  function scharf(){ var P = S.plan || {}; return S.enabled && P.aktiv && P.schalten ? ((S.probe || {}).stand || null) : null; }
  function pbBis(st){ return st.bis ? ' ' + t(st.bis.slice(0, 10) === S.today.date ? 'bisH' : 'bisM', { t:st.bis.slice(11, 16) }) : ''; }
  function pbStand(){
    var P = S.plan || {}, st = scharf();
    if (!P.schalten) return t('pbSwOff');
    if (!st) return t('pbSwAlt');
    if (st.pause) return t('pbSwPause') + pbBis(st);
    if (st.noWd) return t('pbSwWd');
    if (st.error) return t('err', { e:st.error });
    return st.an && PM[st.mode] ? t('pbSwOn', { m:t(PM[st.mode]) }) + pbBis(st) : t('pbSwWart');
  }
  function renderStand(){
    var st = scharf(), p = st && st.pause, k = p ? 'Pause' : st ? 'An' : '';
    $('infoTag').textContent = t('infoTag' + k); $('infoTag').classList.toggle('an', !!st && !p);
    $('sub').textContent = t(st ? 'subAn' : 'sub');
    $('previewTag').textContent = t(st ? 'infoTag' + k : 'previewTag'); $('previewTag').classList.toggle('an', !!st && !p);
    $('pbTag').textContent = t(st ? 'infoTag' + k : 'pbTag'); $('pbTag').classList.toggle('an', !!st && !p);
    $('pbSec').textContent = t(st ? 'pbSecAn' : 'pbSec');
    $('pbHint').textContent = t(st ? 'pbHintAn' : 'pbHint');
    $('pauseBox').hidden = !p;
    if (p) $('pauseH').textContent = t('pauseH') + pbBis(st) + ' ' + t(p.art === 'ladeende' ? 'pauseE' : p.id == null ? 'pauseE' : 'pauseG');
    if (p) $('pauseWer').textContent = t('pauseWer', { w:t({ da:'ppDa', laden:'ppLaden', ladeende:'ppEnde', fix:'ppFix' }[p.art] || 'ppDa'),
      d:p.label ? p.label + ': ' : '', s:new Date(p.t).toLocaleString(lang, { day:'numeric', month:'numeric', hour:'2-digit', minute:'2-digit' }) });
  }
  // ab 9.0.4: Aenderung der Einstellungen (why "set", set = {Schluessel: [alt, neu]})
  var EL = [['enabled','enLbl'],['bzn','zone'],['aufschlag_ct','auf'],['mwst','mwst'],['aktiv','paLbl'],['kap_kwh','kap'],
    ['netz_laden','nlLbl'],['ziel_soc','ziel'],['lade_w','ladeW'],['lade_max_ct','ladeMax'],['wirkungsgrad','eff'],
    ['verschleiss_ct','wear'],['sparen','spLbl'],['entlade_min_ct','entMin'],['entlade_w','entW'],['schalten','swLbl']];
  function pbWert(v){ return v === true ? t('xOn') : v === false ? t('xOff') : v == null ? '–' : typeof v === 'number' ? v.toLocaleString(lang) : String(v); }
  function pbSet(r){ var d = r.set || {};
    return t('pbSet', { l:EL.filter(function(e){ return d[e[0]]; }).map(function(e){ return t(e[1]) + ' ' + pbWert(d[e[0]][0]) + ' → ' + pbWert(d[e[0]][1]); }).join(', ') }); }
  function pbLine(r){ if (r.why === 'set') return pbSet(r); var z = r.act ? pbZp(r) : ''; return pbAct(r) + (r.act ? ' – ' + pbWhy(r) + (z ? ' ' + z : '') : ''); }
  function renderProbe(){
    var pb = S.probe, P = S.plan || {};
    $('pbWrap').hidden = !(S.enabled && pb && (P.aktiv || (pb.log || []).length));
    if ($('pbWrap').hidden) return;
    var r = P.aktiv ? pb.cur : null;
    $('pbDot').className = r && r.act === 'n' ? 'n' : '';
    $('pbDot').style.background = r && PCOL[r.act] ? PCOL[r.act] : '';
    $('pbDot').style.opacity = r && r.act === 'h' ? '.45' : '';
    $('pbDot').hidden = !r;
    $('pbAct').textContent = P.aktiv && !r ? t('xPbN') : t('pbAct', { a:pbAct(r) });
    $('pbSlot').textContent = r && r.slot ? hm(r.slot) + '–' + plus15(r.slot) : '';
    $('pbWhy').textContent = pbWhy(r);
    $('pbZp').textContent = pbZp(r);
    $('pbZp').className = 'hint' + (r && r.abw ? ' pb-abw' : '');
    $('pbSw').textContent = r ? pbStand() : '';
    var log = (pb.log || []).slice().reverse();
    $('pbLogT').textContent = t('pbLogT', { n:log.length });
    $('pbLog').innerHTML = log.length ? log.map(function(e){
      return '<div' + (e.abw ? ' class="pb-abw"' : '') + '><span class="num">' + esc(new Date(e.t).toLocaleString(lang, { day:'numeric', month:'numeric', hour:'2-digit', minute:'2-digit' })) + '</span> ' + esc(pbLine(e)) + '</div>'; }).join('')
      : '<div class="hint">' + esc(t('pbLogNone')) + '</div>';
  }
  function planHtml(pl){
    var h = '<div class="plan">' + (pl.items.length ? pl.items.map(function(it){
      return '<div class="pl"><i style="background:' + PCOL[it[0]] + (it[0] === 'h' ? ';opacity:.45' : '') + '"></i><span class="num">' + esc(it[2]) + '</span></div>'; }).join('')
      : '<div class="hint">' + esc(t('plNone')) + '</div>');
    if (pl.verdict) h += '<div class="verdict ' + pl.verdict[0] + '">' + esc(pl.verdict[1]) +
      '<button type="button" class="q" data-q="q_lohnt" aria-label="' + esc(t('help', { f:t('hLohnt') })) + '">?</button></div>';
    return h + '</div>';
  }
  // Erklaerung auf Knopfdruck (ab 8.4.0): dieselben Werte wie planDay, als Text zum
  // Kopieren. Bewusst ohne Adressen und Geraetenamen, weil er in Issues landet.
  function diagText(){
    var P = formPlan(), G = geraete(P), o = [], jetzt = false;
    var LBL = { LB:t('ziel'), LM:t('ladeMax'), EM:t('entMin'), NL:t('nlLbl'), SP:t('spLbl'), PA:t('paLbl') };
    function X(k, p){ var a = {}; [LBL, p || {}].forEach(function(q){ Object.keys(q).forEach(function(n){ a[n] = q[n]; }); }); return t(k, a); }
    function L(k, p){ o.push('- ' + X(k, p)); }
    function H(s){ o.push('', s.toUpperCase()); }
    function an(v){ return t(v ? 'xOn' : 'xOff'); }
    function gr(v){ return v == null ? t('xNone') : ct(v) + ' ct'; }
    function zeit(x){ return x ? new Date(x).toLocaleString(lang, { day:'numeric', month:'numeric', year:'numeric', hour:'2-digit', minute:'2-digit' }) : '–'; }
    o.push(X('x0', { v:S.version, s:zeit(S.now) }), t(!scharf() ? 'x1' : scharf().pause ? 'pauseT' : 'x1An')); if (dirty) o.push(t('xDirty'));
    H(t('secSet'));
    L('xTar', { z:$('bzn').value, a:formAuf() == null ? '–' : nf0.format(formAuf()) + ' ct', m:nf0.format(formMwst()), q:S.source === 'smard' ? 'SMARD' : 'Energy-Charts', s:zeit(S.fetched_at) });
    L('xSw', { a:an(P.aktiv), b:an(P.netz_laden), c:an(P.sparen) });
    L('xLad', { z:nf0.format(P.ziel_soc), w:G.w, q:t(P.lade_w != null && (!G.sum || P.lade_w < G.sum) ? 'xQl' : G.sum ? 'xQs' : 'xQn'), x:gr(P.lade_max_ct) });
    L('xEff', { k:nf0.format(P.kap_kwh), e:nf0.format(wg(P)), w:nf0.format(P.verschleiss_ct) });
    L('xEnt', { x:gr(P.entlade_min_ct), w:P.entlade_w });
    G.d.forEach(function(d, i){ L('xDev', { n:i + 1, w:d.maxInputPower, a:nf0.format(d.minSoc), b:nf0.format(d.maxSoc) }); });
    if (!G.d.length) L('xNoDev');
    ['today', 'tomorrow'].forEach(function(key){
      var D = S[key], pl = planDay(D), titel = t(key) + ' ' + new Date(D.date + 'T12:00:00').toLocaleDateString(lang);
      if (!pl) { H(titel); o.push('- ' + (!D.prices.length ? t('noData') : X(P.aktiv ? 'xNoAuf' : 'xAkt'))); return; }
      var x = pl.x, e = x.e, n = e.length, von = hmOf(D, Math.max(0, x.best)), bis = hmX(D, x.best + x.nC);
      // ab 8.7.3: Block von morgen beginnt schon heute
      if (x.R.mAb != null) { von = hmOf(D, x.R.mAb); bis = hmX(D, x.R.mBis); }
      if (x.R.vorN) von = t('hU', { u:hmOf(S.today, S.today.prices.length - x.R.vorN) });
      var laedt = pl.cls.indexOf('c') >= 0;
      H(titel);
      L('xPr', { a:ct(Math.min.apply(null, e)), b:ct(Math.max.apply(null, e)), m:ct(avg(e)), n:D.prices.filter(function(q){ return q[1] < 0; }).length });
      var R = x.R, md = R.mode, ab = md === 'now' ? hmOf(D, R.start) : md === 'next' ? hmOf(S.today, (PL[S.today.date] || {}).start || 0) : '';
      if (md === 'now') { jetzt = true;
        L('xNow', { s:nf0.format(R.soc), r:nf0.format(R.res), e:nf.format(R.eNow), f:nf.format(R.eNeed) });
        L(R.next ? 'xH1' : 'xH0', { t:ab }); }
      if (md === 'next') L('xHm', { t:ab });
      H(titel + ' – ' + t('hLaden'));
      if (x.eIn && md === 'now' && R.mAb != null) { L('xL1r', { e:nf.format(R.eNeed) }); L('xL8', { f:von, t:bis, c:ct(R.mAvg) }); }
      else if (x.eIn && md === 'now' && !x.nC) L('xL1v');
      else if (x.eIn) {
        if (md === 'now') L('xL1r', { e:nf.format(R.eNeed) });
        else { L('xL1', { k:nf0.format(P.kap_kwh), h:nf0.format(G.hub), e:nf.format(x.eIn) }); L('xL1m'); }   // xL1m ab 9.1.2
        L('xL2', { e:nf.format(md === 'now' ? R.eNeed : x.eIn), w:G.w, n:R.part ? R.nFull : x.nC });
        if (R.part) L('xL6', { n:x.nC, m:R.nFull, e:nf.format(R.eK) });
        L('xL3', { f:von, t:bis, c:ct(x.bestAvg) });
        if (R.vorN) L('xL9', { n:R.vorN });
        if (x.dAvg == null) L('xL4n');
        else { if (md) L('xL4r', { n:x.nAfter, d:ct(x.dAvg), b:R.dBisM ? t('mU', { u:R.dBis }) : R.dBis }); else L('xL4', { n:x.nAfter, d:ct(x.dAvg) });
          L(x.worth ? 'xL5j' : 'xL5n', { r:ct(x.maxLade), d:ct(x.dAvg), e:nf0.format(wg(P)), w:nf0.format(P.verschleiss_ct), c:ct(x.bestAvg) }); }
        if (P.sparen && x.gE != null) L('xL4g', { g:ct(x.gE) });
        if (x.gL != null) L('xL7', { x:ct(x.gL), n:x.nG });
      }
      if (P.netz_laden && x.eIn && x.gL != null && x.gE != null && x.gE * x.eta - P.verschleiss_ct < x.gL)
        o.push('- ' + t('vWarn', { e:ct(x.gE) + ' ct', r:ct(x.gE * x.eta - P.verschleiss_ct) + ' ct', x:ct(x.gL) + ' ct', y:nf0.format(wg(P)), v:nf.format(P.verschleiss_ct) + ' ct' }));
      var zr = function(c){ return ranges(pl.cls, c).map(function(g){ return hmOf(D, g[0]) + '–' + hmOf(D, g[1]); }).join(', '); };
      if (laedt) { if (x.gL != null) L('xRg', { r:zr('c') }); else L('xRj', { f:von, t:bis }); }
      else L('xRn', { g:!P.netz_laden ? X('xGo') : !x.eIn ? X('xGl') : R.verdict === 'vVoll' ? X('xGv') : x.gL != null ? t('xGg', { x:ct(x.gL) }) : x.maxLade == null ? t('xGd') : t('xGn', { m:ct(x.maxLade) }) });
      H(titel + ' – ' + t('hEntladen'));
      if (!P.sparen) { L('xEo'); return; }
      if (x.gE != null) L('xE6', { x:ct(x.gE) });
      else {
        L('xE1', { e:nf.format(x.eIn), y:nf0.format(wg(P)), k:nf.format(x.eIn * x.eta), w:P.entlade_w, n:x.nD });
        if (md === 'now') { L('xE2r', { e:nf.format(R.eNow), y:nf0.format(wg(P)), k:nf.format(R.eNow * x.eta), w:P.entlade_w, n:R.nReal });
          if (R.vorL != null) L('xE2v', { c:ct(R.vorC), y:nf0.format(wg(P)), v:ct(P.verschleiss_ct), l:ct(R.vorL) });
          if (R.cut) L('xE2c', { n:x.nHalf, a:R.aufgang || '–' }); }
        else if (md === 'next' && R.carry && R.aufgang) L('xE2s', { n:x.nHalf, a:R.aufgang });
        else if (md === 'next' && R.carry) L('xE2h');
        else L(laedt ? 'xE2' : 'xE2b', { n:x.nHalf });
        if (laedt) L('xE3', { n:R.part ? R.nDk : x.nD });
        L('xE4');
      }
      var dw = e.filter(function(v, i){ return pl.cls[i] === 'd'; });
      if (dw.length) L('xEj', { r:zr('d'), p:ct(Math.min.apply(null, dw)) });
      else L('xEn');
      var nh = pl.cls.filter(function(c){ return c === 'h'; }).length;
      if (nh) L('xW', { h:nf.format(nh / 4) });
    });
    var pb = S.probe;
    if (pb && (S.plan || {}).aktiv) {
      H(t('xPbH'));
      var r = pb.cur;
      if (!r) L('xPbN');
      else { o.push('- ' + t('pbAct', { a:pbAct(r) }) + (r.slot ? ' (' + hm(r.slot) + '–' + plus15(r.slot) + ')' : '') + '. ' + pbWhy(r));
        if (pbZp(r)) o.push('- ' + pbZp(r)); o.push('- ' + pbStand()); }
      o.push('- ' + t('pbLogT', { n:(pb.log || []).length }));
      (pb.log || []).forEach(function(e){ o.push('  ' + zeit(e.t) + ' ' + pbLine(e)); });
    }
    H(t('xG'));
    if (jetzt) { L('xG1r'); L('xG2r'); } else { L('xG1'); L('xG2'); if (P.aktiv && G.d.length) L('xNoSoc'); }
    return o.join('\n');
  }
  function renderDiag(){
    if ($('dgBox').hidden) return;
    var s = diagText(); if ($('dgText').textContent !== s) { $('dgText').textContent = s; $('dgMsg').textContent = ''; }
  }
  $('dgBtn').addEventListener('click', function(){
    var auf = $('dgBox').hidden; $('dgBox').hidden = !auf;
    $('dgBtn').setAttribute('aria-expanded', String(auf)); $('dgBtn').textContent = t(auf ? 'dgZu' : 'dgBtn'); $('dgMsg').textContent = ''; renderDiag();
  });
  // Ohne https (Proxy im Heimnetz) gibt es navigator.clipboard nicht: dann markieren und kopieren
  $('dgCopy').addEventListener('click', function(){
    function fertig(k){ $('dgMsg').textContent = t(k); }
    (navigator.clipboard ? navigator.clipboard.writeText($('dgText').textContent) : Promise.reject()).then(function(){ fertig('dgCopied'); }, function(){
      var r = document.createRange(), w = window.getSelection(), ok = false; r.selectNodeContents($('dgText')); w.removeAllRanges(); w.addRange(r);
      try { ok = document.execCommand('copy'); } catch (e) {}
      fertig(ok ? 'dgCopied' : 'dgSel');
    });
  });

  function renderPlanForm(){
    var P = formPlan(), hasA = formAuf() != null;
    $('needAuf').hidden = !(P.aktiv && !hasA);
    $('planSet').classList.toggle('dis', !P.aktiv);
    $('swRow').classList.toggle('dis', !P.aktiv);
    $('ladeSet').classList.toggle('dis', !P.netz_laden);
    $('emField').classList.toggle('dis', !P.sparen);
    var eta = wg(P) / 100, w = P.verschleiss_ct || 0;
    werte = { e:String(wg(P)).replace('.', nf.format(1.5).charAt(1)), w:nf.format(w), m:nf.format(40 * eta - w), h:t('secSet') + ' → ' + t('hAkku') };   // ab 8.7.3 dort
    $('spanFormula').textContent = t('spanF', werte);
    $('hiBsp').textContent = t('hiB', werte);
    var G = geraete(P), kwh = P.kap_kwh * G.hub / 100 * eta;
    $('eiBsp').textContent = t('eiB', { k:nf.format(kwh), p:nf0.format(P.entlade_w), h:nf.format(kwh / (P.entlade_w / 1000)), n:nEntladen(kwh, P) });
    $('p_lade_w').placeholder = G.sum || 1200;
    $('gerW').textContent = !G.sum ? t('gerWNo') : t('gerW', { w:G.sum, d:G.d.map(function(x){ return x.label + ' ' + x.maxInputPower + ' W'; }).join(' + ') });
    $('gerSoc').textContent = !G.sum ? t('gerSNo') : t('gerS', { d:G.d.map(function(x){ return x.label + ' ' + nf0.format(x.minSoc) + '–' + nf0.format(x.maxSoc) + ' %'; }).join(', ') });
    $('setKurz').textContent = $('en').getAttribute('aria-checked') !== 'true' ? t('kurzAus')
      : t('kurz', { z:$('bzn').value, a:hasA ? nf0.format(formAuf()) + ' ct' : '–', k:nf0.format(P.kap_kwh), e:nf0.format(wg(P)) });
    $('planLegend').hidden = $('rangBox').hidden = !(P.aktiv && hasA && S.enabled);
    $('saveBar').classList.toggle('offen', dirty);
  }

  function render(){
    if (!S) return;
    $('offCard').hidden = S.enabled;
    $('main').hidden = !S.enabled;
    var hasE = S.aufschlag_ct != null;
    var eb = document.querySelector('#modeSeg [data-m="e"]');
    eb.disabled = !hasE;
    mode = hasE ? wahl : 'b';
    document.querySelectorAll('#modeSeg button').forEach(function(b){ b.setAttribute('aria-pressed', String(b.getAttribute('data-m') === mode)); });
    if (!dirty) {
      $('en').setAttribute('aria-checked', String(!!S.enabled));
      var sb = $('bzn');
      if (!sb.options.length) sb.innerHTML = S.zones.map(function(z){ return '<option value="' + z + '">' + esc(z + ' · ' + (ZN[z] || z)) + '</option>'; }).join('');
      sb.value = S.bzn;
      $('auf').value = S.aufschlag_ct == null ? '' : S.aufschlag_ct;
      $('mwst').value = S.mwst;
      var P = S.plan || {};
      PB.forEach(function(k){ $('p_' + k).setAttribute('aria-checked', String(!!P[k])); });
      PN.forEach(function(k){ $('p_' + k).value = P[k] == null ? '' : P[k]; });
    }
    renderPlanForm();
    renderStand();
    if (S.enabled) {
      var c = S.current;
      $('nowB').innerHTML = c ? ct(c.boerse) + '<small>' + esc(t('perKwh')) + '</small>' : '–';
      if (!hasE) { $('nowE').className = 'v muted'; $('nowE').textContent = t('noEnd'); }
      else { $('nowE').className = 'v num'; $('nowE').innerHTML = c ? ct(c.endpreis) + '<small>' + esc(t('perKwh')) + '</small>' : '–'; }
      $('nowValid').textContent = c ? t('validTo', { f:hm(c.from), t:hm(c.to) }) : t('noNow');
      $('errBanner').hidden = !S.error;
      $('errBanner').textContent = S.error ? t('err', { e:S.error }) : '';
      renderDay('today', $('dayToday'));
      renderDay('tomorrow', $('dayTomorrow'));
      renderProbe();
      renderDiag();
    }
    $('curNote').hidden = !!EUR[$('bzn').value];
    var lic = S.license || 'CC BY 4.0 – Bundesnetzagentur | SMARD.de';
    $('lkApi').href = S.url;
    var qu = S.source === 'smard' ? ['https://www.smard.de/', 'smard.de'] : ['https://www.energy-charts.info/', 'energy-charts.info'];
    $('foot').innerHTML = esc(S.fetched_at
      ? t('foot', { lic:lic, q:'\u0001', s:new Date(S.fetched_at).toLocaleString(lang, { day:'numeric', month:'numeric', hour:'2-digit', minute:'2-digit' }) })
      : t('footNone', { lic:lic, q:'\u0001' }))
      .replace('\u0001', '<a href="' + qu[0] + '" target="_blank" rel="noopener noreferrer">' + qu[1] + '</a>');
  }

  function load(){
    return fetch('prices', { cache:'no-store' }).then(function(r){ return r.ok ? r.json() : null; })
      .then(function(j){ if (!j) return;
        if (!S) $('setBox').open = !j.enabled || j.aufschlag_ct == null;     // nur aufgeklappt, wenn noch etwas fehlt
        S = j; if (dirty) requestPlan(); else PL = j.plans || {}; render();
        if (S.enabled && !S.devices && nach++ < 4) setTimeout(load, 3000); }).catch(function(){});
  }

  document.addEventListener('click', function(ev){
    var bar = ev.target.closest('.bar');
    if (bar) { var d = bar.getAttribute('data-d'), i = +bar.getAttribute('data-i');
      sel = (sel.day === d && sel.i === i) ? { day:null, i:-1 } : { day:d, i:i }; render(); return; }
    var mb = ev.target.closest('#modeSeg button');
    if (mb && !mb.disabled) {
      wahl = mb.getAttribute('data-m');
      try { localStorage.setItem('zendash_preis_modus', wahl); } catch(e){}
      render(); return;
    }
    var sw = ev.target.closest('.sw-btn');
    if (sw) { sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')); dirty = true; $('msg').textContent = '';
      if (sw.id === 'p_aktiv' && formAuf() == null) $('setBox').open = true; render(); requestPlan(); }
  });
  ['bzn', 'auf', 'mwst'].concat(PN.map(function(k){ return 'p_' + k; })).forEach(function(id){
    $(id).addEventListener('input', function(){ dirty = true; $('msg').textContent = ''; render(); requestPlan(); }); });
  $('save').addEventListener('click', function(){
    var a = $('auf').value.trim().replace(',', '.'), m = $('mwst').value.trim().replace(',', '.');
    var body = { enabled: $('en').getAttribute('aria-checked') === 'true', bzn: $('bzn').value,
      aufschlag_ct: a === '' ? null : Number(a), mwst: m === '' ? 0 : Number(m), plan: formPlan() };
    $('save').disabled = true; $('msg').className = 'msg'; $('msg').textContent = t('saving');
    fetch('prices/config', { method:'POST', headers:{ 'Content-Type':'application/json' }, body:JSON.stringify(body) })
      .then(function(r){ return r.json(); })
      .then(function(j){
        $('save').disabled = false;
        if (j && j.ok) { dirty = false; $('msg').className = 'msg ok'; $('msg').textContent = t('saved'); setTimeout(load, 1500); return load(); }
        $('setBox').open = true;
        $('msg').className = 'msg err'; $('msg').textContent = (j && j.error) || '?';
      })
      .catch(function(e){ $('save').disabled = false; $('msg').className = 'msg err'; $('msg').textContent = String(e); });
  });
  $('weiter').addEventListener('click', function(){
    $('weiter').disabled = true; $('weiterMsg').textContent = '';
    fetch('prices/weiter', { method:'POST', headers:{ 'Content-Type':'application/json' }, body:'{}' })
      .then(function(r){ return r.json(); })
      .then(function(j){ if (!j || !j.ok) throw new Error((j && j.error) || '?'); return new Promise(function(f){ setTimeout(f, 1500); }).then(load); })
      .catch(function(e){ $('weiterMsg').textContent = t('err', { e:e.message || e }); })
      .then(function(){ $('weiter').disabled = false; });
  });
  load();
  setInterval(load, 60000);
})();
</script>
</body>
</html>
"""
