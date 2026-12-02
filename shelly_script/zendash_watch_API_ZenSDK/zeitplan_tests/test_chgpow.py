import sys, json, datetime
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_chgpow.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("  " + str(info) if info else ""))
    if not cond:
        fails += 1


# ---------- reine Funktionen ----------
def v(w):
    return z.validate({"enabled": True, "excluded": [], "windows": [w]})


base = {"from": "15:00", "to": "15:30", "days": [7], "mode": "charge"}
check("ohne chargePower: gueltig, kein Feld", v(base)[0] and "chargePower" not in v(base)[0]["windows"][0])
check("chargePower 50 gueltig", v(dict(base, chargePower=50))[0] is not None)
check("chargePower 49 abgelehnt", v(dict(base, chargePower=49))[0] is None)
check("chargePower 600.5 abgelehnt", v(dict(base, chargePower=600.5))[0] is None)
check("chargePower true abgelehnt", v(dict(base, chargePower=True))[0] is None)
w = v(dict(base, chargePower=600, soc=80))[0]["windows"][0]
check("window_mode charge mit Leistung", z.window_mode(w) == ("charge", 80, 600))
check("mode_text", z.mode_text(z.window_mode(w)) == "Laden mit 600 W bis 80 %", z.mode_text(z.window_mode(w)))
check("mode_text ohne Leistung", z.mode_text(("charge", 0, 0)) == "Laden")
check("mode_key unterscheidet Leistung", z.mode_key(("charge", 80, 600)) != z.mode_key(("charge", 80, 300)))
check("charge_power: begrenzt auf maxInputPower", z.charge_power({"maxInputPower": 400}, 600) == 400)
check("charge_power: Wunsch unter Max", z.charge_power({"maxInputPower": 800}, 600) == 600)
check("charge_power: 0 = Max", z.charge_power({"maxInputPower": 800}, 0) == 800)
check("charge_power: Max unbekannt -> None", z.charge_power({}, 600) is None)

# ---------- Ablauf mit Mock (2 Geraete, dev1 nur 400 W) ----------
sh = Shelly(2)
orig = sh.get


def get(endpoint, query, timeout):
    b = orig(endpoint, query, timeout)
    if endpoint == "config_api":
        c = json.loads(b)
        c["devices"][1]["maxInputPower"] = 400
        return json.dumps(c).encode()
    return b


z._get = get
log = []
z._say = lambda m: log.append(m)
z._data_dir = sys.argv[2]
z.STEP_PAUSE_S = 0
clock = {"m": 0}
z._now = lambda: (7, clock["m"], datetime.datetime(2026, 11, 29, clock["m"] // 60, clock["m"] % 60))


def run(minute):
    clock["m"] = minute
    with z._lock:
        z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
    z.tick()


run(14 * 60 + 50)                                    # Geraeteliste holen (Plan aus)
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [dict(base, chargePower=900)]})
check("Speichern: 900 W ueber groesstem maxInputPower abgelehnt", not ok and "maxInputPower" in (err or ""), err)
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [dict(base, chargePower=600)]})
check("Speichern: 600 W angenommen", ok, err)
z._rt["apply_now"] = False
run(14 * 60 + 58)
run(14 * 60 + 59)
sh.calls.clear()
run(15 * 60)
check("Start dev0 mit 600 W", {"zdmc_dev0_dischargeAllowed": 0, "zdmc_dev0_reverse": 0, "zdmc_dev0_inputLimit": 600} in sh.calls, sh.calls)
check("Start dev1 begrenzt auf 400 W", {"zdmc_dev1_dischargeAllowed": 0, "zdmc_dev1_reverse": 0, "zdmc_dev1_inputLimit": 400} in sh.calls, sh.calls)
check("je Geraet ein Aufruf", len(sh.calls) == 2)
st = z.state()
check("state: chargePower 600, chargeMax 800", st["chargePower"] == 600 and st["limits"]["chargeMax"] == 800 and st["limits"]["chargeMin"] == 50, st["limits"])
pre = json.dumps(sh.pre, sort_keys=True)
run(15 * 60 + 2)
sh.calls.clear()
# Leistung im laufenden Fenster aendern
ok, err = z.handle_post({"enabled": True, "excluded": [], "windows": [dict(base, chargePower=300)]})
run(15 * 60 + 5)
check("Aenderung: nur inputLimit je Geraet", sh.calls == [{"zdmc_dev0_inputLimit": 300}, {"zdmc_dev1_inputLimit": 300}], sh.calls)
check("laden weiter, Vorzustand unveraendert", sh.manual(0) and sh.manual(1) and json.dumps(sh.pre, sort_keys=True) == pre)
check("Log: Ladeleistung", any("Ladeleistung 300 W" in l for l in log))
sh.calls.clear()
for m in range(6, 12):
    run(15 * 60 + m)
check("danach nichts mehr geschrieben", sh.calls == [], sh.calls)
# gleiche Leistung erneut speichern: nichts
z.handle_post({"enabled": True, "excluded": [], "windows": [dict(base, chargePower=300)]})
run(15 * 60 + 12)
check("gleiche Leistung speichern: nichts geschrieben", sh.calls == [], sh.calls)
# Aenderung, die verloren geht -> wird nachgeholt
z.handle_post({"enabled": True, "excluded": [], "windows": [dict(base, chargePower=500)]})
sh.mode = "half"                                     # dev0: Aufruf bricht ab (1 Key, kommt aber an)
run(15 * 60 + 13)
sh.mode = None
sh.calls.clear()
run(15 * 60 + 14)
check("abgebrochene Aenderung: Rest nachgeholt, bereits angekommenes nicht doppelt",
      all(list(c.keys()) == ["zdmc_dev1_inputLimit"] or list(c.keys()) == ["zdmc_dev0_inputLimit"] for c in sh.calls)
      and sh.dev[0]["il"] == 500 and sh.dev[1]["il"] == 400, (sh.calls, sh.dev))
# Fensterende: beenden, Vorzustand zurueck
sh.calls.clear()
run(15 * 60 + 30)
check("Fensterende: beendet, Schalter wie vorher", not sh.manual(0) and not sh.manual(1)
      and sh.dev[0]["rv"] == 1 and sh.dev[1]["rv"] == 1, sh.dev)
# alter Plan ohne chargePower: Max je Geraet
z.handle_post({"enabled": True, "excluded": [], "windows": [{"from": "16:00", "to": "16:30", "days": [7], "mode": "charge"}]})
z._rt["apply_now"] = False
run(15 * 60 + 58)
run(15 * 60 + 59)
sh.calls.clear()
run(16 * 60)
check("ohne chargePower: Max je Geraet (800/400)",
      sh.dev[0]["il"] == 800 and sh.dev[1]["il"] == 400, sh.dev)
print("\n%d Fehler" % fails)

sys.exit(1 if fails else 0)
