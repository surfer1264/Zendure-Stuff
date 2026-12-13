"""6.7.0: Auto-Kalibrierung - Simulation Minute fuer Minute (calib_tick + tick)."""
import sys, json, datetime, os, time as _time
from urllib.parse import urlencode, parse_qs
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_calib.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


ALL = [1, 2, 3, 4, 5, 6, 7]
BASE = datetime.datetime(2026, 12, 2, 0, 0)


class Clock:
    def __init__(self):
        self.m = 0                                   # Minuten seit BASE

    def dt(self):
        return BASE + datetime.timedelta(minutes=self.m)


CLK = Clock()


class FakeTime:
    """time-Ersatz fuer zeitplan: Wanduhr aus der Simulation."""
    monotonic = staticmethod(_time.monotonic)
    sleep = staticmethod(lambda s: None)

    @staticmethod
    def time():
        return _time.mktime(CLK.dt().timetuple())

    @staticmethod
    def localtime(t=None):
        return _time.localtime(FakeTime.time() if t is None else t)

    @staticmethod
    def strftime(f, t=None):
        return _time.strftime(f, t if t is not None else FakeTime.localtime())


z.time = FakeTime
z._now = lambda: (CLK.dt().isoweekday(), CLK.dt().hour * 60 + CLK.dt().minute, CLK.dt())


def dnum(d):
    return d.year * 10000 + d.month * 100 + d.day


class CM(Shelly):
    def __init__(self, n):
        Shelly.__init__(self, n)
        self.fixed = 0
        self.lastFull = {i: 0 for i in range(n)}
        self.socSet = {i: 100 for i in range(n)}
        self.log = []                                # (minute, quelle, data)
        self.src = "?"

    def get(self, endpoint, query, timeout):
        if endpoint == "config_api":
            c = json.loads(Shelly.get(self, endpoint, query, timeout))
            c["dischargeFixed"] = self.fixed
            c["kvs"] = True
            for d in c["devices"]:
                d["lastFull"] = self.lastFull[d["id"]]
            return json.dumps(c).encode()
        if endpoint == "status_api":
            return json.dumps({"hubs": [{"id": i, "soc": int(self.soc[i]), "socLimit": 1 if self.soc[i] >= 100 else 0,
                                         "online": True, "minVol": 330, "socSet": self.socSet[i]}
                                        for i in self.dev]}).encode()
        data = json.loads(parse_qs(query)["data"][0])
        self.log.append((CLK.m, self.src, dict(data)))
        if "zdmc_dischargeFixed" in data:
            self.fixed = int(data.pop("zdmc_dischargeFixed"))
            if not data:
                return b'{"success":true}'
            query = urlencode({"data": json.dumps(data)})
        return Shelly.get(self, endpoint, query, timeout)


def reset(n, plan, rate=1.0):
    sh = CM(n)
    sh.rate = rate
    z._get = sh.get
    log = []
    z._say = lambda m: log.append("%02d:%02d %s" % (CLK.dt().hour, CLK.dt().minute, m))
    z._data_dir = sys.argv[2]
    try:
        os.remove(os.path.join(sys.argv[2], z.CALIB_FILE))
    except OSError:
        pass
    z.STEP_PAUSE_S = 0
    with z._lock:
        z._rt.update({"prev_key": None, "charge": {}, "devices": {}, "fixed": {"owned": True, "want": None},
                      "cfg": None, "cfg_at": 0.0, "status": None, "status_at": 0.0, "apply_now": False,
                      "write_error": None, "kvs_bad": None, "error": None, "hand_at": {}, "last_write_at": 0.0,
                      "calib_back": set()})
        z._cal.update({"run": {}, "tried": {}, "act": {}, "noted": {}})
    ok, err = z.handle_post(plan)
    assert ok, err
    return sh, log


def step(sh, actions=None):
    """Eine Minute: Geraete laden, calib_tick, tick. Gibt Aufrufe je Quelle."""
    if actions:
        actions(sh)
    for i in sh.dev:
        if sh.manual(i):
            sh.soc[i] = min(100, sh.soc[i] + sh.rate)
            if sh.soc[i] >= 100:                     # zendash Auto-Stop + lastFull
                sh.dev[i].update({"il": 0, "rv": 1, "da": sh.pre.get(i, {"da": 1})["da"]})
                sh.lastFull[i] = dnum(CLK.dt().date())
    with z._lock:
        z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
    sh.src = "calib"
    z.calib_tick()
    during = set(z._cal["run"])                  # waehrend tick() kalibrierend
    sh.src = "plan"
    z.tick()
    return during


