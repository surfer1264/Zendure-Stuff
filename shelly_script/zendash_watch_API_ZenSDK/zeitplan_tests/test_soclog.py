"""7.8.0: SoC-Aufzeichnung zum Sonnenuntergang + 10 min (soclog_tick)."""
import sys, json, datetime, os
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_soclog.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


BASE = datetime.datetime(2026, 12, 2, 0, 0)
NOW = [BASE]
z._now = lambda: (NOW[0].isoweekday(), NOW[0].hour * 60 + NOW[0].minute, NOW[0])
LOC = {"lat": 52.5, "lon": 13.4}


def dnum(d):
    return d.year * 10000 + d.month * 100 + d.day


class SM(Shelly):
    def __init__(self, n):
        Shelly.__init__(self, n)
        self.lastFull = {i: 0 for i in range(n)}
        self.online = {i: True for i in range(n)}

    def get(self, endpoint, query, timeout):
        if endpoint == "config_api":
            c = json.loads(Shelly.get(self, endpoint, query, timeout))
            c["kvs"] = True
            for d in c["devices"]:
                d["lastFull"] = self.lastFull[d["id"]]
            return json.dumps(c).encode()
        if endpoint == "status_api":
            return json.dumps({"hubs": [{"id": i, "soc": self.soc[i], "online": self.online[i]}
                                        for i in self.dev]}).encode()
        return Shelly.get(self, endpoint, query, timeout)


def reset(n, loc=LOC):
    sh = SM(n)
    z._get = sh.get
    z._say = lambda m: None
    z._data_dir = sys.argv[2]
    z._location = (lambda: dict(loc)) if loc else (lambda: {"lat": None, "lon": None})
    try:
        os.remove(os.path.join(sys.argv[2], z.CALIB_FILE))
    except OSError:
        pass
    with z._lock:
        z._rt.update({"cfg": None, "cfg_at": 0.0, "status": None, "status_at": 0.0})
        z._cal.update({"run": {}, "tried": {}, "act": {}, "noted": {}, "soc": {}})
        z._cal.pop("soc_day", None)
        z._ms["sun"] = None
    return sh


def run_day(sh, day, minutes=range(0, 24 * 60), before=None):
    for m in minutes:
        NOW[0] = BASE + datetime.timedelta(days=day, minutes=m)
        if before:
            before(sh, m)
        with z._lock:
            z._rt["cfg_at"] = z._rt["status_at"] = 0.0
        z.soclog_tick()


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


D0 = BASE.date()
SUN = z.sunset_minute(D0, LOC["lat"], LOC["lon"])

# 1) Grundfall: genau ein Wert, zum Sonnenuntergang + 10 min
sh = reset(2)
sh.soc[0], sh.soc[1] = 40, 70
sh.lastFull[0] = dnum(D0 - datetime.timedelta(days=3))
seen = {}


def soc_by_minute(sh, m):
    sh.soc[0] = 40 + m // 60                         # SoC aendert sich stuendlich: Zeitpunkt pruefbar


run_day(sh, 0, before=soc_by_minute)
log = z.soclog_data()
check("1 je Geraet ein Wert", len(log.get(0, [])) == 1 and len(log.get(1, [])) == 1, log)
at = SUN + z.SOCLOG_OFFSET_MIN
check("1 SoC von %s (Sonnenuntergang + 10 min)" % hm(at), log[0][0][1] == 40 + at // 60, (log[0], hm(at)))
check("1 Tage seit voll 3 bzw. unbekannt", log[0][0][2] == 3 and log[1][0][2] is None, log)
check("1 kein Merker", log[0][0][3] == "" and log[1][0][3] == "", log)
check("1 in der Datei", json.load(open(os.path.join(sys.argv[2], z.CALIB_FILE)))["soc"]["0"][0][0] == D0.isoformat())

# 2) 35 Tage: nur die letzten 30, ohne Doppel
sh = reset(1)
for day in range(35):
    sh.soc[0] = 10 + day
    run_day(sh, day, minutes=range(SUN - 5, SUN + 60))
rows = z.soclog_data()[0]
dates = [r[0] for r in rows]
check("2 genau 30 Werte", len(rows) == 30, len(rows))
check("2 juengster heute, aeltester vor 29 Tagen",
      dates[-1] == (D0 + datetime.timedelta(days=34)).isoformat() and
      dates[0] == (D0 + datetime.timedelta(days=5)).isoformat(), (dates[0], dates[-1]))
check("2 Werte passen zum Tag", rows[0][1] == 15 and rows[-1][1] == 44, (rows[0], rows[-1]))

# 3) ohne Standort: 18:10, Merker e
sh = reset(1, loc=None)
sh.soc[0] = 55
calls = []
run_day(sh, 0, before=lambda s, m: s.soc.__setitem__(0, 55 if m <= 18 * 60 + 10 else 99))
rows = z.soclog_data()[0]
check("3 ohne Standort: Wert von 18:10, Merker e", rows == [[D0.isoformat(), 55, None, "e"]], rows)

# 4) Proxy erst spaeter da (> 30 min nach der Zeit): heute kein Wert
sh = reset(1)
run_day(sh, 0, minutes=range(at + z.SOCLOG_LATE_MIN + 1, 24 * 60))
check("4 verpasst: kein Wert", not z.soclog_data().get(0), z.soclog_data())
# ... aber innerhalb der 30 min: nachgeholt
sh = reset(1)
run_day(sh, 0, minutes=range(at + 20, 24 * 60))
check("4 20 min spaeter: nachgeholt", len(z.soclog_data().get(0, [])) == 1)

# 5) Geraet offline: Luecke, das andere wird erfasst
sh = reset(2)
sh.online[1] = False
run_day(sh, 0)
log = z.soclog_data()
check("5 offline: kein Wert, anderes Geraet erfasst", len(log.get(0, [])) == 1 and not log.get(1), log)

# 6) manuelles Laden bzw. Kalibrierung: Merker k
sh = reset(2)
sh.dev[0].update({"il": 300, "rv": 0, "da": 0})
with z._lock:
    z._cal["run"][1] = {"since": 0, "phase": "run", "pre": {}}
run_day(sh, 0)
log = z.soclog_data()
check("6 manuelles Laden: Merker k", log[0][0][3] == "k", log)
check("6 Kalibrierung: Merker k", log[1][0][3] == "k", log)

# 7) Neustart: Werte aus der Datei, am selben Tag kein zweiter
sh = reset(1)
sh.soc[0] = 33
run_day(sh, 0, minutes=range(0, at + 1))
with z._lock:
    z._cal.update({"run": {}, "tried": {}, "act": {}, "noted": {}, "soc": {}})
    z._cal.pop("soc_day", None)
z._cal_load()
sh.soc[0] = 66
run_day(sh, 0, minutes=range(at + 1, at + 20))
rows = z.soclog_data().get(0)
check("7 nach Neustart geladen, kein zweiter Wert", rows == [[D0.isoformat(), 33, None, ""]], rows)

# 8) vor Mittag keine Standortabfrage
sh = reset(1)
asked = []
z._location = lambda: asked.append(1) or dict(LOC)
run_day(sh, 0, minutes=range(0, 12 * 60))
check("8 vormittags keine Standortabfrage", not asked, len(asked))

z._location = None
print("FEHLER:", fails)
sys.exit(1 if fails else 0)
