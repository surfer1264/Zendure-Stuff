"""6.8.0: Spannungssperre des Watchdogs im Entladefenster ist kein Eingriff
von Hand. zendash ab 4.7.0 meldet in config_api, wer gesperrt hat (daBy).
Fall aus einer Nutzermeldung: Wechsel gesperrt -> Nulleinspeisung, danach
sperrt zendash wegen Unterspannung, der Plan zeigte "von Hand"."""
import sys
sys.path.insert(0, sys.argv[1])
import zeitplan as z

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


plan = {"enabled": True, "excluded": [], "windows": []}


def cfg(da, by=None):
    d = {"id": 0, "label": "SF0", "watch": True, "dischargeAllowed": da, "reverse": True, "inputLimit": 0}
    if by is not None:
        d["daBy"] = by
    return {"watchdog": {"enabled": True, "minVoltWarn": 2.9, "minVoltReset": 3.1}, "devices": [d]}


def st(mv):
    return {"hubs": [{"id": 0, "soc": 25, "socLimit": 0, "online": True, "minVol": mv}]}


def start(mv=325):
    rt = {}
    z.evaluate(plan, cfg(True), st(mv), True, True, rt)          # Wechsel: frei
    return rt


# 1) Watchdog sperrt (daBy volt): Spannungssperre, kein "von Hand", keine Freigabe
rt = start()
notes = []
w = z.evaluate(plan, cfg(False, "volt"), st(285), True, False, rt, (), notes)
check("Spannungssperre erkannt", rt[0]["pending"] == "lock" and rt[0]["owned"] and w == {}, rt[0])
check("eine Protokollzeile", [k for _i, k, _n in notes] == ["voltlock"], notes)
print("    " + z.note_text(cfg(False), 0, "voltlock", 0))

notes = []
w = z.evaluate(plan, cfg(False, "volt"), st(305), True, False, rt, (), notes)
check("3,05 V: gesperrt, still", w == {} and rt[0]["pending"] == "lock" and not notes, (rt[0], notes))
w = z.evaluate(plan, cfg(False, "volt"), st(315), True, False, rt)
check("3,15 V im Fenster: KEINE Freigabe", w == {} and rt[0]["pending"] == "lock", (w, rt[0]))

# 2) Spannung schon erholt, wenn der Plan prueft: dank daBy trotzdem Spannungssperre
rt = start()
z.evaluate(plan, cfg(False, "volt"), st(320), True, False, rt)
check("erholt auf 3,20 V vor der Pruefung: trotzdem Spannungssperre", rt[0]["pending"] == "lock" and rt[0]["owned"], rt[0])

# 3) von Hand freigegeben: Plan wieder zustaendig
w = z.evaluate(plan, cfg(True), st(320), True, False, rt)
check("von Hand frei: Plan zustaendig", w == {} and not rt[0]["pending"] and rt[0]["owned"] and rt[0]["reason"] is None, rt[0])

# 4) naechster Wechsel: Freigabe wie immer nur ueber minVoltReset
rt = start()
z.evaluate(plan, cfg(False, "volt"), st(290), True, False, rt)
w = z.evaluate(plan, cfg(False, "volt"), st(300), True, True, rt)
check("Wechsel bei 3,00 V: wartet auf Zellspannung", w == {} and rt[0]["pending"] is True, rt[0])
w = z.evaluate(plan, cfg(False, "volt"), st(315), True, False, rt)
check("danach 3,15 V: Freigabe", w == {0: 1}, (w, rt[0]))

# 5) andere Gruende: wie bisher
for by, name in (("ext", "extern"), (None, "ohne Angabe (zendash < 4.7.0)"), ("plan", "Zeitplan")):
    rt = start()
    for k in range(3):
        z.evaluate(plan, cfg(False, by), st(330), True, False, rt)
    check("%s: nach 3 Pruefungen 'von Hand'" % name, rt[0]["reason"] == "hand", rt[0])
rt = start()
z.evaluate(plan, cfg(False, "dash"), st(330), True, False, rt, (), [], (), {0})
check("Dashboard: sofort 'von Hand'", rt[0]["reason"] == "hand", rt[0])

# 6) Gesperrtes Fenster: Spannungssperre passt zum Plan, nichts zu tun
rt = {}
w = z.evaluate(plan, cfg(False, "volt"), st(285), False, True, rt)
check("gesperrtes Fenster: nichts zu schreiben", w == {} and rt[0]["owned"] and not rt[0]["pending"], rt[0])

# 7) Anzeige
with z._lock:
    z._rt.update({"cfg": cfg(False, "volt"), "status": st(285), "charge": {}, "prev_key": "zero",
                  "devices": {0: {"owned": True, "pending": "lock", "reason": None, "want": None}}})
z.PLAN = {"enabled": True, "outside": "zero", "windows": [{"from": "00:00", "to": "23:59", "days": [1, 2, 3, 4, 5, 6, 7],
                                                           "mode": "zero"}], "excluded": [],
          "minSoc": {"enabled": False, "values": [15] * 12}, "calib": z.calib_default()}
s = z.state()
check("state: voltlock und daBy", s["devices"][0]["state"] == "voltlock" and s["devices"][0]["daBy"] == "volt", s["devices"])

# 8) Schreiben des Plans traegt by=plan
sent = []
z._get = lambda ep, q, to: (sent.append(q), b'{"success":true}')[1]
z._send({"zdmc_dev0_dischargeAllowed": 0})
check("kvs_set_api mit by=plan", sent and sent[0].endswith("&by=plan"), sent)

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