def dash_stop(i):
    def act(sh):
        q = urlencode({"data": json.dumps({"zdmc_dev%d_inputLimit" % i: 0})})
        sh.src = "dash"
        sh.get("kvs_set_api", q, 5)
        z.feed_kvs(q, b'{"success":true}')
    return act


def cplan(enabled=False, windows=(), outside="locked", start="01:00", serial=False, devs=((0, True, 14),), sun=None):
    cb = {"enabled": True, "start": start, "serial": serial}
    if sun is not None:
        cb["sun"] = sun
    return {"enabled": enabled, "outside": outside, "excluded": [], "windows": list(windows),
            "calib": dict(cb, **{
                      "devices": [{"id": i, "on": o, "days": d} for i, o, d in devs]})}


def hm(m):
    return "%02d:%02d" % (m // 60 % 24, m % 60)


def lines(log, *w):
    return [l for l in log if any(x in l for x in w)]


TODAY = BASE.date()

# ---------------------------------------------------------------- 1) Grundfall
CLK.m = 0
sh, log = reset(1, cplan())
sh.soc[0] = 40
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=14))
started = ended = None
for m in range(0, 4 * 60):
    CLK.m = m
    step(sh)
    if started is None and sh.manual(0):
        started = m
    if started is not None and ended is None and not sh.manual(0):
        ended = m
print("\n".join("    " + l for l in lines(log, "Kalibrierung")))
check("1 Start 01:00 (Plan aus)", started == 60, hm(started or 0))
check("1 Start mit Max 800 W, dischargeAllowed 0, reverse 0",
      sh.log and sh.log[0][2] == {"zdmc_dev0_dischargeAllowed": 0, "zdmc_dev0_reverse": 0, "zdmc_dev0_inputLimit": 800}, sh.log[:1])
check("1 Ende bei 100 %", ended is not None and sh.soc[0] >= 100, (ended, sh.soc))
check("1 Log 'fertig ... zurueck im Plan'", len(lines(log, "Kalibrierung fertig")) == 1)
check("1 Zustand leer, Datei ohne run", not z._cal["run"] and
      json.load(open(os.path.join(sys.argv[2], z.CALIB_FILE)))["run"] == {})
check("1 kein zweiter Start am selben Tag", len([c for c in sh.log if c[1] == "calib"]) == 1)
st = z.state()["calib"]["devices"][0]
check("1 naechste Faelligkeit = heute + 14", st["due"] == (TODAY + datetime.timedelta(days=14)).isoformat(), st)

# ---------------------------------------------------------------- 2) nicht faellig
CLK.m = 0
sh, log = reset(1, cplan())
sh.soc[0] = 40
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=13))
for m in range(0, 3 * 60):
    CLK.m = m
    step(sh)
check("2 13 Tage: kein Start", not sh.log and not lines(log, "faellig"))

# ---------------------------------------------------------------- 3) Vorrang vor Zeitplan
W = [{"from": "00:30", "to": "03:00", "days": ALL, "mode": "charge", "chargePower": 200, "soc": 50},
     {"from": "03:00", "to": "04:00", "days": ALL, "mode": "fixed", "power": 300}]
CLK.m = 0
sh, log = reset(2, cplan(enabled=True, windows=W, outside="zero"), rate=0.5)
sh.soc[0], sh.soc[1] = 30, 30
fix_0330 = None
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=20))
sh.lastFull[1] = dnum(TODAY - datetime.timedelta(days=2))
verstoss, calib_calls = [], []
for m in range(0, 5 * 60):
    CLK.m = m
    n0 = len(sh.log)
    rb = step(sh)
    for (mm, src, data) in sh.log[n0:]:
        dev0 = [k for k in data if k.startswith("zdmc_dev0_")]
        if src == "plan" and dev0 and 0 in rb:
            verstoss.append((hm(mm), data))
        if src == "calib":
            calib_calls.append((hm(mm), data))
    if m == 210:
        fix_0330 = (sh.fixed, dict(sh.dev[0]))
print("\n".join("    " + l for l in lines(log, "Kalibrierung", "SF0", "Wechsel")))
check("3 Uebergabe um 01:00: nur inputLimit 800", calib_calls[:1] == [("01:00", {"zdmc_dev0_inputLimit": 800})], calib_calls[:2])
check("3 Plan schreibt nie fuer SF0 waehrend der Kalibrierung", not verstoss, verstoss[:3])
check("3 Ladefenster stoppt SF0 nicht bei 50 %", sh.lastFull[0] == dnum(TODAY), sh.lastFull)
check("3 SF1 laedt weiter nach Plan und endet bei 50 %", 50 <= sh.soc[1] <= 51, sh.soc)
check("3 Log Uebergabe", len(lines(log, "Ladefenster uebergeben")) == 1)
check("3 nach Fertig: SF0 im Plan (03:30 Fix 300 W, Entladen frei)",
      fix_0330 and fix_0330[0] == 300 and fix_0330[1]["da"] == 1 and fix_0330[1]["il"] == 0, fix_0330)
