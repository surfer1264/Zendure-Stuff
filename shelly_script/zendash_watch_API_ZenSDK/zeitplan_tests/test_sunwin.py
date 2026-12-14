"""Sonnenfenster (ab 7.9.0): Start/Ende zu Sonnenaufgang bzw. -untergang,
genau ein Fenster, Nachtfenster und (ab 7.9.1) Fenster am selben Tag, die an
manchen Tagen entfallen, Versatz, Ersatzzeiten 06:00/18:00.
Standort: Mock-Koordinaten (Mitte Deutschland), kein Netz."""
import sys, datetime
sys.path.insert(0, sys.argv[1])
import zeitplan as z
exec(open(__file__.replace("test_sunwin.py", "test_tick2_mock.py"), encoding="utf-8").read())

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("  " + str(info) if info else ""))
    if not cond:
        fails += 1


ALL = [1, 2, 3, 4, 5, 6, 7]
LAT, LON = 51.0, 10.0                      # Mock-Standort
WINTER = datetime.date(2026, 12, 14)       # Montag
SUMMER = datetime.date(2026, 6, 22)        # Montag


def v(*wins, outside="locked"):
    return z.validate({"enabled": True, "outside": outside, "excluded": [], "windows": list(wins)})


def win(f, t, mode="zero", **kw):
    w = {"from": f, "to": t, "days": ALL, "mode": mode}
    w.update(kw)
    return w


# ---------- validate (ab 7.9.1 ohne 12-Uhr-Regel) ----------
good = [("sunrise", "sunset"), ("sunrise", "12:00"), ("sunrise", "23:59"),
        ("sunset", "sunrise"), ("sunset", "00:00"), ("sunset", "12:00"),
        ("00:00", "sunset"), ("11:59", "sunset"), ("12:00", "sunrise"), ("23:59", "sunrise"),
        ("sunrise", "09:00"), ("sunrise", "00:00"), ("sunset", "22:00"), ("sunset", "23:00"),
        ("18:00", "sunset"), ("05:00", "sunrise")]
bad = [("sunrise", "sunrise"), ("sunset", "sunset")]
for f, t in good:
    p, e = v(win(f, t))
    check("erlaubt %s-%s" % (f, t), p is not None, e)
for f, t in bad:
    p, e = v(win(f, t))
    check("abgelehnt %s-%s" % (f, t), p is None, e)

p, e = v(win("sunset", "sunrise"), win("08:00", "10:00"))
check("Sonnenfenster nur allein", p is None and "genau einem Fenster" in e, e)
p, e = v(win("08:00", "10:00"), win("12:00", "14:00"))
check("feste Fenster weiter mehrere", p is not None, e)
p, e = v(win("sunset", "sunrise", "locked"))
check("gesperrt bei outside gesperrt abgelehnt", p is None, e)
p, e = v(win("sunset", "sunrise", "locked"), outside="zero")
check("gesperrt bei outside Nulleinspeisung erlaubt", p is not None, e)
p, e = v(win("08:00", "10:00", "locked"))
check("festes Fenster gesperrt wie bisher erlaubt", p is not None, e)
p, e = v(win("sunset", "sunrise", fromOffset=60, toOffset=-60))
check("Versatz +-60 erlaubt", p is not None and p["windows"][0]["fromOffset"] == 60 and p["windows"][0]["toOffset"] == -60, e)
p, e = v(win("sunset", "sunrise", fromOffset=61))
check("Versatz 61 abgelehnt", p is None, e)
p, e = v(win("sunset", "sunrise", toOffset=True))
check("Versatz bool abgelehnt", p is None, e)
p, e = v(win("sunset", "sunrise", fromOffset=0))
check("Versatz 0 nicht gespeichert", p is not None and "fromOffset" not in p["windows"][0], e)
p, e = v(win("12:00", "sunrise", fromOffset=30))
check("Versatz an fester Zeit ignoriert", p is not None and "fromOffset" not in p["windows"][0], e)
p, e = v(win("sunrise", "13:00", "fixed", power=300))
check("Sonnenfenster fix", p is not None and p["windows"][0]["power"] == 300, e)
p, e = v(win("Sonnenaufgang", "13:00"))
check("unbekannter Text abgelehnt", p is None, e)

