<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](termux_EN.md) · [:fr: Français](termux_FR.md)

# Proxy dauerhaft auf einem alten Android-Handy (Termux)

[← zurück zum Dashboard](dashboard.md)

> **Quelle und Dank:** Diese Anleitung stammt von **[@romualdcz](https://github.com/romualdcz)**. Er hat sie in der GitHub-Diskussion **[#170 „Proxy auf Pixel 3a 24/7 als Server“](https://github.com/surfer1264/Zendure-Stuff/discussions/170)** veröffentlicht (03.12.2026) und betreibt damit selbst drei SolarFlow 2400 AC+. Danke dafür!
>
> Übernommen wurde sie inhaltlich unverändert, Stand: seine Version 2 (12/2026) mit Log-Aufzeichnung und täglicher Statistik. Was die Suite ergänzt hat, ist als **Ergänzung** markiert. Getestet hat der Autor auf einem Google Pixel 3a mit LineageOS (Android 15) und einer Fritz!Box. Andere Handys und Router funktionieren ähnlich, die Menüs heißen dort aber anders.

Ein ausgedientes Handy ohne SIM-Karte braucht wenig Strom und kann rund um die Uhr den Dashboard-Proxy betreiben, das Log des Controllers aufzeichnen und jede Nacht die Statistik auswerten – ohne PC, Home Assistant oder NAS.

## Überblick

| Teil | Aufgabe |
| --- | --- |
| **Controller-Shelly** | regelt die Speicher lokal ohne Cloud und liefert das Log für die Statistik |
| **Dashboard-Shelly** | stellt die Daten für das Dashboard bereit |
| **Android-Handy** (hier Pixel 3a mit LineageOS, ohne SIM) | stromsparender Mini-Server im Heimnetz: Proxy mit Dashboard (`zendure_proxy.py`), Log-Aufzeichnung ([Log-Grabber](../Script_poller/readme.md)) und nächtliche [Auswertung](../stat/auswertung/readme.md) |
| **Fritz!Box** | feste Adressen im Heimnetz und verschlüsselter Zugriff von unterwegs per WireGuard-VPN |

In den Befehlen unten stehen Platzhalter: `<IP-Controller-Shelly>`, `<IP-Dashboard-Shelly>` und `<IP-Handy>` durch die eigenen Adressen ersetzen.

## 1. Handy und Shellys vorbereiten

**Apps aus F-Droid installieren:**

- **Termux** – Terminal mit Programmpaketen
- **Termux:Boot** – führt Skripte beim Hochfahren aus. Nach der Installation einmal antippen.

**Einstellungen in Android bzw. LineageOS:**

- **Akkuschutz:** Einstellungen → Akku → Ladekontrolle auf **80 %** begrenzen.
- **Energieverwaltung:** Einstellungen → Apps → Termux und Termux:Boot → Akku auf **Uneingeschränkt**.
- **Autostart:** Einstellungen → Apps → Termux und Termux:Boot → „Über anderen Apps einblenden“ auf **Zulassen**.
- **Bildschirmsperre:** Einstellungen → Sicherheit → Bildschirmsperre auf **Keine**, damit das Handy nach einem Stromausfall sofort wieder läuft.

**Controller-Shelly für die Log-Aufzeichnung freischalten:** Im Browser `http://<IP-Controller-Shelly>` öffnen → Settings → Debug → **Enable WebSocket debug** einschalten. Oder per Befehl:

```bash
curl -X POST -d '{"id":1,"method":"Sys.SetConfig","params":{"config":{"debug":{"websocket":{"enable":true}}}}}' http://<IP-Controller-Shelly>/rpc
```

> **Ergänzung:** Im Original steht im Befehl `"ws"`. Der Shelly erwartet `"websocket"`.

## 2. Pakete und Suite in Termux installieren

```bash
# 1. TUR-Paketquelle einbinden (liefert fertiges pandas für Android)
cat << 'EOF' > /data/data/com.termux/files/usr/etc/apt/sources.list.d/tur.sources
Components: tur tur-on-device tur-continuous
Signed-By: /data/data/com.termux/files/usr/etc/apt/trusted.gpg.d/tur.gpg
Suites: tur-packages
Types: deb
URIs: https://tur.kcubeterm.com
EOF

# 2. System- und Python-Pakete installieren
pkg update && pkg upgrade -y
pkg install -y python python-pandas python-numpy git cronie
pip install websocket-client

# 3. Repository mit Git holen (macht spätere Updates einfach)
cd ~
git clone https://github.com/surfer1264/Zendure-Stuff.git ~/zendure/Zendure-Stuff-main

# 4. Ordner für die Logs der Statistik anlegen
mkdir -p ~/zendure/Zendure-Stuff-main/shelly_script/stat
```

`pandas` und `numpy` braucht nur die Statistik (`analyse.py`), `websocket-client` nur der Log-Grabber. Der Proxy selbst kommt mit Python allein aus.

> **Ergänzung:** Das Original installiert zusätzlich `requests`. Das nutzt keines der Programme, es kann entfallen.

## 3. Proxy und Log-Grabber einrichten

Beide Einstellungsdateien stehen in `.gitignore`. Updates mit Git (Schritt 5) lassen sie unverändert.

**A) Dashboard-Proxy:**

