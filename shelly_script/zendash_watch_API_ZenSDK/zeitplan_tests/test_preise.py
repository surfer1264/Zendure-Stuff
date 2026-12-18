"""8.2.0: Strompreis (preise.py) - nur INFO, schaltet nichts.
  1) Einstellungen pruefen (Zone, Aufschlag, MwSt) und Endpreis
  2) Antwort von Energy-Charts lesen: Tage, null, unplausibel, kaputt
  3) Viertelstunden je Tag: 96, Umstellung 92/100, Luecken
  4) Abruf: aus = nichts, heute fehlt, morgen ab 13:30, ab 20:00 stuendlich, Retry
  5) Fehler: nicht erreichbar, HTTP 429 mit Retry-After, Log nur einmal
  6) Zonenwechsel verwirft die Preise, Tageswechsel raeumt auf
  7) state() fuer /prices, Cache-Datei ueberlebt den Neustart
  8) Seite /preise: Texte DE/EN/FR vollstaendig, Elemente vorhanden, "nur INFO"
  9) Geraetedaten aus config_api: mitlesen, selbst fragen nur bei offener Seite
Uhr und Datum sind fest vorgegeben, kein Netzwerk."""
import sys, os, re, json, datetime, time, io, urllib.error
sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
sys.path.insert(0, sys.argv[1])
import preise as p

DATA = sys.argv[2]
fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


log = []
p._say = lambda m: log.append(m)
p._data_dir = DATA
TZ = p._tz()


def at(y, mo, d, h, mi):
    if p.TZ:
        return datetime.datetime(y, mo, d, h, mi, tzinfo=p.TZ)
    return datetime.datetime(y, mo, d, h, mi).astimezone()


def day_prices(d, base=100.0, n=None, start_off=0):
    a = int(p._day_start(d).timestamp()) + start_off
    n = p.slots_of_day(d) if n is None else n
    return [a + i * 900 for i in range(n)], [base + (i % 8) for i in range(n)]


def body(*days, lic="CC BY 4.0 test"):
    ts, pr = [], []
    for t, v in days:
        ts += t
        pr += v
    return json.dumps({"license_info": lic, "unix_seconds": ts, "price": pr}).encode()


CLOCK = [0.0]
p.time.monotonic = lambda: CLOCK[0]
calls = []
RESP = [None]


def fake_get(url):
    calls.append(url)
    r = RESP[0]
    if isinstance(r, Exception):
        raise r
    return r


p._http_get = fake_get


def reset(cfg=None):
    p.CFG = dict(p.CONFIG_DEFAULT)
    if cfg:
        p.CFG.update(cfg)
    p._cache = {"bzn": None, "license": None, "fetched_at": None, "days": {}}
    p._rt.update({"next_try": 0.0, "error": None, "error_logged": False})
    calls.clear()
    log.clear()