# ---------- Aufloesung ----------
z._wsun["loc"] = None
z._wsun["days"] = {}
check("ohne Standort Ersatzzeiten", z.win_sun(WINTER) == (6 * 60, 18 * 60, False), z.win_sun(WINTER))
z._wsun["loc"] = (LAT, LON)
rw, sw, ok = z.win_sun(WINTER)
rs, ss, _ = z.win_sun(SUMMER)
check("Winter aus Standort", ok and 7 * 60 + 45 < rw < 8 * 60 + 30 and 16 * 60 < sw < 16 * 60 + 40, (z._fmt(rw), z._fmt(sw)))
check("Sommer aus Standort", 4 * 60 + 40 < rs < 5 * 60 + 30 and 21 * 60 < ss < 21 * 60 + 50, (z._fmt(rs), z._fmt(ss)))
check("gleich sun_minute", rw == z.sun_minute(WINTER, LAT, LON, True) and sw == z.sun_minute(WINTER, LAT, LON))

p, _e = v(win("sunset", "sunrise"))
check("Nacht Winter: vor Untergang aus", z.mode_at(p, 1, sw - 1, WINTER) == ("locked", 0))
check("Nacht Winter: ab Untergang an", z.mode_at(p, 1, sw, WINTER) == ("zero", 0))
check("Nacht Winter: Mitternacht an", z.mode_at(p, 2, 0, WINTER + datetime.timedelta(1)) == ("zero", 0))
r2 = z.win_sun(WINTER + datetime.timedelta(1))[0]
check("Nacht Winter: bis Aufgang Folgetag", z.mode_at(p, 2, r2 - 1, WINTER + datetime.timedelta(1)) == ("zero", 0)
      and z.mode_at(p, 2, r2, WINTER + datetime.timedelta(1)) == ("locked", 0))
check("Nacht Sommer: 21:00 noch aus", z.mode_at(p, 1, 21 * 60, SUMMER) == ("locked", 0))
check("Nacht Sommer: ab Untergang an", z.mode_at(p, 1, ss, SUMMER) == ("zero", 0))
check("Nacht: Mittag aus", z.mode_at(p, 1, 12 * 60, WINTER) == ("locked", 0))

p, _e = v(win("sunrise", "12:00", fromOffset=-30))
check("Versatz -30: Start 30 min vor Aufgang", z.mode_at(p, 1, rw - 30, WINTER) == ("zero", 0)
      and z.mode_at(p, 1, rw - 31, WINTER) == ("locked", 0))
p, _e = v(win("sunset", "sunrise", toOffset=45))
check("Versatz Ende +45", z.mode_at(p, 2, r2 + 44, WINTER + datetime.timedelta(1)) == ("zero", 0)
      and z.mode_at(p, 2, r2 + 45, WINTER + datetime.timedelta(1)) == ("locked", 0))

# Wochentag gehoert zum Starttag: nur Montag
p, _e = v({"from": "sunset", "to": "sunrise", "days": [1], "mode": "zero"})
check("nur Mo: Di frueh noch an", z.mode_at(p, 2, 60, WINTER + datetime.timedelta(1)) == ("zero", 0))
check("nur Mo: Di abend aus", z.mode_at(p, 2, sw + 10, WINTER + datetime.timedelta(1)) == ("locked", 0))

# next_change folgt dem Sonnenstand
p, _e = v(win("sunset", "sunrise"))
check("naechster Wechsel Winter = Untergang", z.next_change(p, 1, 12 * 60, WINTER) == (sw, 0), z.next_change(p, 1, 12 * 60, WINTER))
check("naechster Wechsel Sommer = Untergang", z.next_change(p, 1, 12 * 60, SUMMER) == (ss, 0))
check("naechster Wechsel nachts = Aufgang morgen", z.next_change(p, 1, 23 * 60, WINTER) == (r2, 1))

# Ladefenster neben Nulleinspeisung: erste Minute gesperrt
p, _e = v(win("sunset", "sunrise", "charge"), outside="zero")
check("Ladefenster: Wechselminute gesperrt", z.effective_mode(p, 1, sw, WINTER) == ("locked", 0))
check("Ladefenster: danach Laden", z.effective_mode(p, 1, sw + 1, WINTER)[0] == "charge")
check("Ladefenster: Ende Folgetag gesperrt", z.effective_mode(p, 2, r2, WINTER + datetime.timedelta(1)) == ("locked", 0))

