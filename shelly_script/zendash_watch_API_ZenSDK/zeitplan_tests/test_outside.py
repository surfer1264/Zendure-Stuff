import sys, json, datetime
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_outside.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("  " + str(info) if info else ""))
    if not cond:
        fails += 1


ALL = [1, 2, 3, 4, 5, 6, 7]
WIN = [{"from": "15:00", "to": "15:30", "days": ALL, "mode": "charge", "soc": 90},
       {"from": "16:00", "to": "16:30", "days": ALL, "mode": "locked"},
       {"from": "17:00", "to": "17:30", "days": ALL, "mode": "fixed", "power": 300}]

# ---------- reine Funktionen ----------
p, e = z.validate({"enabled": True, "excluded": [], "windows": WIN})
check("alter Plan ohne outside: gesperrt", e is None and p["outside"] == "locked", e)
check("ausserhalb gesperrt (Standard)", z.effective_mode(p, 7, 14 * 60) == ("locked", 0))
p, e = z.validate({"enabled": True, "outside": "zero", "excluded": [], "windows": WIN})
check("outside zero gueltig", e is None and p["outside"] == "zero", e)
check("outside ungueltig abgelehnt", z.validate({"enabled": True, "outside": "fix", "excluded": [], "windows": []})[0] is None)
check("ausserhalb Nulleinspeisung", z.effective_mode(p, 7, 14 * 60) == ("zero", 0))
check("Fenster gesperrt", z.effective_mode(p, 7, 16 * 60 + 10) == ("locked", 0))
check("Fenster fix", z.effective_mode(p, 7, 17 * 60 + 10) == ("fixed", 300))
check("Wechselminute Nulleinspeisung -> Laden gesperrt", z.effective_mode(p, 7, 15 * 60) == ("locked", 0))
check("Wechselminute Laden -> Nulleinspeisung gesperrt", z.effective_mode(p, 7, 15 * 60 + 30) == ("locked", 0))
check("danach Nulleinspeisung", z.effective_mode(p, 7, 15 * 60 + 31) == ("zero", 0))
check("naechster Wechsel aus Nulleinspeisung", z.next_change(p, 7, 14 * 60) == (15 * 60, 0), z.next_change(p, 7, 14 * 60))
check("describe nennt sonst Nulleinspeisung", "sonst Nulleinspeisung" in z.describe(p) and "gesperrt" in z.describe(p), z.describe(p))
check("leerer Plan mit Nulleinspeisung: nicht aktiv",
      not z.plan_active(z.validate({"enabled": True, "outside": "zero", "excluded": [], "windows": []})[0]))

# ---------- Ablauf mit Mock ----------
sh = Shelly(2)
z._get = sh.get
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


def da():
    return [sh.dev[0]["da"], sh.dev[1]["da"]]


run(14 * 60 + 40)
ok, err = z.handle_post({"enabled": True, "outside": "zero", "excluded": [], "windows": WIN})
check("Speichern mit outside zero", ok, err)
run(14 * 60 + 41)
check("ausserhalb Nulleinspeisung: Entladen frei", da() == [1, 1], sh.dev)
for m in range(42, 60):
    run(14 * 60 + m)
run(15 * 60)
check("15:00 Wechselminute: gesperrt", da() == [0, 0], sh.dev)
run(15 * 60 + 1)
check("15:01 Laden gestartet", sh.manual(0) and sh.manual(1), sh.dev)
for m in range(2, 30):
    run(15 * 60 + m)
run(15 * 60 + 30)
check("15:30 Laden beendet", not sh.manual(0) and not sh.manual(1), sh.dev)
run(15 * 60 + 31)
check("15:31 Nulleinspeisung: Entladen frei", da() == [1, 1], sh.dev)
for m in range(32, 60):
    run(15 * 60 + m)
run(16 * 60)
check("16:00 Fenster gesperrt: Entladen aus", da() == [0, 0], sh.dev)
for m in range(1, 30):
    run(16 * 60 + m)
run(16 * 60 + 30)
check("16:30 wieder Nulleinspeisung: Entladen frei", da() == [1, 1], sh.dev)
# Umschalten auf "ausserhalb gesperrt"
ok, err = z.handle_post({"enabled": True, "outside": "locked", "excluded": [], "windows": WIN})
run(16 * 60 + 40)
check("outside locked: ausserhalb gesperrt", da() == [0, 0], sh.dev)
st = z.state()
check("state: plan.outside und mode", st["plan"]["outside"] == "locked" and st["mode"] == "locked", (st["plan"].get("outside"), st["mode"]))
print("\n%d Fehler" % fails)

sys.exit(1 if fails else 0)
