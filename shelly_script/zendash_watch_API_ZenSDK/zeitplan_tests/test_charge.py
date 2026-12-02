import sys, json
sys.path.insert(0, sys.argv[1])
import zeitplan as z

fails = 0
def check(name, cond):
    global fails
    print(("OK   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1

def dev(i, da=True, rv=True, il=0, mip=800, watch=True):
    return {"id": i, "label": "dev%d" % i, "dischargeAllowed": da, "reverse": rv, "inputLimit": il,
            "maxInputPower": mip, "watch": watch}

def cfg(*devs):
    return {"watchdog": {"enabled": True, "minVoltReset": 3.1}, "dischargeFixed": 0, "devices": list(devs)}

def st(*hubs):
    return {"hubs": [dict(id=i, soc=s, socLimit=sl, online=True, minVol=330) for i, s, sl in hubs]}

plan = {"enabled": True, "excluded": [], "windows": []}

def ec_n(*a):
    """ab 6.6.1: "laedt nicht mehr" erst nach CONFIRM_N Pruefungen"""
    for k in range(z.CONFIRM_N - 1):
        r = z.evaluate_charge(*a)
        rc_ = a[6]
        check("  Pruefung %d: bleibt beim Plan" % (k + 1), not r[2] and not any(v["st"] == "done" and v.get("gone") for v in rc_.values()))
    return z.evaluate_charge(*a)

# --- Validierung
p, e = z.validate({"enabled": True, "windows": [{"from": "05:00", "to": "06:00", "days": [1], "mode": "charge", "soc": 30}]})
check("validate charge soc", p and p["windows"][0] == {"from": "05:00", "to": "06:00", "days": [1], "mode": "charge", "soc": 30})
p, e = z.validate({"enabled": True, "windows": [{"from": "05:00", "to": "06:00", "days": [1], "mode": "charge"}]})
check("validate charge ohne soc", p and "soc" not in p["windows"][0])
p, e = z.validate({"enabled": True, "windows": [{"from": "05:00", "to": "06:00", "days": [1], "mode": "charge", "soc": 100}]})
check("validate soc 100 abgelehnt", p is None)
p, e = z.validate({"enabled": True, "windows": [{"from": "05:00", "to": "07:00", "days": [1], "mode": "charge"},
                                                {"from": "06:00", "to": "08:00", "days": [1], "mode": "zero"}]})
check("Ueberlappung Laden/Entladen abgelehnt", p is None and "ueberschneiden" in e)
p, e = z.validate({"enabled": True, "windows": [{"from": "05:00", "to": "06:00", "days": [1], "mode": "charge"},
                                                {"from": "06:00", "to": "08:00", "days": [1], "mode": "zero"}]})
check("anschliessend erlaubt", p is not None)
pl = p
check("mode_at charge", z.mode_at(pl, 1, 330) == ("charge", 0, 0))
check("allowed_at charge = False", z.allowed_at(pl, 1, 330) is False)
check("allowed_at zero = True", z.allowed_at(pl, 1, 400) is True)
check("next_change im Ladefenster", z.next_change(pl, 1, 330) == (360, 0))

# --- Fensterbeginn: Start mit maxInputPower
rc = {}
c = cfg(dev(0), dev(1, mip=1200))
s, stp, re = z.evaluate_charge(c, st((0, 40, 0), (1, 20, 0)), ("charge", 30), True, False, {0, 1}, rc)
check("SoC 40 >= Ziel 30: kein Start", 0 not in s and rc[0]["st"] == "done")
check("SoC 20 < 30: Start mit 1200 W", s == {1: 1200} and rc[1]["st"] == "wait")
data = z.dev_data(1, z.start_fields(s[1]))
check("Startaufruf wie Dashboard", list(data.items()) == [
    ("zdmc_dev1_dischargeAllowed", 0), ("zdmc_dev1_reverse", 0), ("zdmc_dev1_inputLimit", 1200)])
check("Vorzustand vor Startversuch gemerkt", rc[1].get("pre") == {"da": True, "rv": True})

# Start erfolgreich -> run
rc[1]["st"] = "run"
c = cfg(dev(0, da=False), dev(1, da=False, rv=False, il=1200, mip=1200))
s, stp, re = z.evaluate_charge(c, st((0, 40, 0), (1, 25, 0)), ("charge", 30), False, False, {0, 1}, rc)
check("laeuft, Ziel noch nicht erreicht", not s and not stp and rc[1]["st"] == "run")
s, stp, re = z.evaluate_charge(c, st((0, 40, 0), (1, 30, 0)), ("charge", 30), False, False, {0, 1}, rc)
check("Ziel erreicht: Stopp mit Entladesperre", stp == {1: {"inputLimit": 0, "dischargeAllowed": 0}} and rc[1]["st"] == "stop")
check("Stoppaufruf", list(z.dev_data(1, stp[1]).items()) == [("zdmc_dev1_inputLimit", 0), ("zdmc_dev1_dischargeAllowed", 0)])
# Bestaetigt (zendash hat Vorzustand hergestellt)
c = cfg(dev(0, da=False), dev(1, da=False, rv=True, il=0, mip=1200))
s, stp, re = ec_n(c, st((0, 40, 0), (1, 31, 0)), ("charge", 30), False, False, {0, 1}, rc)
check("Stopp bestaetigt -> done + reedge", rc[1]["st"] == "done" and re == {1} and not stp)
s, stp, re = z.evaluate_charge(c, st((0, 40, 0), (1, 20, 0)), ("charge", 30), False, False, {0, 1}, rc)
check("done: kein Neustart im selben Fenster", not s and rc[1]["st"] == "done")

# --- Ohne Ziel: Fensterende beendet, danach Entladefenster -> ohne Sperre
rc = {0: {"st": "run"}}
c = cfg(dev(0, da=False, rv=False, il=800))
s, stp, re = z.evaluate_charge(c, st((0, 60, 0)), ("charge", 0), False, False, {0}, rc)
check("ohne Ziel: SoC 60 laedt weiter", rc[0]["st"] == "run" and not stp)
s, stp, re = z.evaluate_charge(c, st((0, 70, 0)), ("zero", 0), True, False, {0}, rc)
check("Fensterende -> Entladefenster: Stopp ohne Sperre", stp == {0: {"inputLimit": 0}} and rc[0]["st"] == "stop")
c2 = cfg(dev(0, da=False, rv=True, il=0))
s, stp, re = ec_n(c2, st((0, 70, 0)), ("zero", 0), False, False, {0}, rc)
check("bestaetigt ausserhalb: rc leer + reedge", rc == {} and re == {0})
rt = {0: {"owned": False, "pending": False, "reason": "manual", "want": None}}
w = z.evaluate(plan, c2, st((0, 70, 0)), True, False, rt, re)
check("reedge -> Entladeplan gibt frei", w == {0: 1})

# Fensterende -> Sperre: Stopp mit Entladesperre
rc = {0: {"st": "run"}}
s, stp, re = z.evaluate_charge(c, st((0, 70, 0)), ("locked", 0), True, False, {0}, rc)
check("Fensterende -> gesperrt: Stopp mit Sperre", stp == {0: {"inputLimit": 0, "dischargeAllowed": 0}})

# --- socLimit 1: zendash Auto-Stop, Plan bestaetigt nur
rc = {0: {"st": "run"}}
c3 = cfg(dev(0, da=True, rv=True, il=0))
s, stp, re = z.evaluate_charge(c3, st((0, 100, 1)), ("charge", 0), False, False, {0}, rc)   # voll: sofort
check("Auto-Stop erkannt: done, kein Schreiben", rc[0]["st"] == "done" and not stp and re == {0})
rt = {0: {"owned": False, "pending": False, "reason": "manual", "want": None}}
w = z.evaluate(plan, c3, st((0, 100, 1)), False, False, rt, re)
check("voll im Ladefenster: Freigabe bleibt (PV)", w == {} and rt[0]["reason"] == "full")

# --- voll beim Start / manuell laeuft schon
rc = {}
s, stp, re = z.evaluate_charge(cfg(dev(0)), st((0, 98, 1)), ("charge", 0), True, False, {0}, rc)
check("voll bei Beginn: kein Start", not s and rc[0]["st"] == "done")
rc = {}
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=False, il=400)), st((0, 50, 0)), ("charge", 0), True, False, {0}, rc)
check("manuell bei Beginn: in Ruhe lassen", not s and rc[0]["st"] == "done")
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=False, il=400)), st((0, 50, 0)), ("locked", 0), True, False, {0}, rc)
check("fremdes manuelles Laden am Ende nicht beenden", not stp and rc == {})

