#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
Reaktionszeit eines Solarflows messen.

Der Befehl geht per zenSDK an den Solarflow (POST /properties/write), die
Wirkung misst ein Shelly direkt am Ausgang (Switch.GetStatus bzw. beim
Shelly PM Mini Gen3 PM1.GetStatus -> apower).
Alle Zeiten kommen von derselben Uhr (dieser Rechner), eine Synchronisation
ist nicht noetig.

Schonung des Solarflows: Je Schritt zwei Schreibbefehle (Ausgangszustand,
Sprung) und ein Report zur Gueltigkeitspruefung, sonst wird nur der Shelly
gelesen. Am Ende (auch bei Strg+C oder Fehler) wird der Zustand von vor der
Messung zurueckgeschrieben. smartMode bleibt waehrend der Messung 1 (Werte im
RAM, nicht im Flash).

Gemessen je Schritt (Sekunden ab dem Absenden des Befehls):
  ack      Antwort des Solarflows auf den Schreibbefehl
  totzeit  erste Messung, die deutlich vom Ausgangswert abweicht
  t90      90 % des Sprungs erreicht
  stabil   ab hier bleibt die Leistung im Band +/-5 % um den Endwert
  rampe    W/s zwischen 10 % und 90 % des Sprungs
  null     (nur Richtungswechsel) erste Messung unter NULL_W
  anlauf   Sekunden vom Schreiben des Ausgangszustands, bis er ruhig anliegt

Bleibt der Solarflow beim Einstellen des Ausgangszustands im Standby haengen,
wird nach NACHSCHIEBEN_S einmal Standby und danach der Ausgangszustand erneut
geschrieben (ab 1.2.0). Ein Schritt gilt nur, wenn der Endwert in der Richtung
des Befehls liegt und mindestens ENDWERT_MIN_ANTEIL davon erreicht (ab 1.2.0).

Aufruf: python reaktionszeit.py [--config datei.py] [--ja]
  --config  andere Konfigurationsdatei (Standard: config_local.py, sonst config.py)
  --ja      ohne Rueckfrage starten
