"""8.0.1: Luecken aus der Abdeckungsmessung schliessen.
  1) Voller Akku waehrend der Plansperre: freigeben, und wieder sperren,
     sobald der Akku nicht mehr voll ist und selbst abgibt (ab 5.5.1)
  2) Schreiben: zendash lehnt ab (HTTP 400) -> kein neuer Versuch bis zum
     naechsten Wechsel; anderer Fehler (HTTP 500, Teilerfolg) -> jede Minute
  3) feed_kvs: Eingaben aus dem Dashboard sofort uebernehmen
  4) _load: Plandatei beim Start (fehlt, kaputt, ungueltig, gueltig)
  5) _ms_load: Zustandsdatei der minSoc-Reserve beim Start
  6) 9.2.2 (#214): voll freigeben nur, wenn ALLE Geraete voll sind;
     wieder sperren je Geraet (nicht mehr voll und Akku > 30 W)
Die Uhr ist ueberall fest vorgegeben (Datum inklusive), damit der Test
nicht von der echten Uhrzeit abhaengt."""
import sys, os, json, io, copy, datetime, time, urllib.error
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_luecken.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


ALL = [1, 2, 3, 4, 5, 6, 7]
DATA = sys.argv[2]
PLAN0 = copy.deepcopy(z.PLAN)
log = []
z._say = lambda m: log.append(m)
z._data_dir = DATA
z.STEP_PAUSE_S = 0
clock = {"m": 0}
z._now = lambda: (1, clock["m"], datetime.datetime(2026, 12, 14, clock["m"] // 60, clock["m"] % 60))


def reset_rt():
    with z._lock:
        z._rt.update({"prev_key": None, "charge": {}, "devices": {}, "fixed": {"owned": True, "want": None},
                      "cfg": None, "cfg_at": 0.0, "status": None, "status_at": 0.0, "apply_now": False,
                      "write_error": None, "kvs_bad": None, "error": None, "hand_at": {}})


def run(minute):
    clock["m"] = minute
    with z._lock:
        z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
    z.tick()


# ---------------------------------------------------------------- 1) voller Akku, wieder sperren
plan = {"excluded": []}
cfg = {"watchdog": {"enabled": True, "minVoltReset": 3.1},
       "devices": [{"id": 0, "label": "SF0", "watch": True, "dischargeAllowed": False, "reverse": True, "inputLimit": 0}]}


def hub(sl, pin=None):
    h = {"id": 0, "socLimit": sl, "minVol": 330, "online": True}
    if pin is not None:
        h["packIn"] = pin
    return {"hubs": [h]}


rt = {}
w = z.evaluate(plan, cfg, hub(0, 0), False, True, rt)
check("1 Plansperre an der Flanke: nichts zu schreiben (schon gesperrt)", w == {} and rt[0]["owned"], (w, rt))
w = z.evaluate(plan, cfg, hub(1, 0), False, False, rt)
check("1 Akku voll: freigeben, Grund 'full'", w == {0: 1} and rt[0]["reason"] == "full", (w, rt))
cfg["devices"][0]["dischargeAllowed"] = True
rt[0]["want"] = None
w = z.evaluate(plan, cfg, hub(1, 0), False, False, rt)
check("1 voll und frei: nichts schreiben", w == {}, w)
w = z.evaluate(plan, cfg, hub(0, 10), False, False, rt)
check("1 nicht mehr voll, PV reicht (Akku gibt 10 W ab): bleibt frei", w == {} and rt[0]["reason"] == "full", (w, rt))
w = z.evaluate(plan, cfg, hub(0, z.FULL_RELOCK_W), False, False, rt)
check("1 genau an der Grenze (30 W): bleibt frei", w == {}, w)
w = z.evaluate(plan, cfg, hub(0), False, False, rt)
check("1 ohne packIn-Wert: bleibt frei", w == {}, w)
w = z.evaluate(plan, cfg, hub(0, 120), False, False, rt)
check("1 Akku gibt 120 W ab: wieder sperren, Plan besitzt das Geraet", w == {0: 0} and rt[0]["owned"] and rt[0]["reason"] is None, (w, rt))
cfg["devices"][0]["dischargeAllowed"] = False
rt[0]["want"] = None
w = z.evaluate(plan, cfg, hub(0, 0), False, False, rt)
check("1 gesperrt, nicht voll: nichts schreiben", w == {}, w)
w = z.evaluate(plan, cfg, hub(1, 0), False, False, rt)
check("1 wieder voll: erneut freigeben", w == {0: 1} and rt[0]["reason"] == "full", (w, rt))
# Waehrend eines Entladefensters gilt die Regel nicht
rt2 = {}
cfg["devices"][0]["dischargeAllowed"] = True
z.evaluate(plan, cfg, hub(0, 0), True, True, rt2)
w = z.evaluate(plan, cfg, hub(0, 300), True, False, rt2)
check("1 im Entladefenster: Abgabe des Akkus fuehrt zu keiner Sperre", w == {}, (w, rt2))
# Manuelles Laden hat Vorrang
rt3 = {}
d = cfg["devices"][0]
d.update({"dischargeAllowed": False, "reverse": True, "inputLimit": 0})
z.evaluate(plan, cfg, hub(1, 0), False, True, rt3)
rt3[0]["want"] = None
d.update({"dischargeAllowed": True})
d.update({"dischargeAllowed": False, "reverse": False, "inputLimit": 500})
w = z.evaluate(plan, cfg, hub(0, 120), False, False, rt3)
check("1 manuelles Laden: keine Sperre durch den Plan", w == {}, (w, rt3))
d.update({"dischargeAllowed": False, "reverse": True, "inputLimit": 0})


# ---------------------------------------------------------------- 2) Schreiben abgelehnt / fehlgeschlagen
class Ablehner(Shelly):
    """kvs_set_api: 'reject' -> HTTP 400 mit Fehlertext, 'reject_raw' -> HTTP
    400 ohne JSON, 'fail' -> HTTP 500, 'partial' -> success:false."""
    def __init__(self, n):
        Shelly.__init__(self, n)
        self.fehler = None
        self.versuche = 0

    def get(self, endpoint, query, timeout):
        if endpoint == "kvs_set_api" and self.fehler:
            self.versuche += 1
            if self.fehler == "partial":
                return b'{"success":false,"written":1}'
            code = 500 if self.fehler == "fail" else 400
            body = b'{"success":false,"error":"dischargeFixed muss 0 oder >= 40 sein"}' if self.fehler == "reject" else b"kaputt"
            raise urllib.error.HTTPError("http://shelly/kvs_set_api", code, "x", {}, io.BytesIO(body))
        return Shelly.get(self, endpoint, query, timeout)


def lauf_send(fehler):
    """Plan: 15:00-15:10 Nulleinspeisung, ausserhalb gesperrt. Geraet steht frei.
    14:58 speichern -> sofort sperren (zendash antwortet mit `fehler`)."""
    reset_rt()
    log.clear()
    sh = Ablehner(1)
    z._get = sh.get
    clock["m"] = 14 * 60 + 58
    ok, err = z.handle_post({"enabled": True, "outside": "locked", "excluded": [], "windows": [
        {"from": "15:00", "to": "15:10", "days": ALL, "mode": "zero"}]})
    assert ok, err
    sh.fehler = fehler
    run(14 * 60 + 58)
    n1 = sh.versuche
    run(14 * 60 + 59)
    return sh, n1


sh, n1 = lauf_send("reject")
check("2 HTTP 400: genau ein Versuch, kein neuer in der naechsten Minute", n1 == 1 and sh.versuche == 1, (n1, sh.versuche))
check("2 HTTP 400: Fehlertext von zendash im Zustand", "dischargeFixed muss 0" in (z.state().get("error") or ""), z.state().get("error"))
check("2 HTTP 400: im Log 'abgelehnt'", any("abgelehnt" in l for l in log), log)
sh.fehler = None
run(15 * 60)
check("2 HTTP 400: am naechsten Wechsel Fehler zurueckgesetzt (Geraet ist schon frei, nichts zu schreiben)",
      z._rt["write_error"] is None and not sh.calls and sh.dev[0]["da"] == 1, (sh.calls, z._rt["write_error"]))
run(15 * 60 + 10)
check("2 HTTP 400: beim folgenden Wechsel wird wieder geschrieben (gesperrt)",
      len(sh.calls) == 1 and sh.dev[0]["da"] == 0, (sh.calls, sh.dev))

sh, n1 = lauf_send("reject_raw")
check("2 HTTP 400 ohne JSON: Fehler 'HTTP 400', kein neuer Versuch", z._rt["write_error"] == "HTTP 400" and sh.versuche == 1,
      (z._rt["write_error"], sh.versuche))

sh, n1 = lauf_send("fail")
check("2 HTTP 500: neuer Versuch in der naechsten Minute", n1 == 1 and sh.versuche == 2, (n1, sh.versuche))
check("2 HTTP 500: kein Ablehnungsfehler gemerkt", z._rt["write_error"] is None, z._rt["write_error"])
sh.fehler = None
run(14 * 60 + 59)
check("2 HTTP 500: danach gesperrt", sh.dev[0]["da"] == 0, sh.dev)

sh, n1 = lauf_send("partial")
check("2 success:false: neuer Versuch in der naechsten Minute", n1 == 1 and sh.versuche == 2, (n1, sh.versuche))
check("2 success:false: im Log 'nur teilweise'", any("nur teilweise" in l for l in log), log)


# ---------------------------------------------------------------- 3) feed_kvs
def setup_cache():
    reset_rt()
    with z._lock:
        z._rt["cfg"] = {"dischargeFixed": 0, "devices": [
            {"id": 0, "dischargeAllowed": True, "reverse": True, "inputLimit": 0},
            {"id": 1, "dischargeAllowed": True, "reverse": True, "inputLimit": 0}]}


def q(data):
    return "data=" + json.dumps(data)


OK = b'{"success":true}'
setup_cache()
z.feed_kvs(q({"zdmc_dev0_dischargeAllowed": 0, "zdmc_dev0_reverse": 0, "zdmc_dev0_inputLimit": 500}), OK)
d0 = z._rt["cfg"]["devices"][0]
check("3 Schalter und inputLimit uebernommen", d0["dischargeAllowed"] is False and d0["reverse"] is False and d0["inputLimit"] == 500, d0)
check("3 Eingabe von Hand vermerkt (hand_at)", 0 in z._rt["hand_at"] and 1 not in z._rt["hand_at"], z._rt["hand_at"])
z.feed_kvs(q({"zdmc_dischargeFixed": "250"}), OK)
check("3 Fix-Leistung uebernommen", z._rt["cfg"]["dischargeFixed"] == 250, z._rt["cfg"])
z.feed_kvs(q({"zdmc_dischargeFixed": "x", "zdmc_dev1_inputLimit": "y"}), OK)
check("3 unlesbare Werte ignoriert", z._rt["cfg"]["dischargeFixed"] == 250 and z._rt["cfg"]["devices"][1]["inputLimit"] == 0, z._rt["cfg"])
setup_cache()
z.feed_kvs(q({"zdmc_dev0_dischargeAllowed": 0}), b'{"success":false}')
check("3 zendash meldet Fehler: nichts uebernommen", z._rt["cfg"]["devices"][0]["dischargeAllowed"] is True and not z._rt["hand_at"], z._rt)
z.feed_kvs("data=kein-json", OK)
z.feed_kvs(q({"zdmc_dev0_dischargeAllowed": 0}), b"<html>")
z.feed_kvs(q([1, 2]), OK)
check("3 kaputte Anfrage oder Antwort: nichts uebernommen", z._rt["cfg"]["devices"][0]["dischargeAllowed"] is True, z._rt["cfg"])
z.feed_kvs(q({"zdmc_dev7_dischargeAllowed": 0, "zdmc_foo": 1}), OK)
check("3 unbekanntes Geraet: nur als Eingabe vermerkt, Cache unveraendert",
      7 in z._rt["hand_at"] and len(z._rt["cfg"]["devices"]) == 2, (z._rt["hand_at"], z._rt["cfg"]))
reset_rt()
z.feed_kvs(q({"zdmc_dev0_dischargeAllowed": 0}), OK)
check("3 ohne Cache: kein Absturz, Eingabe vermerkt", 0 in z._rt["hand_at"], z._rt["hand_at"])


# ---------------------------------------------------------------- 4) Plandatei beim Start
def load_file(text):
    log.clear()
    z.PLAN = copy.deepcopy(PLAN0)
    p = z._path()
    if text is None:
        if os.path.exists(p):
            os.remove(p)
    else:
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
    z._load()
    return z.PLAN


p = load_file(None)
check("4 keine Plandatei: Plan aus, keine Meldung", p == PLAN0 and not log, (p, log))
p = load_file("{kaputt")
check("4 kaputte Datei: Plan aus, Meldung 'nicht lesbar'", p == PLAN0 and any("nicht lesbar" in l for l in log), log)
p = load_file(json.dumps({"enabled": True, "windows": [{"from": "25:00", "to": "26:00", "days": [1]}]}))
check("4 ungueltiger Plan: Plan aus, Meldung 'ungueltig'", p == PLAN0 and any("ungueltig" in l for l in log), log)
good = {"enabled": True, "outside": "zero", "excluded": [], "windows": [
    {"from": "17:00", "to": "22:00", "days": ALL, "mode": "fixed", "power": 300}]}
p = load_file(json.dumps(good))
check("4 gueltiger Plan wird geladen", p["enabled"] and p["outside"] == "zero" and p["windows"][0]["power"] == 300 and not log, (p, log))
p = load_file(json.dumps({"enabled": True, "windows": [{"from": "17:00", "to": "22:00", "days": ALL}]}))
check("4 alter Plan ohne Betriebsart: Fenster gilt als Nulleinspeisung", p["windows"][0]["mode"] == "zero", p)
ok, err = z.handle_post(good)
saved = json.load(open(z._path(), encoding="utf-8"))
z.PLAN = copy.deepcopy(PLAN0)
z._load()
check("4 gespeichert und wieder geladen: gleicher Plan", ok and z.PLAN == saved, (err, z.PLAN, saved))
z.PLAN = copy.deepcopy(PLAN0)


# ---------------------------------------------------------------- 5) minSoc-Zustand beim Start
def ms_file(text):
    log.clear()
    z._ms["applied"] = None
    p = z._ms_path()
    if text is None:
        if os.path.exists(p):
            os.remove(p)
    else:
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
    z._ms_load()
    return z._ms["applied"]


check("5 keine Datei: nichts angewendet, keine Meldung", ms_file(None) is None and not log, log)
check("5 gueltiger Monat wird uebernommen", ms_file('{"applied": "2026-11"}') == "2026-11" and not log, log)
check("5 falsches Format: ignoriert", ms_file('{"applied": "Nov 2026"}') is None and not log, log)
check("5 kein Objekt: Meldung, Monat wird neu angewendet",
      ms_file('["2026-11"]') is None and any("nicht lesbar" in l for l in log), log)
check("5 kaputte Datei: Meldung, Monat wird neu angewendet",
      ms_file("{kaputt") is None and any("nicht lesbar" in l for l in log), log)
z._ms_save("2026-12")
z._ms["applied"] = None
z._ms_load()
check("5 gespeichert und wieder geladen", z._ms["applied"] == "2026-12", z._ms)

# ---------------------------------------------------------------- 6) 9.2.2: zwei Geraete, alle voll
plan6 = {"excluded": []}
cfg6 = {"watchdog": {"enabled": True, "minVoltReset": 3.1},
        "devices": [{"id": i, "label": "SF%d" % (i + 1), "watch": True, "dischargeAllowed": False,
                     "reverse": True, "inputLimit": 0} for i in (0, 1)]}
rt6 = {}


def st6(*h):
    return {"hubs": [{"id": i, "socLimit": sl, "packIn": pin, "minVol": 330, "online": True} for i, sl, pin in h]}


def ev6(status, allowed=False, edge=False):
    w = z.evaluate(plan6, cfg6, status, allowed, edge, rt6)
    for i, v in w.items():
        cfg6["devices"][i]["dischargeAllowed"] = bool(v)
    return w


w = ev6(st6((0, 0, -600), (1, 0, -600)), edge=True)
check("6a Sperrfenster beginnt, beide laden: nichts zu schreiben", w == {} and rt6[0]["owned"] and rt6[1]["owned"], (w, rt6))
for k in range(3):
    w = ev6(st6((0, 1, 0), (1, 0, -900)))
    check("6b SF1 voll, SF2 laedt: SF1 bleibt gesperrt (%d)" % k, w == {} and rt6[0]["owned"] and rt6[0]["reason"] is None, (w, rt6))
w = ev6(st6((0, 1, 0), (1, 1, 0)))
check("6c beide voll: beide freigeben", w == {0: 1, 1: 1} and rt6[0]["reason"] == "full" and rt6[1]["reason"] == "full", (w, rt6))
w = ev6(st6((0, 1, 400), (1, 1, 400)))
check("6d beide noch voll, Akkus geben ab: bleiben frei", w == {}, (w, rt6))
w = ev6(st6((0, 1, 400), (1, 0, 400)))
check("6e SF2 nicht mehr voll, gibt 400 W ab: nur SF2 sperren", w == {1: 0} and rt6[0]["reason"] == "full" and rt6[1]["owned"], (w, rt6))
w = ev6(st6((0, 0, 20), (1, 0, -200)))
check("6f SF1 nicht mehr voll, nur 20 W: bleibt frei", w == {}, (w, rt6))
w = ev6(st6((0, 0, 300), (1, 0, -200)))
check("6g SF1 gibt 300 W ab: SF1 sperren", w == {0: 0} and rt6[0]["owned"], (w, rt6))
w = ev6(st6((0, 1, 0), (1, 0, -300)))
check("6h SF1 wieder voll, SF2 nicht: bleibt gesperrt", w == {}, (w, rt6))
w = ev6(st6((0, 1, 0), (1, 1, 0)))
check("6i wieder alle voll: beide freigeben", w == {0: 1, 1: 1}, (w, rt6))
# Planzeit zur Sperre, wenn schon beide bzw. nur einer voll ist
rt6.clear()
for d in cfg6["devices"]:
    d["dischargeAllowed"] = True
w = ev6(st6((0, 1, 0), (1, 1, 0)), edge=True)
check("6j Sperre beginnt, beide voll: gar nicht erst sperren", w == {} and rt6[0]["reason"] == "full", (w, rt6))
rt6.clear()
for d in cfg6["devices"]:
    d["dischargeAllowed"] = True
w = ev6(st6((0, 1, 0), (1, 0, -500)), edge=True)
check("6k Sperre beginnt, nur SF1 voll: beide sperren", w == {0: 0, 1: 0}, (w, rt6))
# alle voll heisst alle Geraete des Reglers: offline, ohne Wert, nicht im Plan
z_alle = z._alle_voll
check("6l ein Geraet offline: nicht alle voll",
      not z_alle(cfg6, {0: {"socLimit": 1}, 1: {"socLimit": 1, "online": False}}))
check("6m ein Geraet ohne Statuswert: nicht alle voll", not z_alle(cfg6, {0: {"socLimit": 1}}))
check("6n beide voll: alle voll", z_alle(cfg6, {0: {"socLimit": 1}, 1: {"socLimit": 1}}))
rt6.clear()
for d in cfg6["devices"]:
    d["dischargeAllowed"] = False
plan6["excluded"] = [1]
ev6(st6((0, 0, -600), (1, 0, -600)), edge=True)
w = ev6(st6((0, 1, 0), (1, 0, -500)))
check("6o Geraet ausserhalb des Plans nicht voll: SF1 bleibt gesperrt", w == {}, (w, rt6))
w = ev6(st6((0, 1, 0), (1, 1, 0)))
check("6p auch das Geraet ausserhalb des Plans voll: SF1 freigeben", w == {0: 1}, (w, rt6))
plan6["excluded"] = []
# Strompreis (voll=False): nie freigeben
rt6.clear()
for d in cfg6["devices"]:
    d["dischargeAllowed"] = False
z.evaluate(plan6, cfg6, st6((0, 1, 0), (1, 1, 0)), False, True, rt6, voll=False)
w = z.evaluate(plan6, cfg6, st6((0, 1, 0), (1, 1, 0)), False, False, rt6, voll=False)
check("6q Strompreis: auch bei allen voll keine Freigabe", w == {} and rt6[0]["owned"], (w, rt6))

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
