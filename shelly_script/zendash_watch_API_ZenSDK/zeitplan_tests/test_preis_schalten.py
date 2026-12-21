"""8.8.0: Strompreis schaltet ueber den Zeitplan - drei Geraete, zendash nachgebildet.

  1) Einschalten, Laden (Aufteilung), Warten, Entladen, Minute Standby
  2) "ausgenommen" gilt nicht, watch:false bleibt unberuehrt, Fenster ruhen
  3) Eingriff von Hand (Dashboard und Home Assistant) pausiert alle Geraete
  4) kein Eingriff: voller Akku, Spannungssperre, offline, Reserve
  5) Schalten aus: aufraeumen, danach Zeitplan
  6) Neustart, Schreibfehler, Teilerfolg, Kalibrierung
  7) preise.steuerung(): Betriebsart, Rueckfall, altes "Schalten"
  8) Zustand fuer die Seiten, Pause fortsetzen
"""
import datetime as dt
import json
import os
import sys
from urllib.parse import parse_qs

sys.dont_write_bytecode = True
MOD, DATA = sys.argv[1], sys.argv[2]
sys.path.insert(0, MOD)
import importlib  # noqa: E402
import zeitplan as z  # noqa: E402
import preise as p  # noqa: E402

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)))
    if not cond:
        fails += 1


class Shelly:
    """KVS und Vorzustand wie zendash (Laden beenden stellt die Schalter her)."""
    def __init__(self):
        self.dev = {i: {"da": 1, "rv": 1, "il": 0, "mip": m, "watch": w, "soc": 40, "sl": 0, "mv": 330,
                        "on": True, "by": None, "ms": 100}
                    for i, m, w in ((0, 800, True), (1, 2400, True), (2, 800, True), (3, 800, False))}
        self.fix, self.pre, self.calls, self.fehler, self.halb = 0, {}, [], 0, 0
        self.wd = True

    def man(self, i):
        d = self.dev[i]
        return not d["da"] and not d["rv"] and d["il"] > 0

    def setze(self, data, by=None):
        for k, v in data.items():
            if k == "zdmc_dischargeFixed":
                self.fix = int(v)
                continue
            i, f = int(k[8]), k[10:]
            war = self.man(i)
            if f == "inputLimit" and int(v) == 0 and war:
                r = self.pre.pop(i, None) or {"da": 1, "rv": 1}
                self.dev[i].update(il=0)
                if "zdmc_dev%d_dischargeAllowed" % i not in data:
                    self.dev[i]["da"] = r["da"]
                if "zdmc_dev%d_reverse" % i not in data:
                    self.dev[i]["rv"] = r["rv"]
                continue
            if f == "dischargeAllowed" and "zdmc_dev%d_reverse" % i in data:
                self.pre[i] = {"da": self.dev[i]["da"], "rv": self.dev[i]["rv"]}
            self.dev[i][{"dischargeAllowed": "da", "reverse": "rv", "inputLimit": "il"}[f]] = int(v)
            if f == "dischargeAllowed":
                self.dev[i]["by"] = by

    def get(self, ep, query, timeout):
        if ep == "config_api":
            return json.dumps({"watchdog": {"enabled": self.wd, "minVoltReset": 3.1}, "dischargeFixed": self.fix,
                               "dischargeStartupPower": 40, "devices": [
                {"id": i, "label": "SF%d" % i, "watch": d["watch"], "maxInputPower": d["mip"], "maxOutput": 800,
                 "minSoc": 15, "maxSoc": d["ms"], "dischargeAllowed": bool(d["da"]), "reverse": bool(d["rv"]),
                 "inputLimit": d["il"], "daBy": None if d["da"] else d["by"]} for i, d in self.dev.items()]}).encode()
        if ep == "status_api":
            return json.dumps({"hubs": [{"id": i, "soc": d["soc"], "socLimit": d["sl"], "online": d["on"],
                                         "minVol": d["mv"]} for i, d in self.dev.items()]}).encode()
        data = json.loads(parse_qs(query)["data"][0])
        self.calls.append(data)
        if self.fehler:
            self.fehler -= 1
            raise OSError("Zeitablauf")
        if self.halb:                                # nur der erste Wert kommt an
            self.halb -= 1
            k = next(iter(data))
            self.setze({k: data[k]}, "plan")
            return b'{"success":false}'
        self.setze(data, "plan")
        return b'{"success":true}'

    def da(self):
        return [self.dev[i]["da"] for i in range(3)]

    def il(self):
        return [self.dev[i]["il"] if self.man(i) else 0 for i in range(3)]