# Ersatzzeiten
z._wsun["loc"] = None
p, _e = v(win("sunrise", "sunset", fromOffset=60))
check("Ersatz: Start 07:00", z.mode_at(p, 1, 7 * 60, WINTER) == ("zero", 0) and z.mode_at(p, 1, 7 * 60 - 1, WINTER) == ("locked", 0))
check("Ersatz: Ende 18:00", z.mode_at(p, 1, 18 * 60 - 1, WINTER) == ("zero", 0) and z.mode_at(p, 1, 18 * 60, WINTER) == ("locked", 0))
check("describe mit Versatz", "Sonnenaufgang+60 min-Sonnenuntergang" in z.describe(p), z.describe(p))

# ---------- Fenster am selben Tag (ab 7.9.1) ----------
z._wsun["loc"] = (LAT, LON)
z._wsun["days"] = {}
check("Nachtfenster erkannt", z.win_night({"from": "sunset", "to": "06:00"}) and z.win_night({"from": "20:00", "to": "sunrise"})
      and not z.win_night({"from": "sunset", "to": "22:00"}) and not z.win_night({"from": "05:00", "to": "sunrise"}))
p, _e = v(win("sunset", "22:00"))
check("Abend Winter: ab Untergang an", z.mode_at(p, 1, sw, WINTER) == ("zero", 0) and z.mode_at(p, 1, sw - 1, WINTER) == ("locked", 0))
check("Abend Winter: 22:00 aus, nicht ueber Mitternacht", z.mode_at(p, 1, 22 * 60, WINTER) == ("locked", 0)
      and z.mode_at(p, 2, 60, WINTER + datetime.timedelta(1)) == ("locked", 0))
check("Abend Sommer ohne Versatz: findet statt", z.win_today(p["windows"][0], SUMMER)[2] and z.mode_at(p, 1, ss, SUMMER) == ("zero", 0))
p, _e = v(win("sunset", "22:00", fromOffset=30))
check("Abend Sommer +30: entfaellt", not z.win_today(p["windows"][0], SUMMER)[2]
      and all(z.mode_at(p, 1, m, SUMMER) == ("locked", 0) for m in range(0, 1440, 5)))
check("Abend Winter +30: findet statt", z.mode_at(p, 1, sw + 30, WINTER) == ("zero", 0))
sk = z.skip_days(p["windows"][0], WINTER)
check("Ausfalltage: ein Zeitraum im Sommer", sk and sk[0] > 20 and len(sk[1]) == 1
      and sk[1][0][0].month in (5, 6) and sk[1][0][1].month in (7, 8), sk)
d0, d1 = sk[1][0]
check("Ausfalltage passen zu win_today", not z.win_today(p["windows"][0], d0)[2]
      and z.win_today(p["windows"][0], d0 - datetime.timedelta(1))[2] and z.win_today(p["windows"][0], d1 + datetime.timedelta(1))[2])
p2, _e = v({"from": "sunset", "to": "22:00", "fromOffset": 30, "days": [1], "mode": "zero"})
sk2 = z.skip_days(p2["windows"][0], WINTER)
check("Ausfalltage nur Montage gezaehlt", sk2[1] == sk[1] and abs(sk2[0] - sk[0] / 7) <= 1, (sk2[0], sk[0]))
nc = z.next_change(p, 1, 12 * 60, SUMMER)
check("naechster Wechsel nicht heute (Ausfall, ggf. ueber 8 Tage hinaus)", nc is None or nc[1] >= 1, nc)
dl = d1 - datetime.timedelta(1)                       # vorletzter Ausfalltag: morgen gibt es das Fenster
nc = z.next_change(p, dl.isoweekday(), 12 * 60, dl)
check("naechster Wechsel springt auf den ersten Tag mit Fenster", nc is not None and nc[1] == 2
      and nc[0] == z.win_today(p["windows"][0], dl + datetime.timedelta(2))[0], nc)
check("Nachtfenster: keine Ausfalltage", z.skip_days(win("sunset", "sunrise"), WINTER) is None)
p, _e = v(win("sunrise", "08:00"))
check("Morgen Sommer an, Winter entfaellt", z.mode_at(p, 1, rs + 5, SUMMER) == ("zero", 0) and not z.win_today(p["windows"][0], WINTER)[2])
sk = z.skip_days(p["windows"][0], WINTER)
check("Morgen: Ausfall um den Jahreswechsel als ein Zeitraum", sk and sum(1 for a, b in sk[1] if a > b) == 1
      and any(a.month == 12 and b.month == 1 for a, b in sk[1]), sk)
