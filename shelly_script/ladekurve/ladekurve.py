#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
Lade- und Entladekurve der Akkupacks eines Solarflows aufzeichnen.

Ablauf: Reserve (minSoc) auf MIN_SOC setzen, dann je Durchlauf
  Entladen -> Pause -> Laden -> Pause   (START_MIT = "entladen", Standard)
  Laden -> Pause -> Entladen -> Pause   (START_MIT = "laden")
Die Messung endet immer mit Laden: bei START_MIT = "laden" folgt nach dem
letzten Durchlauf noch einmal Laden -> Pause (als eigener Durchlauf gezaehlt).
mit einem Messpunkt alle TAKT_S Sekunden, auch in den Pausen. Entladen endet
bei socLimit 2 oder wenn die schwaechste Zelle zweimal hintereinander unter
ENDE_V liegt (unter HART_V sofort), Laden bei socLimit 1.

Der Befehl geht per zenSDK an den Solarflow (POST /properties/write) und wird
mit jedem Messpunkt wiederholt. smartMode bleibt 1 (Werte im RAM, nicht im
Flash). Am Ende (auch bei Strg+C oder Fehler) werden Stellwerte und Reserve
von vorher zurueckgeschrieben.

Ergebnis: messwerte.csv (je Messpunkt und Pack eine Zeile, laufend
geschrieben), phasen.csv, start.txt und grafik.html mit
  a) minVol und maxVol ueber der Zeit
  b) minVol und maxVol ueber dem SoC (Entladen und Laden getrennt)
Seriennummern werden nicht gespeichert.

Aenderungen:
  1.1.0  START_MIT: Durchlauf wahlweise mit Laden beginnen; Messung endet
         immer mit Laden
  1.0.0  erste Fassung

Aufruf: python ladekurve.py [--config datei.py] [--ja]
        python ladekurve.py --grafik <Ergebnisordner>
  --config  andere Konfigurationsdatei (Standard: config_local.py, sonst config.py)
  --ja      ohne Rueckfrage starten
  --grafik  grafik.html aus einer vorhandenen messwerte.csv neu erzeugen