# 1) Einstellungen ---------------------------------------------------------
c, e = p.validate_config({"enabled": True, "bzn": "at", "aufschlag_ct": "18,5".replace(",", "."), "mwst": 20})
check("1a Zone klein geschrieben, Aufschlag als Text", c and c["bzn"] == "AT" and c["aufschlag_ct"] == 18.5 and c["mwst"] == 20, (c, e))
check("1b unbekannte Zone", p.validate_config({"bzn": "XX"})[0] is None)
check("1c DE-AT-LU nicht erlaubt", p.validate_config({"bzn": "DE-AT-LU"})[0] is None)
check("1d Aufschlag leer -> None", p.validate_config({"aufschlag_ct": ""})[0]["aufschlag_ct"] is None)
check("1e Aufschlag zu gross", p.validate_config({"aufschlag_ct": 101})[0] is None)
check("1f Aufschlag keine Zahl", p.validate_config({"aufschlag_ct": "abc"})[0] is None)
check("1g MwSt zu gross", p.validate_config({"mwst": 31})[0] is None)
check("1h MwSt keine Zahl", p.validate_config({"mwst": "x"})[0] is None)
check("1i kein dict", p.validate_config([1])[0] is None)
check("1j enabled nur bei true", p.validate_config({"enabled": "ja"})[0]["enabled"] is False)
check("1k Endpreis", p.endpreis(10.0, {"aufschlag_ct": 20.0, "mwst": 19}) == 35.7)
check("1l Endpreis ohne Aufschlag", p.endpreis(10.0, {"aufschlag_ct": None, "mwst": 19}) is None)
check("1m Endpreis negativ", p.endpreis(-5.0, {"aufschlag_ct": 20.0, "mwst": 0}) == 15.0)
pl, e = p.validate_plan(None)
check("1n Plan Standard", pl == p.PLAN_DEFAULT and pl["aktiv"] is False)
pl, e = p.validate_plan({"aktiv": True, "kap_kwh": "5,76".replace(",", "."), "lade_max_ct": "", "entlade_min_ct": 30})
check("1o Plan Werte", pl and pl["aktiv"] and pl["kap_kwh"] == 5.76 and pl["lade_max_ct"] is None and pl["entlade_min_ct"] == 30, (pl, e))
check("1p alte Schluessel aus 8.2.0 werden ignoriert", p.validate_plan({"ziel_soc": 30, "min_soc": 40, "neg_einspeisung_aus": True})[0] == dict(p.PLAN_DEFAULT, ziel_soc=30.0))
check("1q Plan Kapazitaet zu klein", p.validate_plan({"kap_kwh": 0.1})[0] is None)
check("1r Plan bool als Zahl", p.validate_plan({"lade_w": True})[0] is None)
check("1s Plan kein dict", p.validate_config({"plan": [1]})[0] is None)
check("1t Plan leer bei Pflichtfeld", p.validate_plan({"ziel_soc": ""})[0] is None)
check("1u Ladeleistung leer = aus den Geraeten", p.validate_plan({"lade_w": ""})[0]["lade_w"] is None and p.validate_plan({"lade_w": 7200})[0]["lade_w"] == 7200)

# 2) parse -----------------------------------------------------------------
D = datetime.date(2026, 12, 16)
D2 = D + datetime.timedelta(days=1)
days, lic, err = p.parse(body(day_prices(D), day_prices(D2, 50)))
check("2a zwei Tage", err is None and len(days[D.isoformat()]) == 96 and len(days[D2.isoformat()]) == 96, err)
check("2b Lizenz", lic == "CC BY 4.0 test")
t, v = day_prices(D)
v[10] = None
days, lic, err = p.parse(body((t, v)))
check("2c null fehlt in der Liste", err is None and len(days[D.isoformat()]) == 95)
check("2c2 Tag mit null unvollstaendig", not p.complete(D, days[D.isoformat()]))
v[10] = 5000
check("2d unplausibel", p.parse(body((t, v)))[2] is not None)
v[10] = -500
check("2e Untergrenze erlaubt", p.parse(body((t, v)))[2] is None)
check("2f kein JSON", p.parse(b"<html>")[2] == "Antwort ist kein JSON")
check("2g Liste fehlt", p.parse(b'{"price":[1]}')[2] is not None)
check("2h Laenge ungleich", p.parse(b'{"unix_seconds":[1,2],"price":[1]}')[2] is not None)
check("2i kein Objekt", p.parse(b'[1]')[2] is not None)
check("2j bool als Preis", p.parse(json.dumps({"unix_seconds": [t[0]], "price": [True]}))[2] is not None)

# 3) Viertelstunden --------------------------------------------------------
if p.TZ:
    check("3a normaler Tag 96", p.slots_of_day(D) == 96)
    check("3b Umstellung Maerz 92", p.slots_of_day(datetime.date(2027, 3, 28)) == 92)
    check("3c Umstellung Oktober 100", p.slots_of_day(datetime.date(2026, 10, 25)) == 100)
    m = datetime.date(2027, 3, 28)
    check("3d Maerztag vollstaendig", p.complete(m, list(zip(*day_prices(m)))))
else:
    print("SKIP 3a-3d ohne zoneinfo")
t, v = day_prices(D)
check("3e 95 Werte unvollstaendig", not p.complete(D, list(zip(t[:-1], v[:-1]))))
check("3f verschoben unvollstaendig", not p.complete(D, list(zip(*day_prices(D, start_off=900)))))
check("3g leer", not p.complete(D, []))

