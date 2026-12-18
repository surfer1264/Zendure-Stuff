"""8.5.0: Entscheidung je Tag (plan_day in preise.py) statt im Browser.
  1) Feste Faelle aus der bisherigen Browser-Rechnung (preise_plan_faelle.json):
     jede Viertelstunde und jeder Zwischenwert muss exakt gleich sein.
     Abgedeckt: jede Ergebnisart, 24/92/96/100 Viertelstunden, mehrere Ladezeitraeume.
  2) Rundung und Summe wie im Browser (Math.round, der Reihe nach addieren)
  3) POST /prices/plan: rechnet mit Formularwerten, speichert nichts, prueft Eingaben
  4) GET /prices liefert die Vorschau mit den gespeicherten Werten
Kein Netzwerk."""
import sys, os, json, datetime
sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
sys.path.insert(0, sys.argv[1])
import preise as p

DATA = sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


# 1) Referenzfaelle --------------------------------------------------------
faelle = json.load(open(os.path.join(HERE, "preise_plan_faelle.json"), encoding="utf-8"))["faelle"]
abw = []
for i, f in enumerate(faelle):
    r = p.plan_day([x / 1000 for x in f["prices"]], f["plan"], f["aufschlag_ct"], f["mwst"], f["devices"])
    soll = f["erg"]
    if soll is None or r is None:
        if (soll is None) != (r is None):
            abw.append((i, "None", soll is None, r is None))
        continue
    ist = dict(r, cls="".join(c or "." for c in r["cls"]))
    for k in ("cls", "eIn", "nC", "best", "bestAvg", "nD", "nHalf", "nAfter", "dAvg", "maxLade", "worth", "nG", "w", "sum", "hub", "verdict"):
        if ist[k] != soll[k]:
            abw.append((i, k, soll[k], ist[k]))
            break
check("1a Referenzfaelle vorhanden", len(faelle) >= 30, len(faelle))
check("1b alle Faelle exakt wie die Browser-Rechnung", not abw, abw[:5])
arten = {f["erg"]["verdict"] if f["erg"] else None for f in faelle}
check("1c jede Ergebnisart dabei", {None, "vOk", "vNo", "vNoD", "vLeer", "vGr", "vGr0", "vOff", "vOffD"} <= arten, arten)
check("1d mehrere Ladezeitraeume dabei", any(f["erg"] and "c.c" in f["erg"]["cls"].replace("d", ".").replace("h", ".") for f in faelle))

# 2) Rundung wie im Browser --------------------------------------------------
check("2a Math.round 2,5 -> 3", p._jround(2.5) == 3 and p._jround(3.5) == 4 and p._jround(0.49) == 0)
check("2b Summe der Reihe nach wie im Browser", p._avg([0.1] * 10) == 0.09999999999999999, p._avg([0.1] * 10))
check("2c ranges", p._ranges(["c", "c", "", "c"], "c") == [[0, 2], [3, 4]])

# 3) POST /prices/plan --------------------------------------------------------
p._data_dir = DATA
p._say = lambda m: None
heute = datetime.date(2026, 12, 18)
p._now = lambda: datetime.datetime(2026, 12, 18, 9, 0, tzinfo=p._tz())
a0 = int(p._day_start(heute).timestamp())
p._cache["days"] = {heute.isoformat(): [(a0 + i * 900, 100 + (i % 8) * 20) for i in range(96)]}
p._dev["list"] = [{"label": "x", "minSoc": 10, "maxSoc": 100, "maxInputPower": 800}]
plan = dict(p.PLAN_DEFAULT, aktiv=True, netz_laden=True, sparen=True, lade_max_ct=25)
vor = os.listdir(DATA)
pl, err = p.handle_plan({"plan": plan, "aufschlag_ct": 12, "mwst": 19})
check("3a Vorschau fuer heute und morgen", err is None and set(pl) == {"2026-12-18", "2026-12-19"}, (err, pl and list(pl)))
check("3b morgen ohne Preise = keine Vorschau", pl["2026-12-19"] is None)
r = pl["2026-12-18"]
soll = p.plan_day([round(x / 10.0, 3) for _t, x in p._cache["days"]["2026-12-18"]], p.validate_plan(plan)[0], 12, 19, p._dev["list"])
check("3c gleiches Ergebnis wie plan_day mit den Preisen von /prices", r == soll)
check("3d feste Grenze: laden, wo Endpreis <= 25 ct", all((c == "c") == ((b / 10 + 12) * 1.19 <= 25) for c, (_t, b) in zip(r["cls"], p._cache["days"]["2026-12-18"])))
check("3e speichert nichts", os.listdir(DATA) == vor and p.CFG["plan"]["aktiv"] is False)
check("3f Fehler: Planwert ausserhalb", p.handle_plan({"plan": dict(plan, kap_kwh=0.1), "aufschlag_ct": 12, "mwst": 19})[0] is None)
check("3g Fehler: MwSt ausserhalb", p.handle_plan({"plan": plan, "aufschlag_ct": 12, "mwst": 99})[0] is None)
check("3h ohne Aufschlag keine Vorschau", p.handle_plan({"plan": plan, "aufschlag_ct": None, "mwst": 19})[0]["2026-12-18"] is None)
check("3i kein dict", p.handle_plan([1])[0] is None)

# 4) GET /prices -------------------------------------------------------------
p.CFG = dict(p.CFG, enabled=True, aufschlag_ct=12, mwst=19, plan=p.validate_plan(plan)[0])
st = p.state()
check("4a /prices enthaelt die Vorschau der gespeicherten Werte", st["plans"]["2026-12-18"] == r, st.get("plans", {}).keys())
json.dumps(st)
check("4b /prices bleibt JSON", True)

print("preise_plan: {} Fehler".format(fails))
sys.exit(1 if fails else 0)