"""

import csv
import importlib.util
import json
import os
import sys
import time
import urllib.request

VERSION = "1.1.0"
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
    spec = importlib.util.spec_from_file_location("lk_config", pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, pfad


ARGV = sys.argv[1:]
if any(a in ("-h", "--help") for a in ARGV):
    print(__doc__)
    sys.exit(0)
NUR_GRAFIK = "--grafik" in ARGV
if not NUR_GRAFIK:
    cfg, CFG_PFAD = lade_config(ARGV)
else:
    cfg, CFG_PFAD = None, ""


def c(name, default):
    return getattr(cfg, name, default)


SOLARFLOW = str(c("SOLARFLOW", "")).rstrip("/")
ENTLADEN_W = c("ENTLADEN_W", 400)
LADEN_W = c("LADEN_W", 400)
DURCHLAEUFE = c("DURCHLAEUFE", 2)
START_MIT = str(c("START_MIT", "entladen")).strip().lower()
TAKT_S = c("TAKT_S", 30)
PAUSE_S = c("PAUSE_S", 120)
MIN_SOC = c("MIN_SOC", 5)
ENDE_V = c("ENDE_V", 2.9)
HART_V = c("HART_V", 2.8)
KEINE_ANTWORT_S = c("KEINE_ANTWORT_S", 120)
MAX_PHASE_H = c("MAX_PHASE_H", 12)
AUSGABE_ORDNER = c("AUSGABE_ORDNER", ".")
PRUEF_S = c("PRUEF_S", 10)        # so lange pruefen, ob jemand anderes schreibt


def fehler_konfig():
    if not SOLARFLOW.startswith("http") or "<" in SOLARFLOW:
        return "SOLARFLOW ist nicht eingetragen ({})".format(os.path.basename(CFG_PFAD))
    for name, wert in (("ENTLADEN_W", ENTLADEN_W), ("LADEN_W", LADEN_W)):
        if not isinstance(wert, (int, float)) or wert <= 0:
            return "{} muss groesser als 0 sein ({})".format(name, wert)
    if not isinstance(DURCHLAEUFE, int) or DURCHLAEUFE < 1:
        return "DURCHLAEUFE muss mindestens 1 sein ({})".format(DURCHLAEUFE)
    if START_MIT not in ("entladen", "laden"):
        return "START_MIT muss \"entladen\" oder \"laden\" sein ({})".format(START_MIT)
    if not 0 < TAKT_S <= 300:
        return "TAKT_S muss zwischen 0 und 300 liegen ({})".format(TAKT_S)
    if not 0 <= MIN_SOC <= 50:
        return "MIN_SOC muss zwischen 0 und 50 liegen ({})".format(MIN_SOC)
    if not 2.5 <= HART_V <= ENDE_V <= 3.4:
        return "Es muss gelten 2,5 <= HART_V <= ENDE_V <= 3,4 ({} / {})".format(HART_V, ENDE_V)
    if KEINE_ANTWORT_S < TAKT_S:
        return "KEINE_ANTWORT_S muss mindestens TAKT_S sein ({} / {})".format(KEINE_ANTWORT_S, TAKT_S)
    return None


# ---------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------
def http_json(url, data=None, timeout=5.0):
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
    return http_json(SOLARFLOW + "/properties/report")


def schreibe(sn, props):
    return http_json(SOLARFLOW + "/properties/write", {"sn": sn, "properties": props})


def props_fuer(phase):
    """Phase -> zenSDK-Werte (wie im Controller)."""
    if phase == "entladen":
        return {"acMode": 2, "outputLimit": int(ENTLADEN_W), "inputLimit": 0, "smartMode": 1}
    if phase == "laden":
        return {"acMode": 1, "outputLimit": 0, "inputLimit": int(LADEN_W), "smartMode": 1}
    return {"acMode": 1, "outputLimit": 0, "inputLimit": 0, "smartMode": 1}


# ---------------------------------------------------------------
# Umrechnung (siehe CLAUDE.md, Referenz Geraete-Report)
# ---------------------------------------------------------------
def volt(x):
    return round(x / 100.0, 2) if isinstance(x, (int, float)) and x > 0 else None


def grad(x):
    return round((x - 2731) / 10.0, 1) if isinstance(x, (int, float)) and x > 0 else None


def zahl(x):
    """Dezimalkomma fuer die CSV (wie simplemon)."""
    if x is None:
        return ""
    if isinstance(x, float):
        return ("%.3f" % x).rstrip("0").rstrip(".").replace(".", ",")
    return str(x)


def packs(rep):
    return [p for p in rep.get("packData") or [] if isinstance(p, dict)]


def min_zelle(rep):
    """Kleinste Zellspannung aller Packs in V; schlafende Packs (0) zaehlen nicht."""
    v = [volt(p.get("minVol")) for p in packs(rep)]
    v = [x for x in v if x is not None]
    return min(v) if v else None


# Spalten der messwerte.csv: je Messpunkt und Pack eine Zeile
SPALTEN = ["zeit", "t_min", "durchlauf", "phase", "pack",
           "soc_pack", "minVol_V", "maxVol_V", "totalVol_V", "pack_power_W", "pack_state", "pack_temp_C",
           "soc_geraet", "socLimit", "acMode", "outputLimit_W", "inputLimit_W",
           "packInputPower_W", "outputPackPower_W", "outputHomePower_W", "gridInputPower_W",
           "solarInputPower_W", "BatVolt_V", "geraet_temp_C"]


def zeilen(rep, zeit, t_min, durchlauf, phase):
    pr = rep.get("properties") or {}
    hub = [pr.get("electricLevel"), pr.get("socLimit"), pr.get("acMode"), pr.get("outputLimit"),
           pr.get("inputLimit"), pr.get("packInputPower"), pr.get("outputPackPower"), pr.get("outputHomePower"),
           pr.get("gridInputPower"), pr.get("solarInputPower"), volt(pr.get("BatVolt")), grad(pr.get("hyperTmp"))]
    out = []
    for i, p in enumerate(packs(rep)):
        out.append([zeit, t_min, durchlauf, phase, i + 1,
                    p.get("socLevel"), volt(p.get("minVol")), volt(p.get("maxVol")), volt(p.get("totalVol")),
                    p.get("power"), p.get("state"), grad(p.get("maxTemp"))] + hub)
    return out


# ---------------------------------------------------------------
# Messung
# ---------------------------------------------------------------
class Abbruch(Exception):
    pass


class Lauf:
    def __init__(self, sn, ordner):
        self.sn = sn
        self.ordner = ordner
        self.t_start = time.monotonic()
        self.letzte_antwort = time.monotonic()
        self.phasen = []
        self.fh = open(os.path.join(ordner, "messwerte.csv"), "w", newline="", encoding="utf-8-sig")
        self.wr = csv.writer(self.fh, delimiter=";")
        self.wr.writerow(SPALTEN)
        self.fh.flush()

    def punkt(self, durchlauf, phase, props):
        """Befehl wiederholen, Report lesen, Zeilen schreiben. Gibt den Report
        oder None zurueck (keine Antwort)."""
        try:
            schreibe(self.sn, props)
            rep = report()
        except Exception as e:
            weg = time.monotonic() - self.letzte_antwort
            print("  keine Antwort ({:.0f} s): {}".format(weg, str(e)[:80]))
            if weg >= KEINE_ANTWORT_S:
                raise Abbruch("Solarflow antwortet seit {:.0f} s nicht".format(weg))
            return None
        self.letzte_antwort = time.monotonic()
        t_min = round((time.monotonic() - self.t_start) / 60.0, 2)
        for z in zeilen(rep, time.strftime("%Y-%m-%d %H:%M:%S"), t_min, durchlauf, phase):
            self.wr.writerow([zahl(v) for v in z])
        self.fh.flush()
        return rep

    def phase(self, durchlauf, phase):
        """Eine Phase bis zum Ende. Gibt den Grund des Endes zurueck."""
        props = props_fuer(phase)
        t0 = time.monotonic()
        naechster = t0
        unter = 0
        erster = letzter = None
        energie_wh = 0.0
        t_letzt = None
        grund = None
        print("\n[Durchlauf {}] {} ({})".format(durchlauf, phase.capitalize(),
              "{} W".format(ENTLADEN_W if phase == "entladen" else LADEN_W) if phase != "pause" else
              "{} s".format(PAUSE_S)))
        while True:
            rep = self.punkt(durchlauf, phase, props)
            jetzt = time.monotonic()
            if rep is not None:
                pr = rep.get("properties") or {}
                erster = erster or rep
                letzter = rep
                # Energie am Akku: Entladen = packInputPower, Laden = outputPackPower
                w = pr.get("packInputPower" if phase == "entladen" else "outputPackPower")
                if isinstance(w, (int, float)) and t_letzt is not None:
                    energie_wh += w * (jetzt - t_letzt) / 3600.0
                t_letzt = jetzt
                mv = min_zelle(rep)
                print("  {:>6.1f} min | SoC {:>3} % | Zelle min {} V | socLimit {} | Akku {} W | PV {} W".format(
                    (jetzt - self.t_start) / 60.0, pr.get("electricLevel"),
                    zahl(mv) or "?", pr.get("socLimit"),
                    pr.get("packInputPower" if phase != "laden" else "outputPackPower"), pr.get("solarInputPower")))
                if phase == "entladen":
                    if pr.get("socLimit") == 2:
                        grund = "socLimit 2 (leer)"
                    elif mv is not None and mv < HART_V:
                        grund = "Zelle {} V unter {} V".format(zahl(mv), zahl(HART_V))
                    else:
                        unter = unter + 1 if mv is not None and mv < ENDE_V else 0
                        if unter >= 2:
                            grund = "Zelle {} V zweimal unter {} V".format(zahl(mv), zahl(ENDE_V))
                elif phase == "laden" and pr.get("socLimit") == 1:
                    grund = "socLimit 1 (voll)"
            if phase == "pause" and jetzt - t0 >= PAUSE_S:
                grund = "Pause vorbei"
            if grund is None and phase != "pause" and jetzt - t0 >= MAX_PHASE_H * 3600:
                grund = "nach {} h ohne Ende abgebrochen".format(MAX_PHASE_H)
            if grund:
                break
            naechster += TAKT_S
            time.sleep(max(0.0, naechster - time.monotonic()))
        if phase == "pause":
            return grund
        pr0 = (erster or {}).get("properties") or {}
        pr1 = (letzter or {}).get("properties") or {}
        self.phasen.append({"durchlauf": durchlauf, "phase": phase, "dauer_min": round((time.monotonic() - t0) / 60.0, 1),
                            "soc_start": pr0.get("electricLevel"), "soc_ende": pr1.get("electricLevel"),
                            "zelle_min_ende_V": min_zelle(letzter or {}), "energie_Wh": round(energie_wh),
                            "grund": grund})
        print("  -> Ende: {}".format(grund))
        if "abgebrochen" in grund:
            raise Abbruch(grund)
        return grund

    def schliessen(self):
        self.fh.close()


def start_text(rep, ok_minsoc, gelesen, minsoc_vorher):
    pr = rep.get("properties") or {}
    z = ["Ladekurve {} - Start {}".format(VERSION, time.strftime("%Y-%m-%d %H:%M:%S")),
         "Geraet: {}, Report-Version {}, {} Akkupack(s)".format(rep.get("product", "?"), rep.get("version", "?"),
                                                              len(packs(rep))),
         "SoC {} %, Ladegrenze (socSet) {} %, socLimit {}".format(
             pr.get("electricLevel"), zahl(pr["socSet"] / 10.0) if isinstance(pr.get("socSet"), (int, float)) else "?",
             pr.get("socLimit")),
         "Reserve (minSoc) vorher {} %, waehrend der Messung {} %{}".format(
             zahl(minsoc_vorher / 10.0) if isinstance(minsoc_vorher, (int, float)) else "?", MIN_SOC,
             "" if ok_minsoc else " - Geraet meldet {} % (wird so verwendet)".format(zahl(gelesen))),
         "Geraet: Temperatur {} Grad C, Akkuspannung {} V, PV {} W".format(
             zahl(grad(pr.get("hyperTmp"))), zahl(volt(pr.get("BatVolt"))), pr.get("solarInputPower")),
         "Grenzen: Entladen {} W, Laden {} W (Geraet: inverseMaxPower {} W, chargeMaxLimit {} W)".format(
             ENTLADEN_W, LADEN_W, pr.get("inverseMaxPower"), pr.get("chargeMaxLimit")),
         "Plan: {} Durchlaeufe, Beginn mit {}, Ende immer mit Laden, Messpunkt alle {} s, Pause {} s, Ende Entladen bei socLimit 2 oder Zelle "
         "zweimal unter {} V (sofort unter {} V), Ende Laden bei socLimit 1".format(
             DURCHLAEUFE, START_MIT, TAKT_S, PAUSE_S, zahl(ENDE_V), zahl(HART_V)),
         ""]
    for i, p in enumerate(packs(rep)):
        z.append("Pack {}: Typ {}, SoC {} %, Zelle {}-{} V, Packspannung {} V, Temperatur {} Grad C, Firmware {}".format(
            i + 1, p.get("packType"), p.get("socLevel"), zahl(volt(p.get("minVol"))), zahl(volt(p.get("maxVol"))),
            zahl(volt(p.get("totalVol"))), zahl(grad(p.get("maxTemp"))), p.get("softVersion")))
    return "\n".join(z) + "\n"


def main():
    fk = fehler_konfig()
    if fk:
        sys.exit("FEHLER: " + fk)
    print("Ladekurve {} - Konfiguration: {}".format(VERSION, os.path.basename(CFG_PFAD)))
    try:
        rep = report()
    except Exception as e:
        sys.exit("FEHLER: Solarflow nicht erreichbar ({})".format(e))
    sn = rep.get("sn")
    pr = rep.get("properties") or {}
    if not sn:
        sys.exit("FEHLER: Report ohne Seriennummer")
    if not packs(rep):
        sys.exit("FEHLER: Report ohne Akkupacks (packData)")
    max_aus = pr.get("inverseMaxPower") or 800
    max_ein = pr.get("chargeMaxLimit") or 800
    if ENTLADEN_W > max_aus or LADEN_W > max_ein:
        sys.exit("FEHLER: Leistung ueber der Grenze des Geraets ({} W Entladen, {} W Laden)".format(max_aus, max_ein))
    if isinstance(pr.get("socSet"), (int, float)) and pr["socSet"] < 1000:
        print("HINWEIS: Ladegrenze (socSet) steht auf {} % - Laden endet dort, nicht bei 100 %".format(
            zahl(pr["socSet"] / 10.0)))
    vorher = {k: pr.get(k) for k in ("acMode", "outputLimit", "inputLimit", "smartMode", "minSoc")}
    print("Solarflow: {}, {} Akkupack(s), SoC {} %".format(rep.get("product", "?"), len(packs(rep)), pr.get("electricLevel")))
    schritte = ["Entladen {} W".format(ENTLADEN_W), "Pause", "Laden {} W".format(LADEN_W), "Pause"]
    if START_MIT == "laden":
        schritte = schritte[2:] + schritte[:2]
    print("Plan: {} Durchlaeufe ({}){}, Messpunkt alle {} s".format(
        DURCHLAEUFE, ", ".join(schritte),
        ", zum Schluss noch einmal Laden {} W, Pause".format(LADEN_W) if START_MIT == "laden" else "", TAKT_S))
    print("Das kann viele Stunden dauern. Der Controller (Regel-Script) muss fuer diesen Speicher ANGEHALTEN sein.")
    if "--ja" not in ARGV:
        if input("Starten? (j/n) ").strip().lower() not in ("j", "ja", "y", "yes"):
            sys.exit(0)

    print("Pruefe {} s, ob jemand anderes schreibt ...".format(PRUEF_S))
    time.sleep(PRUEF_S)
    pr2 = report().get("properties") or {}
    if any(pr2.get(k) != pr.get(k) for k in ("acMode", "outputLimit", "inputLimit")):
        sys.exit("FEHLER: Stellwerte haben sich ohne dieses Programm geaendert - laeuft der Controller noch?")

    stempel = time.strftime("%Y%m%d-%H%M%S")
    ordner = os.path.join(HERE if AUSGABE_ORDNER == "." else AUSGABE_ORDNER, "ergebnis-" + stempel)
    os.makedirs(ordner, exist_ok=True)

    lauf = None
    abbruch = None
    try:
        # Reserve setzen und zuruecklesen
        schreibe(sn, dict(props_fuer("pause"), minSoc=int(MIN_SOC * 10)))
        time.sleep(min(5, TAKT_S))
        rep = report()
        gelesen = (rep.get("properties") or {}).get("minSoc")
        gelesen = gelesen / 10.0 if isinstance(gelesen, (int, float)) else None
        ok_minsoc = gelesen == MIN_SOC
        if not ok_minsoc:
            print("HINWEIS: Reserve (minSoc) {} % nicht angenommen, Geraet meldet {} %".format(MIN_SOC, zahl(gelesen)))
        txt = start_text(rep, ok_minsoc, gelesen, vorher.get("minSoc"))
        print("\n" + txt)
        with open(os.path.join(ordner, "start.txt"), "w", encoding="utf-8") as fh:
            fh.write(txt)

        lauf = Lauf(sn, ordner)
        reihe = ("laden", "entladen") if START_MIT == "laden" else ("entladen", "laden")
        for d in range(1, DURCHLAEUFE + 1):
            for ph in reihe:
                lauf.phase(d, ph)
                lauf.phase(d, "pause")
        if START_MIT == "laden":
            # Messung endet immer mit Laden: Akku ist danach voll
            lauf.phase(DURCHLAEUFE + 1, "laden")
            lauf.phase(DURCHLAEUFE + 1, "pause")
    except Abbruch as e:
        abbruch = str(e)
        print("\nAbbruch: " + abbruch)
    except KeyboardInterrupt:
        abbruch = "Strg+C"
        print("\nAbbruch (Strg+C)")
    finally:
        wieder = {k: v for k, v in vorher.items() if v is not None}
        for versuch in range(3):          # nach einem Ausfall evtl. erst wieder erreichbar
            try:
                schreibe(sn, wieder)
                print("\nZustand von vorher zurueckgeschrieben: {}".format(wieder))
                break
            except Exception as e:
                if versuch == 2:
                    print("\nWARNUNG: Zustand von vorher NICHT zurueckgeschrieben ({}) - bitte von Hand pruefen: {}".format(
                        e, wieder))
                else:
                    time.sleep(min(10, TAKT_S))
        if lauf:
            lauf.schliessen()

    if lauf:
        speichern_phasen(ordner, lauf.phasen, abbruch)
        grafik(ordner)
        print("\nErgebnis: {}".format(ordner))


# ---------------------------------------------------------------
# Ausgabe
# ---------------------------------------------------------------
PH_SPALTEN = ["durchlauf", "phase", "dauer_min", "soc_start", "soc_ende", "zelle_min_ende_V", "energie_Wh", "grund"]


def speichern_phasen(ordner, phasen, abbruch):
    with open(os.path.join(ordner, "phasen.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.writer(fh, delimiter=";")
        wr.writerow(PH_SPALTEN)
        for p in phasen:
            wr.writerow([zahl(p.get(k)) for k in PH_SPALTEN])
        if abbruch:
            wr.writerow(["", "", "", "", "", "", "", "Abbruch: " + abbruch])
    print("\nPhasen:")
    for p in phasen:
        print("  Durchlauf {} {:<9} {:>6} min, SoC {} -> {} %, {} Wh am Akku, Ende: {}".format(
            p["durchlauf"], p["phase"], p["dauer_min"], p["soc_start"], p["soc_ende"], p["energie_Wh"], p["grund"]))


def lies_csv(ordner):
    def f(x):
        if x in ("", None):
            return None
        try:
            return float(x.replace(",", "."))
        except ValueError:
            return x
    with open(os.path.join(ordner, "messwerte.csv"), encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh, delimiter=";")
        return [{k: f(v) for k, v in r.items()} for r in rd]


FARBE = {"minVol_V": "#2a78d6", "maxVol_V": "#d9822b"}


def _achsen(svg, W, H, L, R, O, U, x_lo, x_hi, y_lo, y_hi, x, y, x_schritt, x_text):
    v = round(y_lo + 0.05 - (y_lo % 0.05), 2)
    while v <= y_hi:
        svg.append('<line class="g" x1="{}" x2="{}" y1="{:.1f}" y2="{:.1f}"/><text class="a" x="{}" y="{:.1f}" '
                   'text-anchor="end">{}</text>'.format(L, W - R, y(v), y(v), L - 6, y(v) + 4, ("%.2f" % v).replace(".", ",")))
        v = round(v + 0.05, 2)
    t = (int(x_lo // x_schritt) + 1) * x_schritt
    while t <= x_hi:
        svg.append('<line class="g" x1="{:.1f}" x2="{:.1f}" y1="{}" y2="{}"/><text class="a" x="{:.1f}" y="{}" '
                   'text-anchor="middle">{:g}</text>'.format(x(t), x(t), O, H - U, x(t), H - U + 16, t))
        t += x_schritt
    svg.append('<text class="a" x="{:.1f}" y="{}" text-anchor="middle">{}</text>'.format((L + W - R) / 2, H - 2, x_text))


def _diagramm(kurven, x_lo, x_hi, x_schritt, x_text, titel, baender=()):
    """kurven: [(punkte [(x, y)], farbe, gestrichelt, titel)]"""
    ys = [p[1] for k in kurven for p in k[0]]
    if not ys:
        return "<p>keine Werte</p>"
    y_lo, y_hi = min(ys) - 0.03, max(ys) + 0.03
    W, H, L, R, O, U = 720, 320, 48, 12, 12, 34

    def x(t):
        return L + (t - x_lo) / (x_hi - x_lo or 1) * (W - L - R)

    def y(v):
        return O + (y_hi - v) / (y_hi - y_lo or 1) * (H - O - U)

    svg = ['<svg viewBox="0 0 {} {}" role="img" aria-label="{}">'.format(W, H, titel)]
    for a, b, cls in baender:
        svg.append('<rect class="{}" x="{:.1f}" y="{}" width="{:.1f}" height="{}"/>'.format(
            cls, x(a), O, max(0.5, x(b) - x(a)), H - O - U))
    _achsen(svg, W, H, L, R, O, U, x_lo, x_hi, y_lo, y_hi, x, y, x_schritt, x_text)
    for pts, farbe, strich, t in kurven:
        if len(pts) < 2:
            continue
        svg.append('<polyline fill="none" stroke="{}" stroke-width="1.6"{} points="{}"><title>{}</title></polyline>'.format(
            farbe, ' stroke-dasharray="5 3"' if strich else "",
            " ".join("{:.1f},{:.1f}".format(x(a), y(b)) for a, b in pts), t))
    svg.append("</svg>")
    return "".join(svg)


def grafik(ordner):
    zeilen_ = lies_csv(ordner)
    if not zeilen_:
        print("Keine Messwerte - keine Grafik")
        return
    packnr = sorted({int(r["pack"]) for r in zeilen_ if isinstance(r.get("pack"), float)})
    teile = []
    for nr in packnr:
        rs = [r for r in zeilen_ if r.get("pack") == nr]
        # Zeitachse: bis 2 h in Minuten, sonst in Stunden
        t_max = max(r["t_min"] for r in rs) or 1
        if t_max <= 120:
            teiler, einheit = 1.0, "Minuten ab Start"
            schritt = 5 if t_max <= 30 else 10 if t_max <= 60 else 20
        else:
            teiler, einheit = 60.0, "Stunden ab Start"
            schritt = 1 if t_max <= 720 else 2 if t_max <= 1800 else 4
        # a) ueber der Zeit, Phasen als Hintergrund
        baender, start, akt = [], None, None
        for r in rs + [{"phase": None, "t_min": rs[-1]["t_min"]}]:
            if r["phase"] != akt:
                if akt in ("entladen", "laden"):
                    baender.append((start / teiler, r["t_min"] / teiler, "e" if akt == "entladen" else "l"))
                akt, start = r["phase"], r["t_min"]
        kurven_a = [([(r["t_min"] / teiler, r[g]) for r in rs if isinstance(r.get(g), float)], FARBE[g], False, g[:6])
                    for g in ("minVol_V", "maxVol_V")]
        a = _diagramm(kurven_a, 0, t_max / teiler, schritt, einheit, "Pack {}: Zellspannung ueber der Zeit".format(nr), baender)
        # b) ueber dem SoC des Packs, je Durchlauf und Richtung eine Kurve
        kurven_b = []
        for d in sorted({r["durchlauf"] for r in rs}):
            for ph in ("entladen", "laden"):
                sel = [r for r in rs if r["durchlauf"] == d and r["phase"] == ph and isinstance(r.get("soc_pack"), float)]
                for g in ("minVol_V", "maxVol_V"):
                    pts = [(r["soc_pack"], r[g]) for r in sel if isinstance(r.get(g), float)]
                    kurven_b.append((pts, FARBE[g], ph == "laden", "Durchlauf {:g}, {}, {}".format(d, ph, g[:6])))
        b = _diagramm(kurven_b, 0, 100, 10, "SoC des Packs in %", "Pack {}: Zellspannung ueber dem SoC".format(nr))
        teile.append('<section><h2>Pack {}</h2><h3>a) minVol und maxVol über der Zeit</h3>{}'
                     '<h3>b) minVol und maxVol über dem SoC</h3>{}</section>'.format(nr, a, b))
    start = ""
    p = os.path.join(ordner, "start.txt")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            start = "<pre>{}</pre>".format(fh.read().replace("&", "&amp;").replace("<", "&lt;"))
    html = """<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ladekurve Solarflow</title><style>
