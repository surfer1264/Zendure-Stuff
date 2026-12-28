"""9.2.0: Seite /setup - bis zu vier Einspeise-Shellys, Leistungsfeld, Suche im Netz.
Aufruf: test_shelly_setup.py <Ordner mit zendure_proxy.py> <leerer Daten-Ordner>
Keine echten Geraete: alle Shellys sind ein lokaler Mock, shelly_url() wird umgelenkt."""
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request

MOD, DD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ["ZENDURE_DATA_DIR"] = DD
sys.path.insert(0, MOD)
import zendure_proxy as z      # noqa: E402


def check(name, ok, info=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else "  -> {}".format(str(info)[:300])))


# ---------------------------------------------------------------- Mock-Shellys
# Netz 10.0.0.x (nur ein Name - angefragt wird 127.0.0.1)
GERAETE = {
    "10.0.0.5": {"shelly": {"gen": 2, "app": "PlusPlugS", "name": "Balkon", "auth_en": False},
                 "status": {"switch:0": {"apower": 312.4}}},
    "10.0.0.6": {"shelly": {"gen": 2, "app": "Pro3EM", "name": "Zaehler", "auth_en": False},
                 "status": {"em:0": {"total_act_power": -1520.0}}},
    "10.0.0.7": {"shelly": {"type": "SHPLG-S", "auth": False}, "settings": {"name": "Garage"},
                 "gen1": {"meters": [{"power": 3.0}]}},
    "10.0.0.8": {"shelly": {"gen": 2, "app": "Plus1", "name": "Flurlicht", "auth_en": False},
                 "status": {"switch:0": {"output": True}}},
    "10.0.0.9": {"shelly": {"gen": 2, "app": "PlusPlugS", "name": "", "auth_en": True}, "auth": True},
    "10.0.0.10": {"shelly": {"gen": 2, "app": "Plus1PM", "name": "Dashboard", "auth_en": False},
                  "status": {"switch:0": {"apower": 0.0}},
                  "scripts": [{"id": 0, "running": False}, {"id": 1, "running": True}, {"id": 2, "running": True}]},
    "10.0.0.11": {"shelly": {"gen": 2, "app": "Plus2PM", "name": "", "auth_en": False},
                  "status": {"switch:0": {"apower": 50.0}, "switch:1": {"apower": 70.0}}},
}