# 4) Abruf -----------------------------------------------------------------
reset()
check("4a aus: kein Abruf", p.tick(at(2026, 12, 16, 9, 0)) is False and not calls)
reset({"enabled": True})
RESP[0] = body(day_prices(D))
p.tick(at(2026, 12, 16, 9, 0))
check("4b heute fehlt -> Abruf", len(calls) == 1 and "bzn=DE-LU&start=2026-12-16&end=2026-12-17" in calls[0], calls)
check("4c heute geladen", p._have(D) and any("Preise fuer 16.12." in m for m in log), log)
check("4d vormittags nichts mehr faellig", p._rt["next_try"] == 0.0)
calls.clear()
p.tick(at(2026, 12, 16, 12, 0))
check("4e vor 13:30 kein Abruf fuer morgen", not calls)
p.tick(at(2026, 12, 16, 13, 30))
check("4f ab 13:30 Abruf", len(calls) == 1)
check("4g morgen noch nicht da -> Retry in 15 min", p._rt["next_try"] == CLOCK[0] + p.RETRY_S)
calls.clear()
CLOCK[0] += 600
p.tick(at(2026, 12, 16, 13, 40))
check("4h vor Ablauf kein Abruf", not calls)
CLOCK[0] += 300
RESP[0] = body(day_prices(D), day_prices(D2, 50))
p.tick(at(2026, 12, 16, 13, 45))
check("4i nach 15 min Abruf, morgen da", len(calls) == 1 and p._have(D2) and p._rt["next_try"] == 0.0)
calls.clear()
p.tick(at(2026, 12, 16, 15, 0))
check("4j beides da -> kein Abruf", not calls)
reset({"enabled": True})
p._cache["days"][D.isoformat()] = list(zip(*day_prices(D)))
p._cache["bzn"] = "DE-LU"
RESP[0] = body(day_prices(D))
p.tick(at(2026, 12, 16, 20, 0))
check("4k ab 20:00 Versuch fuer morgen, dann stuendlich", len(calls) == 1 and p._rt["next_try"] == CLOCK[0] + 3600, (calls, p._rt))
calls.clear()
CLOCK[0] += 3000
p.tick(at(2026, 12, 16, 20, 50))
check("4l vor Ablauf der Stunde kein Abruf", not calls)
CLOCK[0] += 10000
p.tick(at(2026, 12, 16, 23, 40))
check("4m kurz vor Mitternacht nur bis Mitternacht warten", len(calls) == 1 and p._rt["next_try"] == CLOCK[0] + 1200, p._rt)
calls.clear()
reset({"enabled": True})
RESP[0] = urllib.error.HTTPError("u", 503, "Service Unavailable", {}, io.BytesIO(b""))
p.tick(at(2026, 12, 16, 21, 0))
check("4n heute fehlt: auch abends alle 15 min", p._rt["next_try"] == CLOCK[0] + p.RETRY_S and "gestört (HTTP 503), SMARD auch nicht erreichbar - " in p._rt["error"], p._rt)
p._cache["days"][D.isoformat()] = list(zip(*day_prices(D)))
p._rt["next_try"] = 0.0
p.tick(at(2026, 12, 16, 21, 0))
check("4o 503 mit gespeicherten Preisen", "gespeicherte Preise gelten weiter - nächster Versuch in 60 min" in p._rt["error"], p._rt["error"])
calls.clear()

# 4b) Ausweichquelle SMARD (ab 8.3.1) ----------------------------------------
MO = datetime.date(2026, 12, 14)
MO2 = datetime.date(2026, 12, 21)


def ms(d):
    return int(p._day_start(d).timestamp()) * 1000


def smard_get(wochen, kaputt=False, ec=503):
    """wochen: {montag: [tage mit preisen]}"""
    def f(url):
        calls.append(url)
        if "energy-charts" in url:
            if ec == 429:
                raise p.RateLimited(1800)
            raise urllib.error.HTTPError("u", ec, "x", {}, io.BytesIO(b""))
        if kaputt:
            return b"<html>"
        if url.endswith("index_quarterhour.json"):
            return json.dumps({"timestamps": [ms(w) for w in wochen]}).encode()
        for w, tage in wochen.items():
            if url.endswith("_%d.json" % ms(w)):
                s = []
                for k in range(7):
                    d = w + datetime.timedelta(days=k)
                    t, v = day_prices(d)
                    s += [[a * 1000, b if d in tage else None] for a, b in zip(t, v)]
                return json.dumps({"series": s}).encode()
        raise AssertionError(url)
    return f


