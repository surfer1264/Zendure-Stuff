"""8.5.0: Entscheidung je Tag (plan_day in preise.py) statt im Browser.
  1) Feste Faelle aus der bisherigen Browser-Rechnung (preise_plan_faelle.json):
     jede Viertelstunde und jeder Zwischenwert muss exakt gleich sein.
     Abgedeckt: jede Ergebnisart, 24/92/96/100 Viertelstunden, mehrere Ladezeitraeume.
     Ab 9.1.1 (#210): Faelle mit "Akku aufheben" und fester Grenze "Entladen ab" rechnen
     anders (nur Viertelstunden ab der Grenze zaehlen). Dort muessen nur die Werte gleich
     sein, die davon nicht abhaengen; die neue Regel pruefen 1e-1g.
  1h) Fall #210 mit echten Preisen 27./28.12.2026 (plan_now)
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
abw, fest_n, fest_abw, fest_c = [], 0, [], []
NEU_911 = {"cls", "nAfter", "dAvg", "maxLade", "worth", "verdict"}   # haengen ab 9.1.1 an der festen Grenze
for i, f in enumerate(faelle):
    r = p.plan_day([x / 1000 for x in f["prices"]], f["plan"], f["aufschlag_ct"], f["mwst"], f["devices"])
    soll = f["erg"]
    if soll is None or r is None:
        if (soll is None) != (r is None):
            abw.append((i, "None", soll is None, r is None))
        continue
    ist = dict(r, cls="".join(c or "." for c in r["cls"]))
    gE = f["plan"].get("entlade_min_ct")
    if f["plan"].get("sparen") and gE is not None:
        fest_n += 1
        for k in soll:
            if k in ist and k not in NEU_911 and ist[k] != soll[k]:
                fest_abw.append((i, k, soll[k], ist[k]))
        if ist["dAvg"] is not None and ist["dAvg"] < gE:
            fest_abw.append((i, "dAvg unter Grenze", gE, ist["dAvg"]))
        if ist["cls"] != soll["cls"]:
            fest_c.append(i)
            if not (ist["verdict"] == "vNoD" and "c" not in ist["cls"]):
                fest_abw.append((i, "cls", soll["verdict"], ist["verdict"]))
        continue
    for k in ("cls", "eIn", "nC", "best", "bestAvg", "nD", "nHalf", "nAfter", "dAvg", "maxLade", "worth", "nG", "w", "sum", "hub", "verdict"):
        if ist[k] != soll[k]:
            abw.append((i, k, soll[k], ist[k]))
            break
check("1a Referenzfaelle vorhanden", len(faelle) >= 30, len(faelle))
check("1b alle Faelle exakt wie die Browser-Rechnung", not abw, abw[:5])
arten = {f["erg"]["verdict"] if f["erg"] else None for f in faelle}
check("1e feste Grenze + Akku aufheben: Faelle dabei", fest_n >= 10, fest_n)
check("1f feste Grenze: Rest gleich, Schnitt nur ab der Grenze", not fest_abw, fest_abw[:5])
check("1g feste Grenze ueber allen Preisen: nicht mehr laden (Faelle 10, 29)", fest_c == [10, 29], fest_c)
check("1c jede Ergebnisart dabei", {None, "vOk", "vNo", "vNoD", "vLeer", "vGr", "vGr0", "vOff", "vOffD"} <= arten, arten)
check("1d mehrere Ladezeitraeume dabei", any(f["erg"] and "c.c" in f["erg"]["cls"].replace("d", ".").replace("h", ".") for f in faelle))

# 1h) Fall #210: Boerse DE-LU 27./28.12.2026 in ct, Aufschlag 14,18 ct, MwSt 19 %, Start 16:30
B27 = [0.723, 0.654, 0.506, 0.52, 0.746, 0.535, 0.54, 0.581, 0.626, 0.473, 0.382, 0.44, 0.213, 0.23, 0.266, 0.336, 0.223, 0.208, 0.232, 0.237, 0.26, 0.219, 0.365, 0.385, 0.176, 0.197, 0.448, 0.47, 0.42, 0.603, 0.705, 0.98, 1.126, 1.919, 2.821, 2.827, 3.573, 4.072, 3.305, 3.238, 3.863, 3.573, 2.922, 2.973, 3.619, 3.385, 3.466, 3.304, 3.243, 3.775, 4.121, 4.048, 3.759, 3.386, 4.885, 4.467, 4.599, 5.972, 7.67, 8.31, 8.329, 8.492, 8.799, 8.799, 8.799, 8.737, 8.799, 8.737, 8.72, 8.492, 8.459, 8.631, 8.492, 8.077, 8.142, 7.637, 8.144, 8.093, 7.429, 6.861, 6.0, 4.706, 4.999, 3.495, 4.999, 3.509, 2.916, 1.26, 4.197, 3.375, 2.819, 1.291, 1.592, 0.963, 0.945, 0.53]
B28 = [1.265, 0.71, 0.45, 0.376, 0.37, 0.337, 0.301, 0.217, 0.257, 0.097, 0.028, 0.018, 0.086, 0.026, 0.046, 0.013, 0.004, 0.003, 0.004, 0.101, 0.001, 0.045, 0.141, 0.128, 0.0, 0.026, 0.173, 0.279, 0.232, 0.509, 0.743, 1.399, 1.98, 2.619, 2.404, 2.479, 2.999, 3.044, 2.691, 2.5, 3.428, 2.686, 2.058, 1.452, 2.399, 2.277, 1.968, 2.076, 2.33, 2.343, 2.282, 2.325, 2.5, 2.167, 1.841, 1.593, 1.726, 1.997, 3.144, 4.694, 3.63, 5.375, 6.023, 6.363, 7.0, 7.0, 7.0, 6.859, 6.978, 7.814, 7.997, 8.304, 8.079, 8.005, 8.491, 8.491, 8.359, 7.93, 7.772, 7.319, 7.172, 6.968, 7.16, 6.424, 6.25, 6.248, 5.791, 5.15, 6.347, 5.955, 5.903, 5.756, 5.629, 4.796, 4.957, 3.719]
D210 = [{"id": 0, "maxInputPower": 800, "minSoc": 10, "maxSoc": 95}, {"id": 1, "maxInputPower": 2400, "minSoc": 10, "maxSoc": 95}]
P210 = dict(p.PLAN_DEFAULT, aktiv=True, kap_kwh=7.2, netz_laden=True, ziel_soc=100, wirkungsgrad=90,
            verschleiss_ct=3.2, sparen=True, entlade_min_ct=22.8, entlade_w=100)
for ew in (100, 400):
    R = p.plan_now(B27, B28, 66, dict(P210, entlade_w=ew), 14.18, 19.0, D210, [92, 92])
    m, h = R["tomorrow"], R["today"]
    check("1h #210 {} W: morgen volle Ladung (8 von 8)".format(ew), m["verdict"] == "vOk" and m["nC"] == 8 and not m["part"],
          (m["verdict"], m["nC"], m["nFull"]))
    check("1h #210 {} W: Schnitt nur ab 22,8 ct, lohnt bis ueber 19 ct".format(ew),
          m["dAvg"] >= 22.8 and m["maxLade"] > 19, (m["dAvg"], m["maxLade"]))
    check("1h #210 {} W: heute nicht laden, bis morgen frueh keine Viertelstunde ab 22,8 ct".format(ew),
          h["verdict"] == "vNoD", h["verdict"])
R = p.plan_now(B27, B28, 66, dict(P210, entlade_min_ct=None), 14.18, 19.0, D210, [92, 92])
check("1h #210 ohne feste Grenze: wie bisher Teilladung (1 von 8)", R["tomorrow"]["verdict"] == "vTeil" and R["tomorrow"]["nC"] == 1,
      (R["tomorrow"]["verdict"], R["tomorrow"]["nC"]))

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