log = []
uhr = {"t": dt.datetime(2026, 12, 21, 10, 0)}
z.STEP_PAUSE_S = 0
preis = {"m": None}                                  # None = aus, sonst {"mode": ...}


def frisch(plan=None, neu=True):
    """Neu gestarteter Proxy (Modul neu geladen); neu: ohne gespeicherten Zustand."""
    global z
    if neu:
        for f in os.listdir(DATA):
            os.remove(os.path.join(DATA, f))
    z = importlib.reload(z)
    z.STEP_PAUSE_S = 0
    z._say = log.append
    z._data_dir = DATA
    z._get = sh.get
    z._now = lambda: (uhr["t"].isoweekday(), uhr["t"].hour * 60 + uhr["t"].minute, uhr["t"])
    z._preis = lambda: preis["m"]
    if plan is not None:
        ok, err = z.handle_post(plan)
        assert ok, err
    else:
        z._load()
    z._cal_load()
    z._preis_load()


def takt(n=1):
    """n Minuten: je Minute ein Durchlauf mit frischen Werten."""
    for _ in range(n):
        uhr["t"] += dt.timedelta(minutes=1)
        with z._lock:
            z._rt["cfg_at"] = z._rt["status_at"] = 0.0
            z._rt["last_check"] = -1e9
        z.tick()


def soll(m):
    preis["m"] = None if m is None else {"mode": m, "bis": "2026-12-21T17:00+01:00"}


def dash(data):
    """Schalten im Dashboard ueber den Proxy."""
    from urllib.parse import quote
    sh.setze(data, "ext")
    z.feed_kvs("data=" + quote(json.dumps(data)), b'{"success":true}')


C, D, H = ("charge", 90, 3000), ("zero", 0), ("locked", 0)
AUS = {"enabled": False, "excluded": [], "windows": []}
ZP = {"enabled": True, "excluded": [2], "windows": [
    {"from": "00:01", "to": "23:59", "days": [1, 2, 3, 4, 5, 6, 7], "mode": "fixed", "power": 300}]}

# ---- 1) Wechsel -----------------------------------------------------------------
sh = Shelly()
frisch(AUS)
soll(None)
takt(3)
check("1a Preis aus, Plan aus: nichts geschrieben", sh.calls == [])
soll(D)
takt(2)
check("1b Uebernahme mit entladen: alles steht schon richtig", sh.calls == [] and z.preis_stand()["an"])
soll(H)
takt(1)
check("1c warten: alle ueberwachten gesperrt, in einem Aufruf", sh.da() == [0, 0, 0] and len(sh.calls) == 1, sh.calls)
check("1d watch:false bleibt unberuehrt", sh.dev[3]["da"] == 1)
soll(C)
takt(1)
check("1e warten -> laden: ohne Standby, 3000 W als 600 + 1800 + 600 W", sh.il() == [600, 1800, 600] and sum(sh.il()) == 3000, sh.il())
check("1f je Geraet ein eigener Aufruf", len(sh.calls) == 4 and all(len(c) == 3 for c in sh.calls[1:]), sh.calls)
n = len(sh.calls)
takt(5)
check("1g laeuft ruhig weiter", len(sh.calls) == n and sh.il() == [600, 1800, 600])
soll(D)
takt(1)
check("1h laden -> entladen: erst eine Minute Standby", sh.il() == [0, 0, 0] and sh.da() == [0, 0, 0], (sh.il(), sh.da()))
check("1i Netzladen (reverse) wiederhergestellt", [sh.dev[i]["rv"] for i in range(3)] == [1, 1, 1])
takt(2)
check("1j danach alle frei", sh.da() == [1, 1, 1])
soll(C)
takt(1)
check("1k entladen -> laden: Standby", sh.da() == [0, 0, 0] and sh.il() == [0, 0, 0])
takt(1)
check("1l danach laden", sh.il() == [600, 1800, 600])
sh.dev[1]["soc"] = 90
takt(2)
check("1m ein Geraet am Ziel: es stoppt, die anderen laden weiter", sh.il() == [600, 0, 600] and sh.da() == [0, 0, 0], (sh.il(), sh.da()))
soll(("charge", 90, 0))
sh.dev[1]["soc"] = 40
takt(2)
check("1n Leistung leer: jedes mit seinem Maximum", sh.il() == [800, 2400, 800], sh.il())
check("1o keine Pause ausgeloest", z.preis_stand()["pause"] is None)
check("1p Anteile: kleine Werte mindestens 50 W, Summe ueber Maximum = {}",
      z.preis_anteile(json.loads(sh.get("config_api", "", 1)), 100) == {0: 50, 1: 60, 2: 50}
      and z.preis_anteile(json.loads(sh.get("config_api", "", 1)), 4000) == {})