reset({"enabled": True})
p._http_get = smard_get({MO: [D, D2]})
p.tick(at(2026, 12, 16, 14, 0))
check("4p SMARD springt ein: heute und morgen da", p._have(D) and p._have(D2) and p._rt["error"] is None and p._rt["next_try"] == 0.0, p._rt)
check("4q eine Woche, zwei Anfragen an SMARD", len(calls) == 3 and "4169/DE-LU/" in calls[2], calls)
check("4r Werte wie bei Energy-Charts", p._cache["days"][D.isoformat()] == [(a, float(b)) for a, b in zip(*day_prices(D))])
s = p.state(at(2026, 12, 16, 14, 0))
check("4s Quelle und Link", s["source"] == "smard" and s["url"].startswith("https://www.smard.de/") and "SMARD.de" in s["license"], s["source"])
check("4t Log nennt Grund und SMARD", any("HTTP 503" in m and "Preise von SMARD geholt" in m for m in log), log)
sv = p._cache
p._cache = {"bzn": None, "license": None, "fetched_at": None, "days": {}}
p._load()
check("4u Quelle uebersteht Neustart", p._cache["source"] == "smard" and p._cache["url"] == sv["url"])
reset({"enabled": True})
so = datetime.date(2026, 12, 20)
p._http_get = smard_get({MO: [so], MO2: [MO2]})
p.tick(at(2026, 12, 20, 14, 0))
check("4v Sonntag: morgen liegt in der naechsten Woche", p._have(so) and p._have(MO2) and len(calls) == 4, calls)
reset({"enabled": True})
p._http_get = smard_get({MO: [D]})
p.tick(at(2026, 12, 16, 14, 0))
check("4w morgen fehlt auch dort: Meldung, Retry 15 min", p._have(D) and "SMARD hat noch nicht alle Preise, gespeicherte" in (p._rt["error"] or "")
      and p._rt["next_try"] == CLOCK[0] + p.RETRY_S, p._rt)
reset({"enabled": True})
p._http_get = smard_get({MO: [D]}, kaputt=True)
p.tick(at(2026, 12, 16, 9, 0))
check("4x SMARD antwortet Unsinn", not p._cache["days"] and "SMARD auch nicht erreichbar" in (p._rt["error"] or ""), p._rt)
reset({"enabled": True, "bzn": "FR"})
p._http_get = smard_get({MO: [D]})
p.tick(at(2026, 12, 16, 9, 0))
check("4y andere Zone: SMARD wird nicht gefragt", len(calls) == 1 and "SMARD" not in (p._rt["error"] or "SMARD"), (calls, p._rt))
reset({"enabled": True})
p._http_get = smard_get({MO: [D]}, ec=429)
p.tick(at(2026, 12, 16, 14, 0))
check("4z HTTP 429: SMARD hilft, Wartezeit bleibt", p._have(D) and p._rt["next_try"] == CLOCK[0] + 1800, p._rt)
p._http_get = fake_get
os.remove(os.path.join(DATA, p.CACHE_FILE))

# 5) Fehler ----------------------------------------------------------------
reset({"enabled": True})
RESP[0] = urllib.error.URLError("timeout")
p.tick(at(2026, 12, 16, 9, 0))
p._rt["next_try"] = 0.0
p.tick(at(2026, 12, 16, 9, 15))
check("5a nicht erreichbar, Log nur einmal", len([m for m in log if "nicht erreichbar" in m]) == 1 and p._rt["error"], log)
check("5b Retry 15 min", p._rt["next_try"] == CLOCK[0] + p.RETRY_S)
RESP[0] = p.RateLimited(600)
p._rt["next_try"] = 0.0
p.tick(at(2026, 12, 16, 9, 30))
check("5c HTTP 429 wartet Retry-After", p._rt["next_try"] == CLOCK[0] + 600 and "429" in p._rt["error"])
RESP[0] = b"kaputt"
p._rt["next_try"] = 0.0
p.tick(at(2026, 12, 16, 9, 45))
check("5d kaputte Antwort -> Fehler", "kein JSON" in p._rt["error"])
RESP[0] = body(day_prices(D))
p._rt["next_try"] = 0.0
p.tick(at(2026, 12, 16, 10, 0))
check("5e wieder erreichbar", p._rt["error"] is None and any("wieder erreichbar" in m for m in log))