```bash
cat << 'EOF' > ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy_config.json
{
  "shelly_ip": "<IP-Dashboard-Shelly>",
  "shelly_script_id": 1
}
EOF
```

`shelly_script_id` ist die Nummer des Scripts auf dem Dashboard-Shelly (in der Shelly-Oberfläche unter Scripts).

> **Ergänzung:** Diesen Schritt kann man auch weglassen. Fehlt die Datei, öffnet das Dashboard beim ersten Aufruf die Einrichtungsseite, dort Adresse und Script eintragen.

**B) Log-Grabber für den Controller-Shelly:**

```bash
cat << 'EOF' > ~/zendure/Zendure-Stuff-main/shelly_script/Script_poller/config.json
{
  "shelly_ip": "<IP-Controller-Shelly>",
  "target_script_ids": [1],
  "only_script_logs": true,
  "log_to_file": true,
  "log_file_path": "/data/data/com.termux/files/home/zendure/Zendure-Stuff-main/shelly_script/stat/shelly_debug.log",
  "separate_log_files": false,
  "daily_log_rotation": true,
  "show_script_prefix": true,
  "auto_reconnect": true,
  "reconnect_delay": 5,
  "script_fd_base": 100,
  "show_fd_debug": false
}
EOF
```

`target_script_ids` ist die Nummer des Controller-Scripts. Der Log-Grabber schreibt je Tag eine Datei `shelly_debug_<JJMMTT>.log` nach `shelly_script/stat`. Genau dort sucht die Auswertung.

## 4. Automatischer Start und tägliche Auswertung

**A) Boot-Skript** – startet Cron, Proxy und Log-Grabber. Der Wake-Lock hält CPU und WLAN wach:

```bash
mkdir -p ~/.termux/boot
cat << 'EOF' > ~/.termux/boot/start-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
sleep 15

# 1. Cron für die nächtliche Auswertung
pgrep -x crond >/dev/null || crond

# 2. Dashboard-Proxy
cd ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK
python zendure_proxy.py -q --no-browser > ~/zendure.log 2>&1 &

# 3. Log-Grabber (Aufzeichnung rund um die Uhr)
cd ~/zendure/Zendure-Stuff-main/shelly_script/Script_poller
python shelly_log_grabber.py > ~/grabber.log 2>&1 &
EOF
chmod +x ~/.termux/boot/start-zendure.sh
```

> **Ergänzung:** Die Optionen `-q --no-browser` sind gegenüber dem Original neu. `-q` lässt das Zugriffsprotokoll weg, damit `~/zendure.log` nicht wächst. Startmeldung, Fehler und Zeitplan stehen weiter darin. `--no-browser` versucht nicht, auf dem Handy einen Browser zu öffnen. Mehr unter [Startoptionen](dashboard.md#startoptionen).

**B) Auswertung jede Nacht um 01:05 Uhr:**

