"""9.3.0: Berichtsstatistik - Tagesergebnisse bleiben nach dem Loeschen der Logs,
Grenze der Regelguete aus der Geraetekonfiguration.
  1) Summe maxOutput aus config_api merken, neuer Eintrag nur bei Aenderung
  2) Grenze je Tag: Konfiguration, Startblock im Log, Ersatzwert, fester Wert
  3) Logs aelter als 60 Tage weg, CSV-Dateien unveraendert (auch mit --neu)
  4) Log ohne Tagesergebnis bleibt liegen, defektes Archiv stoert nicht
Kein Netzwerk."""
import sys, os, csv, gzip, json, datetime, random, subprocess, shutil
sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
sys.path.insert(0, sys.argv[1])
import statistik as s

DATA = sys.argv[2]
fails = 0
CSVS = ("tage.csv", "verlauf_15min.csv", "tagesprofil.csv", "tagesstunden.csv", "geraete.csv")


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


def startblock(p, geraete, luecke=False):
    z = [p + "Version 5.4.2", p + "Multi-Device Controller gestartet", p + "Geraete    : %d" % len(geraete)]
    for i, (g, w) in enumerate(geraete):
        if not (luecke and i == 1):
            z.append(p + "  - [dev%d] %s (<IP-Speicher>): Entladen ja, minSoc 15%%, maxOutput %d W, "
                         "Laden vom Netz ja (maxInput 1000 W, maxSoc 100%%)" % (i, g, w))
    return z + [p + "Setpoint   : 0 W"]