class _H(dict):
    def get(self, k, d=None):
        return dict.get(self, k, d)


def raise429(ra):
    def f(req, timeout=None):
        raise urllib.error.HTTPError("u", 429, "Too Many", _H({"Retry-After": ra}), io.BytesIO(b""))
    return f


orig_open = p.urllib.request.urlopen
# _http_get selbst pruefen (Original-Funktion aus einem frischen Import)
import importlib.util
spec = importlib.util.spec_from_file_location("preise_raw", os.path.join(sys.argv[1], "preise.py"))
raw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(raw)
raw.urllib.request.urlopen = raise429("120")
try:
    raw._http_get("http://x")
    check("5f 429 -> RateLimited", False)
except raw.RateLimited as ex:
    check("5f 429 -> RateLimited mit Retry-After", ex.wait == 120, ex.wait)
raw.urllib.request.urlopen = raise429("5")
try:
    raw._http_get("http://x")
except raw.RateLimited as ex:
    check("5g Retry-After mindestens 60 s", ex.wait == 60, ex.wait)
raw.urllib.request.urlopen = raise429("abc")
try:
    raw._http_get("http://x")
except raw.RateLimited as ex:
    check("5h Retry-After unlesbar -> 15 min", ex.wait == raw.RETRY_S, ex.wait)
raw.urllib.request.urlopen = orig_open

# 6) Zone und Tageswechsel -------------------------------------------------
reset({"enabled": True})
RESP[0] = body(day_prices(D))
p.tick(at(2026, 12, 16, 9, 0))
CLOCK[0] += 10000
ok, err = p.handle_config({"enabled": True, "bzn": "AT"})
check("6a Zone gespeichert", ok and p.CFG["bzn"] == "AT")
check("6b Zonenwechsel verwirft Preise", not p._cache["days"] and p._rt["next_try"] == 0.0)
calls.clear()
p.tick(at(2026, 12, 16, 9, 5))
check("6c sofort neu abgerufen fuer AT", calls and "bzn=AT" in calls[0])
ok, err = p.handle_config({"bzn": "XX"})
check("6d ungueltige Zone abgelehnt", not ok and "unbekannt" in err and p.CFG["bzn"] == "AT")
reset({"enabled": True})
for k in (-2, -1, 0, 1):
    dd = D + datetime.timedelta(days=k)
    p._cache["days"][dd.isoformat()] = list(zip(*day_prices(dd)))
p._cache["bzn"] = "DE-LU"
p.tick(at(2026, 12, 16, 9, 0))
check("6e nur gestern/heute/morgen behalten", sorted(p._cache["days"]) == [(D + datetime.timedelta(days=k)).isoformat() for k in (-1, 0, 1)])
calls.clear()
RESP[0] = body(day_prices(D2))
p.tick(at(2026, 12, 17, 0, 1))
check("6f nach Mitternacht: morgen ist heute, kein Abruf", not calls and p._have(D2))
reset({"enabled": True})
p._cache = {"bzn": "FR", "license": None, "fetched_at": None, "days": {D.isoformat(): list(zip(*day_prices(D)))}}
RESP[0] = body(day_prices(D))
p.tick(at(2026, 12, 16, 9, 0))
check("6g Cache anderer Zone wird verworfen", len(calls) == 1 and p._cache["bzn"] == "DE-LU")

# 7) state und Cache-Datei -------------------------------------------------
reset()
p.handle_config({"enabled": True, "bzn": "DE-LU", "aufschlag_ct": 20, "mwst": 19})
RESP[0] = body(day_prices(D), day_prices(D2, -20))
p.tick(at(2026, 12, 16, 14, 7))
s = p.state(at(2026, 12, 16, 14, 7))
check("7a aktueller Preis 14:00-14:15", s["current"] and s["current"]["from"].endswith("14:00+01:00") and s["current"]["to"].endswith("14:15+01:00"), s["current"])
check("7b ct/kWh und Endpreis", s["current"]["boerse"] == 10.0 and s["current"]["endpreis"] == round((10 + 20) * 1.19, 2), s["current"])
check("7c Statistik morgen negativ", s["tomorrow"]["stats"]["negative"] == 96 and s["tomorrow"]["complete"])
check("7d heute 96 Preise", len(s["today"]["prices"]) == 96 and s["today"]["stats"]["max"] == 10.7)
check("7e kein Fehler, kein Versuch offen", s["error"] is None and s["next_try_s"] is None)
check("7f JSON-faehig", json.loads(json.dumps(s))["bzn"] == "DE-LU")
saved = dict(p._cache)
p._cache = {"bzn": None, "license": None, "fetched_at": None, "days": {}}
p.CFG = dict(p.CONFIG_DEFAULT)
p._load()
check("7g Neustart: Einstellungen geladen", p.CFG["enabled"] is True and p.CFG["aufschlag_ct"] == 20.0, p.CFG)
check("7h Neustart: Preise geladen", p._cache["days"].keys() == saved["days"].keys() and p._have(D2))
with open(os.path.join(DATA, p.CONFIG_FILE), "w") as fh:
    fh.write("{kaputt")
