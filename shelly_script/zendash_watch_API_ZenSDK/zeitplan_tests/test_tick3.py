import sys, json
sys.path.insert(0, sys.argv[1])
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]
import zeitplan as z
exec(open(__file__.replace("test_tick3.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0
def check(name, cond):
    global fails
    print(("OK   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1

sh = Shelly(1)
z._get = sh.get
z._say = lambda m: None
z._data_dir = sys.argv[2]
z.STEP_PAUSE_S = 0
clock = {"d": 7, "m": 0}
z._now = lambda: (clock["d"], clock["m"], None)
def run(minute):
    clock["m"] = minute
    with z._lock:
        z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
    z.tick()

z.handle_post({"enabled": True, "excluded": [], "windows": [
    {"from": "15:00", "to": "15:10", "days": [7], "mode": "charge"}]})
z._rt["apply_now"] = False
run(14 * 60 + 58)
run(14 * 60 + 59)
run(15 * 60)
check("Fenster: laedt", sh.manual(0))
run(15 * 60 + 10)
check("Fensterende: beendet", not sh.manual(0))
# Nutzer startet sofort manuelles Laden im Dashboard (zendash fuettert feed_kvs)
q = "data=" + json.dumps({"zdmc_dev0_dischargeAllowed": 0, "zdmc_dev0_reverse": 0, "zdmc_dev0_inputLimit": 800})
sh.get("kvs_set_api", q, 5)
for m in range(11, 20):
    run(15 * 60 + m)
check("manuelles Laden nach dem Fenster laeuft weiter", sh.manual(0))
check("Plan hat nichts mehr geschrieben", len([c for c in sh.calls if "zdmc_dev0_inputLimit" in c and c["zdmc_dev0_inputLimit"] == 0]) == 1)

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