```bash
(crontab -l 2>/dev/null; echo "5 1 * * * python /data/data/com.termux/files/home/zendure/Zendure-Stuff-main/shelly_script/stat/auswertung/analyse.py >> ~/analyse.log 2>&1") | crontab -
```

`analyse.py` liest die Logs aus `shelly_script/stat` und erzeugt den Bericht. Ein Tag zählt, sobald mindestens 22 Stunden aufgezeichnet sind. Tageswerte erscheinen also erst nach dem ersten vollen Tag. Mehrere Speicher wertet die Auswertung einzeln und als Summe aus.

## 5. Update-Skript

Holt den neuen Stand mit Git in wenigen Sekunden. Einstellungen, Zeitplan und Logs bleiben erhalten:

```bash
cat << 'EOF' > ~/update-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
cd ~/zendure/Zendure-Stuff-main || exit 1
pkill -f zendure_proxy.py
pkill -f shelly_log_grabber.py
git fetch origin
git reset --hard origin/main
sh ~/.termux/boot/start-zendure.sh
echo "Update abgeschlossen!"
EOF
chmod +x ~/update-zendure.sh
```

> **Ergänzung:** `git reset --hard` überschreibt nur Dateien, die zum Repository gehören. Eigene Dateien wie Einstellungen, Zeitplan, Kalibrierzustand und Logs bleiben liegen. Eigene Änderungen an Dateien der Suite gehen dagegen verloren.
>
> **Umstieg von Version 1 dieser Anleitung (Installation per ZIP):** `git clone` braucht einen leeren Zielordner. Vorher Proxy stoppen und den alten Ordner umbenennen:
>
> ```bash
> pkill -f zendure_proxy.py
> mv ~/zendure ~/zendure-alt
> ```
>
> Dann ab Schritt 2 einrichten. Wer schon `~/zendure-daten` mit `ZENDURE_DATA_DIR` nutzt, nimmt die Zeile `export ZENDURE_DATA_DIR=~/zendure-daten` ins neue Boot-Skript vor `cd …` mit. Einrichtung und Zeitplan bleiben dann erhalten, und Schritt 3 A entfällt. Läuft alles, kann `~/zendure-alt` weg.

## 6. Fritz!Box und Zugriff von unterwegs

1. **Feste Adressen:** Auf `http://fritz.box` unter Heimnetz → Netzwerk für das Handy, beide Shellys und alle Speicher die Option **„Diesem Netzwerkgerät immer die gleiche IPv4-Adresse zuweisen“** einschalten.
2. **WLAN-Geräte untereinander:** Unter WLAN → Sicherheit → Weitere Sicherheitseinstellungen den Haken bei **„Die unten angezeigten aktiven WLAN-Geräte dürfen untereinander kommunizieren“** setzen.
3. **WireGuard-VPN:** Unter Internet → Freigaben → VPN (WireGuard) eine Einzelgerät-Verbindung anlegen und den QR-Code mit der WireGuard-App auf dem eigenen Handy scannen.
4. **Aufrufen** – zu Hause und über VPN:
    - **Dashboard:** `http://<IP-Handy>:8000/`. Im Handy-Browser über „Zum Startbildschirm hinzufügen“ als App-Symbol ablegen.
    - **Statistik-Bericht:** unten im Dashboard über „Auswertung: Log-Bericht“ oder direkt `http://<IP-Handy>:8000/bericht_zendure`.

> **Ergänzung:** Den Port 8000 nicht per Portfreigabe ins Internet stellen. Der Proxy hat keine Anmeldung. Von unterwegs nur über das VPN zugreifen.

## 7. Wichtige Befehle

- **Update einspielen:** `sh ~/update-zendure.sh`
- **Von Hand starten:** `sh ~/.termux/boot/start-zendure.sh`
- **Stoppen:** `pkill -f zendure_proxy.py; pkill -f shelly_log_grabber.py`
- **Statistik sofort berechnen:** `python ~/zendure/Zendure-Stuff-main/shelly_script/stat/auswertung/analyse.py`
- **Logs ansehen:** `cat ~/zendure.log` · `cat ~/grabber.log` · `cat ~/analyse.log`
