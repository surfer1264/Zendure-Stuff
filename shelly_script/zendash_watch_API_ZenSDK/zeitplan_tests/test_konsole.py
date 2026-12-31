"""9.4.0: Speicherkonsole (konsole.py): Sperrliste, Maske, Abstand, Zwischenspeicher, Seite.
Kein Netzwerk: zen_konsole.rpc ist nachgebildet."""
import sys, json, re, threading, time
sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
sys.path.insert(0, sys.argv[1])
import konsole as k

fails = 0


def check(name, cond, info=""):
    global fails
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  " + str(info)))
    if not cond:
        fails += 1


rufe, aktiv, max_aktiv = [], 0, 0
antwort = {"d": {"uptimeS": 5}, "f": None}


def rpc(ip, methode, params=None):
    global aktiv, max_aktiv
    aktiv += 1
    max_aktiv = max(max_aktiv, aktiv)
    rufe.append((time.monotonic(), ip, methode))
    time.sleep(0.02)
    aktiv -= 1
    return antwort["d"], antwort["f"]


k.kern.rpc = rpc
k.PAUSE_S = 0.15
k.start(lambda: {0: {"ip": "192.0.2.10", "name": "A"}, 1: {"ip": "192.0.2.11", "name": "B"}})

for c in ("Energy.ExportJson", "Wifi.GetConfig", "MQTT.GetConfig", "HA.Mqtt.GetConfig", "Sys.Reboot", "Device.SetX", ""):
    check("1 gesperrt: %r" % c, k.abfrage(0, c)[0] == 400)
check("1b unbekanntes Geraet", k.abfrage(7, "Sys.GetStatus")[0] == 404)
check("1c dabei ging nichts an die Speicher", rufe == [])
check("1d alle Web-Befehle gelten im Kern als lesend", all(k.kern.nur_lesend(c) for c in k.BEFEHLE_WEB))
check("1e Liste ohne IP", "192.0.2" not in json.dumps(k.liste()))

check("1f MQTT.GetConfig auch im Script gesperrt", not k.kern.nur_lesend("MQTT.GetConfig") and "MQTT.GetConfig" not in dict(k.kern.BEFEHLE))

st, j = k.abfrage(0, "Sys.GetStatus")
check("2a Antwort", st == 200 and j["ok"] and j["daten"]["uptimeS"] == 5, j)
k.abfrage(0, "Sys.GetStatus")
check("2b zweite Anfrage aus dem Zwischenspeicher", len(rufe) == 1)
ts = [threading.Thread(target=k.abfrage, args=(0, c)) for c in ("Device.GetVer", "Device.GetPack", "Energy.GetLedger", "Device.GetVer")]
[t.start() for t in ts]; [t.join() for t in ts]
z = [r[0] for r in rufe]
check("2c gleichzeitig: je Speicher nacheinander", max_aktiv == 1, max_aktiv)
check("2d gleichzeitig: gleicher Befehl nur einmal", len(rufe) == 4, rufe)
check("2e Abstand eingehalten", all(b - a >= k.PAUSE_S - 0.01 for a, b in zip(z, z[1:])), z)

antwort["d"] = {"sn": "ABC123456789XY", "mac": "aa:bb:cc:dd:ee:ff", "ip": "192.0.2.10", "note": "an 192.0.2.10 ABC123456789XY",
                "topic": "iot/abcDEF/x", "nested": [{"deviceId": "aB3xY9", "clientId": "zz9"}], "uptimeS": 7}
txt = json.dumps(k.abfrage(1, "Device.GetInfo")[1])
check("3 Maske", not re.search(r"ABC123|aa:bb|192\.0\.2|abcDEF|aB3xY9|zz9", txt) and '"uptimeS": 7' in txt, txt)

m = k.kern.maske({"properties": {"pass": 2, "sn": "X1"}, "wifi": {"pass": "geheim", "password": 12345678}})
check("3b pass als Zahl ist Bypass und bleibt sichtbar", m["properties"]["pass"] == 2, m)
check("3c Passwoerter und pass als Text bleiben maskiert", m["wifi"] == {"pass": "***", "password": "***"} and m["properties"]["sn"] == "***", m)

for f, art in (("HTTP 404", "ohne_konsole"), ("nicht erreichbar (timed out)", "offline"),
               ("Unknown method", "unbekannt"), ("HTTP 500", "fehler")):
    k._stand.clear(); antwort.update(d=None, f=f)
    j = k.abfrage(0, "Sys.GetStatus")[1]
    check("4 %s -> %s" % (f, art), not j["ok"] and j["art"] == art and f not in json.dumps(j), j)

p = k.page_html()
keys = [set(re.findall(r"(?:^|[ ,{\n])([A-Za-z_0-9]+):'", b)) for b in re.split(r"\n    (?:de|en|fr):\{", p.split("var T = {")[1].split("\n  };")[0])[1:]]
check("5a Texte DE/EN/FR vollstaendig", len(keys) == 3 and keys[0] == keys[1] == keys[2] and len(keys[0]) > 35, [len(x) for x in keys])
check("5b Elemente vorhanden", all('id="%s"' % i in p for i in set(re.findall(r"\$\('(\w+)'\)", p))))
src = open(k.__file__, encoding="utf-8").read()
check("6 nur auf Aktion: kein Takt auf der Seite, kein Hintergrund-Thread", not re.search(r"setInterval|visibilitychange|threading\.(Thread|Timer)", src))
sys.exit(1 if fails else 0)
