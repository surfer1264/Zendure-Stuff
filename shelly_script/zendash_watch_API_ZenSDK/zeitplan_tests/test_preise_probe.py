"""8.6.0: Probelauf des Strompreises - was der Proxy jetzt tun wuerde, schaltet nichts.
  1) Entscheidung je Viertelstunde: laden/entladen/warten/normal mit Grund,
     gleich der Vorschau (plan_day) fuer dieselbe Viertelstunde
  2) Rueckfall auf normal: ohne Aufschlag, ohne Preis fuer jetzt
  3) Vorrang: Kalibrierung/Weckruf, dann Zeitplan-Fenster, Preis nur ausserhalb
  4) Log nur bei Wechseln, Datei mit 14 Tagen, Laden nach Neustart
  5) GET /prices und Diagnose
  6) zeitplan.jetzt mit echtem Plan
  7) Schalter "Schalten": gespeichert, ohne Funktion (kein Zugriff auf den Shelly)
Kein Netzwerk."""
import sys, os, json, datetime
sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
sys.path.insert(0, sys.argv[1])
import preise as p
import zeitplan as z

DATA = sys.argv[2]
fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


log = []
p._data_dir = DATA
p._say = lambda m: log.append(m)
gets = []
p._get = lambda *a: gets.append(a)
heute = datetime.date(2026, 12, 18)
uhr = {"h": 9, "m": 0}
p._now = lambda: datetime.datetime(2026, 12, 18, uhr["h"], uhr["m"], tzinfo=p._tz())
a0 = int(p._day_start(heute).timestamp())
# Boerse in EUR/MWh: nachts billig (5 ct), 03-05 Uhr negativ, abends teuer (35 ct), sonst 15 ct
def boerse(i):
    h = i // 4
    return -20 if 3 <= h < 5 else 50 if h < 7 else 350 if 17 <= h < 21 else 150
p._cache["days"] = {heute.isoformat(): [(a0 + i * 900, boerse(i)) for i in range(96)]}
p._dev["list"] = [{"label": "x", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800}]
ZP = {"v": None}
p._zp = lambda: ZP["v"]


def setze(**plan):
    cfg = {"enabled": True, "bzn": "DE-LU", "aufschlag_ct": 12, "mwst": 19,
           "plan": dict(dict(p.PLAN_DEFAULT, aktiv=True), **plan)}
    if "auf" in plan:
        cfg["aufschlag_ct"] = plan.pop("auf")
        cfg["plan"].pop("auf")
    p.CFG = p.validate_config(cfg)[0]


def bei(h, m=0):
    uhr["h"], uhr["m"] = h, m
    return p.probe_decide()


