"""7.4.0: Kaelte-Weckruf - Simulation Minute fuer Minute (calib_tick, cold_tick, tick)."""
import sys, json, datetime, os, time as _time
from urllib.parse import urlencode, parse_qs
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_cold.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


ALL = [1, 2, 3, 4, 5, 6, 7]
BASE = datetime.datetime(2026, 12, 10, 0, 0)          # Sonne bei 52,5/13,4: 08:05 bis 15:52
FROM, TO = 9 * 60 + 5, 15 * 60 + 52
M = 0                                                 # Minuten seit BASE


def dt():
    return BASE + datetime.timedelta(minutes=M)


class FakeTime:
    monotonic = staticmethod(_time.monotonic)
    sleep = staticmethod(lambda s: None)
    time = staticmethod(lambda: _time.mktime(dt().timetuple()))
    localtime = staticmethod(lambda t=None: _time.localtime(FakeTime.time() if t is None else t))
    strftime = staticmethod(lambda f, t=None: _time.strftime(f, t if t is not None else FakeTime.localtime()))


z.time = FakeTime
z._now = lambda: (dt().isoweekday(), dt().hour * 60 + dt().minute, dt())
z._location = lambda: {"lat": 52.5, "lon": 13.4}


class CM(Shelly):
    """Mock mit Kaelteschutz: err/heat/temp je Geraet, daBy und Neustart von zendash."""
    def __init__(self, n):
        Shelly.__init__(self, n)
        self.err = {i: 0 for i in range(n)}
        self.heat = {i: 0 for i in range(n)}
        self.temp = {i: 3 for i in range(n)}
        self.full = set()
        self.off = set()
        self.daby = {}
        self.lastFull = {i: 0 for i in range(n)}
        self.old = False
        self.log = []                                 # (Minute, Quelle, Felder)
        self.src = "?"

    def get(self, endpoint, query, timeout):
        if endpoint == "config_api":
            c = json.loads(Shelly.get(self, endpoint, query, timeout))
            for d in c["devices"]:
                d["daBy"] = None if d["dischargeAllowed"] else self.daby.get(d["id"])
                d["lastFull"] = self.lastFull[d["id"]]
            return json.dumps(c).encode()
        if endpoint == "status_api":
            hubs = []
            for i in self.dev:
                h = {"id": i, "soc": self.soc[i], "socLimit": 1 if i in self.full else 0, "online": i not in self.off,
                     "minVol": 330, "socSet": 100, "packTempLow": self.temp[i], "heatState": self.heat[i]}
                if not self.old:
                    h["isError"] = self.err[i]
                hubs.append(h)
            return json.dumps({"hubs": hubs}).encode()
        data = json.loads(parse_qs(query)["data"][0])
        self.log.append((M, self.src, dict(data)))
        data.pop("zdmc_dischargeFixed", None)
        if not data:
            return b'{"success":true}'
        return Shelly.get(self, endpoint, urlencode({"data": json.dumps(data)}), timeout)


def clean():
    with z._lock:
        z._rt.update({"prev_key": None, "charge": {}, "devices": {}, "fixed": {"owned": True, "want": None},
                      "cfg": None, "cfg_at": 0.0, "status": None, "status_at": 0.0, "apply_now": False,
                      "write_error": None, "kvs_bad": None, "error": None, "hand_at": {}, "last_write_at": 0.0,
                      "calib_back": set()})
        z._cal.update({"run": {}, "tried": {}, "act": {}, "noted": {}})
        z._cold.update({"run": {}, "days": {}, "seen": {}, "why": {}, "noted": {}, "sun": None, "last": -1e9, "err": False})


def reset(n, plan):
    global M
    M = 0
    sh = CM(n)
    z._get = sh.get
    log = []
    z._say = lambda m: log.append("%s %s" % (hm(M), m))
    z._data_dir = sys.argv[2]
    for f in (z.CALIB_FILE, z.COLD_FILE):
        try:
            os.remove(os.path.join(sys.argv[2], f))
        except OSError:
            pass
    z.STEP_PAUSE_S = 0
    clean()
    ok, err = z.handle_post(plan)
    assert ok, err
    return sh, log