check("3 kein Neustart des Ladefensters fuer SF0", not [c for c in sh.log if c[1] == "plan" and c[0] > 60 and c[2].get("zdmc_dev0_inputLimit")])

# ---------------------------------------------------------------- 4) Abbruch im Dashboard, Neuversuch morgen
CLK.m = 0
sh, log = reset(1, cplan(), rate=0.2)
sh.soc[0] = 40
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=15))
for m in range(0, 24 * 60 + 90):
    CLK.m = m
    step(sh, dash_stop(0) if m == 90 else None)
print("\n".join("    " + l for l in lines(log, "Kalibrierung")))
check("4 sofort 'im Dashboard abgebrochen'", len(lines(log, "im Dashboard abgebrochen")) == 1)
check("4 kein Neustart am selben Tag", not [c for c in sh.log if c[1] == "calib" and 90 < c[0] < 24 * 60])
check("4 neuer Versuch am naechsten Tag 01:00", [c[0] for c in sh.log if c[1] == "calib"][-1:] == [24 * 60 + 60],
      [c[0] for c in sh.log if c[1] == "calib"])

# ---------------------------------------------------------------- 5) Proxy-Neustart
for lud in (True, False):
    CLK.m = 0
    sh, log = reset(1, cplan(), rate=0.5)
    sh.soc[0] = 40
    sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=14))
    for m in range(0, 24 * 60):
        CLK.m = m
        if m == 100:
            # Neustart: Speicher leer, Datei bleibt
            if not lud:
                sh.dev[0].update({"il": 0, "rv": 1, "da": 1})     # Laden ging waehrend der Pause aus
            with z._lock:
                z._rt.update({"prev_key": None, "charge": {}, "devices": {}, "cfg": None, "status": None,
                              "hand_at": {}, "calib_back": set()})
                z._cal.update({"run": {}, "tried": {}, "act": {}, "noted": {}})
            z._cal_load()
            check("5%s Datei: Kalibrierung gemerkt" % ("a" if lud else "b"), 0 in z._cal["run"])
        step(sh)
    print("\n".join("    " + l for l in lines(log, "Kalibrierung")))
    check("5%s fortgesetzt bzw. neu gestartet" % ("a" if lud else "b"),
          len(lines(log, "nach Neustart fortgesetzt" if lud else "nach Neustart neu gestartet")) == 1)
    check("5%s am Ende voll und fertig" % ("a" if lud else "b"),
          sh.lastFull[0] == dnum(TODAY) and len(lines(log, "Kalibrierung fertig")) == 1)

# ---------------------------------------------------------------- 6) gleichzeitig / nacheinander
for serial in (False, True):
    CLK.m = 0
    sh, log = reset(2, cplan(serial=serial, devs=((0, True, 7), (1, True, 7))))
    for i in (0, 1):
        sh.soc[i] = 50
        sh.lastFull[i] = dnum(TODAY - datetime.timedelta(days=9))
    st = {}
    for m in range(0, 5 * 60):
        CLK.m = m
        step(sh)
        for i in (0, 1):
            if sh.manual(i):
                st.setdefault(i, m)
    if serial:
        check("6 nacheinander: SF1 erst nach SF0", st.get(0) == 60 and st.get(1, 0) > 60 + 45, st)
    else:
        check("6 gleichzeitig: beide 01:00", st.get(0) == 60 and st.get(1) == 60, st)

# ---------------------------------------------------------------- 7) socSet < 100, 8) Timeout, 9) fremdes manuelles Laden, 10) ausgeschaltet
CLK.m = 0
sh, log = reset(1, cplan())
sh.soc[0] = 40
sh.socSet[0] = 90
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=30))
for m in range(0, 3 * 60):
    CLK.m = m
    step(sh)
check("7 socSet 90: kein Start, einmal gemeldet", not sh.log and len(lines(log, "socSet) 90 %")) == 1, lines(log, "Kalib"))

CLK.m = 0
sh, log = reset(1, cplan(), rate=0.01)
sh.soc[0] = 40
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=14))
for m in range(0, 14 * 60):
    CLK.m = m
    step(sh)