# 1) Entscheidung je Viertelstunde ------------------------------------------
setze(netz_laden=True, sparen=True)
pd = p.plan_day([round(b / 10.0, 3) for _t, b in p._cache["days"]["2026-12-18"]], p.CFG["plan"], 12, 19, p._dev["list"])
abw = []
for i in range(96):
    r = bei(i // 4, (i % 4) * 15 + 7)
    soll = {"c": "c", "d": "d", "h": "h", "": "n"}[pd["cls"][i]]
    if r["act"] != soll or r["slot"] != p._iso(a0 + i * 900):
        abw.append((i, soll, r["act"], r["slot"]))
check("1a jede Viertelstunde wie die Vorschau (plan_day)", not abw, abw[:4])
r = bei(1)
check("1b Laden nach Rechnung mit Zeitraum und Grenze", r["act"] == "c" and r["why"] == "calc"
      and r["x"]["c"] < r["x"]["m"] and r["x"]["f"] <= r["slot"] < r["x"]["t"], r)
check("1c Endpreis und Boerse der Viertelstunde", r["b"] == 5.0 and r["e"] == round((5 + 12) * 1.19, 2), (r["b"], r["e"]))
r = bei(18)
check("1d teuerste Viertelstunde: entladen", r["act"] == "d" and r["why"] == "top", r)
r = bei(12)
check("1e mittags: warten (aufheben)", r["act"] == "h" and r["why"] in ("hold", "holdT"), r)
# 8.6.1: Grund nennt Anzahl, guenstigste entladene Viertelstunde und Ende des Abschnitts
cr = p._ranges(pd["cls"], "c")
ab = cr[-1][1]
ds = [round((b / 10.0 + 12) * 1.19, 2) for k, (_t, b) in enumerate(p._cache["days"]["2026-12-18"]) if k >= ab and pd["cls"][k] == "d"]
check("1m warten bei Gleichstand: Abschnitt nach dem Laden bis 24:00", r["why"] == "holdT" and r["x"]["bis"] == "24:00"
      and r["x"]["n"] == len(ds) and abs(r["x"]["p"] - min(ds)) < 0.01 and r["e"] == r["x"]["p"], (r, len(ds), min(ds)))
check("1m2 Logtext bei Gleichstand", "gewaehlt sind die frueheren" in p.probe_text(r), p.probe_text(r))
r = bei(18)
check("1n entladen: gleiche Zahlen", r["x"]["n"] == len(ds) and r["x"]["bis"] == "24:00" and r["e"] >= r["x"]["p"], r["x"])
check("1o Logtext nennt die Zahlen", "33" not in "" and str(len(ds)) in p.probe_text(r) and "bis 24:00" in p.probe_text(r), p.probe_text(r))
alt_e = {"t": "2026-12-18T12:00:00+01:00", "slot": "2026-12-18T12:00+01:00", "act": "h", "why": "hold", "b": 15.0, "e": 32.13, "x": {}, "schalten": False, "zp": None, "wirkt": "preis", "abw": False}
check("1p Eintrag von 8.6.0 ohne Zahlen bleibt lesbar", "aufgehoben" in p.probe_text(alt_e), p.probe_text(alt_e))
setze(netz_laden=True, sparen=True, lade_max_ct=22, entlade_min_ct=40)
r = bei(1)
check("1f feste Ladegrenze", r["act"] == "c" and r["why"] == "gL" and r["x"] == {"g": 22}, r)
r = bei(18)
check("1g feste Entladegrenze", r["act"] == "d" and r["why"] == "gE" and r["x"] == {"g": 40}, r)
r = bei(12)
check("1h unter der Entladegrenze: warten mit Grenze", r["act"] == "h" and r["why"] == "holdG", r)
setze(netz_laden=False, sparen=True, entlade_min_ct=10)
r = bei(4)
check("1i negativer Boersenpreis: warten, nicht entladen", r["act"] == "h" and r["why"] == "neg", r)
setze(netz_laden=False, sparen=False)
r = bei(12)
check("1j ohne Regel: normal", r["act"] == "n" and r["why"] == "free", r)
setze(aktiv=False)
check("1k Nach Preis steuern aus: kein Probelauf", bei(12) is None)
p.CFG = dict(p.CFG, enabled=False, plan=dict(p.CFG["plan"], aktiv=True))
check("1l Strompreis aus: kein Probelauf", bei(12) is None)

# 2) Rueckfall ------------------------------------------------------------------
setze(netz_laden=True, sparen=True, auf=None)
r = bei(1)
check("2a ohne Aufschlag normal", r["act"] == "n" and r["why"] == "noAuf", r)
setze(netz_laden=True, sparen=True)
alt = p._cache["days"]
p._cache["days"] = {}
r = bei(1)
check("2b ohne Preis fuer jetzt normal", r["act"] == "n" and r["why"] == "noPrice" and r["slot"] is None, r)
p._cache["days"] = alt
devs = p._dev["list"]
p._dev["list"] = None
r = bei(18)
check("2c ohne Geraetedaten: nicht mit Ersatzwerten raten, normal", r["act"] == "n" and r["why"] == "noDev", r)
p._dev["list"] = devs

# 3) Vorrang ---------------------------------------------------------------------
setze(netz_laden=True, sparen=True)
ZP["v"] = None
r = bei(1)
check("3a ohne Zeitplan wuerde der Preis gelten", r["wirkt"] == "preis" and not r["abw"])
ZP["v"] = {"active": False, "window": False, "mode": None, "text": None, "special": None}
check("3b Zeitplan aus: Preis", bei(1)["wirkt"] == "preis")
ZP["v"] = {"active": True, "window": True, "mode": "charge", "text": "Laden", "special": None}
r = bei(1)
check("3c Fenster laeuft: Zeitplan hat Vorrang, gleiche Richtung", r["wirkt"] == "zeitplan" and not r["abw"], r)
ZP["v"] = {"active": True, "window": True, "mode": "zero", "text": "Nulleinspeisung", "special": None}
r = bei(1)
check("3d Fenster Nulleinspeisung, Preis will laden: Abweichung", r["wirkt"] == "zeitplan" and r["abw"], r)
r = bei(18)
check("3e Fenster Nulleinspeisung, Preis will entladen: keine Abweichung", r["act"] == "d" and not r["abw"], r)
ZP["v"] = {"active": True, "window": False, "mode": "locked", "text": "gesperrt", "special": None}
r = bei(1)
check("3f ausserhalb der Fenster: Preis wuerde gelten", r["wirkt"] == "preis" and not r["abw"], r)
setze(netz_laden=False, sparen=False)
r = bei(12)
check("3g ausserhalb, Preis ohne Regel: es gilt der Zeitplan", r["wirkt"] == "zeitplan" and not r["abw"], r)
setze(netz_laden=True, sparen=True)
ZP["v"] = {"active": True, "window": True, "mode": "zero", "text": "Nulleinspeisung", "special": "calib"}
r = bei(1)
check("3h Kalibrierung hat Vorrang vor allem", r["wirkt"] == "special", r)
def kaputt():
    raise RuntimeError("x")
p._zp = kaputt
check("3i Zeitplan nicht lesbar: wie ohne Zeitplan", bei(1)["wirkt"] == "preis")
p._zp = lambda: ZP["v"]
ZP["v"] = None

# 4) Log nur bei Wechseln ---------------------------------------------------------
log.clear()
p._probe.update({"cur": None, "key": None, "log": []})
setze(netz_laden=True, sparen=True)
n = 0
for i in range(96):
    for m in (0, 7):
        uhr["h"], uhr["m"] = i // 4, (i % 4) * 15 + m
        n += p.probe_tick()
wechsel = sum(1 for k in range(96) if k == 0 or pd["cls"][k] != pd["cls"][k - 1]
              or (pd["cls"][k] == "h") != (pd["cls"][k - 1] == "h"))
# Gruende wechseln auch innerhalb gleicher Art (warten: negativ/aufheben)
check("4a nur Wechsel ins Log, nicht jede Pruefung", 0 < n < 30 and n == len(log) and n >= wechsel, (n, len(log), wechsel))
check("4b Logzeile mit Grund und Zeitplan", all(x.startswith("[preise] Probelauf ") and " | Zeitplan: " in x for x in log), log[:2])
check("4c Logzeile ohne Umlaute", all(x == x.encode("ascii", "ignore").decode() for x in log), [x for x in log if x != x.encode("ascii", "ignore").decode()][:1])
f = json.load(open(os.path.join(DATA, p.PROBE_FILE), encoding="utf-8"))
check("4d Datei mit allen Wechseln", len(f["log"]) == n, (len(f["log"]), n))
uhr["h"], uhr["m"] = 23, 59
check("4e gleiche Lage: kein neuer Eintrag", p.probe_tick() is False)
p.CFG = dict(p.CFG, plan=dict(p.CFG["plan"], schalten=True))
check("4f Schalten umgelegt: Eintrag", p.probe_tick() is True and "Schalten an (noch ohne Funktion)" in log[-1], log[-1])
p.CFG = dict(p.CFG, plan=dict(p.CFG["plan"], aktiv=False))
check("4g Probelauf aus: ein Eintrag 'aus'", p.probe_tick() is True and log[-1].endswith("Probelauf aus")
      and p._probe["log"][-1]["act"] is None, log[-1])
check("4h danach Ruhe", p.probe_tick() is False)
# alte Eintraege fallen nach 14 Tagen raus
p._probe["log"].insert(0, {"t": "2026-11-01T10:00:00+01:00", "act": "c", "why": "gL"})
p.CFG = dict(p.CFG, plan=dict(p.CFG["plan"], aktiv=True))
p.probe_tick()
check("4i aelter als 14 Tage wird entfernt", all(x["t"] >= "2026-12-04" for x in p._probe["log"]))
gesp = list(p._probe["log"])
p._probe["log"] = []
p._probe_load()
check("4j nach Neustart geladen", p._probe["log"] == json.loads(json.dumps(gesp)))
with open(os.path.join(DATA, p.PROBE_FILE), "w", encoding="utf-8") as fh:
    fh.write("kaputt")
p._probe["log"] = []
p._probe_load()
check("4k kaputte Datei: leer, kein Absturz", p._probe["log"] == [])

# 5) GET /prices und Diagnose --------------------------------------------------------
uhr["h"], uhr["m"] = 1, 0
p.probe_tick()
st = p.state()
check("5a /prices enthaelt den Probelauf", st["probe"]["cur"]["act"] == "c" and isinstance(st["probe"]["log"], list), st.get("probe"))
check("5b nur die letzten 24 h", all(x["t"] >= "2026-12-17T01" for x in st["probe"]["log"]))
json.dumps(st)
d = p.describe()
check("5c Diagnose nennt Schalten und Probelauf", any("Schalten" in x for x in d) and any(x.startswith("Probelauf jetzt: ") for x in d), d)
p.CFG = dict(p.CFG, enabled=False)
check("5d Diagnose Strompreis aus", p.describe() == ["Strompreis: aus"])
p.CFG = dict(p.CFG, enabled=True)

# 6) zeitplan.jetzt ---------------------------------------------------------------------
ALL = [1, 2, 3, 4, 5, 6, 7]
plan, e = z.validate({"enabled": True, "outside": "locked", "excluded": [],
                      "windows": [{"from": "08:00", "to": "10:00", "days": ALL, "mode": "charge", "soc": 90}]})
z.PLAN = plan
zu = {"m": 9 * 60}
z._now = lambda: (5, zu["m"], datetime.datetime(2026, 12, 18, zu["m"] // 60, zu["m"] % 60))
j = z.jetzt()
check("6a im Fenster", e is None and j["active"] and j["window"] and j["mode"] == "charge" and j["special"] is None, j)
zu["m"] = 12 * 60
j = z.jetzt()
check("6b ausserhalb: gesperrt", j["active"] and not j["window"] and j["mode"] == "locked" and j["text"] == "gesperrt", j)
z.PLAN = dict(plan, enabled=False)
check("6c Plan aus", z.jetzt() == {"active": False, "window": False, "mode": None, "text": None, "special": None})
z.PLAN = plan
z._cal["run"][0] = {"x": 1}
check("6d Kalibrierung laeuft", z.jetzt()["special"] == "calib")
z._cal["run"].clear()
p._zp = z.jetzt
zu["m"] = 9 * 60
uhr["h"], uhr["m"] = 9, 0
r = p.probe_decide()
check("6e Probelauf mit echtem Zeitplan: Fenster hat Vorrang", r["zp"]["window"] and r["wirkt"] == "zeitplan", r)

# 8) Geraetedaten fuer den Probelauf selbst holen (ab 8.6.1) --------------------------
import time as _time
CFGJ = json.dumps({"kvs": True, "devices": [{"label": "A", "minSoc": 20, "maxSoc": 100, "maxInputPower": 800}]}).encode()
fragen = []
p._get = lambda ep, q, to: (fragen.append(ep), CFGJ)[1]
p._dev.update({"list": None, "at": None, "try_at": None, "seen": None})
setze(netz_laden=True, sparen=True)
check("8a Probelauf ohne Daten und ohne offene Seite: fragt sofort", p.dev_tick() is True and fragen == ["config_api"]
      and p._dev["list"][0]["minSoc"] == 20, (fragen, p._dev["list"]))
check("8b frische Daten: fragt nicht erneut", p.dev_tick() is False and len(fragen) == 1)
p._dev["at"] = _time.monotonic() - p.DEV_PROBE_S - 1
p._dev["try_at"] = None
check("8c nach 30 min wieder", p.dev_tick() is True and len(fragen) == 2)
p._dev.update({"list": None, "at": None, "try_at": None, "seen": None})
setze(aktiv=False)
check("8d Probelauf aus, Seite zu: fragt nicht", p.dev_tick() is False and len(fragen) == 2)
p._dev.update({"seen": _time.monotonic(), "try_at": None})
check("8e Probelauf aus, Seite offen: fragt (wie bisher)", p.dev_tick() is True and len(fragen) == 3)
p._dev["seen"] = None
def weg(*a):
    raise OSError("weg")
p._get = weg
p._dev.update({"list": None, "at": None, "try_at": None})
setze(netz_laden=True, sparen=True)
check("8f Shelly nicht erreichbar: kein Absturz, Probelauf meldet noDev", p.dev_tick() is True and bei(18)["why"] == "noDev")
check("8g Wiederholung erst nach 60 s", p.dev_tick() is False)
p._dev["list"] = devs
p._get = lambda *a: gets.append(a)

# 7) Schalten ohne Funktion ---------------------------------------------------------------
check("7a Schalten ist eine Einstellung, Standard aus", p.PLAN_DEFAULT["schalten"] is False
      and p.validate_plan({"schalten": True})[0]["schalten"] is True)
gets.clear()
for h in range(24):
    uhr["h"] = h
    p.probe_tick()
check("7b Probelauf fragt und schreibt nichts beim Shelly", gets == [], gets[:2])
src = open(os.path.join(sys.argv[1], "preise.py"), encoding="utf-8").read()
probe_src = src[src.index("# Probelauf (ab 8.6.0): was"):src.index("# GET /prices\n")]
check("7c Probelauf-Code ohne Schreibzugriff", "kvs" not in probe_src.lower() and "_get(" not in probe_src)

print("preise_probe: {} Fehler".format(fails))
sys.exit(1 if fails else 0)
