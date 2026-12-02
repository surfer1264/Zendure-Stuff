"""6.6.1: Ladefenster ohne Netzstoerung in allen Kombinationen.
Fenster 07:00-09:00 Laden, danach optional ein Folgefenster 09:00-10:00.
Prueft je Lauf: Start, Ende (Ziel / Fensterende / voll / von Hand),
kein Neustart, keine Rueckfrage (1/3) ohne Grund, Zustand nach dem Fenster."""
import sys, json, datetime, itertools
from urllib.parse import urlencode, parse_qs
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_matrix.py", "test_tick2_mock.py"), encoding="utf-8").read())

ALL = [1, 2, 3, 4, 5, 6, 7]
fails = []


class M(Shelly):
    def __init__(self, n):
        Shelly.__init__(self, n)
        self.fixed = 0

    def get(self, endpoint, query, timeout):
        if endpoint == "config_api":
            c = json.loads(Shelly.get(self, endpoint, query, timeout))
            c["dischargeFixed"] = self.fixed
            c["kvs"] = True
            return json.dumps(c).encode()
        if endpoint == "status_api":
            return json.dumps({"hubs": [{"id": i, "soc": int(self.soc[i]), "socLimit": 1 if self.soc[i] >= 100 else 0,
                                         "online": True, "minVol": 330} for i in self.dev]}).encode()
        data = json.loads(parse_qs(query)["data"][0])
        if "zdmc_dischargeFixed" in data:
            self.fixed = int(data.pop("zdmc_dischargeFixed"))
            if not data:
                return b'{"success":true}'
            query = urlencode({"data": json.dumps(data)})
        return Shelly.get(self, endpoint, query, timeout)


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def lauf(outside, ziel, cp, n, ende_art, folge, rate):
    sh = M(n)
    for i in range(n):
        sh.soc[i] = 40 + i            # leicht verschieden
    z._get = sh.get
    log = []
    z._say = lambda msg: log.append(msg)
    z._data_dir = sys.argv[2]
    z.STEP_PAUSE_S = 0
    with z._lock:
        z._rt.update({"prev_key": None, "charge": {}, "devices": {}, "fixed": {"owned": True, "want": None},
                      "cfg": None, "cfg_at": 0.0, "status": None, "status_at": 0.0, "apply_now": False,
                      "write_error": None, "kvs_bad": None, "error": None, "hand_at": {}, "last_write_at": 0.0})
    clock = {"m": 0}
    z._now = lambda: (3, clock["m"], datetime.datetime(2026, 12, 2, clock["m"] // 60, clock["m"] % 60))
    w = {"from": "07:00", "to": "09:00", "days": ALL, "mode": "charge"}
    if cp:
        w["chargePower"] = cp
    if ziel:
        w["soc"] = ziel
    wins = [w]
    if folge == "fixed":
        wins.append({"from": "09:00", "to": "10:00", "days": ALL, "mode": "fixed", "power": 300})
    elif folge == "zero":
        wins.append({"from": "09:00", "to": "10:00", "days": ALL, "mode": "zero"})
    elif folge == "locked":
        wins.append({"from": "09:00", "to": "10:00", "days": ALL, "mode": "locked"})
    clock["m"] = 6 * 60 + 50
    ok, err = z.handle_post({"enabled": True, "outside": outside, "excluded": [], "windows": wins})
    assert ok, err
    start, stop, hit = {}, {}, {}
    neustart = 0
    for m in range(6 * 60 + 50, 9 * 60 + 10):
        clock["m"] = m
        if m == 7 * 60 + 30 and ende_art == "dashboard":
            for i in range(n):
                q = urlencode({"data": json.dumps({"zdmc_dev%d_inputLimit" % i: 0})})
                sh.get("kvs_set_api", q, 5)
                z.feed_kvs(q, b'{"success":true}')
        if m == 7 * 60 + 30 and ende_art == "hand":
            for i in range(n):
                if sh.manual(i):
                    sh.dev[i].update({"il": 0, "rv": 1, "da": sh.pre.get(i, {"da": 1})["da"]})
        for i in range(n):
            if sh.manual(i):
                sh.soc[i] = min(100, sh.soc[i] + rate)
                if ziel and sh.soc[i] >= ziel and i not in hit:
                    hit[i] = m
                if sh.soc[i] >= 100:                   # zendash Auto-Stop
                    sh.dev[i].update({"il": 0, "rv": 1, "da": sh.pre.get(i, {"da": 1})["da"]})
        with z._lock:
            z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
        z.tick()
        for i in range(n):
            if sh.manual(i):
                if i in stop:
                    neustart += 1
                start.setdefault(i, m)
            elif i in start and i not in stop:
                stop[i] = m
    return sh, log, start, stop, hit, neustart


def pruef(name, cond, info=""):
    if not cond:
        fails.append(name + " " + info)


laeufe = 0
for outside, ziel, cp, n, ende_art, folge in itertools.product(
        ("locked", "zero"), (None, 50, 90), (200, None), (1, 3),
        ("normal", "dashboard", "hand", "voll"), (None, "fixed", "zero", "locked")):
    if ende_art == "voll" and ziel:
        continue
    rate = 1.0 if ende_art == "voll" else 0.1
    sh, log, start, stop, hit, neustart = lauf(outside, ziel, cp, n, ende_art, folge, rate)
    laeufe += 1
    tag = "[%s ziel=%s cp=%s n=%d %s folge=%s]" % (outside, ziel, cp, n, ende_art, folge)
    erw_start = 7 * 60 + (1 if outside == "zero" else 0)
    # Start
    pruef(tag + " Start", all(start.get(i) == erw_start for i in range(n)), str({i: hm(v) for i, v in start.items()}))
    pruef(tag + " Leistung", all(c.get("zdmc_dev%d_inputLimit" % i) in (None, cp or 800)
                                 for c in sh.calls for i in range(n) if "zdmc_dev%d_reverse" % i in c), "")
    # Ende
    for i in range(n):
        s = stop.get(i)
        if s is None:
            pruef(tag + " Ende fehlt", False, "SF%d" % i)
            continue
        if ende_art in ("dashboard", "hand"):
            erw = 7 * 60 + 30 if not (ziel and hit.get(i, 999) < 7 * 60 + 30) else hit[i]
        elif ende_art == "voll":
            erw = None                              # zendash stoppt bei 100 %
        elif ziel and i in hit and hit[i] < 9 * 60:
            erw = hit[i]
        else:
            erw = 9 * 60
        if erw is not None:
            pruef(tag + " Ende", erw <= s <= erw + 1, "SF%d %s statt %s" % (i, hm(s), hm(erw)))
    pruef(tag + " kein Neustart", neustart == 0, str(neustart))
    # Protokoll
    rueck = [l for l in log if "(1/3)" in l]
    if ende_art == "hand":
        pruef(tag + " 3x-Bestaetigung (Hand)", len([l for l in log if "Laden gilt als beendet" in l]) == len(
            [i for i in range(n) if not (ziel and hit.get(i, 999) < 7 * 60 + 30)]))
    else:
        pruef(tag + " keine Rueckfrage", not rueck, rueck[:1] and rueck[0] or "")
    if ende_art == "dashboard":
        pruef(tag + " Dashboard sofort", len([l for l in log if "im Dashboard beendet" in l]) == len(
            [i for i in range(n) if not (ziel and hit.get(i, 999) < 7 * 60 + 30)]))
    if ende_art == "voll":
        pruef(tag + " Akku voll sofort", len([l for l in log if "Akku voll" in l]) == n)
    pruef(tag + " keine Fehler", not [l for l in log if "nicht erreichbar" in l or "abgelehnt" in l])
    # Zustand um 09:09
    if folge in ("fixed", "zero"):
        erw_da, erw_fix = 1, (300 if folge == "fixed" else 0)
    elif folge == "locked":
        erw_da, erw_fix = 0, 0
    else:
        erw_da, erw_fix = (1 if outside == "zero" else 0), 0
    if ende_art == "voll" and erw_da == 0:
        erw_da = 1          # voll: Freigabe fuer PV-Durchleitung (gewollt, seit 6.2)
    pruef(tag + " nach 09:00 Schalter", all(d["il"] == 0 and d["rv"] == 1 and d["da"] == erw_da
                                             for d in sh.dev.values()), str(sh.dev))
    pruef(tag + " nach 09:00 Fix-Leistung", sh.fixed == erw_fix, str(sh.fixed))

print("Laeufe:", laeufe, "Fehler:", len(fails))
if not fails:
    print("OK   %d Laeufe ohne Fehler" % laeufe)
import collections
kat = collections.Counter(f.split("] ", 1)[1].split(" ")[0:3].__str__() for f in fails)
print(kat)
for f in fails[:40]:
    print("FAIL", f)
sys.exit(1 if fails else 0)
