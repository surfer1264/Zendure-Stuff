"""8.9.0: Proxy-Protokoll in einer Datei - uebersteht Neustart und App-Update.
Aufruf: test_protokoll.py <Ordner mit zendure_proxy.py> <leerer Daten-Ordner>"""
import datetime
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request

MOD, DD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ["ZENDURE_DATA_DIR"] = DD
sys.path.insert(0, MOD)
import zendure_proxy as z      # noqa: E402

PFAD = os.path.join(DD, "zendure_proxy.log")


def check(name, ok, info=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else "  -> {}".format(str(info)[:300])))


def datei():
    with open(PFAD, encoding="utf-8") as f:
        return f.read().splitlines()


def neu():
    """Wie ein frisch gestarteter Proxy."""
    z.LOGDATEI["zeilen"].clear()
    z.LOGDATEI.update(neu=[], n=0, fehler=None)
    z.LOGBUF.clear()


HEUTE = time.strftime("%Y-%m-%d ")
ST = HEUTE + "12:00:00 "

# 1 Merken, schreiben, einlesen
z.logdatei_laden()
check("1a ohne Datei: leer, kein Fehler", not z.LOGBUF and z.LOGDATEI["fehler"] is None)
z.logdatei_merken(ST, "[zeitplan] SF2400: Laden gestartet (1000 W) - Grüße")
check("1b vor dem Takt noch nichts geschrieben", not os.path.exists(PFAD))
z.logdatei_schreiben()
check("1c geschrieben", datei() == [ST + "[zeitplan] SF2400: Laden gestartet (1000 W) - Grüße"], datei())
t = os.stat(PFAD).st_mtime_ns
z.logdatei_schreiben()
check("1d nichts Neues: Datei bleibt unberuehrt", os.stat(PFAD).st_mtime_ns == t)
neu()
z.logdatei_laden()
check("1e nach Neustart wieder da", list(z.LOGBUF) == datei())

# 2 Was nicht hineingehoert
for m in ('[proxy] "GET /status_api HTTP/1.1" 200 -', "[thingspeak] Hub 0 12:00 gesendet (Eintrag 5)",
          "[bridge] eigene Abfrage config_api (Sollwert)"):
    z.logdatei_merken(ST, m)
check("2a Anfragen und Uploads (nur ohne -q) nicht", not z.LOGDATEI["neu"], z.LOGDATEI["neu"])
z.logdatei_merken(ST, "[bridge] Shelly nicht erreichbar: timeout")
z.logdatei_merken(ST, "Fehler api_key=ABCD1234EFGH5678 an a.b@example.org")
z.logdatei_merken(ST, "x" * 5000)
z.logdatei_schreiben()
d = datei()
check("2b Fehler der Uploads schon", "[bridge] Shelly nicht erreichbar" in d[1], d[1])
check("2c Schluessel und Mail nie in der Datei", "ABCD1234" not in d[2] and "example" not in d[2] and "<SCHLUESSEL>" in d[2], d[2])
check("2d ueberlange Zeile gekuerzt", len(d[3]) == len(ST) + z.LOG_ZEILE_MAX, len(d[3]))
# ab 9.1.1: nur Abrufe, die geklappt haben, fallen weg, Meldungen des Proxys und Fehler bleiben
z.LOGDATEI["neu"].clear()
for m in ('[proxy] "GET /hems HTTP/1.1" 304 -', '[proxy] "POST /kvs_set_api HTTP/1.1" 200 -',
          '[proxy] "GET /schedule HTTP/1.1" 200 -[proxy] "GET /hems HTTP/1.1" 200 -'):
    z.logdatei_merken(ST, m)
check("2e laufende Abrufe (auch zusammengeklebt) nicht", not z.LOGDATEI["neu"], z.LOGDATEI["neu"])
for m in ('[proxy] "GET /report?dev=7 HTTP/1.1" 404 -', "[proxy] code 404, message Geraet unbekannt",
          "[proxy] Fehler bei status_api: Zeitueberschreitung (timeout)", "[proxy] Neuere Version 9.2.0 verfuegbar"):
    z.logdatei_merken(ST, m)
check("2f Fehler und Meldungen des Proxys schon", len(z.LOGDATEI["neu"]) == 4, z.LOGDATEI["neu"])
# Diagnose (LOGBUF) filtert wie die Datei, die Konsole bekommt alles
import io as _io
_kons = _io.StringIO()
_m = z.LogMitschnitt(_kons)
z.LOGBUF.clear()
_m.write('[proxy] "GET /status_api HTTP/1.1" 200 -\n[preise] Einstellung geaendert: Entladeleistung 600 -> 100\n'
         '[proxy] "GET /report?dev=9 HTTP/1.1" 404 -\n')
check("2g Diagnose ohne laufende Abrufe", [x[20:] for x in z.LOGBUF] ==
      ["[preise] Einstellung geaendert: Entladeleistung 600 -> 100", '[proxy] "GET /report?dev=9 HTTP/1.1" 404 -'], list(z.LOGBUF))