# ---- 2) Vorrang vor dem Zeitplan ------------------------------------------------
sh = Shelly()
frisch(ZP)
soll(None)
takt(2)
check("2a Zeitplan wie immer: Fix 300 W", sh.fix == 300)
soll(H)
takt(2)
check("2b Preis: Fenster ruht, Fix aus, auch das ausgenommene Geraet gesperrt", sh.fix == 0 and sh.da() == [0, 0, 0], (sh.fix, sh.da()))
st = z.state()
check("2c /schedule nennt den Preis", st["price"] and st["price"]["an"] and st["mode"] == "locked" and st["next"] is None
      and [d["state"] for d in st["devices"]] == ["locked", "locked", "locked", "nowatch"], [d["state"] for d in st["devices"]])
check("2d jetzt() nennt weiter das Fenster (kein Rueckkoppeln)", z.jetzt()["mode"] == "fixed" and z.jetzt()["window"])
soll(None)
takt(3)
check("2e Schalten aus: Zeitplan uebernimmt, ausgenommenes Geraet wieder frei", sh.fix == 300 and sh.da() == [1, 1, 1], (sh.fix, sh.da()))
check("2f Stand: Preis aus", z.preis_stand() is None and z.state()["mode"] == "fixed")

# ---- 3) Eingriff von Hand ---------------------------------------------------------
def fall(name, mode, tat, pruef, ha=False, minuten=1):
    global sh
    sh = Shelly()
    frisch(ZP)
    soll(mode)
    takt(3)
    if ha:
        sh.setze(tat, "ext")
    else:
        dash(tat)
    takt(minuten)
    vor = z.preis_stand()["pause"]
    takt(4)
    check(name, vor is not None and pruef(), (vor, sh.da(), sh.il(), sh.fix))


fall("3a warten, Entladen freigegeben: Geraet bleibt, andere frei", H, {"zdmc_dev0_dischargeAllowed": 1},
     lambda: sh.da() == [1, 1, 1] and z.preis_stand()["pause"]["art"] == "da" and z.preis_stand()["pause"]["id"] == 0)
fall("3b entladen, Entladen gesperrt: bleibt gesperrt, andere frei", D, {"zdmc_dev1_dischargeAllowed": 0},
     lambda: sh.da() == [1, 0, 1])
fall("3c Laden beendet: alle hoeren auf zu laden und werden frei", C, {"zdmc_dev1_inputLimit": 0},
     lambda: sh.il() == [0, 0, 0] and sh.da() == [1, 1, 1] and z.preis_stand()["pause"]["art"] == "ladeende")
LADEN = {"zdmc_dev2_dischargeAllowed": 0, "zdmc_dev2_reverse": 0, "zdmc_dev2_inputLimit": 400}
fall("3d von Hand geladen: laedt weiter, andere frei", H, LADEN,
     lambda: sh.il() == [0, 0, 400] and sh.da() == [1, 1, 0] and z.preis_stand()["pause"]["art"] == "laden")
fall("3e Fix-Leistung geaendert: bleibt stehen, alle frei", H, {"zdmc_dischargeFixed": 200},
     lambda: sh.fix == 200 and sh.da() == [1, 1, 1] and z.preis_stand()["pause"]["id"] is None)
fall("3f Home Assistant gibt frei: nach 3 Pruefungen", H, {"zdmc_dev0_dischargeAllowed": 1},
     lambda: sh.da() == [1, 1, 1], ha=True, minuten=3)
