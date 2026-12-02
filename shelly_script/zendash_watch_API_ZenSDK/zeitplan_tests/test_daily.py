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
z.LOG = False                      # wie mit -q: nur _note/_err
loc_calls = [0]
LOC = {"v": {"lat": 52.52, "lon": 13.40}}


def location():
    loc_calls[0] += 1
    return LOC["v"]


z._location = location


def check(name, cond):
    global fails
    print(("OK   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1


clock = {"t": datetime.datetime(2026, 11, 29, 12, 0)}
z._now = lambda: (clock["t"].isoweekday(), clock["t"].hour * 60 + clock["t"].minute, clock["t"])
cfg = {"watchdog": {"enabled": True},
       "devices": [{"id": 0, "label": "A", "watch": True, "dischargeAllowed": True, "reverse": False,
                    "inputLimit": 0, "minSoc": 15, "maxSoc": 100},
                   {"id": 1, "label": "B", "watch": True, "dischargeAllowed": True, "reverse": False,
                    "inputLimit": 0, "minSoc": 15, "maxSoc": 100}]}
calls = []
reads = [0]


def get(ep, q, to):
    if ep == "config_api":
        reads[0] += 1
        return json.dumps(cfg).encode()
    if ep == "status_api":
        return b'{"hubs":[]}'
    if ep == "kvs_set_api":
        data = json.loads(parse_qs(q)["data"][0])
        calls.append((clock["t"].strftime("%d %H:%M"), data))
        for k, v in data.items():
            i, f = k[len("zdmc_dev"):].split("_", 1)
            cfg["devices"][int(i)][f] = v
        return b'{"success":true}'
    raise RuntimeError(ep)


z._get = get


def step(n=1):
    for _ in range(n):
        z._rt["cfg_at"] = 0.0           # eine Minute vergeht auch fuer den Zwischenspeicher
        z.minsoc_tick(False)
        clock["t"] += datetime.timedelta(minutes=1)


def run_to(h, m):
    while clock["t"].hour * 60 + clock["t"].minute < h * 60 + m or clock["t"].day != day[0]:
        step()


vals = [20] * 10 + [25, 30]
ok, err = z.handle_post({"enabled": False, "windows": [], "excluded": [],
                         "minSoc": {"enabled": True, "values": vals}})
step(3)
check("nach Speichern: beide auf 25", [d["minSoc"] for d in cfg["devices"]] == [25, 25])
calls.clear(); reads[0] = 0; log.clear()
cfg["devices"][0]["minSoc"] = 40          # von Hand
day = [29]
run_to(15, 56)
check("vor Sonnenuntergang (15:57): nichts gelesen, nichts geschrieben", not calls and reads[0] == 0)
check("Standort nur einmal abgefragt (Tag gecacht)", loc_calls[0] == 1)
st = z.state()["minSoc"]
check("state: Abgleich 15:57 nach Sonnenuntergang", st["checkAt"] == "15:57" and st["checkBySun"])
run_to(16, 5)
check("zum Sonnenuntergang: nur abweichendes Geraet geschrieben", [c[1] for c in calls] == [{"zdmc_dev0_minSoc": 25}] and calls[0][0] == "29 15:57")
check("Log nennt taeglichen Abgleich", any("A Reserve 40 -> 25 % (taeglicher Abgleich)" in l for l in log))
n = len(calls); r = reads[0]
run_to(23, 59)
check("danach am selben Tag nichts mehr", len(calls) == n and reads[0] == r)
log.clear()
day[0] = 30
run_to(16, 10)
check("naechster Tag ohne Abweichung: nichts geschrieben", len(calls) == n)
check("ohne Abweichung: keine Zeile im -q-Log", not any("minSoc" in l for l in log))
check("aber einmal gelesen", reads[0] == r + 1)
# ohne Standort
LOC["v"] = {"lat": None, "lon": None}
z._ms["sun"] = None
day[0] = 1
cfg["devices"][1]["minSoc"] = 50
run_to(0, 5)                               # Monatswechsel Dezember -> 30
check("Monatswechsel Dezember: beide 30", [d["minSoc"] for d in cfg["devices"]] == [30, 30])
cfg["devices"][1]["minSoc"] = 50
n = len(calls)
run_to(17, 59)
check("ohne Standort: vor 18:00 nichts", len(calls) == n)
check("state: Abgleich 18:00 ohne Standort", z.state()["minSoc"]["checkAt"] == "18:00" and not z.state()["minSoc"]["checkBySun"])
run_to(18, 3)
check("ohne Standort: um 18:00 abgeglichen", cfg["devices"][1]["minSoc"] == 30)
# aus: keine Anfrage
z.handle_post({"enabled": False, "windows": [], "excluded": [], "minSoc": {"enabled": False, "values": vals}})
r = reads[0]; lc = loc_calls[0]
day[0] = 2
run_to(20, 0)
check("aus: weder lesen noch Standort", reads[0] == r and loc_calls[0] == lc)
print("\n%d Fehler" % fails)

sys.exit(1 if fails else 0)
