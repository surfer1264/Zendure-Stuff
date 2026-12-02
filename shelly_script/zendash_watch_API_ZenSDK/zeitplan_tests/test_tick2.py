import sys, json
from urllib.parse import parse_qs
sys.path.insert(0, sys.argv[1])
import zeitplan as z

fails = 0
def check(name, cond):
    global fails
    print(("OK   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1

class Shelly:
    """Mock wie zendash_watch: preManual, fillManualStopDefaults, Keys
    nacheinander. mode: None | "lose" (schreibt alles, Antwort geht
    verloren) | "half" (bricht nach 2 Keys ab)."""
    def __init__(self, n):
        self.dev = {i: {"da": 1, "rv": 1, "il": 0} for i in range(n)}
        self.soc = {i: 20 for i in range(n)}
        self.pre = {}
        self.calls = []
        self.mode = None
    def manual(self, i, d=None):
        d = d or self.dev[i]
        return not d["da"] and not d["rv"] and d["il"] > 0
    def get(self, endpoint, query, timeout):
        if endpoint == "config_api":
            return json.dumps({"watchdog": {"enabled": True, "minVoltReset": 3.1}, "dischargeFixed": 0,
                               "dischargeStartupPower": 40,
                               "devices": [{"id": i, "label": "SF%d" % i, "watch": True, "maxInputPower": 800,
                                            "maxOutput": 800, "dischargeAllowed": bool(d["da"]),
                                            "reverse": bool(d["rv"]), "inputLimit": d["il"]}
                                           for i, d in self.dev.items()]}).encode()
        if endpoint == "status_api":
            return json.dumps({"hubs": [{"id": i, "soc": self.soc[i], "socLimit": 0, "online": True, "minVol": 330}
                                        for i in self.dev]}).encode()
        data = json.loads(parse_qs(query)["data"][0])
        self.calls.append(dict(data))
        for k in list(data):
            if k.endswith("_inputLimit") and int(data[k]) == 0:
                i = int(k[8:k.index("_", 8)])
                if self.manual(i):
                    r = self.pre.get(i) or {"da": 1, "rv": 1}
                    data.setdefault("zdmc_dev%d_dischargeAllowed" % i, r["da"])
                    data.setdefault("zdmc_dev%d_reverse" % i, r["rv"])
        new = {i: dict(v) for i, v in self.dev.items()}
        for k, v in data.items():
            if k.startswith("zdmc_dev"):
                i = int(k[8:k.index("_", 8)])
                f = k[k.index("_", 8) + 1:]
                new[i][{"dischargeAllowed": "da", "reverse": "rv", "inputLimit": "il"}[f]] = int(v)
        for i in new:
            if self.manual(i, new[i]) and not self.manual(i):
                self.pre[i] = {"da": self.dev[i]["da"], "rv": self.dev[i]["rv"]}
        keys = list(data)
        if self.mode == "half":
            for k in keys[:2]:
                i = int(k[8:k.index("_", 8)]); f = k[k.index("_", 8) + 1:]
                self.dev[i][{"dischargeAllowed": "da", "reverse": "rv", "inputLimit": "il"}[f]] = int(data[k])
            raise TimeoutError("timed out")
        self.dev = new
        if self.mode == "lose":
            raise TimeoutError("timed out")
        return b'{"success":true}'

sh = Shelly(2)
z._get = sh.get
z._say = lambda m: None
z._data_dir = sys.argv[2]
z.STEP_PAUSE_S = 0
clock = {"d": 1, "m": 0}
z._now = lambda: (clock["d"], clock["m"], None)

def run(minute, day=None):
    if day:
        clock["d"] = day
    clock["m"] = minute
    with z._lock:
        z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
    z.tick()

ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [
    {"from": "17:00", "to": "22:00", "days": [1, 2, 3, 4, 5, 6, 7], "mode": "zero"},
    {"from": "22:00", "to": "06:00", "days": [1, 2, 3, 4, 5, 6, 7], "mode": "charge", "soc": 60}]})
z._rt["apply_now"] = False
run(20 * 60, 1)
run(20 * 60 + 1)

# 1) Zwei Geraete: je Geraet ein eigener Aufruf, Start wie Dashboard
run(22 * 60)
sh.calls = []
run(22 * 60 + 1)
check("2 Geraete gestartet", sh.manual(0) and sh.manual(1))
check("je Geraet ein Aufruf, 3 Keys in Dashboard-Reihenfolge",
      [list(c) for c in sh.calls] == [["zdmc_dev0_dischargeAllowed", "zdmc_dev0_reverse", "zdmc_dev0_inputLimit"],
                                      ["zdmc_dev1_dischargeAllowed", "zdmc_dev1_reverse", "zdmc_dev1_inputLimit"]])
check("Vorzustand je Geraet = nach der Wechselminute (da 0, rv 1)", sh.pre == {0: {"da": 0, "rv": 1}, 1: {"da": 0, "rv": 1}})
sh.calls = []
sh.soc = {0: 60, 1: 60}
run(23 * 60)
check("Ziel: je Geraet ein Stoppaufruf", [list(c) for c in sh.calls] == [
    ["zdmc_dev0_inputLimit", "zdmc_dev0_dischargeAllowed"], ["zdmc_dev1_inputLimit", "zdmc_dev1_dischargeAllowed"]])
check("beendet, reverse zurueck, Entladen gesperrt",
      all(not sh.manual(i) and sh.dev[i]["rv"] == 1 and sh.dev[i]["da"] == 0 for i in (0, 1)))
run(6 * 60, 2)
run(12 * 60)

# 2) Antwort auf den Start geht verloren
sh.soc = {0: 20, 1: 70}
run(22 * 60)
sh.mode = "lose"
run(22 * 60 + 1)
sh.mode = None
check("verlorene Antwort: Geraet laedt trotzdem", sh.manual(0) and not sh.manual(1))
n = len(sh.calls)
run(22 * 60 + 2)
check("kein doppelter Start, als Plan-Start uebernommen", len(sh.calls) == n and z._rt["charge"][0]["st"] == "run")
sh.soc[0] = 61
run(22 * 60 + 3)
check("Ziel greift trotz verlorener Antwort", not sh.manual(0))
run(6 * 60, 3)
run(12 * 60)

# 3) Start nur halb angekommen, Fenster endet, bevor er nachgeholt ist
sh.soc = {0: 20, 1: 70}
sh.dev[0] = {"da": 0, "rv": 1, "il": 0}      # vorher: gesperrt, Netzladen erlaubt
clock["d"] = 4
sh.mode = "half"
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [
    {"from": "05:00", "to": "06:00", "days": [4], "mode": "charge"},
    {"from": "06:00", "to": "09:00", "days": [4], "mode": "zero"}]})
run(5 * 60 + 59)                             # nach dem Speichern sofort: Startversuch, bricht ab
check("Start halb: da 0, rv 0, il 0", sh.dev[0] == {"da": 0, "rv": 0, "il": 0})
sh.mode = None
sh.dev[0]["rv"] = 0
sh.mode = "half"
run(6 * 60)                                  # Fensterende ins Entladefenster
sh.mode = None
run(6 * 60 + 1)
check("Netzladen wieder erlaubt (Vorzustand)", sh.dev[0]["rv"] == 1 and sh.dev[0]["il"] == 0)
run(6 * 60 + 2)
check("Entladefenster: Plan gibt frei", sh.dev[0]["da"] == 1)
check("Ladezustand aufgeraeumt", z._rt["charge"] == {})

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