fall("3g Home Assistant laedt", D, LADEN, lambda: sh.il() == [0, 0, 400] and sh.da() == [1, 1, 0], ha=True, minuten=3)
fall("3h Home Assistant beendet Laden", C, {"zdmc_dev0_inputLimit": 0},
     lambda: sh.il() == [0, 0, 0] and sh.da() == [1, 1, 1], ha=True, minuten=3)
fall("3i Home Assistant aendert Fix-Leistung", D, {"zdmc_dischargeFixed": 500}, lambda: sh.fix == 500, ha=True, minuten=3)
n = len(sh.calls)
takt(20)
check("3j pausiert: weder Preis noch Fenster schalten", len(sh.calls) == n and sh.il() == [0, 0, 0] and sh.fix == 500)
frisch(neu=False)
takt(5)
check("3k Pause uebersteht den Neustart", len(sh.calls) == n and z.preis_stand()["pause"]["art"] == "fix")
st = z.state()
check("3l /schedule: pausiert", not st["active"] and st["devices"][0]["state"] == "pricepause" and st["mode"] is None)
check("3m fortsetzen", z.preis_weiter() == (True, None) and not z.preis_weiter()[0])
takt(1)
check("3n danach gilt der Preis sofort wieder, Fix zurueck auf 0", sh.fix == 0 and z.preis_stand()["an"], sh.fix)

# Pause endet beim naechsten Wechsel des Preisplans von selbst
sh = Shelly()
frisch(ZP)
soll(C)
takt(3)
dash({"zdmc_dev1_inputLimit": 0})
takt(3)
check("3t Pause merkt sich, was der Preis wollte", z.preis_stand()["pause"]["mode"] == "charge" and z.preis_stand()["bis"][11:16] == "17:00")
soll(("charge", 80, 1000))
takt(3)
check("3u gleiche Handlung, andere Leistung: weiter pausiert", z.preis_stand()["pause"] and sh.il() == [0, 0, 0])
preis["m"] = {"mode": H, "rueck": True}
takt(3)
check("3v Warten nur wegen fehlender Daten: weiter pausiert", z.preis_stand()["pause"] and sh.da() == [1, 1, 1])
frisch(neu=False)
takt(2)
check("3w Neustart: Pause und gemerkte Handlung bleiben", z.preis_stand()["pause"]["mode"] == "charge")
soll(H)
takt(1)
check("3x Wechsel: Pause beendet, alle folgen wieder", z.preis_stand()["pause"] is None and sh.da() == [0, 0, 0], sh.da())
takt(4)
check("3y keine neue Pause danach", z.preis_stand()["pause"] is None and z.preis_stand()["an"])
dash({"zdmc_dev0_dischargeAllowed": 1})
takt(3)
soll(C)
takt(1)
check("3z Wechsel zu laden: erst eine Minute Standby", sh.da() == [0, 0, 0] and sh.il() == [0, 0, 0], (sh.da(), sh.il()))
takt(1)
check("3z2 dann laden alle", sh.il() == [600, 1800, 600], sh.il())

sh = Shelly()
frisch(AUS)
soll(H)
takt(2)
soll(C)
takt(2)
dash({"zdmc_dev1_inputLimit": 0})
check("3r Vorzustand aus dem Warten: gesperrt", sh.da() == [0, 0, 0])
takt(4)
check("3s Laden beendet nach Warten: Sperre des Preises bleibt nicht stehen", sh.da() == [1, 1, 1] and sh.il() == [0, 0, 0]
      and z.preis_stand()["pause"]["id"] == 1, (sh.da(), sh.il()))

# Eingriff in derselben Minute wie ein Wechsel
sh = Shelly()
frisch(AUS)
soll(H)
takt(3)
dash({"zdmc_dev0_dischargeAllowed": 1})
soll(C)
takt(1)
check("3o Eingriff kurz vor dem Wechsel gewinnt", z.preis_stand()["pause"] is not None and sh.il() == [0, 0, 0] and sh.da() == [1, 1, 1],
      (z.preis_stand(), sh.il(), sh.da()))
check("3o2 Pause gilt gegen die neue Handlung, endet nicht sofort", z.preis_stand()["pause"]["mode"] == "charge")
z.preis_weiter()
sh.setze(LADEN, "ext")
takt(2)
check("3p fortsetzen uebernimmt auch manuelles Laden", z.preis_stand()["an"] and sh.il() == [600, 1800, 600], sh.il())
dash({"zdmc_dev0_dischargeAllowed": 0})
takt(2)
check("3q Eingabe ohne Aenderung am Stand ist kein Eingriff", z.preis_stand()["pause"] is None)