class Mock(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def antwort(self, code, obj=None):
        body = json.dumps(obj).encode() if obj is not None else b""
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        teile = self.path.split("/", 2)       # "", ip, rest
        ip, pfad = teile[1], "/" + (teile[2] if len(teile) > 2 else "")
        g = GERAETE.get(ip)
        if g is None:
            return self.antwort(404)
        if pfad == "/shelly":
            return self.antwort(200, g["shelly"])
        if g.get("auth"):
            return self.antwort(401)
        if pfad == "/settings" and "settings" in g:
            return self.antwort(200, g["settings"])
        if pfad == "/status" and "gen1" in g:
            return self.antwort(200, g["gen1"])
        if pfad == "/rpc/Shelly.GetStatus" and "status" in g:
            return self.antwort(200, g["status"])
        if pfad == "/rpc/Script.List" and "scripts" in g:
            return self.antwort(200, {"scripts": g["scripts"]})
        if pfad == "/script/2/config_api" and ip == "10.0.0.10":
            return self.antwort(200, {"devices": []})
        if pfad.startswith("/script/") and ip == "10.0.0.10":
            return self.antwort(200, {"anders": True})
        return self.antwort(404)


mock = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
threading.Thread(target=mock.serve_forever, daemon=True).start()
PORT = mock.server_address[1]
# 10.0.0.99 antwortet gar nicht (geschlossener Port), wie ein ausgeschaltetes Geraet
z.shelly_url = lambda ip, pfad: "http://127.0.0.1:{}/{}{}".format(1 if ip == "10.0.0.99" else PORT, ip, pfad)

# ---------------------------------------------------------------- 1 Netz pruefen
P = z.suche_netz_pruefen
check("1a 192.168.178.0 -> 192.168.178", P("192.168.178.0") == "192.168.178")
check("1b mit /24 und Adresse darin", P("192.168.1.0/24") == "192.168.1" and P("10.1.2.77") == "10.1.2")
check("1c drei Zahlen reichen", P("172.16.5") == "172.16.5")
check("1d oeffentlich abgelehnt", P("8.8.8.0") is None and P("172.32.0.0") is None and P("193.168.1.0") is None)
check("1e Unsinn abgelehnt", P("") is None and P("abc") is None and P("192.168.300.0") is None and P("192.168.1.0/16") is None)
z.CONFIG = {"shelly_ip": "10.0.0.10", "shelly_script_id": 2}
check("1f Vorschlag = Netz des Dashboard-Shellys", z.suche_netz_vorschlag() == "10.0.0")

# ---------------------------------------------------------------- 2 Leistungsfeld
F = z._einsp_feld_rpc
check("2a switch:0", F({"switch:0": {"apower": 5}}) == (5.0, "switch:0", None))
check("2b Mehrkanal -> kanal0", F({"switch:0": {"apower": 5}, "switch:1": {"apower": 1}})[2] == "kanal0")
check("2c em:0 -> summe3", F({"em:0": {"total_act_power": 9}}) == (9.0, "em:0", "summe3"))
check("2d ohne Leistung", F({"switch:0": {"output": True}}) == (None, None, None))
G = z._einsp_feld_gen1
check("2e Gen1 3EM Summe", G({"emeters": [{"power": 1}, {"power": 2}, {"power": 3}]}) == (6.0, "emeters", "summe3"))
check("2f Gen1 meters[0]", G({"meters": [{"power": 4}]}) == (4.0, "meters[0]", None))
check("2g alte Aufrufer unveraendert", z._einsp_leistung_rpc({"pm1:0": {"apower": 7}}) == 7.0
      and z._einsp_leistung_gen1({"meters": [{"power": 2}]}) == 2.0)

# ---------------------------------------------------------------- 3 Einstellung mit 4 Shellys
cfg, f = z.einspeisung_pruefen({"aktiv": True, "name": "x", "ips": ["10.0.0.5", "10.0.0.6", "", "10.0.0.7", "10.0.0.11", "10.0.0.8"]})
check("3a hoechstens 4 Eintraege, leere uebersprungen", cfg["ips"] == ["10.0.0.5", "10.0.0.6", "10.0.0.7"], cfg)
cfg, f = z.einspeisung_pruefen({"aktiv": True, "ips": ["10.0.0.5", "10.0.0.6", "10.0.0.7", "10.0.0.11"]})
check("3b vier Adressen erlaubt", len(cfg["ips"]) == 4)
res = z.einspeisung_speichern({"aktiv": True, "name": "PV", "ips": ["10.0.0.5", "10.0.0.6", "10.0.0.7", "10.0.0.11"]})
check("3c speichern mit vier erreichbaren Shellys", res.get("ok") and res["test"] == [312, 1520, 0, 50], res)
m = z.einspeisung_messen()
check("3d Summe der Betraege (3 W -> 0)", m == {"power": 312 + 1520 + 0 + 50, "online": 4, "anzahl": 4}, m)
res = z.einspeisung_speichern({"aktiv": True, "name": "PV", "ips": ["10.0.0.5", "10.0.0.8"]})
check("3e ohne Leistungsmessung abgelehnt", not res["ok"] and res["code"] == "nopower" and res["ip"] == "10.0.0.8", res)
res = z.einspeisung_speichern({"aktiv": True, "name": "PV", "ips": ["10.0.0.5", "10.0.0.99"]})
check("3f nicht erreichbar abgelehnt", not res["ok"] and res["code"] == "unreach", res)
with open(z.einspeisung_pfad(), "w", encoding="utf-8") as fh:
    json.dump({"aktiv": True, "name": "Alt", "ips": ["10.0.0.5", "10.0.0.7"]}, fh)
z.einspeisung_laden()
check("3g alte Datei mit 2 Adressen gilt weiter", z.EINSP == {"aktiv": True, "name": "Alt", "ips": ["10.0.0.5", "10.0.0.7"]})

# ---------------------------------------------------------------- 4 GET /einspeisung?detail=1
st = z.einspeisung_stand(False, True)
q = st["quellen"]
check("4a max = 4", st["max"] == 4)
check("4b Gen2 mit Typ, Name, Feld", q[0]["typ"] == "Plus Plug S" and q[0]["name"] == "Balkon" and q[0]["feld"] == "switch:0" and q[0]["w"] == 312, q[0])
check("4c Gen1 mit Typ und Name aus /settings", q[1]["typ"] == "Plug S (Gen1)" and q[1]["name"] == "Garage" and q[1]["feld"] == "meters[0]", q[1])
check("4d ohne detail keine quellen", "quellen" not in z.einspeisung_stand(False))

# ---------------------------------------------------------------- 5 Suche
erg = z.shellys_suchen()
ips = [t["ip"] for t in erg["treffer"]]
check("5a Suche ok im Netz des Dashboard-Shellys", erg["ok"] and erg["netz"] == "10.0.0.0/24", erg)
check("5b alle Mock-Shellys gefunden, sortiert", ips == ["10.0.0.5", "10.0.0.6", "10.0.0.7", "10.0.0.8", "10.0.0.9", "10.0.0.10", "10.0.0.11"], ips)
T = {t["ip"]: t for t in erg["treffer"]}
check("5c Pro3EM: Summe 3 Phasen, Betrag", T["10.0.0.6"]["feld"] == "em:0" and T["10.0.0.6"]["hinweis"] == "summe3" and T["10.0.0.6"]["w"] == 1520)
check("5d Plus 1 ohne PM: nopower", T["10.0.0.8"]["code"] == "nopower" and T["10.0.0.8"]["feld"] is None)
check("5e Passwort: auth, keine Leistung", T["10.0.0.9"]["code"] == "auth" and T["10.0.0.9"]["w"] is None)
check("5f Dashboard-Shelly: laufendes zendash-Script 2 erkannt", T["10.0.0.10"]["script"] == 2, T["10.0.0.10"])
check("5g andere ohne Script", T["10.0.0.5"]["script"] is None)
check("5h Plus 2PM: Kanal 0", T["10.0.0.11"]["hinweis"] == "kanal0" and T["10.0.0.11"]["w"] == 50)
check("5i Gen1 ohne Script-Abfrage", T["10.0.0.7"]["script"] is None and T["10.0.0.7"]["gen"] == 1)
erg2 = z.shellys_suchen("10.0.0.0")
check("5j zweite Suche kommt aus dem Zwischenspeicher", erg2 is erg)
check("5k oeffentliches Netz abgelehnt", z.shellys_suchen("8.8.8.0") == {"ok": False, "code": "netz", "error": z.shellys_suchen("8.8.8.0")["error"]})

# ---------------------------------------------------------------- 6 Seite und Routen ueber den echten Handler
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), z.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:{}/".format(srv.server_address[1])


