"""9.0.2: Berichtsstatistik - Controller-Log als Datei herunterladen.
  1) Tage von..bis als eine saubere .log.gz, Dateiname mit Datum
  2) Zeilen im Speicher (noch nicht geschrieben) kommen mit, ohne Schreiben
  3) abgebrochenes letztes gzip-Stueck: bis zur letzten ganzen Zeile
  4) Grenzen: hoechstens 7 Tage, bis vor von, kein Log, ungueltiges Datum
  5) Liste der Tage fuer die Seite, heute auch nur mit Zeilen im Speicher
  6) Seite: Texte DE/EN/FR, Elemente
Kein Netzwerk."""
import sys, os, gzip, datetime, re
sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
sys.path.insert(0, sys.argv[1])
import statistik as s

DATA = sys.argv[2]
fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


s._dir = DATA
os.makedirs(s.log_ordner(), exist_ok=True)
heute = datetime.date.today()
gestern = heute - datetime.timedelta(days=1)


def tagesdatei(tag, bloecke, kaputt=b""):
    pfad = os.path.join(s.log_ordner(), tag.strftime(s.LOG_MUSTER))
    with open(pfad, "wb") as f:
        for z in bloecke:
            f.write(gzip.compress(("\n".join(z) + "\n").encode("utf-8"), mtime=0))
        f.write(kaputt)


def zeile(tag, hms, text):
    return "[%s %s] [Script 1] %s" % (tag.isoformat(), hms, text)


tagesdatei(gestern, [[zeile(gestern, "10:00:00", "a1"), zeile(gestern, "10:00:01", "a2")], [zeile(gestern, "10:10:00", "a3")]])
tagesdatei(heute, [[zeile(heute, "00:05:00", "b1")]])
s._puffer[:] = [(heute.strftime(s.LOG_MUSTER), zeile(heute, "00:15:00", "b2 im Speicher"))]

# 1) + 2)
name, body = s.log_export(gestern.isoformat(), heute.isoformat())
txt = gzip.decompress(body).decode("utf-8")
check("1a Dateiname mit von und bis", name == "shelly_debug_%s_%s.log.gz" % (gestern.isoformat(), heute.isoformat()), name)
check("1b alle Zeilen in Reihenfolge", [l.split()[-1] for l in txt.splitlines()][:4] == ["a1", "a2", "a3", "b1"], txt)
check("1c eine saubere gzip-Datei (ein Stueck)", body[:2] == b"\x1f\x8b" and len(re.findall(b"\x1f\x8b\x08", body)) == 1)
check("2a Zeilen im Speicher kommen mit", "b2 im Speicher" in txt.splitlines()[-1], txt)
check("2b Speicher bleibt (wird spaeter geschrieben)", len(s._puffer) == 1)
check("2c heute-Datei nicht veraendert", len(open(os.path.join(s.log_ordner(), heute.strftime(s.LOG_MUSTER)), "rb").read()) < 100)
name, body = s.log_export(heute.isoformat(), heute.isoformat())
check("1d ein Tag: Dateiname mit einem Datum", name == "shelly_debug_%s.log.gz" % heute.isoformat(), name)

# 3) abgebrochenes letztes Stueck
vor = heute - datetime.timedelta(days=2)
ganz = gzip.compress(("\n".join([zeile(vor, "23:00:00", "c2"), zeile(vor, "23:00:01", "c3-halb")]) + "\n").encode("utf-8"), mtime=0)
tagesdatei(vor, [[zeile(vor, "22:00:00", "c1")]], ganz[:len(ganz) - 12])
name, body = s.log_export(vor.isoformat(), vor.isoformat())
txt = gzip.decompress(body).decode("utf-8")
check("3a abgebrochenes Stueck: bis zur letzten ganzen Zeile", txt.splitlines()[0].endswith("c1") and all("c3" not in l or l.endswith("c3-halb") for l in txt.splitlines()), txt)
check("3b Ergebnis endet mit Zeilenende", txt.endswith("\n"))
tagesdatei(vor, [[zeile(vor, "22:00:00", "c1")]], b"\x00" * 64)
check("3c Nullen am Ende werden ignoriert", gzip.decompress(s.log_export(vor.isoformat(), vor.isoformat())[1]).decode().splitlines() == [zeile(vor, "22:00:00", "c1")])

# 4) Grenzen
def fehler(v, b):
    try:
        s.log_export(v, b)
    except ValueError as e:
        return str(e)
    return None
check("4a hoechstens 7 Tage", "7" in (fehler((heute - datetime.timedelta(days=7)).isoformat(), heute.isoformat()) or ""))
check("4b genau 7 Tage gehen", fehler((heute - datetime.timedelta(days=6)).isoformat(), heute.isoformat()) is None)
check("4c bis vor von", fehler(heute.isoformat(), gestern.isoformat()) is not None)
check("4d kein Log im Zeitraum", fehler("2020-01-01", "2020-01-03") is not None)
check("4e ungueltiges Datum", fehler("gestern", "") is not None)
check("4f fehlende Tage werden uebersprungen", fehler((heute - datetime.timedelta(days=5)).isoformat(), (heute - datetime.timedelta(days=2)).isoformat()) is None)

# 5) Liste fuer die Seite
st = s._logs_stand()
tage = [x[0] for x in st["liste"]]
check("5a Liste mit Datum und Groesse", tage == sorted([vor.isoformat(), gestern.isoformat(), heute.isoformat()]) and all(x[1] > 0 for x in st["liste"]), st)
os.remove(os.path.join(s.log_ordner(), heute.strftime(s.LOG_MUSTER)))
st = s._logs_stand()
check("5b heute nur im Speicher: steht in der Liste (0 Bytes)", [heute.isoformat(), 0] in st["liste"], st["liste"])
s._puffer[:] = []
check("5c ohne Speicher und Datei: nicht in der Liste", heute.isoformat() not in [x[0] for x in s._logs_stand()["liste"]])

# 6) Seite
h = s.page_html()
for k in ("dlCard", 'id="von"', 'id="bis"', 'id="logDl"', "statistik/log?von=", "MAXT = 7"):
    check("6 Seite enthaelt " + k, k in h)
for txt6 in ("Log herunterladen", "Download log", "Télécharger le journal", "Gestern + heute", "Yesterday + today", "Hier + aujourd"):
    check("6 Text " + txt6, txt6 in h)
check("6 Grenze Seite = Proxy", s.LOG_DL_TAGE == 7)

print("statistik_log: {} Fehler".format(fails))
sys.exit(1 if fails else 0)