# ---- 4) kein Eingriff ---------------------------------------------------------------
sh = Shelly()
frisch(AUS)
soll(("charge", 0, 0))
takt(3)
sh.dev[0]["sl"] = 1
sh.setze({"zdmc_dev0_inputLimit": 0})                # zendash: Auto-Stop bei vollem Akku
takt(5)
check("4a Akku voll: keine Pause, bleibt gesperrt, andere laden", z.preis_stand()["pause"] is None and sh.il() == [0, 2400, 800]
      and sh.da() == [0, 0, 0], (z.preis_stand(), sh.il(), sh.da()))
sh.dev[1].update(soc=100, sl=0)
sh.setze({"zdmc_dev1_inputLimit": 0})                # voll, socLimit schon wieder 0
takt(5)
check("4b voll, socLimit zurueckgefallen: keine Pause", z.preis_stand()["pause"] is None)
soll(H)
takt(3)
check("4c voller Akku wartet auch (keine Freigabe wie im Zeitplan)", sh.da() == [0, 0, 0])
soll(D)
takt(3)
check("4d entladen", sh.da() == [1, 1, 1])
sh.dev[1].update(da=0, by="volt", mv=300)
takt(6)
check("4e Spannungssperre: keine Pause, bleibt gesperrt", z.preis_stand()["pause"] is None and sh.da() == [1, 0, 1])
sh.dev[2]["on"] = False
takt(6)
check("4f offline: keine Pause", z.preis_stand()["pause"] is None)
sh.dev[2]["on"] = True
soll(C)
takt(2)
sh.dev[0].update(on=False, da=1, rv=1, il=0)
takt(6)
check("4g laedt, geht offline: keine Pause", z.preis_stand()["pause"] is None)

# ---- 5) Schalten aus ------------------------------------------------------------------
sh = Shelly()
frisch(AUS)
soll(C)
takt(3)
soll(None)
takt(3)
check("5a aus beim Laden, ohne Zeitplan: beendet und frei", sh.il() == [0, 0, 0] and sh.da() == [1, 1, 1] and z.preis_stand() is None,
      (sh.il(), sh.da()))
n = len(sh.calls)
takt(10)
check("5b danach Ruhe", len(sh.calls) == n)
soll(H)
takt(3)
sh.dev[1]["mv"] = 300
soll(None)
takt(4)
check("5c Zellspannung zu niedrig: dieses Geraet noch nicht frei", sh.da() == [1, 0, 1], sh.da())
sh.dev[1]["mv"] = 330
takt(2)
check("5d Zellspannung erholt: frei", sh.da() == [1, 1, 1] and z.preis_stand() is None)
soll(H)
takt(3)
sh.fehler = 2
soll(None)
takt(5)
check("5e Schreiben scheitert zweimal: danach trotzdem frei", sh.da() == [1, 1, 1])
soll(H)
takt(3)
dash({"zdmc_dev0_dischargeAllowed": 1})
takt(2)
soll(None)
takt(2)
check("5f aus waehrend der Pause: Pause weg", z.preis_stand() is None and z._pr["pause"] is None)
soll(H)
takt(2)
check("5g wieder an: schaltet", sh.da() == [0, 0, 0] and z.preis_stand()["an"])

# ---- 6) Stoerungen --------------------------------------------------------------------
sh = Shelly()
frisch(AUS)
soll(C)
takt(3)
soll(H)                                              # waehrend der Proxy aus ist
frisch(neu=False)
takt(3)
check("6a Neustart: Entscheidung sofort, eigenes Laden beendet, keine Pause", sh.il() == [0, 0, 0] and sh.da() == [0, 0, 0]
      and z.preis_stand()["pause"] is None, (sh.il(), sh.da(), z.preis_stand()))
soll(C)
takt(3)
frisch(neu=False)
n = len(sh.calls)
takt(3)
check("6b Neustart beim Laden: laedt ohne Unterbrechung weiter", sh.il() == [600, 1800, 600] and len(sh.calls) == n, sh.calls[n:])
frisch(neu=False)
soll(None)
takt(4)
check("6c Neustart, Schalten inzwischen aus: aufgeraeumt", sh.il() == [0, 0, 0] and sh.da() == [1, 1, 1], (sh.il(), sh.da()))