"""

import csv
import importlib.util
import json
import os
import random
import statistics
import sys
import threading
import time
import urllib.request

VERSION = "1.2.0"
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------
def lade_config(argv):
    pfad = None
    if "--config" in argv:
        i = argv.index("--config")
        if i + 1 >= len(argv):
            sys.exit("--config braucht einen Dateinamen")
        pfad = argv[i + 1]
    else:
        for name in ("config_local.py", "config.py"):
            p = os.path.join(HERE, name)
            if os.path.exists(p):
                pfad = p
                break
    if not pfad or not os.path.exists(pfad):
        sys.exit("FEHLER: keine Konfiguration gefunden (config_local.py oder config.py)")
    spec = importlib.util.spec_from_file_location("rz_config", pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, pfad


ARGV = sys.argv[1:]
if any(a in ("-h", "--help") for a in ARGV):
    print(__doc__)
    sys.exit(0)
cfg, CFG_PFAD = lade_config(ARGV)


def c(name, default):
    return getattr(cfg, name, default)


SOLARFLOW = c("SOLARFLOW", "").rstrip("/")
SHELLY = c("SHELLY", "").rstrip("/")
SHELLY_ID = c("SHELLY_ID", 0)
# Komponente, ueber die der Shelly seine Leistung meldet (ab 1.1.0):
# "Switch" (z. B. Pro 1PM, Plus 1PM), "PM1" (PM Mini Gen3, ohne Schaltausgang)
# oder "auto" = erst Switch, dann PM1 probieren
SHELLY_KOMPONENTE = c("SHELLY_KOMPONENTE", "auto")
KOMPONENTEN = ("Switch", "PM1")
FAELLE = c("FAELLE", [])
WIEDERHOLUNGEN = c("WIEDERHOLUNGEN", 5)
PAUSE_S = c("PAUSE_S", 5)
SHELLY_TAKT_S = c("SHELLY_TAKT_S", 0.25)
RUHE_TIMEOUT_S = c("RUHE_TIMEOUT_S", 90)
NULL_W = c("NULL_W", 15)
AUSGABE_ORDNER = c("AUSGABE_ORDNER", ".")
# ab 1.2.0: haengt der Solarflow nach dem Schreiben des Ausgangszustands noch
# so viele Sekunden im Standby, einmal Standby + Ausgangszustand neu schreiben
# (0 = aus). Endwert muss mindestens diesen Anteil des Ziels erreichen.
NACHSCHIEBEN_S = c("NACHSCHIEBEN_S", 30)
ENDWERT_MIN_ANTEIL = c("ENDWERT_MIN_ANTEIL", 0.5)

RUHE_FENSTER_S = 3.0          # so lange muss die Leistung ruhig sein
VOR_S = 3.0                   # Ausgangswert = Median der letzten 3 s vor dem Befehl
END_S = 5.0                   # Endwert = Median der letzten 5 s des Fensters
STABIL_MIN_S = 3.0            # stabil nur, wenn es danach noch mind. 3 s so bleibt
NACHSCHIEBEN_STANDBY_S = 3.0  # so lange Standby beim Nachschieben


def fehler_konfig():
    for name, wert in (("SOLARFLOW", SOLARFLOW), ("SHELLY", SHELLY)):
        if not wert.startswith("http") or "<" in wert:
            return "{} ist nicht eingetragen ({})".format(name, os.path.basename(CFG_PFAD))
    if SHELLY_KOMPONENTE not in KOMPONENTEN + ("auto",):
        return "SHELLY_KOMPONENTE muss \"Switch\", \"PM1\" oder \"auto\" sein ({})".format(SHELLY_KOMPONENTE)
    if not FAELLE:
        return "FAELLE ist leer"
    if not 0 <= ENDWERT_MIN_ANTEIL <= 1:
        return "ENDWERT_MIN_ANTEIL muss zwischen 0 und 1 liegen ({})".format(ENDWERT_MIN_ANTEIL)
    if NACHSCHIEBEN_S < 0 or (NACHSCHIEBEN_S and NACHSCHIEBEN_S + NACHSCHIEBEN_STANDBY_S + 10 > RUHE_TIMEOUT_S):
        return "NACHSCHIEBEN_S muss 0 sein oder mindestens 13 s unter RUHE_TIMEOUT_S liegen ({} / {})".format(
            NACHSCHIEBEN_S, RUHE_TIMEOUT_S)
    for f in FAELLE:
        if not all(k in f for k in ("name", "von", "nach")):
            return "Fall ohne name/von/nach: {}".format(f)
        if f["von"] == f["nach"]:
            return "Fall {}: von und nach sind gleich".format(f["name"])
    return None


# ---------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------
def http_json(url, data=None, timeout=3.0):
    body = None
    headers = {}
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return json.loads(raw.decode("utf-8")) if raw.strip() else {}


def report():
    return http_json(SOLARFLOW + "/properties/report", timeout=5.0)


def schreibe(sn, props):
    return http_json(SOLARFLOW + "/properties/write", {"sn": sn, "properties": props}, timeout=5.0)


def props_fuer(w):
    """Leistung in W -> zenSDK-Werte (wie im Controller)."""
    if w > 0:
        return {"acMode": 2, "outputLimit": int(w), "inputLimit": 0, "smartMode": 1}
    if w < 0:
        return {"acMode": 1, "outputLimit": 0, "inputLimit": int(-w), "smartMode": 1}
    return {"acMode": 1, "outputLimit": 0, "inputLimit": 0, "smartMode": 1}


_komp = None   # erkannte Komponente ("Switch" oder "PM1"), gesetzt in shelly_erkennen()


def shelly_status(komp=None):
    return http_json("{}/rpc/{}.GetStatus?id={}".format(SHELLY, komp or _komp, SHELLY_ID), timeout=1.5)


def shelly_erkennen():
    """Komponente festlegen (bei "auto": erst Switch, dann PM1). Gibt den
    ersten Status zurueck; Abbruch, wenn keine Komponente apower liefert."""
    global _komp
    probe = KOMPONENTEN if SHELLY_KOMPONENTE == "auto" else (SHELLY_KOMPONENTE,)
    gruende = []
    for k in probe:
        try:
            st = shelly_status(k)
        except Exception as e:
            gruende.append("{}: {}".format(k, e))
            continue
        if isinstance(st, dict) and "apower" in st:
            _komp = k
            return st
        gruende.append("{}: kein apower".format(k))
    sys.exit("FEHLER: Shelly liefert keine Leistung (ID {}) - {}".format(SHELLY_ID, "; ".join(gruende)))


# ---------------------------------------------------------------
# Shelly fortlaufend lesen (eigener Thread)
# ---------------------------------------------------------------
class Messung:
    def __init__(self):
        self.lock = threading.Lock()
        self.werte = []           # (t, apower roh)
        self.fehler = 0
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._lauf, daemon=True)

    def start(self):
        self.thread.start()

    def _lauf(self):
        naechst = time.monotonic()
        while not self.stop.is_set():
            t_a = time.monotonic()
            try:
                p = shelly_status().get("apower")
                t_b = time.monotonic()
                if isinstance(p, (int, float)):
                    with self.lock:
                        self.werte.append(((t_a + t_b) / 2, float(p)))
            except Exception:
                with self.lock:
                    self.fehler += 1
            naechst += SHELLY_TAKT_S
            warte = naechst - time.monotonic()
            if warte > 0:
                self.stop.wait(warte)
            else:
                naechst = time.monotonic()

    def zwischen(self, t_von, t_bis):
        with self.lock:
            return [(t, p) for t, p in self.werte if t_von <= t <= t_bis]


# ---------------------------------------------------------------
# Auswertung eines Schritts
# ---------------------------------------------------------------
def vorzeichen(x):
    return (x > 0) - (x < 0)


def signiert(proben, faktor, von, nach, t0):
    """Rohwerte -> Leistung mit Vorzeichen (Entladen positiv). Liefert der
    Shelly beim Laden kein Minus, wird die Richtung aus dem Befehl ergaenzt:
    bis zum Tiefpunkt nach dem Befehl die alte, danach die neue. (Den
    Nulldurchgang selbst sieht der Shelly bei 1 s Takt meist nicht.)"""
    werte = [(t, p * faktor) for t, p in proben]
    if nach >= 0 and von >= 0:
        return werte, True
    mit_minus = any(p < -NULL_W for _t, p in werte)
    if mit_minus:
        return werte, True
    alt = vorzeichen(von) or vorzeichen(nach)
    neu = vorzeichen(nach) or alt
    if alt == neu:
        return [(t, abs(p) * alt) for t, p in werte], False
    nach_befehl = [k for k, (t, _p) in enumerate(werte) if t > t0]
    k_tief = min(nach_befehl, key=lambda k: abs(werte[k][1])) if nach_befehl else len(werte)
    return [(t, abs(p) * (neu if k > k_tief else alt)) for k, (t, p) in enumerate(werte)], False


def auswerten(proben, t0, fenster, von, nach):
    vor = [p for t, p in proben if t0 - VOR_S <= t <= t0]
    nachher = [(t - t0, p) for t, p in proben if t0 < t <= t0 + fenster]
    ende = [p for t, p in nachher if t >= fenster - END_S]
    r = {"p0": None, "p1": None, "totzeit": None, "t90": None, "stabil": None,
         "rampe": None, "null": None, "gueltig": False, "hinweis": ""}
    if len(vor) < 3 or len(ende) < 3:
        r["hinweis"] = "zu wenige Messwerte"
        return r
    p0, p1 = statistics.median(vor), statistics.median(ende)
    r["p0"], r["p1"] = round(p0, 1) + 0.0, round(p1, 1) + 0.0   # + 0.0: kein "-0"
    if not nah_am_soll(p0, von):
        r["hinweis"] = "Ausgangswert {:.0f} W statt {} W".format(p0, von)
        return r
    # Endwert muss in der Richtung des Befehls liegen und einen Teil davon
    # erreichen - sonst zaehlt z. B. ein Haenger bei 0 W statt Laden als Sprung
    if nach != 0 and (vorzeichen(p1) != vorzeichen(nach) or abs(p1) < ENDWERT_MIN_ANTEIL * abs(nach)):
        r["hinweis"] = "Endwert {:.0f} W statt {} W (nicht umgesetzt)".format(p1 if abs(p1) >= 0.5 else 0.0, nach)
        return r
    sprung = p1 - p0
    if abs(sprung) < max(20.0, 0.3 * abs(nach - von)):
        r["hinweis"] = "kein Sprung ({:+.0f} W)".format(sprung)
        return r
    schwelle = max(0.1 * abs(sprung), 10.0)
    for t, p in nachher:
        if abs(p - p0) > schwelle:
            r["totzeit"] = round(t, 2)
            break
    t10 = t90 = None
    for t, p in nachher:
        anteil = (p - p0) / sprung
        if t10 is None and anteil >= 0.1:
            t10 = t
        if anteil >= 0.9:
            t90 = t
            break
    r["t90"] = round(t90, 2) if t90 is not None else None
    if t10 is not None and t90 is not None and t90 > t10:
        r["rampe"] = round(0.8 * abs(sprung) / (t90 - t10))
    band = max(0.05 * abs(sprung), 10.0)
    letzter_aus = None
    for k, (t, p) in enumerate(nachher):
        if abs(p - p1) > band:
            letzter_aus = k
    k0 = 0 if letzter_aus is None else letzter_aus + 1
    if k0 < len(nachher) and fenster - nachher[k0][0] >= STABIL_MIN_S:
        r["stabil"] = round(nachher[k0][0], 2)
    if vorzeichen(von) != vorzeichen(nach) and von != 0 and nach != 0:
        # Nulldurchgang: erster Wert unter NULL_W, sonst zwischen dem letzten
        # Wert der alten und dem ersten der neuen Richtung interpolieren
        vorher_t, vorher_p = 0.0, p0
        for t, p in nachher:
            if abs(p) < NULL_W:
                r["null"] = round(t, 2)
                break
            if vorzeichen(p) == vorzeichen(nach) and vorzeichen(vorher_p) == vorzeichen(von):
                r["null"] = round(vorher_t + (t - vorher_t) * vorher_p / (vorher_p - p), 2)
                break
            vorher_t, vorher_p = t, p
    fehlt = [n for n in ("totzeit", "t90", "stabil") if r[n] is None]
    r["gueltig"] = not fehlt
    if fehlt:
        r["hinweis"] = "nicht erreicht: " + ", ".join(fehlt)
    return r


# ---------------------------------------------------------------
# Ablauf
# ---------------------------------------------------------------
def nah_am_soll(p, soll):
    """Liegt die gemessene Leistung beim befohlenen Wert? Betrag, weil die
    Richtung des Shellys vor dem ersten Entladen noch unbekannt ist."""
    if soll == 0:
        return abs(p) < NULL_W
    return abs(abs(p) - abs(soll)) <= max(0.2 * abs(soll), 25.0)


def anlaufzeit(m, t_set, soll):
    """Sekunden vom Schreiben des Ausgangszustands bis zum ersten Messwert,
    ab dem die Leistung bis jetzt durchgehend beim Sollwert liegt."""
    werte = m.zwischen(t_set, time.monotonic())
    k = len(werte)
    while k > 0 and nah_am_soll(werte[k - 1][1], soll):
        k -= 1
    return round(werte[k][0] - t_set, 1) if k < len(werte) else None


def noch_standby(m):
    """True, wenn die Leistung in den letzten RUHE_FENSTER_S durchgehend
    unter NULL_W lag (Solarflow steht noch im Standby)."""
    jetzt = time.monotonic()
    werte = [p for _t, p in m.zwischen(jetzt - RUHE_FENSTER_S, jetzt)]
    return len(werte) >= 3 and all(abs(p) < NULL_W for p in werte)


def ruhig(m, seit, soll):
    """True, wenn die letzten RUHE_FENSTER_S ruhig waren UND die Leistung
    beim befohlenen Ausgangswert liegt (nicht etwa noch im Standby)."""
    jetzt = time.monotonic()
    if jetzt - seit < RUHE_FENSTER_S:
        return False
    werte = [p for _t, p in m.zwischen(jetzt - RUHE_FENSTER_S, jetzt)]
    if len(werte) < 3:
        return False
    med = statistics.median(werte)
    band = max(0.05 * abs(med), 10.0)
    if not nah_am_soll(med, soll):
        return False
    return all(abs(p - med) <= band for p in werte)


def shelly_takt(werte):
    """Takt des Shellys aus allen Messwerten: Median der Abstaende zwischen
    zwei Wertaenderungen. Lange Abschnitte mit gleichem Wert (z. B. Standby
    0 W) zaehlen nicht mit."""
    wechsel = [t for (_ta, pa), (t, p) in zip(werte, werte[1:]) if p != pa]
    abst = [b - a for a, b in zip(wechsel, wechsel[1:]) if b - a < 5.0]
    return round(statistics.median(abst), 2) if len(abst) >= 5 else None


def pruefe_report(rep, props):
    """Gueltigkeit nach dem Schritt: niemand sonst hat geschrieben, keine
    Sperre durch SoC-Grenzen."""
    pr = rep.get("properties") or {}
    hinweise = []
    for k in ("acMode", "outputLimit", "inputLimit"):
        if k in pr and pr[k] != props[k]:
            hinweise.append("{} {} statt {}".format(k, pr[k], props[k]))
    fremd = bool(hinweise)
    if pr.get("socLimit", 0) != 0:
        hinweise.append("socLimit {}".format(pr.get("socLimit")))
    return hinweise, fremd


def soc_ok(rep):
    pr = rep.get("properties") or {}
    soc, mn, mx = pr.get("electricLevel"), pr.get("minSoc"), pr.get("socSet")
    if not isinstance(soc, (int, float)):
        return True, "SoC unbekannt"
    lo = (mn / 10 if isinstance(mn, (int, float)) else 10) + 5
    hi = (mx / 10 if isinstance(mx, (int, float)) else 100) - 5
    return lo <= soc <= hi, "SoC {} % (erlaubt {:.0f}-{:.0f} %)".format(soc, lo, hi)


def zahl(x):
    """Dezimalkomma fuer die CSV (wie simplemon)."""
    if x is None:
        return ""
    if isinstance(x, float):
        return ("%.3f" % x).rstrip("0").rstrip(".").replace(".", ",")
    return str(x)


def main():
    fk = fehler_konfig()
    if fk:
        sys.exit("FEHLER: " + fk)
    print("Reaktionszeit-Messung {} - Konfiguration: {}".format(VERSION, os.path.basename(CFG_PFAD)))

    # --- Vorpruefung -------------------------------------------------
    st = shelly_erkennen()
    print("Shelly: {}.GetStatus (ID {})".format(_komp, SHELLY_ID))
    # Schaltausgang gibt es nur bei Switch; PM1 (PM Mini) misst nur
    if _komp == "Switch" and st.get("output") is False:
        sys.exit("FEHLER: Ausgang des Shellys ist aus - der Solarflow haette kein Netz")
    try:
        rep1 = report()
    except Exception as e:
        sys.exit("FEHLER: Solarflow nicht erreichbar ({})".format(e))
    sn = rep1.get("sn")
    pr = rep1.get("properties") or {}
    if not sn:
        sys.exit("FEHLER: Report ohne Seriennummer")
    max_aus = pr.get("inverseMaxPower") or 800
    max_ein = pr.get("chargeMaxLimit") or 800
    for f in FAELLE:
        for w in (f["von"], f["nach"]):
            if w > max_aus or -w > max_ein:
                sys.exit("FEHLER: Fall {}: {} W ueber der Grenze des Geraets ({} W Entladen, {} W Laden)".format(
                    f["name"], w, max_aus, max_ein))
    ok, txt = soc_ok(rep1)
    print("Solarflow: {}, {}".format(rep1.get("product", "?"), txt))
    if not ok:
        sys.exit("FEHLER: SoC zu nah an Reserve oder Ladegrenze - spaeter messen")
    vorher = {k: pr.get(k) for k in ("acMode", "outputLimit", "inputLimit", "smartMode")}

    dauer = sum(f.get("vorlauf", 10) + f.get("fenster", 20) + PAUSE_S + 5 for f in FAELLE) * WIEDERHOLUNGEN
    print("Plan: {} Faelle x {} Wiederholungen, etwa {} min".format(len(FAELLE), WIEDERHOLUNGEN, round(dauer / 60)))
    print("Der Controller (Regel-Script) muss fuer diesen Speicher ANGEHALTEN sein.")
    if "--ja" not in ARGV:
        if input("Starten? (j/n) ").strip().lower() not in ("j", "ja", "y", "yes"):
            sys.exit(0)

    # Schreibt jemand anderes? Zwei Reports im Abstand von 10 s vergleichen.
    print("Pruefe 10 s, ob jemand anderes schreibt ...")
    time.sleep(10)
    rep2 = report()
    pr2 = rep2.get("properties") or {}
    if any(pr2.get(k) != pr.get(k) for k in ("acMode", "outputLimit", "inputLimit")):
        sys.exit("FEHLER: Stellwerte haben sich ohne dieses Programm geaendert - laeuft der Controller noch?")

    stempel = time.strftime("%Y%m%d-%H%M%S")
    ordner = os.path.join(HERE if AUSGABE_ORDNER == "." else AUSGABE_ORDNER, "ergebnis-" + stempel)
    os.makedirs(ordner, exist_ok=True)

    m = Messung()
    m.start()
    # Takt des Shellys: wie oft aendert sich apower?
    time.sleep(10)
    w = m.zwischen(0, time.monotonic())
    wechsel = sum(1 for a, b in zip(w, w[1:]) if a[1] != b[1])
    takt = shelly_takt(w) or (round((w[-1][0] - w[0][0]) / wechsel, 2) if wechsel and len(w) > 1 else None)
    print("Shelly: {} Werte in 10 s, apower aendert sich etwa alle {} s".format(
        len(w), takt if takt else "? (Leistung konstant - wird am Ende aus allen Werten bestimmt)"))

    faktor = None                 # Richtung des Shellys (+1/-1), am ersten Entladen erkannt
    schritte, roh = [], []
    abbruch = None
    try:
        nr = 0
        for wdh in range(1, WIEDERHOLUNGEN + 1):
            for f in FAELLE:
                nr += 1
                von, nach = f["von"], f["nach"]
                vorlauf, fenster = f.get("vorlauf", 10), f.get("fenster", 20)
                print("\n[{}/{}] {} ({} -> {} W), Wiederholung {}".format(
                    nr, len(FAELLE) * WIEDERHOLUNGEN, f["name"], von, nach, wdh))
                # 1. Ausgangszustand einstellen und Ruhe abwarten
                schreibe(sn, props_fuer(von))
                t_set = time.monotonic()
                t_ruhe = t_set                       # ab hier zaehlt das Ruhefenster
                time.sleep(vorlauf)
                ruhe_ok = True
                nachgeschoben = False
                while not ruhig(m, t_ruhe, von):
                    jetzt = time.monotonic()
                    if jetzt - t_set > RUHE_TIMEOUT_S:
                        ruhe_ok = False              # trotzdem messen, Schritt aber ungueltig
                        break
                    if (NACHSCHIEBEN_S and not nachgeschoben and von != 0
                            and jetzt - t_set >= NACHSCHIEBEN_S and noch_standby(m)):
                        # Haengt im Standby (z. B. Laden angenommen, aber nicht
                        # gestartet): einmal Standby, dann den Ausgangszustand neu
                        nachgeschoben = True
                        print("  nach {:.0f} s noch Standby - schreibe Standby und dann {} W erneut".format(
                            jetzt - t_set, von))
                        try:
                            schreibe(sn, props_fuer(0))
                            time.sleep(NACHSCHIEBEN_STANDBY_S)
                            schreibe(sn, props_fuer(von))
                        except Exception as e:
                            print("  Nachschieben fehlgeschlagen: {}".format(e))
                        t_ruhe = time.monotonic()
                        continue
                    time.sleep(0.5)
                anlauf = anlaufzeit(m, t_set, von) if ruhe_ok else None
                if nachgeschoben:
                    print("  Ausgangszustand nach dem Nachschieben {}".format(
                        "nach {} s ab dem ersten Schreiben erreicht".format(anlauf) if ruhe_ok else "weiter nicht erreicht"))
                if faktor is None and von > 0:
                    jetzt = time.monotonic()
                    med = statistics.median([p for _t, p in m.zwischen(jetzt - RUHE_FENSTER_S, jetzt)] or [0])
                    if abs(med) >= NULL_W:
                        faktor = -1 if med < 0 else 1
                        print("  Shelly misst Entladen als {}".format("negativ" if faktor < 0 else "positiv"))
                # 2. Sprung: zufaellig innerhalb einer Sekunde, damit sich der
                #    Takt des Shellys ueber die Wiederholungen ausmittelt
                time.sleep(random.random())
                props = props_fuer(nach)
                t0 = time.monotonic()
                try:
                    schreibe(sn, props)
                    ack = round(time.monotonic() - t0, 3)
                except Exception as e:
                    ack = None
                    print("  Schreiben fehlgeschlagen: {}".format(e))
                time.sleep(max(0.0, t0 + fenster - time.monotonic()))
                # 3. Gueltigkeit pruefen (ein Report)
                try:
                    rep = report()
                    hinweise, fremd = pruefe_report(rep, props)
                    s_ok, s_txt = soc_ok(rep)
                except Exception as e:
                    rep, hinweise, fremd, s_ok, s_txt = {}, ["Report fehlt ({})".format(e)], False, True, ""
                proben, mit_vz = signiert(m.zwischen(t0 - VOR_S - 1, t0 + fenster), faktor or 1, von, nach, t0)
                r = auswerten(proben, t0, fenster, von, nach)
                if ack is None:
                    hinweise.append("Schreiben fehlgeschlagen")
                if not ruhe_ok:
                    hinweise.append("Ausgangszustand nach {} s nicht ruhig".format(RUHE_TIMEOUT_S))
                if hinweise:
                    r["gueltig"] = False
                    r["hinweis"] = "; ".join(filter(None, [r["hinweis"]] + hinweise))
                r.update(nr=nr, fall=f["name"], von=von, nach=nach, wdh=wdh, ack=ack,
                         anlauf=anlauf, nachgeschoben="ja" if nachgeschoben else "nein",
                         vorzeichen="ja" if mit_vz else "ergaenzt")
                schritte.append(r)
                for t, p in proben:
                    roh.append((nr, f["name"], wdh, round(t - t0, 3), round(p, 1)))
                print("  ack {} s | Totzeit {} s | t90 {} s | stabil {} s | Rampe {} W/s | Endwert {} W{}".format(
                    r["ack"], r["totzeit"], r["t90"], r["stabil"], r["rampe"], r["p1"],
                    "" if r["gueltig"] else "  -> ungueltig: " + r["hinweis"]))
                if fremd:
                    abbruch = "Stellwerte weichen ab - schreibt der Controller noch?"
                    raise KeyboardInterrupt
                if not s_ok:
                    abbruch = s_txt + " - SoC-Grenze zu nah"
                    raise KeyboardInterrupt
                time.sleep(PAUSE_S)
    except KeyboardInterrupt:
        print("\nAbbruch" + (": " + abbruch if abbruch else " (Strg+C)"))
    finally:
        m.stop.set()
        try:
            wieder = {k: v for k, v in vorher.items() if v is not None}
            schreibe(sn, wieder)
            print("\nZustand von vorher zurueckgeschrieben: {}".format(wieder))
        except Exception as e:
            print("\nWARNUNG: Zustand von vorher NICHT zurueckgeschrieben ({}) - bitte von Hand pruefen: {}".format(e, vorher))

    if schritte:
        with m.lock:
            takt = shelly_takt(m.werte) or takt      # aus dem ganzen Lauf, genauer als die 10 s am Start
        speichern(ordner, schritte, roh, takt)
        print("\nErgebnis: {}".format(ordner))
    print("Shelly-Lesefehler: {}".format(m.fehler))


# ---------------------------------------------------------------
# Ausgabe
# ---------------------------------------------------------------
SPALTEN = ["nr", "fall", "wdh", "von", "nach", "ack", "totzeit", "null", "t90", "stabil",
           "rampe", "p0", "p1", "anlauf", "nachgeschoben", "gueltig", "vorzeichen", "hinweis"]
GROESSEN = ["ack", "totzeit", "null", "t90", "stabil", "rampe"]


def speichern(ordner, schritte, roh, takt):
    with open(os.path.join(ordner, "schritte.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.writer(fh, delimiter=";")
        wr.writerow(SPALTEN)
        for r in schritte:
            wr.writerow([("ja" if r["gueltig"] else "nein") if k == "gueltig"
                         else r.get(k, "") if k == "nachgeschoben" else zahl(r.get(k)) for k in SPALTEN])
    with open(os.path.join(ordner, "rohdaten.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.writer(fh, delimiter=";")
        wr.writerow(["nr", "fall", "wdh", "t_s", "leistung_w"])
        for z in roh:
            wr.writerow([zahl(v) for v in z])

    zus = []
    print("\nZusammenfassung (Median, in Klammern Min-Max; nur gueltige Schritte)")
    print("Aufloesung: Shelly aktualisiert etwa alle {} s".format(takt or "?"))
    for f in FAELLE:
        gs = [r for r in schritte if r["fall"] == f["name"] and r["gueltig"]]
        alle = [r for r in schritte if r["fall"] == f["name"]]
        zeile = {"fall": f["name"], "von": f["von"], "nach": f["nach"], "gueltig": len(gs), "schritte": len(alle)}
        teile = []
        for g in GROESSEN:
            v = [r[g] for r in gs if r.get(g) is not None]
            if v:
                zeile[g] = statistics.median(v)
                zeile[g + "_min"], zeile[g + "_max"] = min(v), max(v)
                teile.append("{} {:g} ({:g}-{:g})".format(g, zeile[g], min(v), max(v)))
        zus.append(zeile)
        ns = sum(1 for r in alle if r.get("nachgeschoben") == "ja")
        zeile["nachgeschoben"] = ns
        print("  {:<20} {}/{} gueltig{} | {}".format(f["name"], len(gs), len(alle),
              ", {}x nachgeschoben".format(ns) if ns else "", " | ".join(teile) or "-"))
    kopf = ["fall", "von", "nach", "gueltig", "schritte", "nachgeschoben"] + [x for g in GROESSEN for x in (g, g + "_min", g + "_max")]
    with open(os.path.join(ordner, "zusammenfassung.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.writer(fh, delimiter=";")
        wr.writerow(kopf)
        for z in zus:
            wr.writerow([zahl(z.get(k)) for k in kopf])
    grafik(ordner, roh, schritte, zus, takt)


def grafik(ordner, roh, schritte, zus, takt):
    """Eine HTML-Datei, je Fall ein Diagramm mit allen Wiederholungen."""
    farben = ["#2a78d6", "#d9822b", "#2e9e6a", "#b7489b", "#7a6cd6", "#c74545", "#4a9fb0", "#8a8f2a"]
    teile = []
    for z in zus:
        name = z["fall"]
        kurven = {}
        for nr, fall, wdh, t, p in roh:
            if fall == name:
                kurven.setdefault(wdh, []).append((t, p))
        if not kurven:
            continue
        ts = [t for k in kurven.values() for t, _p in k]
        ps = [p for k in kurven.values() for _t, p in k]
        t_lo, t_hi = min(ts), max(ts)
        p_lo, p_hi = min(ps + [0]), max(ps + [0])
        p_pad = max(20, (p_hi - p_lo) * 0.08)
        p_lo, p_hi = p_lo - p_pad, p_hi + p_pad
        W, H, L, R, O, U = 720, 300, 52, 12, 12, 34

        def x(t):
            return L + (t - t_lo) / (t_hi - t_lo or 1) * (W - L - R)

        def y(p):
            return O + (p_hi - p) / (p_hi - p_lo or 1) * (H - O - U)

        svg = ['<svg viewBox="0 0 {} {}" role="img" aria-label="Leistung ueber der Zeit: {}">'.format(W, H, name)]
        schritt_p = 100 if p_hi - p_lo > 400 else 50
        p = int(p_lo // schritt_p + 1) * schritt_p
        while p < p_hi:
            svg.append('<line class="g" x1="{}" x2="{}" y1="{:.1f}" y2="{:.1f}"/><text class="a" x="{}" y="{:.1f}" text-anchor="end">{}</text>'.format(
                L, W - R, y(p), y(p), L - 6, y(p) + 4, p))
            p += schritt_p
        t = int(t_lo // 5 + 1) * 5
        while t <= t_hi:
            svg.append('<line class="g" x1="{:.1f}" x2="{:.1f}" y1="{}" y2="{}"/><text class="a" x="{:.1f}" y="{}" text-anchor="middle">{}</text>'.format(
                x(t), x(t), O, H - U, x(t), H - U + 16, t))
            t += 5
        svg.append('<line class="b" x1="{0:.1f}" x2="{0:.1f}" y1="{1}" y2="{2}"/>'.format(x(0), O, H - U))
        svg.append('<text class="a" x="{:.1f}" y="{}" text-anchor="middle">s nach dem Befehl</text>'.format((L + W - R) / 2, H - 2))
        for k, (wdh, pts) in enumerate(sorted(kurven.items())):
            d = " ".join("{:.1f},{:.1f}".format(x(t), y(p)) for t, p in pts)
            svg.append('<polyline fill="none" stroke="{}" stroke-width="1.6" points="{}"><title>Wiederholung {}</title></polyline>'.format(
                farben[k % len(farben)], d, wdh))
        svg.append("</svg>")
        werte = " · ".join("{} {:g} s".format(n, z[g]) for g, n in (("totzeit", "Totzeit"), ("t90", "t90"), ("stabil", "stabil")) if g in z)
        if "rampe" in z:
            werte += " · Rampe {:g} W/s".format(z["rampe"])
        teile.append('<section><h2>{} <small>{} → {} W · {}/{} gültig</small></h2><p>{}</p>{}</section>'.format(
            name, z["von"], z["nach"], z["gueltig"], z["schritte"], werte or "keine gültigen Schritte", "".join(svg)))
    html = """<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reaktionszeit Solarflow</title><style>
