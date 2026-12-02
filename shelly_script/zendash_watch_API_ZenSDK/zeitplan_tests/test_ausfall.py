"""6.6.1: Netzausfall waehrend des Ladefensters (Fall aus dem Log 02.12.2026).
Ladefenster 07:00-09:00, 200 W, bis 50 %, ausserhalb Nulleinspeisung,
3 Geraete. Von 07:35 an liefert config_api fuer `dauer` Minuten falsche Werte:
  "alt"  - zendash 4.6.1: still die CONFIG-Vorgaben (da 1, rv 1, il 0)
  "neu"  - zendash 4.6.2: dieselben Vorgaben, aber mit kvs:false
Schreiben schlaegt in der Zeit fehl. offline: status_api meldet die Hubs offline."""
import sys, json, datetime
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_ausfall.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond):
    global fails
    print(("OK   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1


ALL = [1, 2, 3, 4, 5, 6, 7]


class Gestoert(Shelly):
    def __init__(self, n):
        Shelly.__init__(self, n)
        self.fault = None          # None | "alt" | "neu"
        self.offline = False

    def get(self, endpoint, query, timeout):
        if self.fault and endpoint == "config_api":
            body = {"watchdog": {"enabled": True, "minVoltReset": 3.1}, "dischargeFixed": 0,
                    "dischargeStartupPower": 40,
                    "devices": [{"id": i, "label": "SF%d" % i, "watch": True, "maxInputPower": 800,
                                 "maxOutput": 800, "dischargeAllowed": True, "reverse": True, "inputLimit": 0}
                                for i in self.dev]}
            if self.fault == "neu":
                body["kvs"] = False
            return json.dumps(body).encode()
        if endpoint == "status_api" and not self.offline:
            return json.dumps({"hubs": [{"id": i, "soc": self.soc[i], "socLimit": 1 if self.soc[i] >= 100 else 0,
                                         "online": True, "minVol": 330} for i in self.dev]}).encode()
        if endpoint == "status_api" and self.offline:
            return json.dumps({"hubs": [{"id": i, "online": False} for i in self.dev]}).encode()
        if self.fault and endpoint == "kvs_set_api":
            raise TimeoutError("timed out")
        return Shelly.get(self, endpoint, query, timeout)


def lauf(fault, dauer, offline=False, hand_at=None, n=3, soc_pro_min=0.1, dash_at=None, ziel=50):
    sh = Gestoert(n)
    for i in range(n):
        sh.soc[i] = 40
    z._get = sh.get
    log = []
    z._say = lambda m: log.append(m)
    z._data_dir = sys.argv[2]
    z.STEP_PAUSE_S = 0
    with z._lock:
        z._rt.update({"prev_key": None, "charge": {}, "devices": {}, "fixed": {"owned": True, "want": None},
                      "cfg": None, "cfg_at": 0.0, "status": None, "status_at": 0.0, "apply_now": False,
                      "write_error": None, "kvs_bad": None, "error": None, "hand_at": {}})
    clock = {"m": 0}
    z._now = lambda: (3, clock["m"], datetime.datetime(2026, 12, 2, clock["m"] // 60, clock["m"] % 60))
    w = {"from": "07:00", "to": "09:00", "days": ALL, "mode": "charge", "chargePower": 200}
    if ziel:
        w["soc"] = ziel
    clock["m"] = 6 * 60 + 50
    ok, err = z.handle_post({"enabled": True, "outside": "zero", "excluded": [], "windows": [w]})
    assert ok, err
    z._rt["apply_now"] = False
    ende = {}
    for m in range(6 * 60 + 50, 9 * 60 + 15):
        clock["m"] = m
        sh.fault = fault if 7 * 60 + 35 <= m < 7 * 60 + 35 + dauer else None
        sh.offline = offline and bool(sh.fault)
        if hand_at is not None and m == hand_at:
            for i in range(n):     # von Hand beendet: zendash stellt den Vorzustand her
                sh.dev[i].update({"il": 0, "rv": 1, "da": sh.pre.get(i, {"da": 1})["da"]})
        if dash_at is not None and m == dash_at:
            # im Dashboard beendet: kvs_set_api ueber den Proxy -> feed_kvs
            from urllib.parse import urlencode
            for i in range(n):
                q = urlencode({"data": json.dumps({"zdmc_dev%d_inputLimit" % i: 0})})
                sh.get("kvs_set_api", q, 5)
                z.feed_kvs(q, b'{"success":true}')
        for i in range(n):
            if sh.manual(i):
                sh.soc[i] = min(100, sh.soc[i] + soc_pro_min)
                if sh.soc[i] >= 100:   # zendash Auto-Stop bei voll: Vorzustand
                    sh.dev[i].update({"il": 0, "rv": 1, "da": sh.pre.get(i, {"da": 1})["da"]})
        with z._lock:
            z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
        z.tick()
        for i in range(n):
            if i not in ende and m > 7 * 60 + 2 and not sh.manual(i):
                ende[i] = "%02d:%02d" % (m // 60, m % 60)
    return sh, log, ende


def zeilen(log, *worte):
    return [l for l in log if any(w in l for w in worte)]


# 1) zendash 4.6.2: 4 Minuten kvs:false, Hubs online
sh, log, ende = lauf("neu", 4)
print("neu 4 min:", ende, [round(s) for s in sh.soc.values()])
for l in zeilen(log, "KVS", "Laden beendet", "Laden gestartet"):
    print("   ", l)
check("neu: alle laden bis Ziel 50 % (Ende ab 07:5x/08:xx, nicht 07:35)",
      len(ende) == 3 and all(v >= "08:00" for v in ende.values()))
check("neu: SoC am Ende ~50, nicht voll", all(49 <= s <= 52 for s in sh.soc.values()))
check("neu: 'KVS nicht lesen' genau einmal", len(zeilen(log, "KVS nicht lesen")) == 1)
check("neu: 'KVS wieder lesbar' gemeldet", len(zeilen(log, "KVS wieder lesbar nach")) == 1)
check("neu: keine Fehlmeldung 'kein manuelles Laden'", not zeilen(log, "kein manuelles Laden"))
check("neu: nach 09:00 Nulleinspeisung frei", all(d["da"] == 1 and d["il"] == 0 for d in sh.dev.values()))

# 2) zendash 4.6.1: 2 Minuten Vorgaben, Hubs online -> Bestaetigung faengt es ab
sh, log, ende = lauf("alt", 2)
print("alt 2 min:", ende, [round(s) for s in sh.soc.values()])
for l in zeilen(log, "manuelles Laden", "laedt wieder", "Laden beendet"):
    print("   ", l)
check("alt 2 min: alle laden bis Ziel", len(ende) == 3 and all(v >= "08:00" for v in ende.values()))
check("alt 2 min: Fehlmeldung protokolliert (1/3, 2/3)", len(zeilen(log, "(2/3)")) == 3)
check("alt 2 min: 'laedt wieder wie geplant' protokolliert", len(zeilen(log, "laedt wieder wie geplant")) == 3)
check("alt 2 min: nach 09:00 frei", all(d["da"] == 1 and d["il"] == 0 for d in sh.dev.values()))

# 3) zendash 4.6.1: 4 Minuten Vorgaben, Hubs offline -> offline zaehlt nicht
sh, log, ende = lauf("alt", 4, offline=True)
print("alt 4 min offline:", ende, [round(s) for s in sh.soc.values()])
for l in zeilen(log, "offline", "manuelles Laden", "Laden beendet"):
    print("   ", l)
check("alt offline: alle laden bis Ziel", len(ende) == 3 and all(v >= "08:00" for v in ende.values()))
check("alt offline: 'offline' je Geraet einmal", len(zeilen(log, "offline - Laden bleibt")) == 3)

# 4) Fensterende statt Ziel: Ziel nicht erreichbar, Ausfall 2 min (alt)
sh, log, ende = lauf("alt", 2, soc_pro_min=0.05)
print("alt Fensterende:", ende, [round(s, 1) for s in sh.soc.values()])
check("Fensterende: Laden endet um 09:00", all(v == "09:00" for v in ende.values()))

# 5) Echt von Hand beendet um 07:30 -> nach 3 Pruefungen abgegeben, kein Neustart
sh, log, ende = lauf(None, 0, hand_at=7 * 60 + 30)
print("von Hand 07:30:", ende)
for l in zeilen(log, "manuelles Laden", "Laden beendet", "Laden gestartet"):
    print("   ", l)
check("Hand: Laden aus ab 07:30", all(v == "07:30" for v in ende.values()))
check("Hand: '3x hintereinander - beendet' je Geraet", len(zeilen(log, "Laden gilt als beendet")) == 3)
check("Hand: kein neuer Start", len(zeilen(log, "Laden gestartet")) == 3)
check("Hand: Plan schreibt kein 'Laden beendet'", not zeilen(log, "Laden beendet"))

# 5b) Im Dashboard beendet um 07:30 -> sofort abgegeben
sh, log, ende = lauf(None, 0, dash_at=7 * 60 + 30)
print("Dashboard 07:30:", ende)
for l in zeilen(log, "manuelles Laden", "Dashboard", "Laden gestartet"):
    print("   ", l)
check("Dashboard: Laden aus ab 07:30", all(v == "07:30" for v in ende.values()))
check("Dashboard: sofort 'im Dashboard beendet' je Geraet", len(zeilen(log, "Laden im Dashboard beendet")) == 3)
check("Dashboard: keine Rueckfrage (1/3)", not zeilen(log, "(1/3)"))
check("Dashboard: kein neuer Start", len(zeilen(log, "Laden gestartet")) == 3)

# 5c) Ohne Ziel bis voll: zendash Auto-Stop -> sofort abgegeben
sh, log, ende = lauf(None, 0, ziel=0, soc_pro_min=1.0)
print("voll:", ende, [round(s) for s in sh.soc.values()])
for l in zeilen(log, "voll", "manuelles Laden"):
    print("   ", l)
check("voll: sofort 'Akku voll' je Geraet", len(zeilen(log, "Akku voll")) == 3)
check("voll: keine Rueckfrage (1/3)", not zeilen(log, "(1/3)"))

# 6) Entladeplan: einzelne Fehlantwort im Sperrfenster -> nicht "von Hand"
plan = {"enabled": True, "excluded": [], "windows": []}
c_ok = {"watchdog": {"enabled": True, "minVoltReset": 3.1}, "devices": [
    {"id": 0, "label": "SF0", "watch": True, "dischargeAllowed": False, "reverse": True, "inputLimit": 0}]}
c_bad = json.loads(json.dumps(c_ok)); c_bad["devices"][0]["dischargeAllowed"] = True
stt = {"hubs": [{"id": 0, "soc": 50, "socLimit": 0, "online": True, "minVol": 330}]}
rt = {}
z.evaluate(plan, c_ok, stt, False, True, rt)
notes = []
z.evaluate(plan, c_bad, stt, False, False, rt, (), notes)
z.evaluate(plan, c_bad, stt, False, False, rt, (), notes)
check("Sperre: 2 Fehlantworten -> Plan behaelt das Geraet", rt[0]["owned"] and rt[0].get("susp") == 2)
z.evaluate(plan, c_ok, stt, False, False, rt, (), notes)
check("Sperre: danach wieder ok -> Zaehler weg", rt[0]["owned"] and "susp" not in rt[0])
for k in range(3):
    z.evaluate(plan, c_bad, stt, False, False, rt, (), notes)
check("Sperre: 3x von Hand frei -> 'hand'", not rt[0]["owned"] and rt[0]["reason"] == "hand")
check("Sperre: Protokoll 'von Hand freigegeben'", any(k == "hand1" for _i, k, _n in notes))
print("   ", z.note_text(c_ok, 0, "hand1", 3))
rt = {}
z.evaluate(plan, c_ok, stt, False, True, rt)
notes = []
z.evaluate(plan, c_bad, stt, False, False, rt, (), notes, (), {0})
check("Sperre: im Dashboard frei -> sofort 'hand'", not rt[0]["owned"] and rt[0]["reason"] == "hand")
print("   ", z.note_text(c_ok, *notes[0]))

# 7) feed: Dashboard-Antwort mit kvs:false wird nicht zwischengespeichert
with z._lock:
    z._rt["cfg"], z._rt["last_write_at"] = None, 0.0
z.feed("config_api", json.dumps(dict(c_bad, kvs=False)).encode())
check("feed: kvs:false nicht uebernommen", z._rt["cfg"] is None)
z.feed("config_api", json.dumps(dict(c_ok, kvs=True)).encode())
check("feed: kvs:true uebernommen", z._rt["cfg"] is not None)

print("FEHLER:", fails)
sys.exit(1 if fails else 0)
