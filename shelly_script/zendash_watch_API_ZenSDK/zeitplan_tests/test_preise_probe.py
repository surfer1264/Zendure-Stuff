"""8.6.0: Probelauf des Strompreises - was der Proxy jetzt tun wuerde, schaltet nichts.
  1) Entscheidung je Viertelstunde: laden/entladen/warten/normal mit Grund,
     gleich der Vorschau ab jetzt (plan_now, ab 8.7.0 mit echtem Ladestand)
  2) Rueckfall auf normal: ohne Aufschlag, ohne Preis fuer jetzt
  3) Vorrang: Kalibrierung/Weckruf, dann Zeitplan-Fenster, Preis nur ausserhalb
  4) Log nur bei Wechseln, Datei mit 14 Tagen, Laden nach Neustart
  5) GET /prices und Diagnose
  6) zeitplan.jetzt mit echtem Plan
  7) Schalter "Schalten": gespeichert, ohne Funktion (kein Zugriff auf den Shelly)
  9) 8.7.0: echter Ladestand, Rechnung ab jetzt und ueber Mitternacht
 10) 8.7.1: Teilladung
 11) 8.7.2: vor dem Laden nur entladen, wenn es teurer ist als das Nachladen
 12) 8.7.2: Entscheidung gilt fuer die ganze Viertelstunde
 13) 8.7.3: Laden von heute ueber Mitternacht, Log nur bei anderer Handlung
 14) 8.10.1: nachts kein "halb voll", mit Schalten kein Zeitplan-Vergleich
 15) 9.0.0: begonnenes Ladefenster laeuft bis zu seinem Ende
 16) 9.0.1: fuer spaeter aufheben erst ab 1 ct Vorteil
 17) 9.0.4: Aenderungen der Einstellungen stehen im Log
 18) 9.2.1: unter 0,5 % bis zum Ziel keine Mini-Ladung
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
import time as _time
def _seg_bis(R):
    return R["uhr"](R["segs"][0][1])
def soc(v):                                # Ladestand wie aus status_api
    p._soc.update({"map": {0: v}, "at": _time.monotonic()})
soc(50)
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
B = [round(b / 10.0, 3) for _t, b in p._cache["days"]["2026-12-18"]]
abw = []
for i in range(96):
    r = bei(i // 4, (i % 4) * 15 + 7)
    pn = p.plan_now(B, [], i, p.CFG["plan"], 12, 19, p._dev["list"], [50])
    soll = {"c": "c", "d": "d", "h": "h", "": "n"}[pn["cls"][i]]
    if r["act"] != soll or r["slot"] != p._iso(a0 + i * 900):
        abw.append((i, soll, r["act"], r["slot"]))
check("1a jede Viertelstunde wie die Vorschau ab jetzt (plan_now)", not abw, abw[:4])
# SoC 50 %, Reserve 10, Laden bis 90, 5 kWh, 800 W, 81 %, 600 W:
# bis 90 % fehlen 2 kWh = 10 Viertelstunden, nutzbar 2 kWh x 0,81 = 11 Viertelstunden
r = bei(3)
check("1b Laden nach Rechnung: 10 Viertelstunden ab 03:00 (negativ + 05:00)", r["act"] == "c" and r["why"] == "calc"
      and r["x"]["c"] < r["x"]["m"] and r["x"]["f"][11:16] == "03:00" and r["x"]["t"][11:16] == "05:30", r)
check("1c Endpreis und Boerse der Viertelstunde", r["b"] == -2.0 and r["e"] == round(10 * 1.19, 2), (r["b"], r["e"]))
r = bei(1)
bis_i = (int(r["x"]["bis"][:2]) * 60 + int(r["x"]["bis"][3:])) // 15
check("1d vor dem Laden: die echte Ladung (11 Viertelstunden) reicht fuer alle bis zum Laden", r["act"] == "d" and r["why"] == "top"
      and r["x"]["bis"] in ("02:30", "02:45") and r["x"]["n"] == bis_i - 4 and not r["x"]["bisM"], r)
r = bei(18)
check("1e abends: entladen, Ladung reicht fuer 11 der 12 teuersten", r["act"] == "d" and r["why"] == "top"
      and r["x"]["n"] == 11 and r["x"]["bis"] == "24:00", r)
check("1o Logtext nennt die Zahlen", "11 teuersten" in p.probe_text(r) and "bis 24:00" in p.probe_text(r), p.probe_text(r))
soc(20)                                    # nutzbar 0,5 kWh x 0,81 = 3 Viertelstunden
r = bei(18, 45)
check("1m Gleichstand: ab jetzt gerechnet gewinnt die laufende Viertelstunde (die frueheste)", r["act"] == "d"
      and r["why"] == "top" and r["x"]["n"] == 3 and r["e"] == r["x"]["p"] and r["x"]["bis"] == "24:00", r)
alt_t = {"t": "2026-12-18T18:45:00+01:00", "slot": "2026-12-18T18:45+01:00", "act": "h", "why": "holdT", "b": 35.0, "e": 55.93,
         "x": {"n": 3, "p": 55.93, "bis": "24:00"}, "schalten": False, "zp": None, "wirkt": "preis", "abw": False}
check("1m2 Logtext bei Gleichstand (Eintraege von 8.6.1)", "gewaehlt sind die frueheren" in p.probe_text(alt_t), p.probe_text(alt_t))
setze(netz_laden=False, sparen=True)
r = bei(12)
check("1n mittags warten: billiger als die 3 gewaehlten am Abend", r["act"] == "h" and r["why"] == "hold"
      and r["x"]["n"] == 3 and r["e"] < r["x"]["p"], r)
soc(50)
alt_e = {"t": "2026-12-18T12:00:00+01:00", "slot": "2026-12-18T12:00+01:00", "act": "h", "why": "hold", "b": 15.0, "e": 32.13, "x": {}, "schalten": False, "zp": None, "wirkt": "preis", "abw": False}
zt_e = dict(alt_e, zp={"active": True, "window": True, "mode": "charge", "text": "Laden"}, abw=True)
t1, t2 = p.probe_text(zt_e), p.probe_text(dict(zt_e, scharf="an"))
t3 = p.probe_text(dict(zt_e, zp={"active": True, "window": False, "mode": "locked", "text": "gesperrt"}, abw=False))
check("1q Probelauf: Logtext sagt, dass der Zeitplan schaltet (ab 8.8.0)", "Fenster Laden laeuft und schaltet" in t1
      and "Preis haette anders" in t1 and "es gilt: gesperrt" in t3 and "ruht" not in t1 + t3, (t1, t3))
check("1r mit Schalten (ab 8.10.1): kein Zeitplan im Text", "Zeitplan" not in t2 and "Fenster" not in t2 and "Schalten an" in t2, t2)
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
check("1j ohne Regel: entladen wie gewohnt (Nulleinspeisung, ab 8.7.3)", r["act"] == "d" and r["why"] == "free", r)
setze(aktiv=False)
check("1k Nach Preis steuern aus: kein Probelauf", bei(12) is None)
p.CFG = dict(p.CFG, enabled=False, plan=dict(p.CFG["plan"], aktiv=True))
check("1l Strompreis aus: kein Probelauf", bei(12) is None)

# 2) Rueckfall ------------------------------------------------------------------
setze(netz_laden=True, sparen=True, auf=None)
r = bei(1)
check("2a ohne Aufschlag warten (ab 8.7.3)", r["act"] == "h" and r["why"] == "noAuf", r)
setze(netz_laden=True, sparen=True)
alt = p._cache["days"]
p._cache["days"] = {}
r = bei(1)
check("2b ohne Preis fuer jetzt warten", r["act"] == "h" and r["why"] == "noPrice" and r["slot"] is None, r)
p._cache["days"] = alt
devs = p._dev["list"]
p._dev["list"] = None
r = bei(18)
check("2c ohne Geraetedaten: nicht mit Ersatzwerten raten, warten", r["act"] == "h" and r["why"] == "noDev", r)
p._dev["list"] = devs

# 3) Vorrang ---------------------------------------------------------------------
setze(netz_laden=True, sparen=True)
ZP["v"] = None
r = bei(1)
check("3a ohne Zeitplan wuerde der Preis gelten", r["wirkt"] == "preis" and not r["abw"])
r = bei(3)
ZP["v"] = {"active": False, "window": False, "mode": None, "text": None, "special": None}
check("3b Zeitplan aus: Preis", bei(3)["wirkt"] == "preis")
ZP["v"] = {"active": True, "window": True, "mode": "charge", "text": "Laden", "special": None}
r = bei(3)
check("3c Fenster laeuft: ruht, Preis hat Vorrang (ab 8.7.3), gleiche Richtung", r["wirkt"] == "preis" and not r["abw"], r)
ZP["v"] = {"active": True, "window": True, "mode": "zero", "text": "Nulleinspeisung", "special": None}
r = bei(3)
check("3d Fenster Nulleinspeisung ruht, Preis laedt: Fenster haette anders entschieden", r["wirkt"] == "preis" and r["abw"], r)
r = bei(18)
check("3e Fenster Nulleinspeisung, Preis will entladen: keine Abweichung", r["act"] == "d" and not r["abw"], r)
ZP["v"] = {"active": True, "window": False, "mode": "locked", "text": "gesperrt", "special": None}
r = bei(1)
check("3f ausserhalb der Fenster: Preis", r["wirkt"] == "preis" and not r["abw"], r)
setze(netz_laden=False, sparen=False)
r = bei(12)
check("3g Preis ohne Regel: entladen wie gewohnt, Zeitplan ruht trotzdem (ab 8.7.3)", r["act"] == "d" and r["wirkt"] == "preis", r)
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
check("4a nur Wechsel ins Log, nicht jede Pruefung", 0 < n < 40 and n == len(log), (n, len(log)))
check("4b Logzeile mit Grund und Zeitplan", all(x.startswith("[preise] Probelauf ") and " | Zeitplan: " in x for x in log), log[:2])
check("4c Logzeile ohne Umlaute", all(x == x.encode("ascii", "ignore").decode() for x in log), [x for x in log if x != x.encode("ascii", "ignore").decode()][:1])
f = json.load(open(os.path.join(DATA, p.PROBE_FILE), encoding="utf-8"))
check("4d Datei mit allen Wechseln", len(f["log"]) == n, (len(f["log"]), n))
uhr["h"], uhr["m"] = 23, 59
check("4e gleiche Lage: kein neuer Eintrag", p.probe_tick() is False)
p.CFG = dict(p.CFG, plan=dict(p.CFG["plan"], schalten=True))
check("4f Schalten umgelegt: Eintrag", p.probe_tick() is True and log[-1].endswith("umgesetzt") and p._probe["cur"]["schalten"] is True, log[-1])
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
uhr["h"], uhr["m"] = 3, 0
p.probe_tick()
st = p.state()
check("5a /prices enthaelt den Probelauf", st["probe"]["cur"]["act"] == "c" and isinstance(st["probe"]["log"], list), st.get("probe"))
check("5b nur die letzten 24 h", all(x["t"] >= "2026-12-17T01" for x in st["probe"]["log"]))
json.dumps(st)
d = p.describe()
check("5c Diagnose nennt Schalten und Probelauf", any("Schalten" in x for x in d) and any(x.startswith("Probelauf jetzt: ") for x in d), d)
_e = [x for x in d if x.startswith("Einstellungen: ")]
check("5c2 Diagnose nennt alle Einstellungen der Rechnung (ab 9.1.1)", len(_e) == 1 and all(
    w in _e[0] for w in ("Kapazitaet ", "Laden bis ", "Ladeleistung ", "Laden bei hoechstens ", "Wirkungsgrad ",
                         "Verschleiss ", "Akku aufheben ", "Entladen ab ", "Entladeleistung ")), _e)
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
j6 = z.jetzt()
check("6c Plan aus", {k: v for k, v in j6.items() if k != "aufgang"} == {"active": False, "window": False, "mode": None, "text": None, "special": None}
      and isinstance(j6.get("aufgang"), int), j6)
z.PLAN = plan
z._cal["run"][0] = {"x": 1}
check("6d Kalibrierung laeuft", z.jetzt()["special"] == "calib")
z._cal["run"].clear()
p._zp = z.jetzt
zu["m"] = 9 * 60
uhr["h"], uhr["m"] = 9, 0
r = p.probe_decide()
check("6e Probelauf mit echtem Zeitplan: Fenster ruht, Preis hat Vorrang", r["zp"]["window"] and r["wirkt"] in ("preis", None), r)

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

# 9) 8.7.0: echter Ladestand, ab jetzt, ueber Mitternacht ------------------------------
p._get = lambda *a: gets.append(a)
p._dev["list"] = [{"id": 0, "label": "x", "minSoc": 45, "maxSoc": 100, "maxInputPower": 800}]
# Beispiel aus dem Konzept: 5,4 kWh, SoC 51 %, Reserve 45 %, 85 %, 400 W -> 0,32 kWh -> 3 Viertelstunden
setze(netz_laden=False, sparen=True, kap_kwh=5.4, wirkungsgrad=85, entlade_w=400)
soc(51)
r = bei(18)
check("9a SoC 51 % bei Reserve 45 %: nur 3 Viertelstunden (statt 11 bei halb voll)", r["act"] == "d" and r["x"]["n"] == 3
      and r["soc"] == 51, r)
soc(45)
r = bei(18)
# ab 8.10.1: an der Reserve nicht extra sperren, Nulleinspeisung bleibt (das Geraet stoppt ohnehin)
check("9b SoC auf der Reserve: Nulleinspeisung bleibt, Grund leer", r["act"] == "d" and r["why"] == "leer" and r["x"] == {"s": 45, "r": 45}, r)
check("9b2 Logtext leer", "an der Reserve (Ladestand 45 %, Reserve 45 %)" in p.probe_text(r)
      and "gesperrt wird nicht" in p.probe_text(r), p.probe_text(r))
# ab 8.11.1: vorne "Nulleinspeisung" statt "(wuerde) entladen" - mit und ohne Schalten
check("9b4 Logtext leer beginnt mit Nulleinspeisung", " - " in p.probe_text(r)
      and p.probe_text(r).split(" - ")[0].endswith(": Nulleinspeisung")
      and "entladen" not in p.probe_text(r).split(" - ")[0]
      and p.probe_text(dict(r, scharf="an")).split(" - ")[0].endswith(": Nulleinspeisung"), p.probe_text(r))
setze(netz_laden=False, sparen=True, entlade_min_ct=40)
r = bei(18)
check("9b3 feste Entladegrenze, Akku leer: Nulleinspeisung, leer", r["act"] == "d" and r["why"] == "leer", r)
setze(netz_laden=True, sparen=True)
soc(90)
uhr["h"], uhr["m"] = 9, 0
pl = p._plans(p.CFG["plan"], 12, 19)["2026-12-18"]
check("9c bei Laden bis erreicht: heute kein Laden, vVoll", pl["mode"] == "now" and pl["verdict"] == "vVoll"
      and "c" not in pl["cls"] and pl["nC"] == 0, pl and pl["verdict"])
check("9d vergangene Viertelstunden bleiben leer", pl["cls"][:36] == [""] * 36 and pl["cls"][36] != "", pl["cls"][30:40])
p._soc["at"] = _time.monotonic() - p.SOC_OLD_S - 1
r = bei(18)
check("9e Ladestand aelter als 10 min: warten, noSoc", r["act"] == "h" and r["why"] == "noSoc", r)
check("9e2 Vorschau ohne Ladestand: wie bisher ganzer Tag (plan_day)", "mode" not in p._plans(p.CFG["plan"], 12, 19)["2026-12-18"])
# status_api mitlesen
p.feed_status(json.dumps({"hubs": [{"id": 0, "soc": 67, "online": True}, {"id": 1, "soc": None, "online": False}]}).encode())
check("9f status_api: Ladestand je id, offline = unbekannt", p._soc["map"] == {0: 67.0, 1: None}, p._soc)
p.feed_status(b"{kaputt")
p.feed_status(b'{"grid":{}}')
check("9g Kaputtes aendert nichts", p._soc["map"] == {0: 67.0, 1: None})
p._dev["list"] = [{"id": 0, "label": "a", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800},
                  {"id": 1, "label": "b", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800}]
check("9h ein Geraet ohne Ladestand: noSoc", bei(18)["why"] == "noSoc")
p.feed_status(json.dumps({"hubs": [{"id": 0, "soc": 30, "online": True}, {"id": 1, "soc": 70, "online": True}]}).encode())
r = bei(18)
check("9i zwei Geraete: Mittelwert", r["soc"] == 50 and r["act"] == "d", r)
p.feed_config(json.dumps({"kvs": True, "devices": [{"id": 3, "label": "A", "minSoc": 20, "maxSoc": 100, "maxInputPower": 800}]}).encode())
check("9j config_api: id wird uebernommen", p._dev["list"][0]["id"] == 3, p._dev["list"])
check("9k Ladestand passt per id, nicht per Reihenfolge", bei(18)["why"] == "noSoc")
p.feed_status(json.dumps({"hubs": [{"id": 3, "soc": 60, "online": True}]}).encode())
check("9k2 id 3 gefunden", bei(18)["soc"] == 60)
# selbst fragen
fragen = []
p._get = lambda ep, q, to: (fragen.append((ep, q)), json.dumps({"hubs": [{"id": 3, "soc": 55, "online": True}]}).encode())[1]
p._soc["try_at"] = None
check("9l frischer Ladestand: fragt nicht", p.soc_tick() is False and fragen == [])
p._soc["at"] = _time.monotonic() - p.SOC_ASK_S - 1
check("9m aelter als 2 min: liest status_api?bg=read (kein zusaetzlicher Poll)", p.soc_tick() is True
      and fragen == [("status_api", "bg=read")] and p._soc["map"] == {3: 55.0}, fragen)
p._soc["at"] = _time.monotonic() - p.SOC_ASK_S - 1
check("9n Wiederholung erst nach 60 s", p.soc_tick() is False and len(fragen) == 1)
setze(aktiv=False)
p._soc.update({"at": None, "try_at": None})
check("9o Probelauf aus, Seite zu: fragt nicht", p.soc_tick() is False and len(fragen) == 1)
p._get = lambda *a: gets.append(a)
# ueber Mitternacht
p._dev["list"] = [{"id": 0, "label": "x", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800}]
soc(50)
morgen = heute + datetime.timedelta(days=1)
m0 = int(p._day_start(morgen).timestamp())
# morgen: mittags 12-17 Uhr negativ, abends teuer
p._cache["days"][morgen.isoformat()] = [(m0 + i * 900, -50 if 48 <= i < 68 else 150 if i < 68 else 350) for i in range(96)]
setze(netz_laden=True, sparen=True)
r = bei(20)
check("9p0 die Ladung von jetzt reicht bis zum Laden morgen 12:00 (nachts keine Sonne)",
      p._jetzt(p._now(), p.CFG["plan"], 12, 19)[0]["segs"][0][1:] == [144, 11, "real"])
check("9p 20:00: Abschnitt endet morgen 12:00", r["act"] == "d" and r["x"]["bis"] == "12:00"
      and r["x"]["bisM"] and r["x"]["art"] == "real" and r["x"]["n"] == 11, r)
check("9p1 Logtext mit morgen", "bis morgen 12:00" in p.probe_text(r), p.probe_text(r))
pls = p._plans(p.CFG["plan"], 12, 19)
T, M = pls["2026-12-18"], pls["2026-12-19"]
check("9q Vorschau heute und morgen aus einer Rechnung", T["mode"] == "now" and T["next"] and not T["cut"]
      and M["mode"] == "next" and M["carry"] and "d" not in M["cls"][:48] and M["verdict"] == "vOk" and "c" in M["cls"], (T["verdict"], M["verdict"]))
check("9q2 heute lohnt Laden nicht: gerechnet bis zum billigeren Laden morgen 12:00", T["verdict"] == "vNo"
      and T["dBis"] == "12:00" and T["dBisM"], (T["verdict"], T["dBis"], T["dBisM"]))
json.dumps(pls)
setze(netz_laden=False, sparen=True)
R = p._jetzt(p._now(), p.CFG["plan"], 12, 19)[0]
# ab 8.10.1: die Ladung von jetzt reicht bis Sonnenaufgang morgen (ohne Standort 08:00), erst dann halb voll
check("9q3 ganz ohne Laden: bis Sonnenaufgang morgen die Ladung von jetzt, dann halb voll", R["today"]["cut"] and R["tomorrow"]["carry"]
      and [x[2:] for x in R["segs"]] == [[11, "real"], [11, "half"]] and R["segs"][0][1] == 96 + 32
      and _seg_bis(R) == ("08:00", True) and R["today"]["aufgang"] == "08:00" and R["tomorrow"]["aufgang"] == "08:00",
      (R["segs"], _seg_bis(R), R["today"].get("aufgang")))
setze(netz_laden=True, sparen=True)
# heute 22-24 Uhr negativ, morgen den ganzen Tag 30 ct: heute laden, Ladung reicht bis morgen
p._cache["days"][heute.isoformat()] = [(a0 + i * 900, -200 if i >= 88 else boerse(i)) for i in range(96)]
p._cache["days"][morgen.isoformat()] = [(m0 + i * 900, 300) for i in range(96)]
r = bei(22)
check("9r 22:00: laden bis Mitternacht, lohnt wegen morgen", r["act"] == "c" and r["why"] == "calc"
      and r["x"]["f"][11:16] == "22:00" and r["x"]["t"][11:16] == "00:00", r)
pls = p._plans(p.CFG["plan"], 12, 19)
T, M = pls["2026-12-18"], pls["2026-12-19"]
# 8.7.1: nach dem Laden zaehlt die geladene Menge (8 Viertelstunden x 200 Wh = 1,6 kWh -> 9) plus Rest (11) = 20
# 8.7.3: die volle Menge reicht ueber Mitternacht in teure Viertelstunden -> Teilladung 22:00-24:00
check("9s morgen: Ladung von heute plus Rest, kein eigenes Laden", T["verdict"] == "vTeil" and T["nC"] == 8 and T["nFull"] > 8
      and M["carry"] and M["verdict"] == "vNo"
      and M["cls"].count("d") == 20 and T["eK"] == 1.6, (T["verdict"], T["nC"], T["nFull"], M["verdict"], M["cls"].count("d"), T["eK"]))
r = dict(r, act="d", why="top", x={"n": 22, "p": 50.0, "bis": "07:30", "bisM": True})
check("9t Logtext mit morgen", "bis morgen 07:30" in p.probe_text(r), p.probe_text(r))
p._cache["days"] = {heute.isoformat(): [(a0 + i * 900, boerse(i)) for i in range(96)]}
# Wirkungsgrad leer = 81 %
check("9u Wirkungsgrad leer = 81 %", p.PLAN_DEFAULT["wirkungsgrad"] is None and p._eta(p.PLAN_DEFAULT) == 0.81
      and p.validate_plan({"wirkungsgrad": ""})[0]["wirkungsgrad"] is None
      and p.validate_plan({"wirkungsgrad": 85})[0]["wirkungsgrad"] == 85, p.PLAN_DEFAULT["wirkungsgrad"])

# 10) 8.7.1: Teilladung - lohnt die volle Menge nicht, die groesste, die sich lohnt ----------
# 24 Viertelstunden: 4 billige (10 ct Endpreis), dann 4 teure (40 ct), Rest 25 ct
E = [10] * 4 + [40] * 4 + [25] * 16
pl = dict(p.PLAN_DEFAULT, aktiv=True, netz_laden=True, sparen=True, kap_kwh=10, wirkungsgrad=81, verschleiss_ct=0, entlade_w=400)
dv = [{"id": 0, "label": "x", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800}]
R = p.plan_now(E, [], 0, pl, 0, 0, dv, [10])     # Aufschlag 0, MwSt 0: Endpreis = Boerse
T = R["today"]
# voll: 8 kWh = 40 Viertelstunden, nur 24 da -> alle; Teilmenge: 4 x 200 Wh = 0,8 kWh -> 7 Viertelstunden
check("10a volle Menge lohnt nicht, Teilladung mit dem groessten Gewinn: 4 Viertelstunden", T["verdict"] == "vTeil" and T["part"] and T["nC"] == 4
      and T["nFull"] == 24 and abs(T["eK"] - 0.8) < 1e-9 and T["best"] == 0, (T["verdict"], T["nC"], T["nFull"], T["eK"]))
check("10b Ladepreis unter der Grenze", T["bestAvg"] == 10 and T["maxLade"] > 10 and T["nDk"] == 7, (T["bestAvg"], T["maxLade"], T["nDk"]))
check("10c geladen in den billigen, entladen in den teuren", R["cls"][:4] == ["c"] * 4 and R["cls"][4:8] == ["d"] * 4
      and R["cls"].count("d") == 7, "".join(c or "." for c in R["cls"]))
pl2 = dict(pl, kap_kwh=1)
T2 = p.plan_now(E, [], 0, pl2, 0, 0, dv, [10])["today"]
check("10d kleine Menge: volle Ladung lohnt, kein Teil", T2["verdict"] == "vOk" and not T2["part"] and T2["nC"] == T2["nFull"], (T2["verdict"], T2["nC"]))
E3 = [30] * 24
T3 = p.plan_now(E3, [], 0, pl, 0, 0, dv, [10])["today"]
check("10e lohnt gar nicht: kein Laden, Werte der vollen Menge", T3["verdict"] in ("vNo", "vNoD") and T3["nC"] == T3["nFull"] == 24 and not T3["part"], (T3["verdict"], T3["nC"]))

# 11) 8.7.2: vor dem Laden nur entladen ueber Ladepreis / Wirkungsgrad + Verschleiss ---------
# Nacht aus einer Tester-Diagnose (19.12.): nachts 32-34 ct, Laden 05:45 fuer 32 ct, abends 40,5 ct.
# 8.7.1 entlud um 01:00 fuer 33,8 ct, was danach fuer 32 / 0,81 = 39,5 ct nachgeladen werden muesste.
def nacht(h):
    return 33.2 if h < 1 else 33.8 if h < 3.25 else 32.4 if h < 4.5 else 32.5 if h < 5.75 else \
        32.0 if h < 7.5 else 35.0 if h < 16.5 else 40.5 if h < 19 else 36.0
EN = [nacht(i / 4) for i in range(96)]
pn = dict(p.PLAN_DEFAULT, aktiv=True, netz_laden=True, sparen=True, kap_kwh=5, wirkungsgrad=81, verschleiss_ct=0, entlade_w=400)
dn = [{"id": 0, "label": "a", "minSoc": 45, "maxSoc": 100, "maxInputPower": 1000},
      {"id": 1, "label": "b", "minSoc": 45, "maxSoc": 100, "maxInputPower": 800}]
R = p.plan_now(EN, [], 0, pn, 0, 0, dn, [49, 50])
cn = "".join(c or "." for c in R["cls"])
c0 = cn.index("c")
check("11a nachts vor dem Laden kein Entladen (alles unter 39,5 ct)", "d" not in cn[:c0], cn[:c0])
check("11b Schwelle = Ladepreis / Wirkungsgrad + Verschleiss", abs(R["today"]["vorL"] - 32.0 / 0.81) < 1e-6
      and R["today"]["vorC"] == 32.0, (R["today"]["vorL"], R["today"]["vorC"]))
check("11c die Ladung von jetzt bleibt fuer den Abend: 10 statt 8 Viertelstunden Entladen",
      cn.count("d") == 10 and all(EN[i] == 40.5 for i, c in enumerate(cn) if c == "d"), cn)
pv = dict(pn, verschleiss_ct=3)
Rv = p.plan_now(EN, [], 0, pv, 0, 0, dn, [49, 50])
check("11d Verschleiss erhoeht die Schwelle", Rv["today"]["vorL"] is None or abs(Rv["today"]["vorL"] - (Rv["today"]["vorC"] / 0.81 + 3)) < 1e-6,
      (Rv["today"]["vorL"], Rv["today"]["vorC"]))
EH = list(EN)
for i in range(4, 8):
    EH[i] = 45.0                           # 01:00-02:00 teurer als das Nachladen (39,5 ct)
RH = p.plan_now(EH, [], 0, pn, 0, 0, dn, [49, 50])
ch = "".join(c or "." for c in RH["cls"])
check("11e liegt der Preis vor dem Laden ueber der Schwelle, wird dort entladen", ch[4:8].count("d") == RH["today"]["nReal"]
      and "d" not in ch[:4] + ch[8:ch.index("c")], ch[:ch.index("c")])
# Grund im Probelauf
p._cache["days"] = {heute.isoformat(): [(a0 + i * 900, EN[i] * 10) for i in range(96)]}   # EUR/MWh
setze(aktiv=True, netz_laden=True, sparen=True, kap_kwh=5, wirkungsgrad=81, verschleiss_ct=0, entlade_w=400, ziel_soc=90)
p._dev["list"] = dn
with p._lock:
    p.CFG["aufschlag_ct"], p.CFG["mwst"] = 0, 0
p._soc.update({"map": {0: 49, 1: 50}, "at": _time.monotonic()})
bei(1, 0)
r = p.probe_decide()
check("11f Probelauf 01:00: wartet mit Grund holdL", r["act"] == "h" and r["why"] == "holdL"
      and abs(r["x"]["l"] - 39.51) < 0.01 and r["x"]["c"] == 32.0, (r["act"], r["why"], r.get("x")))
check("11g Logtext holdL", "lohnt vor dem Laden nicht" in p.probe_text(r) and "39,5 ct" in p.probe_text(r), p.probe_text(r))

# 12) 8.7.2: Entscheidung gilt fuer die ganze Viertelstunde ---------------------------------
p._probe["hold"] = None
sig = "S1"
a = {"slot": "2026-12-18T22:45+01:00", "act": "d", "why": "top", "x": {"n": 3}, "wirkt": "preis", "zp": {}, "abw": False}
b = dict(a, act="h", why="hold", x={"n": 1})
check("12a erste Entscheidung gilt", p.probe_hold(dict(a), sig)["act"] == "d")
r = p.probe_hold(dict(b), sig)
check("12b gleiche Viertelstunde, nur Ladestand anders: bleibt entladen", r["act"] == "d" and r["why"] == "top" and r.get("held"), r)
r = p.probe_hold(dict(b, slot="2026-12-18T23:00+01:00"), sig)
check("12c neue Viertelstunde: neu entschieden", r["act"] == "h" and not r.get("held"), r)
p.probe_hold(dict(a), sig)
r = p.probe_hold(dict(b), "S2")
check("12d Einstellungen/Preise geaendert: sofort neu", r["act"] == "h" and not r.get("held"), r)
p.probe_hold(dict(a), sig)
for w in ("leer", "noDev", "noPrice", "neg"):
    p.probe_hold(dict(a), sig)
    r = p.probe_hold(dict(a, act="h" if w in ("leer", "neg") else "n", why=w), sig)
    check("12e sofort bei " + w, r["why"] == w and not r.get("held"), r)
for w0 in ("top", "calc"):                          # ab 8.8.0: eine verlorene Antwort bricht nichts ab
    p._probe["hold"] = None
    p.probe_hold(dict(a, act="c" if w0 == "calc" else "d", why=w0), sig)
    r = p.probe_hold(dict(a, act="h", why="noSoc"), sig)
    check("12k Ladestand fehlt mitten in der Viertelstunde: gehalten (%s)" % w0, r["why"] == w0 and r.get("held"), r)
    r = p.probe_hold(dict(a, slot="2026-12-18T23:00+01:00", act="h", why="noSoc"), sig)
    check("12l neue Viertelstunde: warten (%s)" % w0, r["act"] == "h" and r["why"] == "noSoc", r)
p.probe_hold(dict(a, act="c", why="calc"), sig)
r = p.probe_hold(dict(a, act="h", why="hold0", voll=True), sig)
check("12f Laden am Ziel: sofort neu", r["act"] == "h" and not r.get("held"), r)
p._probe["hold"] = None
p.probe_hold(dict(a, act="c", why="calc"), sig)
r = p.probe_hold(dict(a, act="h", why="hold0"), sig)
check("12f2 ab 9.0.0: laden -> warten ohne Ziel erreicht wird gehalten", r["act"] == "c" and r.get("held"), r)
p._probe["hold"] = None
p.probe_hold(dict(a, act="h", why="hold"), sig)
r = p.probe_hold(dict(a, act="c", why="calc"), sig)
check("12g warten -> laden in derselben Viertelstunde wird gehalten", r["act"] == "h" and r.get("held"), r)
zp = {"active": True, "window": True, "mode": "locked"}   # gesperrt = warten
p._probe["hold"] = None
p.probe_hold(dict(a, act="d", zp=zp, wirkt="preis"), sig)
r = p.probe_hold(dict(a, act="n", why="free", zp=zp, wirkt=None), sig)
check("12h gehalten: Preis hat Vorrang, Abweichung neu gerechnet", r["wirkt"] == "preis" and r["act"] == "d" and r["abw"] is True, r)
check("12i ohne Viertelstunde: nichts gehalten", p.probe_hold({"slot": None, "act": "n", "why": "noPrice"}, sig)["act"] == "n"
      and p._probe["hold"] is None)
check("12j Signatur aendert sich mit den Einstellungen", (lambda s1: (p.CFG["plan"].__setitem__("entlade_w", 500), p._probe_sig() != s1)[1])(p._probe_sig()))

# 13) 8.7.3: Laden von heute darf ueber Mitternacht laufen -----------------------------------
# Diagnose 19.12. 23:52: um 23:45 fehlen 1,8 kWh = 4 Viertelstunden bei 1800 W; 8.7.2 kuerzte auf 1.
f19 = 1.19
H13 = [35.0] * 95 + [36.6]
M13 = [38.5] * 8 + [41.0] * 56 + [47.5] * 10 + [45.5] * 9 + [42.0] * 13
pm = dict(p.PLAN_DEFAULT, aktiv=True, netz_laden=True, sparen=True, ziel_soc=90, kap_kwh=5, wirkungsgrad=81,
          verschleiss_ct=1, entlade_w=400)
R = p.plan_now([x / f19 - 17 for x in H13], [x / f19 - 17 for x in M13], 95, pm, 17, 19, dn, [55, 55])
T = R["today"]
check("13a volle Menge 4 Viertelstunden ueber Mitternacht (23:45-00:45), nicht 1", T["nFull"] == 4 and T["best"] == 95, (T["nFull"], T["best"]))
check("13b volle Menge lohnt nicht (Ø 38,0 ct), Teilladung 23:45 (36,6 ct)", T["verdict"] == "vTeil" and T["nC"] == 1
      and abs(T["bestAvg"] - 36.6) < 1e-6, (T["verdict"], T["nC"], T["bestAvg"]))
check("13c morgen gilt die Ladung von heute weiter", R["tomorrow"]["carry"] is True)
# Gleich teuer vor Mitternacht (30 ct wie das Ende des Blocks): der Block von morgen rueckt nicht vor.
H14 = [42.0] * 94 + [30.0] * 2
M14 = [30.0] * 2 + [48.0] * 4 + [39.0] * 90
R = p.plan_now(H14, M14, 94, dict(pm, verschleiss_ct=0), 0, 0, dn, [55, 55])
c14 = "".join(x or "." for x in R["cls"])
check("13d gleich teuer: morgen laedt ab 00:00, heute nicht", R["tomorrow"]["worth"] and R["tomorrow"]["best"] == 0
      and c14[94:96] == "hh" and c14[96:98] == "cc", c14[94:100])
# morgen lohnt das Laden ab 00:00: das Laden von heute endet spaetestens dort, kein Ueberlappen
H15 = [42.0] * 95 + [36.0]
M15 = [30.0] * 6 + [48.0] * 20 + [39.0] * 70
R = p.plan_now(H15, M15, 95, dict(pm, verschleiss_ct=0), 0, 0, dn, [55, 55])
T, M = R["today"], R["tomorrow"]
check("13g morgen lohnt ab 00:00: heute endet vor dem Laden von morgen", M["worth"] and M["best"] == 0
      and (T["nC"] == 0 or T["best"] + T["nC"] <= 96), (T["best"], T["nC"], M["best"], M["nC"]))
# ohne Preise fuer morgen: Laden endet wie bisher um 24:00
R = p.plan_now(H13, [], 95, pm, 0, 0, dn, [55, 55])
check("13h ohne morgen: hoechstens bis 24:00", R["today"]["best"] == 95 and R["today"]["nFull"] == 1, (R["today"]["best"], R["today"]["nFull"]))

# 8.7.3: Block von morgen rueckt in den heutigen Tag, wenn die Viertelstunde davor billiger ist
# als seine letzte (Menge gleich). Beispiel: heute 23:00-24:00 20 ct, morgen ab 00:00 30 ct.
pv = dict(pm, verschleiss_ct=0)
M16 = [30.0] * 6 + [48.0] * 20 + [39.0] * 70
R = p.plan_now([42.0] * 92 + [20.0] * 4, M16, 92, pv, 0, 0, dn, [50, 50])
T, M = R["today"], R["tomorrow"]
c16 = "".join(x or "." for x in R["cls"])
check("13l vorgezogen: heute 23:00-24:00 laden, morgen bis 00:15", c16[92:96] == "cccc" and c16[96] == "c" and c16[97] != "c"
      and T["verdict"] == "vVorM" and T["mAb"] == 92 and T["mBis"] == 97, (c16[92:100], T["verdict"], T.get("mAb")))
check("13m morgen: gleiche Menge, Beginn 4 Viertelstunden vorher, Ø neu", M["nC"] == 5 and M["vorN"] == 4 and M["best"] == -4
      and abs(M["bestAvg"] - 22.0) < 1e-6 and M["carry"], (M["nC"], M.get("vorN"), M["best"], M["bestAvg"]))
# Durchschnitt waere falsch: Block 25,25,28,28 (Ø 26,5), heute 30 -> nicht vorziehen
R = p.plan_now([42.0] * 95 + [30.0], [25.0] * 2 + [28.0] * 2 + [50.0] * 10 + [45.0] * 82, 95, pv, 0, 0, dn, [55, 55])
check("13n teurer als das Ende des Blocks: nicht vorziehen", R["today"].get("mAb") is None and R["tomorrow"]["best"] == 0,
      (R["today"].get("mAb"), R["tomorrow"]["best"]))
# hoechstens bis jetzt
R = p.plan_now([42.0] * 90 + [20.0] * 6, M16, 94, pv, 0, 0, dn, [50, 50])
check("13o vorziehen hoechstens bis jetzt", R["today"]["mAb"] == 94 and R["tomorrow"]["vorN"] == 2,
      (R["today"].get("mAb"), R["tomorrow"].get("vorN")))
# negative Preise vor Mitternacht: ebenfalls vorziehen
R = p.plan_now([42.0] * 92 + [-5.0] * 4, M16, 88, pv, 0, 0, dn, [50, 50])
check("13p negativ vor Mitternacht: vorgezogen", R["today"]["mAb"] == 92 and "".join(R["cls"][92:96]) == "cccc", R["today"].get("mAb"))
# laedt heute selbst: nichts verschieben
R = p.plan_now(H13, M13, 95, pm, 0, 0, dn, [55, 55])
check("13q heute laedt selbst: kein Vorziehen", R["today"].get("mAb") is None and not R["tomorrow"].get("vorN"))

# Log nur bei anderer Handlung (8.7.3)
k1 = p._probe_key({"act": "h", "why": "holdL", "wirkt": "preis", "abw": False, "schalten": False, "zp": {}})
k2 = p._probe_key({"act": "h", "why": "hold", "wirkt": "preis", "abw": False, "schalten": False, "zp": {}})
k3 = p._probe_key({"act": "d", "why": "top", "wirkt": "preis", "abw": False, "schalten": False, "zp": {}})
k4 = p._probe_key({"act": "h", "why": "noSoc", "wirkt": "preis", "abw": False, "schalten": False, "zp": {}})
k5 = p._probe_key({"act": "h", "why": "noPrice", "wirkt": "preis", "abw": False, "schalten": False, "zp": {}})
check("13i warten mit anderem Grund: kein neuer Eintrag", k1 == k2)
check("13j andere Handlung: neuer Eintrag", k1 != k3)
check("13k Rueckfall mit anderem Grund: neuer Eintrag", k4 != k5)
k6 = p._probe_key({"act": "h", "why": "noSoc", "wirkt": "preis", "abw": False, "schalten": False, "zp": {}})
check("13r Rueckfall warten vs. Preis warten: neuer Eintrag", k6 != k1)

# Download des Entscheidungslogs (8.7.5)
import json as _j
alt = p._probe["log"]
ein = {"t": "2026-12-20T17:00:00+01:00", "slot": "2026-12-20T17:00:00+01:00", "act": "h", "why": "noPrice", "b": None,
       "e": None, "x": {}, "wirkt": "preis", "abw": False, "schalten": False, "zp": None}
p._probe["log"] = [ein, {"t": "2026-12-20T18:00:00+01:00", "act": None, "why": "off"}, {"t": "2026-12-20T19:00:00+01:00", "act": "c"}]
name, body = p.probe_export()
j = _j.loads(body.decode("utf-8"))
check("14a Export: alle Eintraege, Name mit Datum", len(j["log"]) == 3 and name.startswith("zendure_preise_probelauf_2") and name.endswith(".json"), name)
check("14b Export: lesbarer Text und Rohdaten", "kein Preis" in j["log"][0]["text"] and j["log"][0]["why"] == "noPrice"
      and j["log"][1]["text"] == "aus", j["log"][0])
check("14c Export: Einstellungen dabei, keine Geraetedaten", "plan" in j and "aufschlag_ct" in j and "devices" not in j, sorted(j))
p._probe["log"] = []
check("14d Export: leeres Log ist gueltiges JSON", _j.loads(p.probe_export()[1].decode("utf-8"))["log"] == [])
p._probe["log"] = alt

# 14) 8.10.1: nachts kein "halb voll", mit Schalten kein Zeitplan-Vergleich, leer ohne Sperre ---------
# Diagnose 22.12. 22:20: Akku an der Reserve, bis morgen 24:00 kein Laden -> morgen 00:00-00:30 "entladen"
H22 = [44.0] * 88 + [36.0] * 8
M23 = [40.5] * 2 + [36.0] * 30 + [39.8] * 8 + [35.0] * 30 + [40.9] * 10 + [30.0] * 14 + [23.1] * 2
p22 = dict(p.PLAN_DEFAULT, aktiv=True, netz_laden=True, sparen=True, ziel_soc=90, kap_kwh=2, wirkungsgrad=81,
           verschleiss_ct=2, entlade_w=400)
R = p.plan_now(H22, M23, 89, p22, 0, 0, dn, [44, 44])
c22 = "".join(x or "." for x in R["cls"])
check("14a Akku an der Reserve, kein Laden: nachts morgen kein Entladen", "d" not in c22[96:96 + 32], c22[96:128])
check("14b ab Sonnenaufgang (08:00) halb voll: teuerste Viertelstunden des Tages",
      all(M23[i - 96] >= 39.8 for i, c in enumerate(c22) if c == "d" and i >= 96) and "d" in c22[128:], c22[96:])
R = p.plan_now(H22, M23, 89, p22, 0, 0, dn, [44, 44], aufgang=7 * 60 + 50)
check("14c Sonnenaufgang 07:50: halb voll ab Viertelstunde 07:45", R["segs"][1][0] == 96 + 31 and R["today"]["aufgang"] == "07:45", (R["segs"], R["today"]["aufgang"]))
check("14d _aufgang_idx mit Zeitstempeln (Zeitumstellung beachtet)",
      p._aufgang_idx(480, 96, [int(p._day_start(heute + datetime.timedelta(days=1)).timestamp()) + i * 900 for i in range(96)]) == 32
      and p._aufgang_idx(None, 96) == 32 and p._aufgang_idx(23 * 60 + 59, 96) == 95 and p._aufgang_idx(0, 96) == 0)
# mit Schalten: kein Zeitplan-Vergleich, Abweichung aus, Log-Schluessel ohne Fenster
rr = {"act": "h", "why": "hold", "x": {"n": 1, "p": 44.0, "bis": "24:00"}, "e": 42.0, "b": 20.0, "soc": 44, "wirkt": "preis", "schalten": True, "scharf": "an",
      "zp": {"active": True, "window": True, "mode": "zero", "text": "Nulleinspeisung", "special": None}, "t": "2026-12-22T19:41:00+01:00",
      "slot": "2026-12-22T19:30+01:00"}
p._vorrang(rr)
check("14e mit Schalten: keine Abweichung zum Zeitplan", rr["abw"] is False, rr)
check("14f mit Schalten: Logtext ohne Zeitplan", "Zeitplan" not in p.probe_text(rr), p.probe_text(rr))
k1 = p._probe_key(rr)
k2 = p._probe_key(dict(rr, zp=dict(rr["zp"], window=False, mode="locked")))
check("14g mit Schalten: Fensterwechsel des Zeitplans gibt keinen Log-Eintrag", k1 == k2)
k3 = p._probe_key(dict(rr, scharf=None))
k4 = p._probe_key(dict(rr, scharf=None, zp=dict(rr["zp"], window=False, mode="locked")))
check("14h ohne Schalten (Probelauf): Fensterwechsel zaehlt weiter", k3 != k4)
rs = dict(rr, zp={"special": "calib", "active": True, "window": True, "mode": "zero"})
p._vorrang(rs)
check("14i Kalibrierung wird mit Schalten weiter genannt", rs["wirkt"] == "special" and "Kalibrierung" in p.probe_text(rs), p.probe_text(rs))

# 15) 9.0.0: ein begonnenes Ladefenster laeuft bis zu seinem Ende -----------------------------
# Tester 24.12.: fast gleiche Nachtpreise, die Rechnung von jetzt schob das Fenster mit steigendem
# Ladestand nach hinten - 4 Starts in 4 Stunden. Hier: 02:00-04:30 100 EUR/MWh, 04:30-05:00 101,
# 05:00-07:00 99,9. Bei 50 % (10 Viertelstunden) ist 02:00-04:30 am billigsten, bei 58 %
# (8 Viertelstunden) waere es 05:00-07:00.
def nacht15(i):
    return 100 if 8 <= i < 18 else 101 if i < 20 and i >= 18 else 99.9 if 20 <= i < 28 else 150 if i < 68 else 350
p._cache["days"] = {heute.isoformat(): [(a0 + i * 900, nacht15(i)) for i in range(96)]}
p._dev["list"] = [{"id": 0, "label": "x", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800}]
setze(netz_laden=True)
for k in ("hold", "fenster", "cur", "key"):
    p._probe[k] = None
p._probe["log"] = []
def tick15(h, m, s):
    uhr["h"], uhr["m"] = h, m
    soc(s)
    p.probe_tick(p._now())
    return p._probe["cur"]
r = tick15(2, 0, 50)
check("15a 02:00 laden, Fenster 02:00-04:30", r["act"] == "c" and r["x"]["t"].startswith("2026-12-18T04:30"), r.get("x"))
roh = p.probe_decide(datetime.datetime(2026, 12, 18, 2, 30, tzinfo=p._tz()))
check("15b ohne Festhalten waere 02:30 bei 58 % warten (Fenster wandert)", roh["act"] != "c", roh)
acts = [tick15(h, m, s)["act"] for h, m, s in ((2, 30, 58), (2, 45, 62), (3, 15, 70), (3, 50, 78), (4, 20, 86))]
check("15c bis 04:30 durchgehend laden", acts == ["c"] * 5, acts)
check("15d bis = Ende des Fensters", p._probe["cur"]["bis"].startswith("2026-12-18T04:30"), p._probe["cur"].get("bis"))
check("15e ein Eintrag im Log", [e["act"] for e in p._probe["log"]] == ["c"], [e["act"] for e in p._probe["log"]])
r = tick15(4, 25, 90)
check("15f Ziel erreicht: sofort Schluss, auch mitten in der Viertelstunde", r["act"] != "c" and p._probe["fenster"] is None, r)
# Ladestand fehlt kurz: das Fenster laeuft weiter
for k in ("hold", "fenster"):
    p._probe[k] = None
tick15(2, 0, 50)
p._soc.update({"map": {}, "at": None})
uhr["h"], uhr["m"] = 2, 40
p.probe_tick(p._now())
check("15g Ladestand fehlt: Fenster laeuft weiter", p._probe["cur"]["act"] == "c", p._probe["cur"])
# Neustart: das Fenster steht in der Datei
p._probe_load()
check("15h nach Neustart noch da", p._probe["fenster"] is not None and p._probe["fenster"]["x"]["t"].startswith("2026-12-18T04:30"),
      p._probe["fenster"])
# Einstellungen geaendert: neu entschieden
setze(netz_laden=True, ziel_soc=60)
r = tick15(2, 45, 58)
check("15i Einstellungen geaendert: Fenster neu", p._probe["fenster"] is None or not p._probe["fenster"]["x"]["t"].startswith("2026-12-18T04:30"),
      p._probe["fenster"])
# am Ende des Fensters neu entschieden
setze(netz_laden=True)
for k in ("hold", "fenster"):
    p._probe[k] = None
tick15(2, 0, 50)
r = tick15(4, 30, 80)
check("15j 04:30: Fenster vorbei, neu entschieden", p._probe["fenster"] is None or not p._probe["fenster"]["x"]["t"].startswith("2026-12-18T04:30"),
      p._probe["fenster"])

# 16) 9.0.1: fuer spaeter aufheben erst ab 1 ct Vorteil ------------------------------------------
# Tester 24.12. 18:30: jetzt 34,5 ct, aufgehoben fuer eine Viertelstunde mit 34,7 ct (0,2 ct Vorteil)
def abend16(spaet):
    return lambda i: 300 if i == 74 else spaet if i == 80 else 150
p._dev["list"] = [{"id": 0, "label": "x", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800}]
setze(netz_laden=False, sparen=True)
for k in ("hold", "fenster"):
    p._probe[k] = None
soc(13)                                    # 0,15 kWh ueber der Reserve = 1 Viertelstunde mit 600 W
for spaet, act, why, txt in ((301.7, "d", "knapp", "16a 0,2 ct Vorteil: jetzt entladen"),
                             (300, "d", "top", "16b gleich teuer: jetzt entladen (frueher gewinnt)"),
                             (342, "h", "hold", "16c 5 ct Vorteil: aufheben wie bisher")):
    p._cache["days"] = {heute.isoformat(): [(a0 + i * 900, abend16(spaet)(i)) for i in range(96)]}
    r = bei(18, 30)
    check(txt, r["act"] == act and r["why"] == why, (r["act"], r["why"], r.get("e"), r.get("x")))
p._cache["days"] = {heute.isoformat(): [(a0 + i * 900, abend16(301.7)(i)) for i in range(96)]}
r = bei(18, 30)
t16 = p.probe_text(r)
check("16d Logtext nennt Vorteil", "Aufheben lohnt nicht" in t16 and "1,0 ct" in t16, t16)
check("16e Grenze 1 ct", p.VORTEIL_CT == 1.0)
setze(netz_laden=False, sparen=True, entlade_min_ct=60)
r = bei(18, 30)
check("16f mit fester Entladegrenze gilt die Grenze", r["why"] == "holdG", r["why"])

# 17) 9.0.4: beim Speichern geaenderte Einstellungen stehen im Log ------------------------------
setze(netz_laden=True, sparen=True)
p._probe.update({"cur": None, "key": None, "log": [], "hold": None, "fenster": None})
uhr["h"], uhr["m"] = 10, 0
basis = json.loads(json.dumps(p.CFG))
log.clear()
ok, err = p.handle_config(json.loads(json.dumps(basis)))
check("17a Speichern ohne Aenderung: kein Eintrag", ok and not p._probe["log"], (err, p._probe["log"]))
z0 = basis["plan"]["ziel_soc"]
neu = json.loads(json.dumps(basis))
neu["aufschlag_ct"] = 17.0
neu["plan"]["ziel_soc"] = 100
ok, err = p.handle_config(neu)
e17 = p._probe["log"]
check("17b Speichern mit Aenderung: ein Eintrag mit alt und neu", ok and len(e17) == 1 and e17[0]["why"] == "set"
      and e17[0]["act"] is None and e17[0]["set"] == {"aufschlag_ct": [basis["aufschlag_ct"], 17.0], "ziel_soc": [z0, 100]}, e17)
check("17c Logzeile nennt die Aenderung, ohne Umlaute", any(x.startswith("[preise] Einstellung geaendert: ") and "Laden bis 90 -> 100" in x for x in log)
      and all(x == x.encode("ascii", "ignore").decode() for x in log), log)
f = json.load(open(os.path.join(DATA, p.PROBE_FILE), encoding="utf-8"))
check("17d sofort in der Datei", f["log"] == json.loads(json.dumps(e17)), f["log"])
n17 = p.probe_tick()
check("17e danach normale Entscheidung, Eintrag bleibt", n17 is True and p._probe["log"][0]["why"] == "set" and p._probe["log"][-1]["act"] is not None,
      p._probe["log"])
name, body = p.probe_export()
ts = [x["text"] for x in json.loads(body.decode("utf-8"))["log"] if x.get("why") == "set"]
check("17f Export mit lesbarem Text", ts == ["geaendert: Aufschlag 12 -> 17, Laden bis 90 -> 100"], ts)
check("17h Dezimalzahl mit Komma", p._einst_wert(81.5) == "81,5" and p._einst_wert(None) == "leer" and p._einst_wert(True) == "an")
wz = [z_ for z_ in p.describe() if z_.startswith("Wechsel in den letzten 24 h")]
check("17g Diagnose zaehlt Aenderungen nicht als Wechsel", wz == ["Wechsel in den letzten 24 h: 1"], wz)

# 18) 9.2.1: fehlen weniger als 0,5 % bis "Laden bis", wird nicht mehr geladen
pz = dict(pn, ziel_soc=85)
d18 = [dict(dn[0], minSoc=10), dict(dn[1], minSoc=10)]
e18 = p.soc_energie(pz, d18, [84.5, 84.5])
check("18a 0,5 % unter dem Ziel: nichts fehlt", e18["need"] == 0.0, e18)
R18 = p.plan_now(EN, [], 0, pz, 0, 0, d18, [84.5, 84.5])
c18 = "".join(c or "." for c in R18["cls"])
check("18b keine Mini-Ladung", "c" not in c18, c18)
R18b = p.plan_now(EN, [], 0, pz, 0, 0, d18, [84, 84])
check("18c 1 % unter dem Ziel wird weiter geladen", "c" in "".join(c or "." for c in R18b["cls"])
      and p.soc_energie(pz, d18, [84, 84])["need"] > 0, R18b["cls"])

print("preise_probe: {} Fehler".format(fails))
sys.exit(1 if fails else 0)