preis["m"] = {"mode": None}
n = len(sh.calls)
frisch(ZP)
takt(5)
check("6d noch keine Entscheidung: auch das Fenster schaltet nicht", len(sh.calls) == n)
frisch(AUS)
sh = Shelly()
z._get = sh.get
soll(H)
takt(2)
sh.fehler = 1
soll(C)
takt(1)
check("6e ein Startaufruf verloren: die anderen laden", sorted(sh.il())[0] == 0 and sum(1 for v in sh.il() if v) == 2, sh.il())
takt(2)
check("6f naechste Minute nachgeholt", sh.il() == [600, 1800, 600] and z.preis_stand()["pause"] is None)
soll(H)
takt(2)
sh.halb = 1
soll(C)
takt(4)
check("6g Start nur teilweise angekommen: nachgeholt, keine Pause", sh.il() == [600, 1800, 600] and z.preis_stand()["pause"] is None, sh.il())
sh.wd = False
n = len(sh.calls)
takt(3)
check("6h Watchdog aus: eigenes Laden endet, sonst nichts", sh.il() == [0, 0, 0] and z.preis_stand()["noWd"], (sh.il(), z.preis_stand()))
sh.wd = True

sh = Shelly()
frisch(AUS)
soll(H)
takt(2)
z._cal["run"][1] = {"since": 1, "phase": "run"}      # Kalibrierung auf Geraet 1
sh.setze({"zdmc_dev1_dischargeAllowed": 0, "zdmc_dev1_reverse": 0, "zdmc_dev1_inputLimit": 2400})
takt(4)
check("6i Kalibrierung ist kein Eingriff und laeuft weiter", z.preis_stand()["pause"] is None and sh.il()[1] == 2400)
soll(C)
takt(2)
check("6j andere laden mit ihrem Anteil, Kalibrierung unveraendert", sh.il() == [600, 2400, 600], sh.il())
soll(H)
takt(2)
sh.setze({"zdmc_dev1_inputLimit": 0})
sh.dev[1]["da"] = 1
del z._cal["run"][1]
z._rt["calib_back"].add(1)
takt(2)
check("6k Kalibrierung fertig: Geraet folgt wieder dem Preis", sh.da() == [0, 0, 0] and z.preis_stand()["pause"] is None, sh.da())
z._cal["run"][1] = {"since": 1, "phase": "run"}
sh.setze({"zdmc_dev1_dischargeAllowed": 0, "zdmc_dev1_reverse": 0, "zdmc_dev1_inputLimit": 2400})
dash({"zdmc_dev0_dischargeAllowed": 1})
takt(3)
check("6l Pause waehrend der Kalibrierung: sie laeuft weiter", sh.il()[1] == 2400 and z.preis_stand()["raeum"])
sh.setze({"zdmc_dev1_inputLimit": 0})
del z._cal["run"][1]
z._rt["calib_back"].add(1)
takt(3)
check("6m danach auch dieses Geraet frei, aufgeraeumt", sh.da() == [1, 1, 1] and not z.preis_stand()["raeum"], sh.da())
with open(os.path.join(DATA, z.PREIS_FILE), "w") as fh:
    fh.write("{kaputt")
frisch(neu=False)
check("6n kaputte Zustandsdatei: startet ohne Pause", z._pr["pause"] is None)