def log(ordner, tag, geraete, last, start=None):
    """Ein Tag, Takt 20 s: Last bis zum Limit gedeckt, Rest aus dem Netz. last(i) = Last im Takt i."""
    os.makedirs(ordner, exist_ok=True)
    limit = sum(w for _g, w in geraete)
    z = []
    t0 = datetime.datetime.combine(tag, datetime.time())
    if start:
        z += startblock("[%s] [Script 1] " % t0, geraete, start == "luecke")
    for i in range(4320):
        p = "[%s] [Script 1] " % (t0 + datetime.timedelta(seconds=20 * i))
        ist = min(last(i), limit)
        z.append(p + "Netzsaldo: %d W | Ist-Summe: %d W | Regelsignal: %d W | Ladekorrektur: 0 W" % (last(i) - ist, ist, ist))
        for g, w in geraete:
            z.append(p + "  %s: SOC %d%% | socL 0 | gridR 1 | Ist %d W | Soll %d W | acMode 2" % (g, 80 - i // 72, ist * w // limit, ist * w // limit))
    with gzip.open(os.path.join(ordner, tag.strftime(s.LOG_MUSTER)), "wt", encoding="utf-8") as f:
        f.write("\n".join(z) + "\n")


def lauf(ordner, *mehr):
    r = subprocess.run([sys.executable, "-X", "utf8", s.analyse_pfad(), "--daten", ordner] + list(mehr),
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def tage(ordner):
    with open(os.path.join(ordner, "tage.csv"), encoding="utf-8", newline="") as f:
        return {r["tag"]: r for r in csv.DictReader(f)}


def inhalt(ordner):
    return {n: open(os.path.join(ordner, n), "rb").read() for n in CSVS}


EINS, ZWEI = [("SF800", 800)], [("SF800", 800), ("SF2400", 2000)]
D = datetime.date(2026, 11, 1)
tag = lambda n: D + datetime.timedelta(days=n)
halb = lambda a, b: (lambda i: a if i % 2 else b)

# 1) Konfiguration merken
s._dir = os.path.join(DATA, "a")
os.makedirs(s.ordner())
pfad = os.path.join(s.ordner(), s.KONFIG_DATEI)
antwort = {"devices": [{"maxOutput": 800}, {"maxOutput": 2000}]}
s._shelly_get = lambda ep: json.dumps(antwort).encode()
check("1a Summe gemerkt", s.konfig_merken() and json.load(open(pfad))[-1]["max_w"] == 2800)
vorher = open(pfad).read()
check("1b gleiche Summe: kein neuer Eintrag", s.konfig_merken() and open(pfad).read() == vorher)
for name, a in (("ohne maxOutput", {"devices": [{"maxOutput": 800}, {}]}), ("leere Liste", {"devices": []}), ("kein Objekt", [])):
    antwort = a
    check("1c %s: nichts geaendert" % name, not s.konfig_merken() and open(pfad).read() == vorher)
json.dump([{"ab": "2026-11-01", "max_w": 2800}], open(pfad, "w"))
antwort = {"devices": [{"maxOutput": 800}]}
s.konfig_merken()
check("1d Aenderung: zweiter Eintrag, alter bleibt", [x["max_w"] for x in json.load(open(pfad))] == [2800, 800])

# 2) Grenze je Tag
o = os.path.join(DATA, "b")
log(o + "/logs", tag(0), EINS, halb(500, 1500), "ja")        # Haelfte der Takte am Limit (800 W, Rest aus dem Netz)
log(o + "/logs", tag(1), EINS, halb(500, 1500))              # ohne Startblock: Wert vom Vortag
log(o + "/logs", tag(2), ZWEI, halb(1900, 3500), "ja")       # Umbau
log(o + "/logs", tag(3), ZWEI, halb(1900, 3500), "luecke")   # Zeile im Log verschluckt: alter Wert
rc, aus = lauf(o)
t = tage(o)
check("2a Startblock 800 W: 780, Takte am Limit zaehlen nicht", rc == 0 and [float(t[str(tag(0))][k]) for k in ("regel_grenze_w", "regel_im_band_pct")] == [780, 100], aus)
check("2b1 Meldung nennt Summe und Herkunft (Startblock)", "Regelgüte bis 2780 W Ist-Summe (Summe maxOutput 2800 W − 20 W, aus dem Startblock im Log)" in aus, aus)
check("2b gilt am Folgetag weiter", float(t[str(tag(1))]["regel_grenze_w"]) == 780)
check("2c 800 + 2000 W: 2780, 1900 W zaehlt als geregelt", [float(t[str(tag(2))][k]) for k in ("regel_grenze_w", "regel_im_band_pct")] == [2780, 100])
check("2d unvollstaendiger Startblock aendert nichts", float(t[str(tag(3))]["regel_grenze_w"]) == 2780)
h = open(o + "/bericht.html", encoding="utf-8").read()
check("2e Bericht nennt den Bereich", "je nach Tag 780 bis 2780 W" in h)
json.dump([{"ab": str(tag(1)), "max_w": 1600}, {"ab": str(tag(3)), "max_w": 2400}], open(o + "/geraete_konfig.json", "w"))
rc, aus = lauf(o)
check("2f1 Meldung nennt die Geraetekonfiguration", "bis 2380 W Ist-Summe (Summe maxOutput 2400 W − 20 W, aus der Gerätekonfiguration)" in aus, aus)
check("2f Konfiguration je Tag, davor Startblock", [float(t["regel_grenze_w"]) for t in tage(o).values()] == [780, 1580, 1580, 2380])
json.dump({"SATT_SCHWELLE_W": 1580}, open(o + "/analyse_config_local.json", "w"))
rc, aus = lauf(o)
check("2g fester Wert geht vor, mit Hinweis", [float(t["regel_grenze_w"]) for t in tage(o).values()] == [1580] * 4 and "passen 2380 W" in aus, aus)
o = os.path.join(DATA, "c")
log(o + "/logs", tag(0), EINS, halb(500, 600))
rc, aus = lauf(o)
check("2h1 Meldung nennt den Ersatzwert", "bis 1580 W Ist-Summe (Ersatzwert, Gerätekonfiguration nicht bekannt)" in aus, aus)
check("2h nichts bekannt: 1580 wie bisher", float(tage(o)[str(tag(0))]["regel_grenze_w"]) == 1580)
json.dump([{"ab": str(tag(9)), "max_w": 800}], open(o + "/geraete_konfig.json", "w"))
lauf(o)
check("2i Tage vor der ersten Aufzeichnung: aelteste Konfiguration", float(tage(o)[str(tag(0))]["regel_grenze_w"]) == 780)

# 3) Logs loeschen, Daten bleiben
s._dir = os.path.join(DATA, "d")
o = s.ordner()
rnd = random.Random(1)
for n in range(5):
    log(o + "/logs", tag(n), ZWEI if n > 1 else EINS, lambda i: rnd.randint(0, 3500), "ja" if n in (0, 2) else None)
rc, aus = lauf(o)
voll = inhalt(o)
heute = tag(3 + s.TAGE)
check("3a drei Logs geloescht", s.aufraeumen(heute) == 3 and len(os.listdir(o + "/logs")) == 2)
check("3b drei Tage im Archiv", len(os.listdir(o + "/archiv")) == 3)
rc, aus = lauf(o)
check("3c alle CSV-Dateien unveraendert", rc == 0 and inhalt(o) == voll, aus)
check("3d nichts neu gerechnet", "0 neu ausgewertet" in aus and "3 Tage aus dem Archiv" in aus, aus)
rc, aus = lauf(o, "--neu")
check("3e auch mit --neu unveraendert", rc == 0 and inhalt(o) == voll, aus)
shutil.rmtree(o + "/cache")
rc, aus = lauf(o)
check("3f auch ohne cache/ unveraendert", rc == 0 and inhalt(o) == voll, aus)
s.aufraeumen(heute + datetime.timedelta(days=9))
rc, aus = lauf(o)
check("3g alle Logs weg: Bericht bleibt", rc == 0 and inhalt(o) == voll and not os.listdir(o + "/logs"), aus)

# Bausteine des Tagesverlaufs passen zu tagesprofil.csv (Mittel ueber alle vollen Tage)
with open(os.path.join(o, "tagesstunden.csv"), encoding="utf-8", newline="") as f:
    std = list(csv.DictReader(f))
with open(os.path.join(o, "tagesprofil.csv"), encoding="utf-8", newline="") as f:
    prof = {r["stunde"]: r for r in csv.DictReader(f)}
teil = [r for r in std if r["stunde"] == "12"]
mittel = sum(int(r["netzsaldo_summe"]) for r in teil) / sum(int(r["takte"]) for r in teil)
check("3h tagesstunden.csv: 5 Tage x 24 Stunden, Mittel wie Tagesprofil",
      len(std) == 120 and abs(mittel - float(prof["12"]["netzsaldo_w"])) <= 0.051, (len(std), mittel))
check("3i SOC-Haeufigkeiten je Geraet, Summe = Takte, fehlendes Geraet leer",
      sum(int(x.split(":")[1]) for x in teil[0]["soc_sf800"].split()) == int(teil[0]["takte"]) and teil[0]["soc_sf2400"] == "" and teil[-1]["soc_sf2400"] != "", teil[0])

# 4) Sicherheit
log(o + "/logs", tag(5), ZWEI, halb(500, 600))
check("4a ohne Tagesergebnis bleibt das Log", s.aufraeumen(heute + datetime.timedelta(days=99)) == 0 and len(os.listdir(o + "/logs")) == 1)
with open(o + "/archiv/shelly_debug_261101.log.json", "w") as f:
    f.write("{kaputt")
rc, aus = lauf(o)
check("4b defekte Archivdatei: Warnung, Rest bleibt", rc == 0 and "nicht lesbar" in aus and len(tage(o)) == 5, aus)
rc, aus = lauf(o, os.path.join(DATA, "c", "logs"))
check("4c fremder Log-Ordner: ohne Archiv", rc == 0 and len(tage(o)) == 1, aus)

# 5) Vorlage und Standardwerte gleich: eine eigene Datei mit nur einem Wert aendert sonst nichts
o = os.path.join(DATA, "e")
log(o + "/logs", datetime.date(2026, 9, 1), EINS, halb(500, 600))
json.dump({"BAND_W": 30}, open(o + "/analyse_config_local.json", "w"))
rc, aus = lauf(o)
check("5a eigene Datei ohne ZEITRAUM_VON: auch Tage vor dem 06.10.2026", rc == 0 and "2026-09-01" in tage(o), aus)
import ast
vorlage = json.load(open(os.path.join(os.path.dirname(s.analyse_pfad()), "analyse_config.json"), encoding="utf-8"))
quelle = ast.parse(open(s.analyse_pfad(), encoding="utf-8").read())
std = {}
for n in quelle.body:
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in vorlage and n.targets[0].id not in std:
        std[n.targets[0].id] = ast.literal_eval(n.value)
check("5b Vorlage = Standardwerte in analyse.py", json.loads(json.dumps(std)) == {k: v for k, v in vorlage.items() if k[0] != "_"}, std)

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