# --- Abbruch von Hand
rc = {0: {"st": "run"}}
s, stp, re = ec_n(cfg(dev(0, da=True, rv=True, il=0)), st((0, 50, 0)), ("charge", 0), False, False, {0}, rc)
check("von Hand beendet: done, kein Neustart", rc[0]["st"] == "done" and not s and re == {0})

# --- offline bei Beginn, spaeter online
rc = {}
hs = {"hubs": [{"id": 0, "soc": 20, "socLimit": 0, "online": False}]}
s, stp, re = z.evaluate_charge(cfg(dev(0)), hs, ("charge", 0), True, False, {0}, rc)
check("offline: wartet", not s and rc[0]["st"] == "wait")
s, stp, re = z.evaluate_charge(cfg(dev(0)), st((0, 20, 0)), ("charge", 0), False, False, {0}, rc)
check("wieder online: Start", s == {0: 800})

# --- Neustart mitten im Fenster
rc = {}
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=False, il=800), dev(1)), st((0, 50, 0), (1, 20, 0)),
                               ("charge", 60), False, True, {0, 1}, rc)
check("Neustart: laufendes uebernommen, keins gestartet", rc[0]["st"] == "run" and rc[1]["st"] == "done" and not s)

# --- Plan aus / Geraet folgt nicht mehr
rc = {0: {"st": "run"}}
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=False, il=800)), None, None, False, False, set(), rc)
check("Plan aus: eigenes Laden beenden ohne Sperre", stp == {0: {"inputLimit": 0}})
rc = {0: {"st": "run"}}
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=False, il=800)), st((0, 50, 0)), ("charge", 0), False, False, set(), rc)
check("folgt nicht mehr: beenden", stp == {0: {"inputLimit": 0}})