# ---- 7) preise.steuerung ------------------------------------------------------------------
BASIS = {"enabled": True, "bzn": "DE-LU", "aufschlag_ct": 15, "mwst": 19}
p._say = log.append
p._data_dir = DATA
p.CFG = p.validate_config(dict(BASIS, plan={"aktiv": True}))[0]
T0 = p._now().replace(hour=12, minute=1, second=0, microsecond=0)
check("7a Schalten aus: None", p.steuerung(T0) is None)
p.CFG = p.validate_config(dict(BASIS, plan={"aktiv": True, "schalten": True, "ziel_soc": 90, "lade_w": 1500}))[0]
antwort = {"act": "h", "why": "noSoc"}
sl = lambda t: t.replace(minute=t.minute // 15 * 15).isoformat(timespec="minutes")
p.probe_decide = lambda now=None: {"t": now.isoformat(timespec="seconds"), "slot": sl(now), "b": 5.0, "e": 20.0, "x": {}, "zp": {},
                                   "wirkt": "preis", "abw": False, "schalten": True, "scharf": "an", **antwort}
nur = lambda d: {"mode": d["mode"]}
M = lambda m: T0 + dt.timedelta(minutes=m)
check("7b nach dem Start ohne Daten: noch nichts schalten", p.steuerung(M(0)) == {"mode": None} and p.steuerung(M(10)) == {"mode": None})
check("7c naechste Viertelstunde, Daten fehlen immer noch: warten", nur(p.steuerung(M(15))) == {"mode": ("locked", 0)})
antwort.update(act="c", why="calc")
check("7d laden mit Ziel und Leistung", nur(p.steuerung(M(30))) == {"mode": ("charge", 90, 1500)}, p.steuerung(M(30)))
antwort.update(act="h", why="noSoc")
check("7e Ladestand fehlt mitten in der Viertelstunde: laedt weiter", p.steuerung(M(40))["mode"][0] == "charge")
check("7f zur naechsten Viertelstunde: warten", nur(p.steuerung(M(45))) == {"mode": ("locked", 0)})
antwort.update(act="d", why="free")
check("7f2 Rueckfall ist gekennzeichnet", p.steuerung(M(46))["rueck"] is True)
check("7f3 naechster Wechsel", p._bis("c", (int(T0.replace(minute=0).timestamp()), ["c", "c", "d", "h"])) == p._iso(int(T0.replace(minute=0).timestamp()) + 2700)
      and p._bis("c", (0, ["c"])) is None and p._bis("c", None) is None)
check("7g entladen = Nulleinspeisung", nur(p.steuerung(M(60))) == {"mode": ("zero", 0)})
p.CFG["plan"].update(ziel_soc=100, lade_w=None)
antwort.update(act="c", why="calc")
check("7h Ziel 100 % = bis voll, Leistung leer = Maximum", nur(p.steuerung(M(75))) == {"mode": ("charge", 0, 0)})
check("7i Text im Log ohne wuerde", "laden - " in p.probe_text(p._probe["cur"]) and "wuerde" not in p.probe_text(p._probe["cur"])
      and "Schalten an" in p.probe_text(p._probe["cur"]), p.probe_text(p._probe["cur"]))
geweckt = []
p._wecken = lambda: geweckt.append(1)
ok, err = p.handle_config(dict(BASIS, plan={"aktiv": True, "schalten": True}))
check("7j Speichern weckt den Zeitplan", ok and geweckt == [1], err)
p.CFG = dict(p.CONFIG_DEFAULT, plan=dict(p.PLAN_DEFAULT))
p.laden(DATA, log.append)
check("7k mit 8.8.0 gespeichertes Schalten bleibt an", p.CFG["plan"]["schalten"] is True)
with open(os.path.join(DATA, p.CONFIG_FILE)) as fh:
    roh = json.load(fh)
del roh["schaltet"]                                  # wie von 8.7.5 gespeichert
with open(os.path.join(DATA, p.CONFIG_FILE), "w") as fh:
    json.dump(roh, fh)
p.laden(DATA, log.append)
check("7l altes Schalten ohne Funktion wird beim Update nicht scharf", p.CFG["plan"]["schalten"] is False and p.CFG["plan"]["aktiv"] is True)
p._dev["list"] = None
p.feed_config(json.dumps({"devices": [{"id": i, "minSoc": 10, "maxSoc": 100, "maxInputPower": 800, "watch": i != 1} for i in range(3)]}).encode())
check("7m Rechnung nur mit ueberwachten Geraeten", [d["id"] for d in p._dev["list"]] == [0, 2])
p.feed_config(json.dumps({"devices": [{"id": 0, "minSoc": 10, "maxSoc": 100, "maxInputPower": 800, "watch": False}]}).encode())
check("7n keins ueberwacht: Vorschau trotzdem", len(p._dev["list"]) == 1)

check("8  keine Fehler im Ablauf geloggt", not [x for x in log if "Fehler im" in x or "keine Entscheidung (" in x],
      [x for x in log if "Fehler im" in x][:3])
sys.exit(1 if fails else 0)
