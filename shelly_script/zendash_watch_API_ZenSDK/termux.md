<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](termux_EN.md) · [:fr: Français](termux_FR.md)

# Proxy dauerhaft auf einem alten Android-Handy (Termux)

[← zurück zum Dashboard](dashboard.md)

> **Quelle und Dank:** Diese Anleitung stammt von **[@romualdcz](https://github.com/romualdcz)**. Er hat sie in der GitHub-Diskussion **[#170 „Proxy auf Pixel 3a 24/7 als Server“](https://github.com/surfer1264/Zendure-Stuff/discussions/170)** veröffentlicht (03.12.2026) und betreibt damit selbst drei SolarFlow 2400 AC+. Danke dafür!
>
> Übernommen wurde sie inhaltlich unverändert. Was die Suite ergänzt hat, ist als **Ergänzung** markiert. Getestet hat der Autor auf einem Google Pixel 3a mit LineageOS (Android 15) und einer Fritz!Box. Andere Handys und Router funktionieren ähnlich, die Menüs heißen dort aber anders.

Ein ausgedientes Handy ohne SIM-Karte braucht wenig Strom und kann den Dashboard-Proxy rund um die Uhr betreiben – ohne PC, Home Assistant oder NAS.

## Überblick

- **Controller- und Dashboard-Shelly** regeln die Speicher lokal ohne Cloud und stellen die Daten bereit.
- **Android-Handy** (hier Pixel 3a mit LineageOS, ohne SIM) läuft als stromsparender Mini-Server im Heimnetz. Darauf läuft der Proxy (`zendure_proxy.py`) samt Dashboard.
- **Fritz!Box** gibt dem Handy eine feste Adresse im Heimnetz und ermöglicht per WireGuard-VPN den verschlüsselten Zugriff von unterwegs.

## 1. Handy für den Dauerbetrieb vorbereiten

**Apps aus F-Droid installieren:**

- **Termux** – Terminal mit Programmpaketen
- **Termux:Boot** – führt Skripte beim Hochfahren aus. Nach der Installation einmal antippen.

**Einstellungen in Android bzw. LineageOS:**

- **Akkuschutz:** Einstellungen → Akku → Ladekontrolle auf **80 %** begrenzen.
- **Energieverwaltung:** Einstellungen → Apps → Termux und Termux:Boot → Akku auf **Uneingeschränkt**.
- **Autostart:** Einstellungen → Apps → Termux und Termux:Boot → „Über anderen Apps einblenden“ auf **Zulassen**.
- **Bildschirmsperre:** Einstellungen → Sicherheit → Bildschirmsperre auf **Keine**, damit das Handy nach einem Neustart sofort entsperrt ist.

## 2. Proxy und Dashboard in Termux installieren

In Termux eingeben:

```bash
pkg update && pkg upgrade -y
pkg install python unzip curl -y
curl -L https://github.com/surfer1264/Zendure-Stuff/archive/refs/heads/main.zip -o zendure.zip
unzip zendure.zip -d ~/zendure
```

Der Proxy liegt danach in `~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK`. Er braucht nur Python, keine weiteren Pakete.

> **Ergänzung:** Lege einen eigenen Ordner für Einrichtung und Zeitplan an:
>
> ```bash
> mkdir -p ~/zendure-daten
> ```
>
> Ohne ihn speichert der Proxy Shelly-Adresse, Cloud-Schlüssel, Zeitplan und Kalibrierzustand neben dem Script – also in `~/zendure`. Das Update in Schritt 5 löscht diesen Ordner, und alles wäre weg. Das Boot-Skript unten verweist den Proxy mit `ZENDURE_DATA_DIR` auf den eigenen Ordner.

## 3. Automatisch starten nach einem Neustart (Termux:Boot)

Boot-Skript mit Wake-Lock anlegen. Der Wake-Lock hält CPU und WLAN wach:

```bash
mkdir -p ~/.termux/boot
cat << 'EOF' > ~/.termux/boot/start-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
sleep 15
export ZENDURE_DATA_DIR=~/zendure-daten
cd ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK
python zendure_proxy.py -q --no-browser > ~/zendure.log 2>&1 &
EOF
chmod +x ~/.termux/boot/start-zendure.sh
```

> **Ergänzung:** Die Zeile `export ZENDURE_DATA_DIR=…` und die Optionen `-q --no-browser` sind gegenüber dem Original neu. `-q` lässt das Zugriffsprotokoll weg, damit `~/zendure.log` nicht wächst. Startmeldung, Fehler und Zeitplan stehen weiter darin. `--no-browser` versucht nicht, auf dem Handy einen Browser zu öffnen. Mehr unter [Startoptionen](dashboard.md#startoptionen).

**Nützliche Befehle:**

- Log ansehen: `cat ~/zendure.log`
- Von Hand starten: `sh ~/.termux/boot/start-zendure.sh`
- Stoppen: `pkill -f zendure_proxy.py`

## 4. Fritz!Box und Zugriff von unterwegs

1. **Feste Adresse:** Auf `http://fritz.box` unter Heimnetz → Netzwerk → das Handy die Option **„Diesem Netzwerkgerät immer die gleiche IPv4-Adresse zuweisen“** einschalten.
2. **WLAN-Geräte untereinander:** Unter WLAN → Sicherheit → Weitere Sicherheitseinstellungen den Haken bei **„Die unten angezeigten aktiven WLAN-Geräte dürfen untereinander kommunizieren“** setzen.
3. **WireGuard-VPN:** Unter Internet → Freigaben → VPN (WireGuard) eine Einzelgerät-Verbindung anlegen und den QR-Code mit der WireGuard-App auf dem eigenen Handy scannen.
4. **Aufrufen** – zu Hause und über VPN: `http://<Adresse-des-Handys>:8000/`. Im Handy-Browser über „Zum Startbildschirm hinzufügen“ als App-Symbol ablegen. Beim ersten Aufruf einrichten wie unter [Als Python-Prozess starten](dashboard.md#als-python-prozess-starten), Schritt 4.

> **Ergänzung:** Den Port 8000 nicht per Portfreigabe ins Internet stellen. Der Proxy hat keine Anmeldung. Von unterwegs nur über das VPN zugreifen.

## 5. Updates

Erscheint eine neue Version, reichen diese Befehle in Termux:

```bash
pkill -f zendure_proxy.py
rm -rf ~/zendure ~/zendure.zip
curl -L https://github.com/surfer1264/Zendure-Stuff/archive/refs/heads/main.zip -o zendure.zip
unzip zendure.zip -d ~/zendure
sh ~/.termux/boot/start-zendure.sh
```

> **Ergänzung:** Einrichtung, Zeitplan und Kalibrierzustand bleiben erhalten, weil sie in `~/zendure-daten` liegen (Schritt 2).
>
> **Schon eingerichtet ohne `~/zendure-daten`?** Vor dem ersten Update die Dateien in den eigenen Ordner kopieren und das Boot-Skript wie in Schritt 3 anpassen:
>
> ```bash
> mkdir -p ~/zendure-daten
> cp ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK/zendure_*.json ~/zendure-daten/
> ```
>
> Danach ist die Startmeldung im Log der schnellste Test: Sie nennt die Versionen, und das Dashboard fragt nicht erneut nach der Shelly-Adresse.