check("8 nach 12 h abgebrochen, Laden beendet", len(lines(log, "nach 12 h abgebrochen")) == 1 and not sh.manual(0),
      lines(log, "Kalib"))

CLK.m = 0
sh, log = reset(1, cplan(), rate=0.2)
sh.soc[0] = 40
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=14))
sh.dev[0].update({"il": 300, "rv": 0, "da": 0})      # Nutzer laedt schon von Hand
st = None
for m in range(0, 4 * 60):
    CLK.m = m
    step(sh, dash_stop(0) if m == 70 else None)
    if st is None and [c for c in sh.log if c[1] == "calib"]:
        st = m
check("9 fremdes manuelles Laden: wartet, einmal gemeldet", len(lines(log, "wartet, manuelles Laden")) == 1)
check("9 startet in der Minute, in der das manuelle Laden endet", st == 70, st)

CLK.m = 0
sh, log = reset(1, cplan(), rate=0.2)
sh.soc[0] = 40
sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=14))
for m in range(0, 3 * 60):
    CLK.m = m
    if m == 80:
        p = cplan(devs=((0, False, 14),))
        z.handle_post(p)
    step(sh)
check("10 ausgeschaltet: Laden beendet, zurueck", len(lines(log, "Kalibrierung ausgeschaltet")) == 1 and not sh.manual(0)
      and not z._cal["run"], lines(log, "Kalib"))

# ---------------------------------------------------------------- 11) nie voll erfasst: ab Einschalten zaehlen
CLK.m = 0
sh, log = reset(1, cplan(devs=((0, True, 5),)))
sh.soc[0] = 40
for m in range(0, 5 * 24 * 60 + 120, 1):
    CLK.m = m
    if m % 60 == 0 or 5 * 24 * 60 <= m:
        step(sh)
cal = [c[0] for c in sh.log if c[1] == "calib"]
check("11 ohne lastFull: Start am 5. Tag nach dem Einschalten, 01:00", cal[:1] == [5 * 24 * 60 + 60], cal[:2])

# ---------------------------------------------------------------- 13) Start zum Sonnenuntergang (ab 7.7.0)
LOC = {"lat": 52.5, "lon": 13.4}
SUN = z.sunset_minute(TODAY, LOC["lat"], LOC["lon"])
for loc in (LOC, None):
    CLK.m = 0
    z._location = (lambda l=loc: dict(l) if l else {"lat": None, "lon": None})
    z._ms["sun"] = None
    z._cal_sun_note.clear()
    sh, log = reset(1, cplan(sun=True, start="03:00"), rate=0.5)
    sh.soc[0] = 40
    sh.lastFull[0] = dnum(TODAY - datetime.timedelta(days=14))
    started = None
    for m in range(0, SUN + 30):
        CLK.m = m
        step(sh)
        if started is None and sh.manual(0):
            started = m
    cs = z.state()["calib"]
    if loc:
        check("13a mit Standort: Start zum Sonnenuntergang %s, nicht 03:00" % hm(SUN), started == SUN, hm(started or 0))
        check("13a Status startAt = Sonnenuntergang", cs["sun"] is True and cs["startBySun"] is True and
              cs["startAt"] == hm(SUN), cs)
        check("13a kein Log 'kein Standort'", not lines(log, "kein Standort"))
    else:
        check("13b ohne Standort: Start zur Ersatzzeit 03:00", started == 180, hm(started or 0))
        check("13b einmal gemeldet", len(lines(log, "Kalibrierung: kein Standort")) == 1, lines(log, "Standort"))
        check("13b Status startAt = 03:00, nicht aus Sonne", cs["startBySun"] is False and cs["startAt"] == "03:00", cs)
z._location = None
z._ms["sun"] = None

# ---------------------------------------------------------------- 12) Validierung
p, e = z.validate(cplan(sun="ja"))
check("12 sun kein bool abgelehnt", p is None and "sun" in e, e)
p, e = z.validate(cplan())
check("12 calib ohne sun: sun False", p is not None and p["calib"]["sun"] is False)
p, e = z.validate(cplan(sun=True))
check("12 sun True gespeichert", p is not None and p["calib"]["sun"] is True)
p, e = z.validate(cplan(devs=((0, True, 4),)))
check("12 Abstand 4 abgelehnt", p is None and "5 bis 29" in e)
p, e = z.validate(cplan(devs=((0, True, 30),)))
check("12 Abstand 30 abgelehnt", p is None)
p, e = z.validate({"enabled": False, "windows": []})
check("12 alter Plan ohne calib gueltig", p is not None and p["calib"]["enabled"] is False)

print("FEHLER:", fails)
sys.exit(1 if fails else 0)