def cplan(on=True, devs=(0,), power=50, hours=4, windows=(), enabled=False, calib=None, sun=None):
    p = {"enabled": enabled, "outside": "locked", "excluded": [], "windows": list(windows),
         "coldKick": {"enabled": on, "inputLimit": power, "maxHours": hours, "devices": list(devs)}}
    if calib:
        p["calib"] = calib
    if sun is not None:
        p["coldKick"]["sunOffset"] = sun
    return p


def step(sh):
    with z._lock:
        z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
        z._cold["last"] = -1e9
    sh.src = "calib"
    z.calib_tick()
    sh.src = "cold"
    z.cold_tick()
    sh.src = "plan"
    z.tick()


def run(sh, end, act=None, start=0):
    """Minutenweise bis end; act(m, sh) vor jedem Takt."""
    global M
    for m in range(start, end):
        M = m
        if act:
            act(m, sh)
        step(sh)


def dash_stop(sh, i=0):
    q = urlencode({"data": json.dumps({"zdmc_dev%d_inputLimit" % i: 0})})
    sh.src = "dash"
    sh.get("kvs_set_api", q, 5)
    z.feed_kvs(q, b'{"success":true}')


def hm(m):
    return "%02d:%02d" % (m // 60 % 24, m % 60)


def starts(sh, src="cold"):
    return [c[0] for c in sh.log if c[1] == src and c[2].get("zdmc_dev0_inputLimit", 0) > 0]


def stops(sh):
    return [c[0] for c in sh.log if c[1] == "cold" and c[2].get("zdmc_dev0_inputLimit") == 0]


def lines(log, what):
    return [l for l in log if what in l]


def frost(m, sh):
    """Kaelteschutz ab 02:00, Heizung pendelt ab 09:15, warm um 10:40."""
    sh.err[0] = 1 if 120 <= m < 640 else 0
    sh.heat[0] = (1 if (m // 2) % 3 else 0) if 555 <= m < 640 else 0
    sh.temp[0] = 0 if m < 555 else 9


# ---------------------------------------------------------------- 1) Normalfall
sh, log = reset(2, cplan())
run(sh, 24 * 60, frost)
check("1 Start 60 min nach Sonnenaufgang, einmal", starts(sh) == [FROM], [hm(x) for x in starts(sh)])
check("1 Startaufruf wie manuelles Laden mit 50 W", sh.log[0][2] ==
      {"zdmc_dev0_dischargeAllowed": 0, "zdmc_dev0_reverse": 0, "zdmc_dev0_inputLimit": 50}, sh.log[:1])
check("1 Ende 2 min nach Fehler und Heizung aus", stops(sh) == [642], [hm(x) for x in stops(sh)])
check("1 Schalter wiederhergestellt", sh.dev[0] == {"da": 1, "rv": 1, "il": 0}, sh.dev[0])
check("1 nicht gewaehltes Geraet unberuehrt", not any("dev1" in k for c in sh.log for k in c[2]))
check("1 Protokoll: Kaelteschutz, Ende", len(lines(log, "Kaeltewarnung")) == 1
      and len(lines(log, "beendet nach 97 min: Kaelteschutz vorbei")) == 1
      and len(lines(log, ": Kaelteschutz vorbei (")) == 1, lines(log, "Weckruf"))

# ---------------------------------------------------------------- 2) Standard aus, kein Geraet gewaehlt
for name, p in (("ohne Abschnitt", {"enabled": False, "windows": []}), ("aus", cplan(on=False)), ("kein Geraet", cplan(devs=()))):
    sh, log = reset(1, p)
    run(sh, 12 * 60, frost)
    check("2 %s: nichts geschrieben" % name, not sh.log, sh.log)

# ---------------------------------------------------------------- 3) Bedingung
for name, f in (("10 Grad", lambda s: s.temp.update({0: 10})), ("Temperatur unbekannt", lambda s: s.temp.update({0: None})),
                ("kein Fehler", lambda s: s.err.update({0: 0})), ("zendash vor 4.8.0", lambda s: setattr(s, "old", True)),
                ("offline", lambda s: s.off.add(0))):
    sh, log = reset(1, cplan())
    sh.err[0] = 1
    f(sh)
    run(sh, FROM + 30)
    check("3 %s: kein Start" % name, not sh.log, sh.log)
sh, log = reset(1, cplan())
sh.err[0], sh.temp[0] = 1, 9
run(sh, FROM + 5)
check("3 9 Grad und Fehler: Start", starts(sh) == [FROM])

# ---------------------------------------------------------------- 4) Sicherheitsgrenze, Pause, hoechstens zwei am Tag
sh, log = reset(1, cplan())
sh.err[0] = 1
run(sh, 24 * 60 + FROM + 5)
check("4 zwei Weckrufe, am naechsten Tag wieder", starts(sh) == [FROM, FROM + 271, 24 * 60 + FROM + 1],
      [hm(x) for x in starts(sh)])
check("4 Ende nach 4 h, auch nach Sonnenuntergang", stops(sh) == [FROM + 241, FROM + 271 + 241], [hm(x) for x in stops(sh)])
check("4 Protokoll Sicherheitsgrenze", len(lines(log, "Sicherheitsgrenze 4 h")) == 2)
sh, log = reset(1, cplan(hours=1))
run(sh, 24 * 60, lambda m, s: s.err.update({0: 1 if m >= TO else 0}))
check("4 erst nach Sonnenuntergang kalt: kein Start", not sh.log, sh.log)

# ---------------------------------------------------------------- 5) Heizung laeuft nach dem Fehler weiter
sh, log = reset(1, cplan())


def heatlong(m, s):
    s.err[0] = 1 if m < 600 else 0
    s.heat[0] = 1 if 560 <= m < 630 or m == 631 else 0


run(sh, 12 * 60, heatlong)
check("5 Ende erst, wenn auch die Heizung 2 min aus ist", stops(sh) == [634], [hm(x) for x in stops(sh)])

# ---------------------------------------------------------------- 6) von Hand beendet: heute nicht mehr
sh, log = reset(1, cplan())
sh.err[0] = 1
run(sh, 24 * 60, lambda m, s: dash_stop(s) if m == FROM + 20 else None)
check("6 von Hand beendet: kein neuer Start heute", starts(sh) == [FROM] and len(lines(log, "von Hand im Dashboard")) == 1,
      lines(log, "Weckruf"))

# ---------------------------------------------------------------- 7) Akku voll
sh, log = reset(1, cplan())
sh.err[0] = 1
sh.full.add(0)
run(sh, 14 * 60)
check("7 Akku voll: nicht gestartet, einmal gemeldet", not sh.log and len(lines(log, "Akku voll - nicht gestartet")) == 1,
      lines(log, "Weckruf"))
check("7 Anzeige nennt den Grund", z.state()["coldKick"]["devices"][0]["wait"] == "full")

# ---------------------------------------------------------------- 8) Vorrang vor dem Plan
W = [{"from": "10:00", "to": "12:00", "days": ALL, "mode": "zero"}]
sh, log = reset(1, cplan(windows=W, enabled=True))
run(sh, 13 * 60, frost)
dur = [c for c in sh.log if c[1] == "plan" and FROM < c[0] < 642]
check("8 Plan schaltet waehrend des Weckrufs nicht", not dur, dur)
check("8 Plan gilt danach sofort (Fenster offen: frei)", [c for c in sh.log if c[1] == "plan" and c[0] == 642
      and c[2].get("zdmc_dev0_dischargeAllowed") == 1], [c for c in sh.log if c[0] >= 640])
check("8 nach dem Fenster wieder gesperrt", sh.dev[0]["da"] == 0 and sh.dev[0]["il"] == 0, sh.dev[0])

W = [{"from": "10:00", "to": "12:00", "days": ALL, "mode": "charge", "chargePower": 300}]
sh, log = reset(1, cplan(windows=W, enabled=True))
run(sh, 13 * 60, frost)
check("8 Ladefenster holt das Laden nach dem Weckruf nach", starts(sh, "plan") == [642], [hm(x) for x in starts(sh, "plan")])
check("8 Ladefenster endet normal", sh.dev[0]["il"] == 0)

W = [{"from": "08:00", "to": "12:00", "days": ALL, "mode": "charge", "chargePower": 300}]
sh, log = reset(1, cplan(windows=W, enabled=True))
run(sh, 11 * 60, frost)
check("8 Ladefenster laedt: kein Weckruf", not starts(sh), sh.log)

# ---------------------------------------------------------------- 9) Vorzustand ueberlebt einen Neustart von zendash
sh, log = reset(1, cplan())
sh.dev[0].update({"da": 0, "rv": 0})


def zrestart(m, s):
    frost(m, s)
    if m == 600:
        s.pre.clear()                                 # zendash hat den Vorzustand vergessen (Fallback 1/1)


run(sh, 12 * 60, zrestart)
check("9 gesperrt vorher: bleibt nach zendash-Neustart gesperrt", sh.dev[0] == {"da": 0, "rv": 0, "il": 0}, sh.dev[0])

sh, log = reset(1, cplan())


def volt(m, s):
    frost(m, s)
    if m == 600:
        s.pre[0]["da"] = 0                            # Spannungssperre waehrend des Ladens
        s.daby[0] = "volt"


run(sh, 12 * 60, volt)
check("9 Spannungssperre waehrend des Weckrufs bleibt", sh.dev[0]["da"] == 0 and sh.dev[0]["rv"] == 1
      and sh.log[-1][2] == {"zdmc_dev0_inputLimit": 0}, (sh.dev[0], sh.log[-1]))

sh, log = reset(1, cplan())


def volt2(m, s):
    volt(m, s)
    if m == 620:
        s.pre.clear()
        s.daby.clear()


run(sh, 12 * 60, volt2)
check("9 Spannungssperre bleibt auch nach zendash-Neustart", sh.dev[0]["da"] == 0, sh.dev[0])

# ---------------------------------------------------------------- 10) Proxy-Neustart
sh, log = reset(1, cplan())


def prestart(m, s):
    frost(m, s)
    if m == 600:
        clean()
        z._cold_load()


run(sh, 12 * 60, prestart)
check("10 nach Proxy-Neustart fortgesetzt und normal beendet", starts(sh) == [FROM] and stops(sh) == [642]
      and len(lines(log, "nach Neustart fortgesetzt (seit 09:05)")) == 1, lines(log, "Weckruf"))
sh, log = reset(1, cplan())


def prestart2(m, s):
    frost(m, s)
    if m == 600:
        clean()
        z._cold_load()
        s.dev[0].update({"da": 1, "rv": 1, "il": 0})


run(sh, 620, prestart2)
check("10 laedt nach Neustart nicht mehr: Ende", not z._cold["run"] and len(lines(log, "nach Proxy-Neustart nicht mehr")) == 1,
      lines(log, "Weckruf"))

# ---------------------------------------------------------------- 11) ausgeschaltet bzw. abgewaehlt
for name, p in (("ausgeschaltet", cplan(on=False)), ("abgewaehlt", cplan(devs=()))):
    sh, log = reset(1, cplan())
    sh.err[0] = 1
    run(sh, FROM + 60, lambda m, s: z.handle_post(p) if m == FROM + 30 else None)
    check("11 %s: sofort beendet" % name, stops(sh) == [FROM + 30] and not z._cold["run"] and sh.dev[0]["da"] == 1, sh.log)

# ---------------------------------------------------------------- 12) Schreiben gestoert
for mode in ("half", "lose"):
    sh, log = reset(1, cplan())

    def bad(m, s, mode=mode):
        frost(m, s)
        s.mode = mode if m in (FROM, 642) else None

    run(sh, 12 * 60, bad)
    check("12 %s: laedt trotzdem, danach alles zurueck" % mode, sh.dev[0] == {"da": 1, "rv": 1, "il": 0}
          and not z._cold["run"] and len(lines(log, "beendet nach")) == 1, (sh.dev[0], sh.log, lines(log, "Weckruf")))
sh, log = reset(1, cplan())
sh.err[0] = 1
run(sh, FROM + 12, lambda m, s: setattr(s, "mode", "half" if FROM <= m < FROM + 5 else None))
check("12 Start kommt nie an: aufgegeben, Schalter zurueck", len(lines(log, "Start kam nicht an")) == 1
      and sh.dev[0] == {"da": 1, "rv": 1, "il": 0}, (sh.dev[0], lines(log, "Weckruf")))

# ---------------------------------------------------------------- 13) Kalibrierung wartet
sh, log = reset(1, cplan(calib={"enabled": True, "start": "09:30", "serial": False, "devices": [{"id": 0, "on": True, "days": 5}]}))
sh.lastFull[0] = 20261201
run(sh, 12 * 60, frost)
check("13 Kalibrierung startet erst nach dem Weckruf", starts(sh) == [FROM] and starts(sh, "calib")[:1] == [643],
      [hm(x) for x in starts(sh, "calib")])

# ---------------------------------------------------------------- 14) Pruefung des Plans
for name, kw in (("49 W", {"power": 49}), ("0 h", {"hours": 0}), ("9 h", {"hours": 9}), ("Geraet -1", {"devs": (-1,)}),
                 ("Start -1 min", {"sun": -1}), ("Start 61 min", {"sun": 61}), ("Start 1.5 min", {"sun": 1.5})):
    check("14 %s abgelehnt" % name, z.validate(cplan(**kw))[0] is None)
p, e = z.validate({"enabled": False, "windows": []})
check("14 alter Plan: Weckruf aus, kein Geraet", p["coldKick"] == {"enabled": False, "inputLimit": 50, "maxHours": 4, "sunOffset": 60, "devices": []})
check("14 Plan aus 7.4.0 ohne sunOffset: 60 min", z.validate(cplan())[0]["coldKick"]["sunOffset"] == 60)

# ---------------------------------------------------------------- 15) ohne Standort
keep, z._location = z._location, None
sh, log = reset(1, cplan())
sh.err[0] = 1
run(sh, 10 * 60)
check("15 ohne Standort ab 09:00", starts(sh) == [9 * 60], [hm(x) for x in starts(sh)])
sh, log = reset(1, cplan(sun=30))
sh.err[0] = 1
run(sh, 10 * 60)
check("15 ohne Standort, 30 min: ab 08:30", starts(sh) == [8 * 60 + 30], [hm(x) for x in starts(sh)])
z._location = keep

# ---------------------------------------------------------------- 16) Start nach Sonnenaufgang einstellbar (ab 7.5.0)
for off in (0, 30, 60):
    sh, log = reset(1, cplan(sun=off))
    sh.err[0] = 1
    run(sh, FROM - 60 + off + 5)
    check("16 %d min nach Sonnenaufgang" % off, starts(sh) == [FROM - 60 + off], [hm(x) for x in starts(sh)])
sh, log = reset(1, cplan(sun=60))
sh.err[0] = 1
run(sh, FROM, lambda m, s: z.handle_post(cplan(sun=0)) if m == FROM - 20 else None)
check("16 Aenderung gilt sofort", starts(sh) == [FROM - 20], [hm(x) for x in starts(sh)])
sh, log = reset(1, cplan(sun=45))
sh.err[0] = 1
run(sh, FROM - 30)
check("16 Anzeige nennt den eingestellten Start", z._cold_state(z._rt["cfg"])["from"] == hm(FROM - 15), z._cold_state(z._rt["cfg"]))

print("FEHLER:", fails)
sys.exit(1 if fails else 0)