check("Zeitraeume nach Datum sortiert", [a for a, b in sk[1]] == sorted(a for a, b in sk[1]), sk)
p, _e = v(win("sunrise", "00:00"))
check("Sonnenaufgang bis 00:00 = bis Mitternacht", z.mode_at(p, 1, 23 * 60 + 59, WINTER) == ("zero", 0)
      and z.mode_at(p, 2, 0, WINTER + datetime.timedelta(1)) == ("locked", 0))
p, _e = v(win("sunset", "22:00", "charge"), outside="zero")
check("Ladefenster am selben Tag: Wechselminute gesperrt", z.effective_mode(p, 1, sw, WINTER) == ("locked", 0)
      and z.effective_mode(p, 1, 22 * 60, WINTER) == ("locked", 0) and z.effective_mode(p, 1, 22 * 60 + 1, WINTER) == ("zero", 0))

# ---------- Speichern und Ablauf mit Mock ----------
sh = Shelly(2)
z._get = sh.get
log = []
z._say = lambda m: log.append(m)
z._data_dir = sys.argv[2]
z.STEP_PAUSE_S = 0
clock = {"m": 0, "d": WINTER}
z._now = lambda: (clock["d"].isoweekday(), clock["m"],
                  datetime.datetime(clock["d"].year, clock["d"].month, clock["d"].day, clock["m"] // 60, clock["m"] % 60))
loc = {"v": None}
z._location = lambda neu=False: loc["v"] or {"lat": None, "lon": None}
z._wsun["loc"] = None
z._wsun["asked"] = -1e9

ok, err = z.handle_post({"enabled": True, "outside": "locked", "excluded": [], "windows": [win("sunset", "sunrise")]})
check("ohne Standort nicht speicherbar", not ok and "Standort" in err, err)
loc["v"] = {"lat": LAT, "lon": LON}
ok, err = z.handle_post({"enabled": True, "outside": "locked", "excluded": [], "windows": [win("sunset", "sunrise")]})
check("mit Standort gespeichert", ok, err)
check("Standort gemerkt", z._wsun["loc"] == (LAT, LON))


def run(minute):
    clock["m"] = minute
    with z._lock:
        z._rt["cfg_at"] = z._rt["status_at"] = z._rt["last_check"] = 0.0
    z.wsun_tick()
    z.tick()


def da():
    return [sh.dev[0]["da"], sh.dev[1]["da"]]


run(12 * 60)
check("Mittag: gesperrt", da() == [0, 0], sh.dev)
check("Zeiten von heute geloggt", any("Sonnenfenster heute " + z._fmt(sw) in m for m in log), [m for m in log if "Sonnen" in m])
for m in range(12 * 60 + 1, sw):
    run(m)
check("kurz vor Untergang: gesperrt", da() == [0, 0], sh.dev)
run(sw)
check("Untergang: Entladen frei", da() == [1, 1], sh.dev)
st = z.state()
check("state: Sonnenfenster heute", {k: st["sun"]["window"][k] for k in ("from", "to", "today", "night")} ==
      {"from": z._fmt(sw), "to": z._fmt(rw), "today": True, "night": True} and st["sun"]["known"] and st["sun"]["skip"] is None,
      st["sun"])
check("state: naechster Wechsel = Aufgang morgen", st["next"] == {"time": z._fmt(r2), "days": 1}, st["next"])

# Standort faellt aus: gemerkter Standort gilt weiter
loc["v"] = None
check("Standort weg: gemerkt", z._wsun_refresh(fresh=True) == (LAT, LON))
# ohne je bekannten Standort: Ersatzzeit, einmal am Tag gemeldet
z._wsun["loc"] = None
z._wsun["note"] = None
n0 = len(log)
z.wsun_tick()
z.wsun_tick()
fb = [m for m in log[n0:] if "Ersatzzeit" in m]
check("Ersatzzeit einmal gemeldet", len(fb) == 1 and "18:00-06:00" in fb[0], log[n0:])

print("\n%d Fehler" % fails)
sys.exit(1 if fails else 0)