log.clear()
p.CFG = dict(p.CONFIG_DEFAULT)
p._load()
check("7i kaputte Einstellungen -> aus", p.CFG["enabled"] is False and any("nicht lesbar" in m for m in log), log)
with open(os.path.join(DATA, p.CONFIG_FILE), "w") as fh:
    json.dump({"bzn": "XX"}, fh)
log.clear()
p._load()
check("7j ungueltige Einstellungen -> aus", p.CFG["enabled"] is False and any("ungueltig" in m for m in log), log)
reset({"enabled": False})
s = p.state(at(2026, 12, 16, 9, 0))
check("7k aus: kein Versuch angezeigt", s["next_try_s"] is None and s["current"] is None)
check("7l Seite enthaelt Quellenhinweis", "energy-charts.info" in p.page_html() and "SMARD" in p.page_html())

# 9) Geraetedaten aus config_api (ab 8.3.0) ----------------------------------
def cfg_body(**kw):
    return json.dumps(dict({"kvs": True, "devices": [
        {"id": 0, "ip": "localhost:3900/dev0", "label": "A", "minSoc": 15, "maxSoc": 100, "maxInputPower": 800, "maxOutput": 800},
        {"id": 1, "ip": "localhost:3900/dev1", "label": "B", "minSoc": 20, "maxSoc": 90, "maxInputPower": 2400}]}, **kw)).encode()


gets = []
ANTW = [cfg_body()]


def get(endpoint, query, timeout):
    gets.append(endpoint)
    if isinstance(ANTW[0], Exception):
        raise ANTW[0]
    return ANTW[0]


p._get = get
p._dev.update({"list": None, "at": None, "try_at": None, "seen": None})
CLOCK[0] += 10000
reset({"enabled": True})
p.dev_tick()
check("9a Seite zu: keine Anfrage an den Shelly", not gets)
reset({"enabled": False})
p.state(at(2026, 12, 16, 9, 0))
p.dev_tick()
check("9b Strompreis aus: keine Anfrage", not gets)
reset({"enabled": True})
check("9c noch keine Daten", p.state(at(2026, 12, 16, 9, 0))["devices"] is None)
p.dev_tick()
dv = p.state(at(2026, 12, 16, 9, 0))["devices"]
check("9d gelesen, ohne Adresse", gets == ["config_api"] and [d["maxInputPower"] for d in dv] == [800, 2400]
      and dv[1]["minSoc"] == 20 and not any("ip" in d for d in dv), dv)
CLOCK[0] += 200
p.state(at(2026, 12, 16, 9, 0))
p.dev_tick()
check("9e innerhalb 5 min nicht neu", len(gets) == 1)
CLOCK[0] += 140
p.feed_config(cfg_body())
p.state(at(2026, 12, 16, 9, 0))
p.dev_tick()
check("9f mitgelesen: keine eigene Anfrage", len(gets) == 1)
p.feed_config(cfg_body(kvs=False, devices=[]))
p.feed_config(b"{kaputt")
p.feed_config(b'{"devices":[{"label":"X"}]}')
check("9g kvs:false und Kaputtes aendern nichts", len(p._dev["list"]) == 2)
CLOCK[0] += 400
ANTW[0] = OSError("weg")
p.state(at(2026, 12, 16, 9, 0))
p.dev_tick()
p.dev_tick()
check("9h Fehler: alte Daten bleiben, naechster Versuch erst nach 1 min", len(gets) == 2 and len(p._dev["list"]) == 2)
CLOCK[0] += 400
p.dev_tick()
check("9i Seite wieder zu: keine Anfrage", len(gets) == 2)

