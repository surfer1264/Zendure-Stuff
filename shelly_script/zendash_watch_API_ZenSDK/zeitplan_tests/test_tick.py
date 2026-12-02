import sys, json, time
from urllib.parse import parse_qs
sys.path.insert(0, sys.argv[1])
import zeitplan as z

fails = 0
def check(name, cond):
    global fails
    print(("OK   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1

# Mock-Shelly: KVS-Zustand + preManual wie zendash_watch
class Shelly:
    def __init__(self):
        self.dev = {0: {"da": 1, "rv": 1, "il": 0}}
        self.soc = 20
        self.socLimit = 0
        self.pre = {}
        self.calls = []
    def manual(self, i):
        d = self.dev[i]
        return not d["da"] and not d["rv"] and d["il"] > 0
    def get(self, endpoint, query, timeout):
        if endpoint == "config_api":
            return json.dumps({"watchdog": {"enabled": True, "minVoltReset": 3.1}, "dischargeFixed": 0,
                               "dischargeStartupPower": 40,
                               "devices": [{"id": i, "label": "SF", "watch": True, "maxInputPower": 800, "maxOutput": 800,
                                            "dischargeAllowed": bool(d["da"]), "reverse": bool(d["rv"]),
                                            "inputLimit": d["il"]} for i, d in self.dev.items()]}).encode()
        if endpoint == "status_api":
            return json.dumps({"hubs": [{"id": 0, "soc": self.soc, "socLimit": self.socLimit, "online": True,
                                         "minVol": 330}]}).encode()
        if endpoint == "kvs_set_api":
            data = json.loads(parse_qs(query)["data"][0])
            self.calls.append(data)
            keys = list(data)
            # fillManualStopDefaults
            for k in list(keys):
                if k.endswith("_inputLimit") and int(data[k]) == 0:
                    i = int(k[8:k.index("_", 8)])
                    if self.manual(i):
                        r = self.pre.get(i) or {"da": 1, "rv": 1}
                        if "zdmc_dev%d_dischargeAllowed" % i not in data:
                            data["zdmc_dev%d_dischargeAllowed" % i] = r["da"]
                        if "zdmc_dev%d_reverse" % i not in data:
                            data["zdmc_dev%d_reverse" % i] = r["rv"]
            new = json.loads(json.dumps(self.dev))
            new = {int(k): v for k, v in new.items()}
            for k, v in data.items():
                if not k.startswith("zdmc_dev"):
                    continue
                i = int(k[8:k.index("_", 8)])
                f = k[k.index("_", 8) + 1:]
                new[i][{"dischargeAllowed": "da", "reverse": "rv", "inputLimit": "il"}[f]] = int(v)
            for i in new:
                was = self.manual(i)
                nd = new[i]
                will = not nd["da"] and not nd["rv"] and nd["il"] > 0
                if will and not was:
                    self.pre[i] = {"da": self.dev[i]["da"], "rv": self.dev[i]["rv"]}
                if was and not will:
                    self.pre.pop(i, None)
            self.dev = new
            return b'{"success":true}'
        raise RuntimeError(endpoint)

sh = Shelly()
z._get = sh.get
z._say = lambda m: print("   log:", m)
z._data_dir = sys.argv[2]
clock = {"d": 1, "m": 0}
import datetime as _dt; z._now = lambda: (clock["d"], clock["m"], _dt.datetime(2026, 11, 29, clock["m"] // 60, clock["m"] % 60))

def run(minute):
    clock["m"] = minute
    with z._lock:
        z._rt["cfg_at"] = 0.0
        z._rt["status_at"] = 0.0
        z._rt["last_check"] = 0.0
    z.tick()

# Plan: 17:00-22:00 Entladen, 22:00-06:00 Laden bis 60 %, danach gesperrt
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [
    {"from": "17:00", "to": "22:00", "days": [1, 2, 3, 4, 5, 6, 7], "mode": "zero"},
    {"from": "22:00", "to": "06:00", "days": [1, 2, 3, 4, 5, 6, 7], "mode": "charge", "soc": 60}]})
check("Plan gespeichert", ok)
z._rt["apply_now"] = False
run(20 * 60)          # erster Lauf (Neustart) im Entladefenster
run(20 * 60 + 1)
check("Entladefenster: frei", sh.dev[0]["da"] == 1)

n0 = len(sh.calls)
run(22 * 60)          # Wechsel Entladen -> Laden: erste Minute gesperrt
check("Wechselminute: Entladen gesperrt, noch kein Laden", sh.dev[0]["da"] == 0 and not sh.manual(0))
check("Wechselminute: nur ein Aufruf (Sperre)", len(sh.calls) == n0 + 1 and "zdmc_dev0_inputLimit" not in sh.calls[-1])
check("state in der Wechselminute: gesperrt bis 22:01", z.state()["mode"] == "locked" and z.state()["next"]["time"] == "22:01")
run(22 * 60 + 1)      # Beginn Ladefenster
check("Laden gestartet", sh.manual(0) and sh.dev[0]["il"] == 800)
check("Vorzustand gemerkt da=0 (Wechselminute) rv=1", sh.pre.get(0) == {"da": 0, "rv": 1})
st = z.state()
check("state: charge", st["mode"] == "charge" and st["soc"] == 60 and st["devices"][0]["state"] == "charge")

sh.soc = 45
run(22 * 60 + 30)
check("laedt weiter", sh.manual(0))
sh.soc = 60
n = len(sh.calls)
run(23 * 60)
check("Ziel erreicht: beendet", not sh.manual(0) and sh.dev[0]["il"] == 0)
check("reverse aus Vorzustand, Entladen gesperrt", sh.dev[0]["rv"] == 1 and sh.dev[0]["da"] == 0)
run(23 * 60 + 1)
check("bestaetigt: done, kein Neustart", z._rt["charge"][0]["st"] == "done" and len(sh.calls) == n + 1)
sh.soc = 50
run(23 * 60 + 30)
check("unter Ziel gefallen: trotzdem kein Neustart", not sh.manual(0))
check("state nach Ende: gesperrt", z.state()["devices"][0]["state"] == "locked")

# Naechster Tag 22:00: wieder laden, diesmal bis Fensterende
clock["d"] = 2
run(6 * 60)
run(12 * 60)
sh.soc = 30
run(22 * 60)
run(22 * 60 + 1)
check("Tag 2: gestartet", sh.manual(0))
run(23 * 60)
run(5 * 60 + 59) if False else None
clock["d"] = 3
sh.soc = 55
run(5 * 60 + 59)
check("bis kurz vor Ende laedt", sh.manual(0))
run(6 * 60)
check("Fensterende: beendet, Entladen gesperrt (Sperre folgt)", not sh.manual(0) and sh.dev[0]["da"] == 0 and sh.dev[0]["rv"] == 1)
run(6 * 60 + 1)
check("rc leer", z._rt["charge"] == {})

# Abbruch von Hand
clock["d"] = 3
sh.soc = 20
run(22 * 60)
run(22 * 60 + 1)
check("Tag 3: gestartet", sh.manual(0))
sh.get("kvs_set_api", "data=" + json.dumps({"zdmc_dev0_inputLimit": 0}), 5)   # Dashboard "beenden"
run(22 * 60 + 2)
run(22 * 60 + 3)
check("von Hand beendet: kein Neustart, Entladen gesperrt", not sh.manual(0) and sh.dev[0]["da"] == 0)

# Ladefenster direkt vor Entladefenster -> Ende ins Entladefenster
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [
    {"from": "02:00", "to": "05:00", "days": [4], "mode": "charge"},
    {"from": "05:00", "to": "09:00", "days": [4], "mode": "fixed", "power": 300}]})
check("Plan 2 gespeichert", ok)
clock["d"] = 4
sh.dev[0]["da"] = 0
run(1 * 60)
sh.soc = 30
run(2 * 60)
check("Plan 2: Laden", sh.manual(0) and sh.pre[0]["da"] == 0)
run(5 * 60)
check("Wechselminute Laden -> Entladen: beendet und gesperrt", not sh.manual(0) and sh.dev[0]["da"] == 0)
run(5 * 60 + 1)
check("eine Minute spaeter: freigegeben", sh.dev[0]["da"] == 1)

# Plan ausschalten waehrend Laden
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [
    {"from": "10:00", "to": "12:00", "days": [4], "mode": "charge"}]})
z._rt["apply_now"] = False
run(10 * 60)
run(10 * 60 + 1)
check("Plan 3: Laden", sh.manual(0))
ok, err = z.handle_post({"enabled": False, "excluded": [], "windows": [
    {"from": "10:00", "to": "12:00", "days": [4], "mode": "charge"}]})
run(10 * 60 + 2)
check("Plan aus: Laden beendet, Vorzustand", not sh.manual(0) and sh.dev[0]["rv"] == 1)
run(10 * 60 + 3)
check("Plan aus: rc leer", z._rt["charge"] == {})

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