# --- Watchdog aus: follow leer
check("follow_ids Watchdog aus", z.follow_ids(plan, {"watchdog": {"enabled": False}, "devices": [dev(0)]}) == set())
check("follow_ids excluded/watch", z.follow_ids({"excluded": [1]}, cfg(dev(0), dev(1), dev(2, watch=False))) == {0})

# --- Ladefenster -> Ladefenster mit anderem Ziel: weiterladen
rc = {0: {"st": "run"}}
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=False, il=800)), st((0, 55, 0)), ("charge", 80), True, False, {0}, rc)
check("Ladefenster -> Ladefenster: weiter", rc[0]["st"] == "run" and not stp and not s)

# --- Fix-Leistung im Ladefenster = 0
fx = {"owned": True, "want": None}
check("Fix im Ladefenster 0", z.evaluate_fixed({"dischargeFixed": 300}, ("charge", 0), True, fx, True) == 0)

# --- Texte
check("mode_text", z.mode_text(("charge", 80)) == "Laden bis 80 %" and z.mode_text(("charge", 0)) == "Laden")

# --- 6.2.1: Antwort auf den Start verloren, Geraet laedt aber
rc = {}
st20 = st((0, 20, 0))
s, stp, re = z.evaluate_charge(cfg(dev(0)), st20, ("charge", 60), True, False, {0}, rc)
check("6.2.1 Start versucht", s == {0: 800} and "pre" in rc[0])
man = cfg(dev(0, da=False, rv=False, il=800))
s, stp, re = z.evaluate_charge(man, st20, ("charge", 60), False, False, {0}, rc)
check("6.2.1 laedt nach Versuch -> gilt als Plan-Start", rc[0]["st"] == "run" and not s)
s, stp, re = z.evaluate_charge(man, st((0, 60, 0)), ("charge", 60), False, False, {0}, rc)
check("6.2.1 Ziel greift", stp == {0: {"inputLimit": 0, "dischargeAllowed": 0}})
rc = {0: {"st": "wait", "pre": {"da": True, "rv": True}}}
s, stp, re = z.evaluate_charge(man, st20, ("locked", 0), True, False, {0}, rc)
check("6.2.1 verlorene Antwort + gleich Fensterende -> beenden", stp == {0: {"inputLimit": 0, "dischargeAllowed": 0}})
# --- 6.2.1: Start nur teilweise angekommen
rc = {0: {"st": "wait", "pre": {"da": True, "rv": True}}}
half = cfg(dev(0, da=False, rv=False, il=0))
s, stp, re = z.evaluate_charge(half, st20, ("charge", 60), False, False, {0}, rc)
check("6.2.1 halb: im Fenster neuer Startversuch", s == {0: 800} and rc[0]["pre"] == {"da": True, "rv": True})
s, stp, re = z.evaluate_charge(half, st20, ("zero", 0), True, False, {0}, rc)
check("6.2.1 halb + Fensterende: reverse zurueck, da dem Plan", stp == {0: {"reverse": 1}} and rc[0]["st"] == "fix")
s, stp, re = z.evaluate_charge(half, st20, ("zero", 0), False, False, {0}, rc)
check("6.2.1 fix wiederholt, solange nicht zurueck", stp == {0: {"reverse": 1}})
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=True)), st20, ("zero", 0), False, False, {0}, rc)
check("6.2.1 fix erledigt", rc == {} and not stp)
rc = {0: {"st": "wait", "pre": {"da": True, "rv": False}}}
s, stp, re = z.evaluate_charge(cfg(dev(0, da=False, rv=False, il=0)), None, None, False, False, set(), rc)
check("6.2.1 halb + Plan aus: da aus Vorzustand", stp == {0: {"dischargeAllowed": 1}})
rc = {0: {"st": "wait", "pre": {"da": False, "rv": True}}}
s, stp, re = z.evaluate_charge(half, st((0, 65, 0)), ("charge", 60), False, False, {0}, rc)
check("6.2.1 halb + Ziel schon erreicht: zuruecksetzen", stp == {0: {"reverse": 1}} and rc[0]["st"] == "fix")
rc = {}
s, stp, re = z.evaluate_charge(cfg(dev(0)), {"hubs": [{"id": 0, "soc": 20, "online": False}]}, ("charge", 0), True, False, {0}, rc)
check("6.2.1 offline: noch kein Versuch, kein pre", "pre" not in rc[0])

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
