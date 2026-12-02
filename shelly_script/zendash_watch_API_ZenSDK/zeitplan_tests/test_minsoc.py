import sys, json, datetime, os
sys.path.insert(0, sys.argv[1])
import zeitplan as z
from urllib.parse import parse_qs

z.STEP_PAUSE_S = 0
z._data_dir = sys.argv[2]
for f in (z.MINSOC_STATE_FILE, z.SCHEDULE_FILE):
    try:
        os.remove(os.path.join(z._data_dir, f))
    except FileNotFoundError:
        pass
fails = 0
log = []
z._say = lambda m: log.append(m)


def check(name, cond):
    global fails
    print(("OK   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1


clock = {"t": datetime.datetime(2026, 11, 30, 23, 58)}
z._now = lambda: (clock["t"].isoweekday(), clock["t"].hour * 60 + clock["t"].minute, clock["t"])

cfg = {"watchdog": {"enabled": True}, "dischargeStartupPower": 50,
       "devices": [{"id": 0, "label": "A", "watch": True, "dischargeAllowed": True, "reverse": False,
                    "inputLimit": 0, "minSoc": 15, "maxSoc": 100, "maxInputPower": 800, "maxOutput": 800},
                   {"id": 1, "label": "B", "watch": True, "dischargeAllowed": True, "reverse": False,
                    "inputLimit": 0, "minSoc": 15, "maxSoc": 90, "maxInputPower": 800, "maxOutput": 800}]}
status = {"hubs": [{"id": 0, "soc": 50, "socLimit": 0}, {"id": 1, "soc": 50, "socLimit": 0}]}
calls = []


def get(ep, q, to):
    if ep == "config_api":
        return json.dumps(cfg).encode()
    if ep == "status_api":
        return json.dumps(status).encode()
    if ep == "kvs_set_api":
        data = json.loads(parse_qs(q)["data"][0])
        calls.append((clock["t"].strftime("%d %H:%M"), data))
        for k, v in data.items():
            i, f = k[len("zdmc_dev"):].split("_", 1)
            for d in cfg["devices"]:
                if d["id"] == int(i):
                    d[f] = v
        return b'{"success":true}'
    raise RuntimeError(ep)


z._get = get


def step(n=1):
    for _ in range(n):
        before = z._rt["last_write_at"]
        z.tick()
        z.minsoc_tick(z._rt["last_write_at"] != before)
        clock["t"] += datetime.timedelta(minutes=1)


vals = [20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 25, 30]
# Ladefenster 00:00-01:00 am 1.12., Monats-Reserve an
ok, err = z.handle_post({"enabled": True, "excluded": [],
                         "windows": [{"from": "00:00", "to": "01:00", "days": [1, 2, 3, 4, 5, 6, 7], "mode": "charge"}],
                         "minSoc": {"enabled": True, "values": vals}})
check("speichern ok", ok)
step(1)   # 23:58 Nov: apply_now -> Nov 25 % schreiben
nov = [c for c in calls if any(k.endswith("_minSoc") for k in c[1])]
w0 = [c for c in calls if c[0] == "30 23:58"]
check("23:58: Plan schreibt -> Reserve wartet", w0 and not nov)
step(1)   # 23:59 -> dev1
nov = [c for c in calls if any(k.endswith("_minSoc") for k in c[1])]
check("23:59: erstes Geraet allein", len(nov) == 1 and nov[0][1] == {"zdmc_dev0_minSoc": 25} and len([c for c in calls if c[0] == "30 23:59"]) == 1)
calls.clear()
step(1)   # 00:00 Dez: Ladefenster beginnt (Laden-Start), Monatswechsel wartet
t0 = [c for c in calls if c[0] == "01 00:00"]
check("00:00: nur Ladestart, keine Reserve", t0 and all(not any(k.endswith("_minSoc") for k in c[1]) for c in t0))
step(3)
ms = [c for c in calls if any(k.endswith("_minSoc") for k in c[1])]
check("Dezember-Reserve danach je Geraet einzeln", [c[1] for c in ms] == [{"zdmc_dev0_minSoc": 30}, {"zdmc_dev1_minSoc": 30}])
check("nie Reserve und Laden im selben Takt",
      all(not (any(k.endswith("_minSoc") for k in c[1]) and any(c2[0] == c[0] and not any(k.endswith("_minSoc") for k in c2[1]) for c2 in calls)) for c in calls))
check("Laden laeuft weiter", cfg["devices"][0]["inputLimit"] == 800 and cfg["devices"][1]["inputLimit"] == 800)
check("angewendet gespeichert", json.load(open(os.path.join(z._data_dir, z.MINSOC_STATE_FILE)))["applied"] == "2026-12")
calls.clear()
cfg["devices"][0]["minSoc"] = 40          # von Hand geaendert
step(5)
check("Reserve von Hand bleibt bis Monatswechsel", not any(any(k.endswith("_minSoc") for k in c[1]) for c in calls))
st = z.state()["minSoc"]
check("state: angewendet, Dez 30, naechster Jan 20", st["applied"] and st["target"] == 30 and st["nextTarget"] == 20)
check("state: Obergrenze 85 durch B", st["ceiling"] == 85 and st["ceilingBy"] == "B")
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [],
                         "minSoc": {"enabled": True, "values": vals[:11] + [90]}})
check("Wert ueber maxSoc-5 abgelehnt", not ok and "Obergrenze" in err)
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [],
                         "minSoc": {"enabled": True, "values": vals[:11] + [9]}})
check("Wert unter 10 abgelehnt", not ok)
ok, err = z.handle_post({"enabled": False, "windows": [], "excluded": []})
check("alter Plan ohne minSoc wird angenommen (Monats-Reserve aus)", ok and z.PLAN["minSoc"]["enabled"] is False)
step(2)
check("Plan aus: Laden beendet", cfg["devices"][0]["inputLimit"] == 0)
calls.clear()
n0 = len(calls)
step(3)
check("aus: keine Anfrage", len(calls) == n0)
print("\n%d Fehler" % fails)
for l in log:
    if "Monats" in l:
        print("   log:", l)

sys.exit(1 if fails else 0)