# 8) Seite ------------------------------------------------------------------
page = p.page_html()
script = max(re.findall(r"<script>(.*?)</script>", page, re.S), key=len)
langs = {}
for anf in ("var T = {", "var TQ = {"):          # Texte und Hilfetexte
    tblock = script[script.index(anf):script.index("\n  };", script.index(anf))]
    parts = re.split(r"\n    (de|en|fr): \{", tblock)
    for lg, body_ in zip(parts[1::2], parts[2::2]):
        langs.setdefault(lg, {}).update(re.findall(r"(\w+):'((?:[^'\\]|\\.)*)'", body_))
check("8a drei Sprachen gefunden", all(len(v) > 50 for v in langs.values()), {k: len(v) for k, v in langs.items()})
for lg in ("en", "fr"):
    check("8b gleiche Texte DE/" + lg.upper(), set(langs[lg]) == set(langs["de"]),
          sorted(set(langs["de"]) ^ set(langs[lg])))
    bad_ph = [k for k in langs["de"] if k in langs[lg] and
              sorted(re.findall(r"\{\w+\}", langs["de"][k])) != sorted(re.findall(r"\{\w+\}", langs[lg][k]))]
    check("8c gleiche Platzhalter DE/" + lg.upper(), not bad_ph, bad_ph)
used = set(re.findall(r'data-t="(\w+)"', page)) | set(re.findall(r"\bt\('(\w+)'", script))
check("8d jeder verwendete Text vorhanden", used <= set(langs["de"]), sorted(used - set(langs["de"])))
# Erklaerung (ab 8.4.0): Schluessel stehen auch in L('x..'), X('x..') und in Bedingungen
diag = script[script.index("function diagText()"):script.index("function renderDiag()")]
xs = set(re.findall(r"'(x[A-Z0-9]\w*)'", diag))
xda = {k for k in langs["de"] if re.match(r"x[A-Z0-9]", k)}
check("8k Erklaerung: Texte vollstaendig und keiner uebrig", len(xs) > 30 and xs == xda, sorted(xs ^ xda))
check("8l Erklaerung ohne Geraetenamen", ".label" not in diag and "innerHTML" not in diag)
ids = re.findall(r'\sid="([\w-]+)"', page)
check("8e keine doppelten IDs", len(ids) == len(set(ids)), [i for i in set(ids) if ids.count(i) > 1])
need = set(re.findall(r"\$\('([\w-]+)'\)", script))
dyn = {"ch_today", "ch_tomorrow"}
need |= {"p_" + k for k in re.findall(r"'(\w+)'", re.search(r"var PB = \[(.*?)\];", script).group(1))}
need |= {"p_" + k for k in re.findall(r"'(\w+)'", re.search(r"var PN = \[(.*?)\];", script).group(1))}
check("8f jedes verwendete Element vorhanden", need - dyn <= set(ids), sorted(need - dyn - set(ids)))
plan_keys = {k for k, *_ in p.PLAN_FIELDS}
check("8g Formularfelder = Entscheidungs-Einstellungen", {i[2:] for i in ids if i.startswith("p_")} == plan_keys,
      sorted({i[2:] for i in ids if i.startswith("p_")} ^ plan_keys))
felder = set(re.findall(r'<(?:input|select)[^>]*\sid="([\w-]+)"', page)) | set(re.findall(r'class="sw-btn" id="([\w-]+)"', page))
hilfe = {"q_" + re.sub(r"^p_", "", i) for i in felder}
check("8i Hilfetext fuer jede Einstellung", len(felder) == 16 and hilfe | {"q_lohnt"} == {k for k in langs["de"] if k.startswith("q_")},
      sorted(hilfe ^ {k for k in langs["de"] if k.startswith("q_")}))
check("8j jedes Eingabefeld hat eine Beschriftung (daran haengt die Hilfe)",
      all('for="%s"' % i in page or re.search(r'id="%s"[^>]*aria-labelledby="\w+"' % i, page) for i in felder))
check("8h Kennzeichnung nur INFO", "nur INFO" in langs["de"].get("infoTag", "") and "nur INFO" in langs["de"].get("previewTag", ""))

print("preise: {} Fehler".format(fails))
sys.exit(1 if fails else 0)