check("2h Konsole unveraendert", _kons.getvalue().count("\n") == 3)

# 3 Begrenzung
neu()
os.remove(PFAD)
gross = 0
for i in range(3500):
    z.logdatei_merken(ST, "[zeitplan] Zeile {} mit einer ueblichen Laenge, damit die Groesse der Datei zum echten Protokoll passt".format(i))
    if i % 7 == 0:
        z.logdatei_schreiben()
        gross = max(gross, len(datei()))
z.logdatei_schreiben()
d = datei()
check("3a nie mehr als 1000 + 200 Zeilen", gross <= 1200, gross)
check("3b die neuesten bleiben, ohne Luecke", [int(x.split("Zeile ")[1].split()[0]) for x in d] == list(range(3500 - len(d), 3500)) and len(d) >= 1000, len(d))
check("3c Groesse unter 200 KB", os.path.getsize(PFAD) < 200000, os.path.getsize(PFAD))
check("3d keine Reste", not os.path.exists(PFAD + ".tmp"))
neu()
z.logdatei_laden()
check("3e Neustart: Diagnose 300, Protokoll 1000", len(z.LOGBUF) == 300 and len(z.LOGDATEI["zeilen"]) == 1000)

# 4 Alter und kaputte Datei
neu()
tag = lambda n: (datetime.date.today() - datetime.timedelta(days=n)).isoformat() + " 08:00:00 "
with open(PFAD, "wb") as f:
    f.write((tag(20) + "zu alt\n" + tag(13) + "jung genug\nohne Zeit\n").encode() + b"\xff\xfe\x00kaputt\n" + (ST + "heute\n").encode())
z.logdatei_laden()
check("4a aelter als 14 Tage und Unlesbares faellt weg", [x[20:] for x in z.LOGBUF] == ["jung genug", "heute"], list(z.LOGBUF))

# 5 Datei nicht beschreibbar: nichts geht verloren, Proxy laeuft weiter
neu()
os.remove(PFAD)
os.mkdir(PFAD)
z.logdatei_laden()
z.logdatei_merken(ST, "waehrend der Stoerung")
z.logdatei_schreiben()
check("5a Fehler gemerkt", bool(z.LOGDATEI["fehler"]) and len(z.LOGDATEI["neu"]) == 1, z.LOGDATEI["fehler"])
os.rmdir(PFAD)
z.logdatei_schreiben()
check("5b danach nachgeholt", datei() == [ST + "waehrend der Stoerung"] and z.LOGDATEI["fehler"] is None)

# 6 SIGTERM: Rest sichern, danach mit dem Signal enden
z.logdatei_merken(ST, "kurz vor dem Stopp")
rufe = []
alt = (z.signal.signal, z.os.kill)
z.signal.signal, z.os.kill = (lambda s, h: rufe.append(h)), (lambda p, s: rufe.append((p, s)))
z._beenden(signal.SIGTERM, None)
z.signal.signal, z.os.kill = alt
check("6a letzte Zeile gesichert", datei()[-1].endswith("kurz vor dem Stopp"))
check("6b endet wie bisher", rufe == [signal.SIG_DFL, (os.getpid(), signal.SIGTERM)], rufe)

# 7 Echter Proxy, zweimal gestartet (Shelly nicht erreichbar: eigener Rechner, Port 80)
os.remove(PFAD)
with open(os.path.join(DD, z.CONFIG_FILENAME), "w", encoding="utf-8") as f:
    json.dump({"shelly_ip": "127.0.0.1", "shelly_script_id": 1}, f)
s = socket.socket()
s.bind(("127.0.0.1", 0))
port = s.getsockname()[1]
s.close()
CODE = ("import sys; sys.path.insert(0, sys.argv.pop(1)); import zendure_proxy as z; z.PORT = {}; "
        "z.BIND_ADDRESS = '127.0.0.1'; z.LOG_TAKT_S = 0.5; z.main()").format(port)


def lauf(marke):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.Popen([sys.executable, "-c", CODE, MOD, "-q", "--no-browser", "--no-update-check"],
                         env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                j = json.loads(urllib.request.urlopen("http://127.0.0.1:{}/diag_api?namen=1".format(port), timeout=20).read().decode())
                break
            except OSError:
                time.sleep(0.25)
        else:
            j = {}
        time.sleep(1.5)
    finally:
        p.terminate()
        p.wait(10)
    return j


a, b = lauf(1), lauf(2)
start = "Zendure Dashboard Proxy " + z.APP_VERSION
check("7a erster Start: ein Startblock", a.get("log", "").count(start) == 1, a.get("log"))
check("7b zweiter Start: Protokoll von vorher ist dabei", b.get("log", "").count(start) == 2, b.get("log"))
check("7c auch im Diagnosepaket", b.get("report", "").count(start) == 2)
check("7d keine Adressen im ganzen Protokoll", not z.RE_DIAG_IP.search(b.get("log", "")), b.get("log"))