:root{{--bg:#fff;--fg:#1d2430;--mut:#5b6575;--grid:#e3e7ee;--axis:#9aa3b2}}
@media (prefers-color-scheme:dark){{:root{{--bg:#14181f;--fg:#e6e9ef;--mut:#a3acbb;--grid:#2a313c;--axis:#5d6878}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;margin:0 auto;max-width:760px;padding:16px}}
h1{{font-size:1.3rem}}h2{{font-size:1.05rem;margin:1.6rem 0 .2rem}}small{{color:var(--mut);font-weight:400}}p{{color:var(--mut);margin:.2rem 0 .5rem}}
svg{{width:100%;height:auto}}.g{{stroke:var(--grid)}}.b{{stroke:var(--axis);stroke-dasharray:4 3}}.a{{fill:var(--mut);font-size:11px}}
</style></head><body><h1>Reaktionszeit Solarflow</h1>
<p>Je Fall alle Wiederholungen übereinander, Leistung am Shelly (Entladen positiv). Gestrichelt: Befehl abgeschickt. Werte: Median der gültigen Schritte. Auflösung: Shelly aktualisiert etwa alle {} s.</p>
{}</body></html>""".format(takt or "?", "".join(teile))
    with open(os.path.join(ordner, "grafik.html"), "w", encoding="utf-8") as fh:
        fh.write(html)


if __name__ == "__main__":
    main()