:root{{--bg:#fff;--fg:#1d2430;--mut:#5b6575;--grid:#e3e7ee;--e:rgba(42,120,214,.08);--l:rgba(46,158,106,.10)}}
@media (prefers-color-scheme:dark){{:root{{--bg:#14181f;--fg:#e6e9ef;--mut:#a3acbb;--grid:#2a313c;--e:rgba(90,150,230,.12);--l:rgba(80,190,130,.12)}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;margin:0 auto;max-width:760px;padding:16px}}
h1{{font-size:1.3rem}}h2{{font-size:1.1rem;margin:1.8rem 0 .2rem}}h3{{font-size:.95rem;margin:1rem 0 .2rem;color:var(--mut)}}
p,pre{{color:var(--mut)}}pre{{font-size:12px;white-space:pre-wrap}}svg{{width:100%;height:auto}}
.g{{stroke:var(--grid)}}.a{{fill:var(--mut);font-size:11px}}.e{{fill:var(--e)}}.l{{fill:var(--l)}}
.k{{display:inline-block;width:18px;height:0;border-top:2px solid;vertical-align:middle;margin:0 4px 0 10px}}
</style></head><body><h1>Ladekurve Solarflow</h1>
<p><span class="k" style="border-color:#2a78d6"></span>minVol (schwächste Zelle)<span class="k" style="border-color:#d9822b"></span>maxVol (stärkste Zelle).
In a) Hintergrund blau = Entladen, grün = Laden, ohne Farbe = Pause. In b) durchgezogen = Entladen, gestrichelt = Laden.</p>
{}{}</body></html>""".format("".join(teile), start)
    with open(os.path.join(ordner, "grafik.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    print("Grafik: {}".format(os.path.join(ordner, "grafik.html")))


if __name__ == "__main__":
    if NUR_GRAFIK:
        i = ARGV.index("--grafik")
        if i + 1 >= len(ARGV) or not os.path.exists(os.path.join(ARGV[i + 1], "messwerte.csv")):
            sys.exit("--grafik braucht einen Ergebnisordner mit messwerte.csv")
        grafik(ARGV[i + 1])
    else:
        main()