def hole(pfad, body=None, ctype="application/json"):
    req = urllib.request.Request(BASE + pfad, data=body, headers={"Content-Type": ctype} if body is not None else {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


code, html = hole("setup")
check("6a /setup liefert die Seite", code == 200 and "__CFG__" not in html and '"eingerichtet": true' in html, code)
for k in ("de", "en", "fr"):
    check("6b Sprache " + k + " vorhanden", re.search(r"\b" + k + r": \{ ttl:", html) is not None)
check("6c Netz-Vorschlag eingebettet", '"netz": "10.0.0"' in html)
code, txt = hole("setup/suche", b'{"netz":"10.0.0.0"}')
check("6d POST /setup/suche", code == 200 and json.loads(txt)["ok"], txt)
code, txt = hole("setup/suche", b'{"netz":"10.0.0.0"}', "text/plain")
check("6e ohne JSON abgelehnt", code == 415, code)
code, txt = hole("einspeisung?detail=1")
check("6f GET /einspeisung?detail=1", code == 200 and len(json.loads(txt)["quellen"]) == 2, txt)
z.CONFIG = {"shelly_ip": None, "shelly_script_id": None}
code, html = hole("")
check("6g ohne Dashboard-Shelly: / liefert /setup", code == 200 and '"eingerichtet": false' in html and 'id="dIp"' in html)

# Script der Seite syntaktisch pruefen (node, falls vorhanden)
node = shutil.which("node")
if node:
    js = re.search(r"<script>\n\(function\(\)\{\n  var CFG = (.*?)</script>", html, re.S).group(0)
    js = js[len("<script>"):-len("</script>")]
    pfad = os.path.join(DD, "setup.js")
    with open(pfad, "w", encoding="utf-8") as fh:
        fh.write(js)
    r = subprocess.run([node, "--check", pfad], capture_output=True, text=True)
    check("6h Script der Seite: Syntax ok", r.returncode == 0, r.stderr)
else:
    print("OK   6h uebersprungen (node fehlt)")

srv.shutdown()
mock.shutdown()
