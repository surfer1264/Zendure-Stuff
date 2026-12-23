<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](readme_EN.md) · [:fr: Français](readme_FR.md)

# Der Configurator

Einrichtung, Update und Upload der Scripte für die lokale Steuerung deiner Zendure-Speicher.

🎬 **Video:** [Die Installation Schritt für Schritt](../videos/suite_installation.mp4) (1¼ Min.) · [alle Videos](../doku/videos.md)

Änderungen je Version: [Changelog](CHANGELOG.md).

**So gehst du vor:**

| Schritt | Was | Kapitel |
| --- | --- | --- |
| 1 | Helfer herunterladen (Windows, Mac) | [2](#2-helfer-herunterladen-exe) |
| 2 | Shellys einrichten | [3](#3-neu-konfigurieren-erstkonfiguration) |
| danach | Updates mit der EXE, Configurator auf dem eigenen Rechner installieren oder Home-Assistant-App | [4](#4-update), [5](#5-auf-diesem-rechner-installieren), [6](#6-home-assistant-app) |
| danach | automatische Updates ohne Browser (braucht die Installation aus 5) | [9](#9-auto-update-auto_updatepy) |
| statt 1 | ohne EXE direkt mit Python, z. B. auf Raspberry Pi oder Synology | [7](#7-python-ohne-exe) |
| ohne Komfort | Web-Configurator: erzeugt nur die Konfiguration, hochladen von Hand | [8](#8-web-configurator) |

Direkt-Upload, Update, Speicherprüfung, Ein/Aus-Schalter und Log-Aufzeichnung gibt es nur mit dem **lokalen Helfer** (`zendure_local_helper.py`). Er steckt in der EXE, in der Installation, in der Home-Assistant-App und im Python-Script und arbeitet überall gleich.

## 1. Funktionsumfang

Der Configurator ist ein Assistent: Er fragt deine Geräte ab, erzeugt die konfigurierten Scripte und lädt sie auf die Shellys.

| Shelly | Script | Aufgabe |
| --- | --- | --- |
| **Controller-Shelly** | Controller (`zerooutput_multi_kvs`) | regelt Laden und Entladen der Speicher, hält die live änderbaren Einstellungen (KVS) |
| **Dashboard-Shelly** | zenDash-API + Watchdog (`zendash_watch`) | ein Script, beide Funktionen einzeln abschaltbar |

- **Controller** – regelt Netzbezug bzw. -export über die Speicher
- **zenDash-API** – liefert die Daten fürs Dashboard; darüber lassen sich Controller-Einstellungen ändern
- **Watchdog** – meldet Akku voll, Temperatur, Zellspannung und Geräteausfall; Übersicht morgens und abends

Die Funktionen sind frei kombinierbar und auch nachträglich einrichtbar. Gemeinsame Angaben (Geräteliste, Netzquelle, Benachrichtigungen) werden einmal abgefragt und in beide Scripte eingetragen.

<img width="800" alt="Startseite des Configurators" src="../img/start_de.png" />

Sprachen: Deutsch, Englisch, Französisch.

## 2. Helfer herunterladen (EXE)

Programm ohne Installation und ohne Python. Startet den Configurator im Browser und verbindet ihn mit den Shellys.

👉 **[Aktuelle Version (latest release)](https://github.com/surfer1264/Zendure-Stuff/releases/latest)**

- [Windows (64 Bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe)
- [Windows (32 Bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe)
- [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) – nur Apple Silicon (M1 oder neuer)

Die Datei ist nicht signiert, beim ersten Start warnt das Betriebssystem:

- **Windows:** SmartScreen „Windows hat den Computer geschützt“ → „Weitere Informationen“ → „Trotzdem ausführen“.
- **macOS:** Rechtsklick → „Öffnen“ → erneut „Öffnen“. Bei Problemen (häufig ab macOS Sequoia): [macOS-Anleitung](local_helper/mcos_helper.md).

Download [prüfen](#integrität-des-downloads-prüfen) (optional).

- Das Fenster des Helfers muss während Einrichtung oder Update offen bleiben. Beenden: Fenster schließen oder `Strg+C`.
- Der Helfer läuft nur unter `http://127.0.0.1:8787` und ist aus dem Netzwerk nicht erreichbar.
- Er speichert nach einem Upload nur die **IP-Adressen** der beiden Shellys. Shelly-Passwörter hält er nur im Arbeitsspeicher, bis er beendet wird.

Im Startdialog stehen die Menüpunkte dieser Seite: „Neu konfigurieren oder manuell updaten“ ([3](#3-neu-konfigurieren-erstkonfiguration)), „Updaten“ ([4](#4-update)), „Auf diesem Rechner installieren“ ([5](#5-auf-diesem-rechner-installieren)), „Log aufzeichnen“ ([10](#10-log-aufzeichnen)) und „Downloads“ ([14](#14-download)).

## 3. Neu konfigurieren (Erstkonfiguration)

Helfer starten, im Startdialog **„Neu konfigurieren oder manuell updaten“** wählen. Nicht benötigte Schritte werden übersprungen.

| Schritt | Inhalt |
| --- | --- |
| **Funktionen** | Controller, zenDash-API und/oder Watchdog wählen, **IP-Adressen beider Shellys** eintragen. Vorhandene Konfiguration hier [einlesen](#konfiguration-einlesen). |
| **Geräte** | Speicher mit IP, maximaler Leistung, Reserve (`minSoc`), Ladegrenze (`maxSoc`) und Watchdog-Überwachung. „Testen“ öffnet den Report des Speichers. Für die Bridge eines anderen Anbieters auch mit Port und Name, z. B. `192.168.178.20:8090/hyper` (ab 3.4.7, ohne Unterstützung für die Regelgüte). **„Speicher suchen und Werte holen“** (ab 3.5.0, nur mit Helfer) findet die Speicher im Heimnetz und liest Einspeisegrenze, höchste Ladeleistung, Reserve (`minSoc`) und Ladegrenze (`maxSoc`) vom Gerät. Übernommen wird erst auf Klick. |
| **Netzquelle** | Controller auf einem Shelly Pro 3EM, ein anderer Pro 3EM im Netz oder ein Messgerät mit JSON-Schnittstelle (Vorlagen: Zendure Smart Meter 3CT, Zendure D0, everHome EcoTracker, Shelly 3EM ohne Pro, Shelly Pro 3EM einphasig, Tasmota). „Testen“ öffnet die URL, „So findest du den Feldnamen“ hilft beim Feld. |
| **Laden vom Netz** | Geräte, die Überschuss aus anderen Anlagen aufnehmen. |
| **Benachrichtigungen** | Webhook, Signal oder WhatsApp, gemeinsam für Controller und Watchdog. |
| **Watchdog-Schwellen** | Melde- und Rücksetzwerte für Akku voll, Zellspannung, Temperatur. Standard 99/90 %, 2,9/3,1 V, 45/30 °C. |
| **Bei vollem Akku / KVS** | Umgang mit Netzexport bei vollen Akkus; Live-Einstellungen (KVS) ein/aus. Ohne KVS zeigt das Dashboard nur an. |
| **Regelparameter** | Sollwert, Hysterese, Schwellen für die Leistungsverteilung, vorausgefüllt aus der Geräteliste oder der eingelesenen Konfiguration. Bei späteren Geräteänderungen werden sie **nicht** angepasst, siehe [Controller-Dokumentation](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/readme.md). |
| **Ergebnis** | fertige Scripte, Upload, siehe unten. |

Hinweise zur Netzquelle: Zendure D0 einmalig über HEMS in der Zendure-App freischalten (betrifft nur den Zähler, die Speicher bleiben aus dem HEMS entfernt). EcoTracker: „Lokaler HTTP-Server“ in der everHome-App einschalten. **Shelly Pro 3EM einphasig (Profil `monophase`): funktioniert nur über `http_json`,** nicht über `local` oder `remote`, auch wenn der Controller direkt darauf läuft. Dazu die Vorlage wählen, am Ende der URL die Zange am Netzanschluss wählen (`id=0`, `1` oder `2`) und die echte IP eintragen, nicht `127.0.0.1`. Tasmota: `<Gerät>` im Feldnamen ersetzen. Verschachtelte Felder mit Punkten, z. B. `StatusSNS.DVS7420.power`.

### Ergebnis-Schritt

1. **Übersicht** – Script je Shelly mit Version (beim Update „installiert → neu“), „Deine Entscheidungen“ aufklappbar.
2. **Vor dem Hochladen** – Regel-Intervall, **🐞 Debug-Ausgaben** je Script (nur zur Fehlersuche, danach wieder aus), beim Update „Alten Stand sichern“.
3. **⚡ Direkt hochladen** *(nur mit Helfer)* – lädt das Script auf den Shelly, startet es und aktiviert den Autostart. Liegen weitere Scripte auf dem Shelly, folgt eine Rückfrage ([Mehrere Scripte](#mehrere-scripte-auf-einem-shelly)). **„⚡ Beide hochladen“** lädt erst den Controller, dann zenDash-API + Watchdog. Danach merkt sich der Helfer die IPs.
4. **Dashboard-Proxy** – Links zum passenden Proxy (nur mit Dashboard).
5. **Script oder Konfiguration sichern** – **🔗 Komplettes Script von GitHub speichern** (Datei z. B. `zerooutput_multi_kvs_mini_v5.4.0.js`, zum [Hochladen von Hand](#script-von-hand-hochladen)) oder **📋 Kopieren / 💾 Nur CONFIG-Block speichern** (Block `let CONFIG = { ... };` als Sicherung). Beides lässt sich wieder [einlesen](#konfiguration-einlesen).
6. **So lädst du das Script auf den Shelly hoch** – Anleitung für den Upload von Hand, ohne Helfer aufgeklappt.

## 4. Update

Bringt die Scripte auf die neueste Version, die Einstellungen bleiben erhalten. Voraussetzung: Die Shellys wurden einmal [eingerichtet](#3-neu-konfigurieren-erstkonfiguration).

Der Menüpunkt **„Updaten“** ist überall derselbe, du kannst ihn nutzen mit:

- der **EXE** ([2](#2-helfer-herunterladen-exe)),
- dem **installierten Configurator** auf deinem Rechner (`start_configurator`, [5](#5-auf-diesem-rechner-installieren)),
- der **Home-Assistant-App** ([6](#6-home-assistant-app)).

Ohne Browser und zeitgesteuert geht es mit [`auto_update.py`](#9-auto-update-auto_updatepy).

### Ablauf beim Update

1. Helfer starten, im Startdialog **„Updaten“** wählen.
2. Shelly-IPs prüfen (vom letzten Upload gemerkt), mindestens eine.
3. Der Configurator vergleicht die installierten Versionen mit GitHub:

    | Status | Bedeutung |
    | --- | --- |
    | **Update verfügbar** | neuere Version, Änderungen darunter aufgelistet, automatisch angehakt |
    | **aktuell** | nichts zu tun |
    | **neuer als GitHub** | Test- oder Vorabversion, nichts zu tun |
    | **nicht installiert** / **kein eindeutiges Script** | Update nicht möglich, [„Neu konfigurieren oder manuell updaten“](#3-neu-konfigurieren-erstkonfiguration) |
    | **Shelly nicht erreichbar** | siehe [Fehlermeldungen](#12-fehlermeldungen) |

    Darunter steht, ob es einen neuen Configurator/Helfer gibt (Download-Link bzw. in der Home-Assistant-App der Weg zum Update). Beim Öffnen der Seite erscheint dieser Hinweis auch oben (nur mit Internet).

4. Scripte anhaken → **„Jetzt updaten“**. Die Konfiguration wird vom Shelly gelesen, der Configurator springt zum Ergebnis.
5. **„⚡ Direkt hochladen“**. Das neue Script ersetzt das alte unter derselben Script-Nummer und wird gestartet.
6. Bei „zenDash-API + Watchdog“: **Dashboard-Proxy** prüfen. Proxy und Script haben eigene Versionsnummern; ein neues Script kann einen neueren Proxy voraussetzen. Update-Tabelle und Hinweis nach dem Upload nennen die Download-Links bzw. den Weg in Home Assistant.

### Übernahme der Einstellungen

- Alle Werte werden übernommen, auch solche, die der Assistent nicht abfragt (z. B. `dampingFactor`, `interval`, Watchdog-Schwellen). Neue Einstellungen erhalten ihren Standardwert.
- **Alten Stand sichern:** Häkchen „Vor dem Hochladen alten Stand sichern“ (Standard an, nur mit Helfer). Speichert das bisherige Script als Datei, z. B. `zerooutput_multi_kvs_v5.3.12_backup_261113-0915.js`. Die Datei enthält Zugangsdaten (Tokens, Passwörter, Telefonnummern) – nicht weitergeben. Zurück zum alten Stand: Datei [von Hand hochladen](#script-von-hand-hochladen).
- **Regel-Intervall (`interval`):** Empfehlung 3000 ms + 500 ms je Gerät (1 Gerät 3500 ms, 2 Geräte 4000 ms, 3 Geräte 4500 ms), bei Neueinrichtung gesetzt. Die Ergebnisseite zeigt Wert und Empfehlung; änderbar auf die Empfehlung oder einen eigenen Wert ab 3000 ms. Bei abweichendem übernommenem Wert gibt es zusätzlich „Beibehalten“; ohne Auswahl bleibt der bisherige Wert.
- **Debug-Ausgaben umschalten:** „Updaten“ wählen, Häkchen setzen bzw. entfernen, hochladen.

### Update ohne Helfer

**„Neu konfigurieren oder manuell updaten“** → Konfiguration [einlesen](#konfiguration-einlesen) → durchklicken → Script speichern → [von Hand hochladen](#script-von-hand-hochladen).

## 5. Auf diesem Rechner installieren

Holt Configurator, Dashboard-Proxy, Script Poller und Statistik-Auswertung als Python-Fassung aus dem neuesten Release in einen Ordner, mit Start-Dateien für Windows, Mac und Linux. Danach brauchst du die EXE nicht mehr. Nur mit dem Helfer auf diesem Rechner, als [EXE](#2-helfer-herunterladen-exe) oder [Python-Script](#7-python-ohne-exe); nicht im Web-Configurator und nicht in der Home-Assistant-App. Die installierten Teile brauchen Python, auch wenn der Helfer als EXE läuft – so kommt man z. B. von der EXE zum Script Poller.

1. Startdialog → **„Auf diesem Rechner installieren“**.
2. Python wird geprüft (ab 3.7). Fehlt es, zeigt der Configurator einen Link zu python.org; installieren geht trotzdem, starten erst mit Python.
3. Teile ankreuzen: **Configurator mit lokalem Helfer**, **Dashboard-Proxy**, **Script Poller**, **Statistik-Auswertung**.
4. Zielordner eintragen. Vorschlag: der Ordner der letzten Installation (ab 3.4.4, der Helfer merkt ihn sich im Benutzerordner), läuft der Helfer selbst aus einer Installation dieser Ordner, sonst `Zendure` im Benutzerordner. Laufwerke, Systemordner und fremde Ordner mit Inhalt werden abgelehnt.
5. **„Installieren“**.

Danach zeigt der Configurator die Start-Dateien `start_configurator`, `start_dashboard` und (ab 3.4.3, mit dem Configurator) `start_auto_update` (Windows `.cmd`, Mac `.command`, Linux `.sh`) mit Kopierknopf. `start_auto_update` ruft [`auto_update.py --suite`](#9-auto-update-auto_updatepy) auf, weitere Optionen werden angehängt. `start_configurator` startet den Helfer aus der Installation, für Updates wie in [4](#4-update). Der Dashboard-Proxy startet leise (`-q`): Startmeldung ja, keine Zeile je Zugriff. Ganz still, nur Fehler: `start_dashboard -s`.

- **Nachinstallieren und Aktualisieren:** einfach erneut in denselben Ordner installieren. Bereits installierte Teile sind vorgewählt. Automatisch: [`auto_update.py --suite`](#9-auto-update-auto_updatepy).
- **Eigene Einstellungen bleiben:** vorhandene `.json`-Dateien (Helfer-, Proxy- und Poller-Config) werden nicht überschrieben.
- **Shelly-Scripte:** Bei jeder Installation kommen `Controller/zerooutput_multi_kvs_mini.js` und `zendash_watch_API_ZenSDK/zendash_watch_mini.js` mit, ohne Auswahl. Es sind Vorlagen ohne eigene Einstellungen: Zum Anpassen von Hand den CONFIG-Block ausfüllen, dann [von Hand hochladen](#script-von-hand-hochladen). Fertig konfigurierte Scripte erzeugt und lädt der Configurator.
- **Statistik-Auswertung:** braucht nur Python ab 3.8, keine weiteren Pakete. Ist das gefundene Python älter, zeigt der Configurator das bei der Python-Zeile. Logs in den Ordner `stat` legen, dann `stat\auswertung\analyse.cmd` starten. Details in der [Anleitung der Auswertung](../stat/auswertung/readme.md).
- **Prüfung:** Das Paket `zendure_suite.zip` und jede Datei darin werden per SHA-256 geprüft. `.md`-Dateien sind nicht dabei.
- Läuft schon ein Helfer auf Port 8787, startet der neu installierte nicht. Den alten vorher beenden.

## 6. Home-Assistant-App

Configurator und Helfer als App unter Home Assistant OS, nutzbar auch von Tablet oder Handy. Alle Funktionen des Helfers, auch die Erstkonfiguration – die EXE brauchst du dafür nicht. Nicht möglich: „Auf diesem Rechner installieren“ und `auto_update.py`.

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Repository `https://github.com/surfer1264/ha-zendure-apps` im App Store hinzufügen, App „Zendure Multi-Configurator“ installieren, starten, „Web-UI öffnen“.

👉 **[Anleitung für die Home-Assistant-App](HA_zendure_installer/INSTALLATION.md)**

## 7. Python ohne EXE

Für Rechner, auf denen die EXE nicht läuft oder die ohnehin dauerhaft an sind: Linux, Mac mit Intel, Raspberry Pi, Synology mit Python 3. Der Helfer ist dasselbe Programm wie in der EXE, nur als Python-Script.

**Synology mit DSM 7:** Einfacher geht es mit dem Paket für das Paket-Zentrum, ohne Terminal und ohne SSH-Tunnel. 👉 **[Anleitung für das Synology-Paket](Synology_zendure_configurator/INSTALLATION.md)**

Dateien laut [14. Download](#14-download) in einen Ordner legen, dort ein Terminal öffnen:

```bash
python3 zendure_local_helper.py
```

Unter Windows ggf. `python` oder `py`. Das Fenster offen lassen, beenden mit `Strg+C`. Auf einem Rechner mit Bildschirm öffnet sich der Browser automatisch.

**Ohne Bildschirm** (Raspberry Pi, Synology): Der Helfer nimmt nur Anfragen vom selben Gerät an. Vom PC aus per SSH-Tunnel verbinden und dann im Browser des PCs `http://127.0.0.1:8787` öffnen:

```bash
ssh -L 8787:127.0.0.1:8787 benutzer@<IP-des-Geräts>
ZENDURE_HELPER_NO_BROWSER=1 python3 zendure_local_helper.py
```

Läuft der Helfer, holt [Auf diesem Rechner installieren](#5-auf-diesem-rechner-installieren) die übrigen Python-Teile samt Start-Dateien. Auf einem dauerhaft laufenden Gerät bieten sich danach Dashboard-Proxy und [Auto-Update](#9-auto-update-auto_updatepy) per cron an.

## 8. Web-Configurator

👉 [Web-Configurator öffnen](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html)

Ohne Download und ohne Helfer, dafür ohne Komfort: Er erzeugt nur die Konfiguration bzw. das fertige Script. Hochladen musst du es [von Hand](#script-von-hand-hochladen); Update, Speicherprüfung, Ein/Aus-Schalter und Log-Aufzeichnung gibt es nicht. Läuft der Helfer im Hintergrund, schaltet der Web-Configurator dessen Funktionen frei.

## 9. Auto-Update (`auto_update.py`)

Aktualisiert die Scripte auf den Shellys ohne Browser, z. B. jede Woche über die Aufgabenplanung oder cron. Macht dasselbe wie „Updaten“ im Configurator.

**Voraussetzungen:**

1. **Erstkonfiguration** ([3](#3-neu-konfigurieren-erstkonfiguration)): `auto_update.py` aktualisiert nur, die erste Einrichtung samt CONFIG-Block macht der Configurator.
2. **Installation auf diesem Rechner** ([5](#5-auf-diesem-rechner-installieren)) mit dem Teil Configurator: `auto_update.py` liegt dort in `Multiconfigurator/local_helper/` neben dem Helfer.
3. Python ab 3.7 und Internet (ohne Internet nur `--lokal`).
4. Shelly-Passwort, falls gesetzt: Umgebungsvariable `ZENDURE_SHELLY_PASSWORD`, sonst Abfrage im Terminal.

So arbeitet es:

- **Helfer:** Läuft keiner, startet es `zendure_local_helper.py` aus demselben Ordner ohne Browser und beendet ihn danach. Ein laufender Helfer (auch die EXE) wird mitbenutzt.
- **Neues Script:** wie im Configurator aus dem Versions-Manifest auf GitHub, Prüfsumme wird geprüft. Ohne Internet mit `--lokal`: die mini-Scripte aus der Installation.
- **Einstellungen:** Der CONFIG-Block wird vom Shelly gelesen und unverändert übernommen. Neue Einstellungen einer neuen Version gelten mit ihrem Standardwert; sehen und ändern kannst du sie im Configurator.
- **Sicherung:** Der alte Code landet vorher im Ordner `sicherung` neben dem Script (enthält Zugangsdaten, nicht weitergeben).
- **Prüfung:** Danach muss das Script laufen und die neue Version melden.
- **Installation mit aktualisieren (`--suite`):** Vorher werden auch die Python- und HTML-Dateien der Installation aktualisiert, wie mit „Auf diesem Rechner installieren“: installierte Version (`install.json`) mit dem neuesten Release vergleichen, bei Bedarf dieselben Teile neu installieren. Eigene `.json`-Dateien bleiben. Ein selbst gestarteter Helfer wird danach neu gestartet, damit die Shellys schon mit dem neuen Helfer aktualisiert werden. Ein laufender Dashboard-Proxy nutzt die neuen Dateien erst nach seinem Neustart.

```text
python3 auto_update.py                    beide Shellys, IPs vom letzten Upload
python3 auto_update.py --pruefen          nur anzeigen, nichts hochladen
python3 auto_update.py --nur ctrl --ctrl 192.168.1.50
python3 auto_update.py --suite           erst Installation, dann beide Shellys
python3 auto_update.py --nur suite       nur die Installation
python3 auto_update.py --nur suite --ziel ~/Zendure   Installation in einem anderen Ordner
```

Unter Windows `py -3` statt `python3`.

### Optionen

| Option | Werte | Standard | Wirkung |
| --- | --- | --- | --- |
| `--ctrl` | IP | gemerkte IP | Controller-Shelly |
| `--zdw` | IP | gemerkte IP | Shelly mit zenDash-API + Watchdog |
| `--nur` | `ctrl`, `zdw`, `suite` | beide Shellys | nur dieses Script bzw. nur die Installation |
| `--suite` | – | aus | vorher die Installation auf diesem Rechner aktualisieren |
| `--ziel` | Ordner | Installation, in der das Script liegt, sonst die vom Helfer gemerkte (ab 1.2.0) | Installationsordner für `--suite` |
| `--lokal` | – | aus | mini-Scripte der Installation statt Versions-Manifest |
| `--pruefen` | – | aus | nur anzeigen, nichts ändern |
| `--immer` | – | aus | auch bei gleichem Stand aktualisieren |
| `--fremde` | `behalten`, `loeschen` | abbrechen | Umgang mit weiteren Scripten auf dem Shelly |
| `--sicherung` | Ordner | `sicherung` neben dem Script | Ablage des alten Codes |
| `--helfer` | URL | `http://127.0.0.1:8787` | Adresse des Helfers |
| `--version` | – | – | Version anzeigen |

Es bricht ab, ohne etwas zu ändern, wenn ein Eingriff nötig ist: kein oder mehr als ein passendes Script, weitere Scripte ohne `--fremde`, Passwort fehlt, bei `--suite` keine Installation (`install.json` fehlt), oder die neue Version hat ein anderes `CONFIG_SCHEMA` (dann über den Configurator updaten). Exit-Code: 0 aktuell bzw. aktualisiert, 1 Fehler, 2 Eingriff nötig.

**IPs besser fest angeben.** Die gemerkten IPs stehen in der `zendure_helper_config.json` neben dem Helfer, der zuletzt hochgeladen hat. War das die EXE in einem anderen Ordner, findet der Helfer der Installation sie nicht („Keine Shelly-IP bekannt“). Mit `--ctrl` und `--zdw` gibt es dieses Problem nicht.

### Start-Datei `start_auto_update`

Ab Configurator 3.4.3 legt „Auf diesem Rechner installieren“ im Zielordner neben den anderen Start-Dateien `start_auto_update` an (Windows `.cmd`, Mac `.command`, Linux `.sh`). Sie startet `auto_update.py --suite` mit dem gefundenen Python, weitere Optionen werden angehängt, z. B. `start_auto_update --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51`.

- **Doppelklick:** zeigt die Ausgabe. Unter Windows wartet das Fenster am Ende auf eine Taste.
- **Aufgabenplanung (Windows):** mit `/auto` als erstem Parameter aufrufen, dann wartet es am Ende nicht und gibt den Exit-Code weiter. Ohne `/auto` bliebe die Aufgabe am Tastendruck hängen.
- **cron (Linux, Mac):** wartet nie, einfach aufrufen.
- Bestehende Installationen bekommen die Datei beim nächsten „Auf diesem Rechner installieren“ bzw. `auto_update.py --suite` mit einem Helfer ab 3.4.3.

### Windows

Die Beispiele gehen vom vorgeschlagenen Zielordner `%USERPROFILE%\Zendure` aus.

Von Hand in der Eingabeaufforderung:

```bat
cd /d "%USERPROFILE%\Zendure\Multiconfigurator\local_helper"
py -3 auto_update.py --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51
py -3 auto_update.py --ctrl 192.168.1.50 --zdw 192.168.1.51
```

Automatisch über die Aufgabenplanung mit der Start-Datei, hier jeden Sonntag um 3 Uhr Installation und Shellys, Ausgaben in `auto_update.log`:

```bat
schtasks /Create /TN "Zendure Auto-Update" /SC WEEKLY /D SUN /ST 03:00 /TR "cmd /c \"\"%USERPROFILE%\Zendure\start_auto_update.cmd\" /auto --ctrl 192.168.1.50 --zdw 192.168.1.51 >> \"%USERPROFILE%\Zendure\auto_update.log\" 2>&1\""
```

- Ohne Start-Datei (Installation vor 3.4.3): `/TR "cmd /c py -3 \"%USERPROFILE%\Zendure\Multiconfigurator\local_helper\auto_update.py\" --suite --ctrl … >> \"%USERPROFILE%\Zendure\auto_update.log\" 2>&1"`.
- Die Aufgabe läuft, wenn du angemeldet bist und der Rechner an ist. Der Helfer startet ohne Fenster und wird danach beendet.
- Testlauf sofort: `schtasks /Run /TN "Zendure Auto-Update"`, entfernen: `schtasks /Delete /TN "Zendure Auto-Update"`.
- Shelly-Passwort, nur falls gesetzt: einmal `setx ZENDURE_SHELLY_PASSWORD "<PASSWORT>"`. Gilt für danach gestartete Programme und steht unverschlüsselt im Benutzerprofil.
- Im Log nachsehen: Bei „Eingriff noetig“ (Exit-Code 2) einmal über den Configurator updaten. Die Ausgaben sind ohne Umlaute, damit Konsole und Log lesbar bleiben.

### Linux und Mac (cron)

```bash
cd ~/Zendure/Multiconfigurator/local_helper
python3 auto_update.py --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51
```

Eintrag mit `crontab -e`, jeden Sonntag um 3 Uhr, mit Installation und Shellys (Mac: `start_auto_update.command`):

```text
0 3 * * 0  ~/Zendure/start_auto_update.sh --ctrl 192.168.1.50 --zdw 192.168.1.51 >> ~/Zendure/auto_update.log 2>&1
```

Ohne Start-Datei (Installation vor 3.4.3): `cd ~/Zendure/Multiconfigurator/local_helper && python3 auto_update.py --suite …`.

Das Shelly-Passwort, falls gesetzt, vor den Befehl schreiben: `ZENDURE_SHELLY_PASSWORD='<PASSWORT>' python3 …`. Die crontab ist nur für dich lesbar.

## 10. Log aufzeichnen

Zeichnet die Meldungen eines Shelly auf. Nur mit Helfer.

1. Startdialog → **„Log aufzeichnen“**.
2. IP eintragen (oder Controller-/Dashboard-Shelly anklicken) → **„Scripte anzeigen“**.
3. Script auswählen.
4. Dauer: **140 s** oder **900 s** (15 Min.).
5. **„Aufzeichnung starten“**.

Der Helfer startet das Script neu, zeichnet auf und speichert das Log als Datei, z. B. `zerooutput_multi_kvs_v5.4.0_261010-1432.log`. Die letzten Zeilen zeigt der Configurator an, ebenso einen Hinweis, wenn das Script danach nicht läuft.

- **Gefiltert (Standard):** „Nur Ausgaben des gewählten Scripts aufzeichnen“ – nur Script-Ausgaben.
- **Ungefiltert:** Häkchen entfernen – zusätzlich Systemmeldungen (nötig, wenn das Script nicht startet oder Speicher fehlt). Script-Zeilen sind mit `[Script 8]` markiert.
- **Größe:** 900 s ≈ 225 Regelzyklen beim Controller, gefiltert etwa 150–450 KB.
- **Maskierung:** Webhook-IDs, Tokens, API-Keys, Passwörter und Telefonnummern werden durch `***` ersetzt, Seriennummern bis auf die letzten 4 Zeichen. IP-Adressen bleiben. Vor dem Teilen trotzdem durchsehen.
- ⚠️ Beim Controller pausiert die Regelung während des Neustarts einige Sekunden. Seite und Helfer offen lassen. Ein ausgeschaltetes Debug-Log schaltet der Helfer nur für die Aufzeichnung ein.
- Mehr Details: vorher [Debug-Ausgaben](#ergebnis-schritt) einschalten. Aufzeichnungen über Stunden: [Websocket-Log-Grabber](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/Script_poller).

## 11. Wechsel eines Shelly oder Speichers

Bei neuem Shelly oder neuer IP-Adresse:

1. **Konfiguration sichern:** gespeicherten CONFIG-Block verwenden oder in der Weboberfläche des alten Shelly unter „Scripts“ den Block `let CONFIG = { ... };` kopieren.
2. Helfer starten, **„Neu konfigurieren oder manuell updaten“** (Update geht nicht, der neue Shelly hat noch kein Script).
3. Im Schritt „Funktionen“ die Konfiguration **einlesen**, Controller und zenDash-API + Watchdog nacheinander.
4. **Danach** die IP des neuen Shelly eintragen – das Einlesen überschreibt die IPs.
5. Assistent durchlaufen, **direkt hochladen**. Der Helfer merkt sich die neue IP.
6. Auf dem **alten** Shelly Script stoppen und Autostart ausschalten oder Script löschen, falls er im Netz bleibt.

Zusätzlich beachten:

- **Controller-Shelly ist der Pro 3EM:** Netzmessung wechselt mit; Schritt „Netzquelle“ prüfen.
- **Neue IP des Controller-Shelly:** auch das Script auf dem Dashboard-Shelly neu hochladen, die zenDash-API liest vom Controller-Shelly.
- **Neue IP eines Speichers:** „Neu konfigurieren oder manuell updaten“, Konfiguration einlesen, im Schritt „Geräte“ IP ändern, beide Scripte neu hochladen.
- Feste IP-Adressen im Router für Shellys und Speicher vermeiden das Problem.

| ⚠️ **Achtung: Live-Einstellungen (KVS) löschen** |
|---|
| **Controller auf einen anderen Shelly verlegt:** Die Live-Einstellungen bleiben auf dem alten Shelly. Auf dem neuen gelten zunächst die Werte aus dem CONFIG-Block. Die `zdmc_*`-Keys auf dem alten Shelly löschen. |
| **Speicher umsortiert, gegen ein anderes Gerät getauscht oder entfernt:** Die Live-Einstellungen hängen an der **Position in der Geräteliste, nicht am Gerät**. Die Keys dieser Positionen löschen, **sonst gelten Reserve, Sperren und „zuletzt voll“ für den falschen Speicher**. |
| Wie das geht: [Wann KVS-Keys gelöscht werden müssen](../Controller/gesamtdoku.md#138-wann-kvs-keys-gelöscht-werden-müssen) |

## 12. Fehlermeldungen

### Mehrere Scripte auf einem Shelly

⚠️ **Genau ein Script pro Shelly.** Weitere Scripte – auch gestoppte – können Start oder Betrieb verhindern. Beim Controller steht dann die Regelung.

Vor jedem Direkt-Upload listet der Configurator vorhandene Scripte mit Status („läuft“/„gestoppt“) und fragt:

- **„Ja, andere löschen und installieren“** – empfohlen.
- **„Nein, andere behalten und installieren“** – nur bei ausreichendem Speicher, vorher [Speicher prüfen](#speicher-eines-shelly-prüfen).
- **„Abbrechen“** – keine Änderung.

Bei mehreren Scripten **desselben Typs** (z. B. zwei Controller) ist „Behalten“ nicht möglich. Controller und zenDash-API + Watchdog laufen **nie** auf demselben Shelly; der Configurator verlangt zwei verschiedene IPs.

### Meldungen

| Meldung | Ursache | Abhilfe |
| --- | --- | --- |
| „Updaten“ ausgegraut: *Nur mit dem lokalen Helfer möglich* | Helfer läuft nicht | [Helfer](#2-helfer-herunterladen-exe) starten |
| *Dein lokaler Helfer ist älter als diese Seite …* | alte Helfer-Version | Helfer schließen, aktuelle Version starten |
| *Shelly nicht erreichbar* / *Shelly … nicht erreichbar* | Shelly antwortet nicht | IP, Stromversorgung und Netz prüfen (nicht Gast-WLAN) |
| Fenster *Passwort für Shelly …* | Passwortschutz aktiv | Passwort eingeben, Benutzer `admin`. Ohne Helfer: Schutz kurz ausschalten, von Hand hochladen, wieder einschalten |
| *Passwort falsch* | Passwort passt nicht | Passwort aus Shelly-App bzw. Weboberfläche eingeben |
| *nicht installiert – bitte „Neu konfigurieren oder manuell updaten“* | kein passendes Script | [„Neu konfigurieren oder manuell updaten“](#3-neu-konfigurieren-erstkonfiguration) |
| *kein eindeutiges Script – bitte „Neu konfigurieren oder manuell updaten“* | mehrere Scripte desselben Typs | „Neu konfigurieren oder manuell updaten“, beim Upload andere löschen |
| *Config konnte nicht vom Shelly gelesen werden* | CONFIG-Block nicht auffindbar | „Neu konfigurieren oder manuell updaten“, Sicherung einlesen |
| *Versionen auf GitHub nicht abrufbar* / *GitHub-Version unbekannt* | keine Verbindung zu GitHub | Internet prüfen, erneut „Versionen prüfen“ |
| *Auf … ist bereits das Script „…“ installiert – … Sind die IP-Adressen vertauscht?* | Controller- und Dashboard-IP vertauscht | **Abbrechen**, IPs prüfen |
| *Auf … sind n Scripte vorhanden* / *ein anderes Script installiert* | weitere Scripte | siehe [Mehrere Scripte](#mehrere-scripte-auf-einem-shelly) |
| *Upload abgebrochen – das Script auf dem Shelly ist unvollständig* | Verbindungsabbruch, **Script läuft nicht** | sofort erneut „Direkt hochladen“ |
| *Hochgeladen …, aber das Script läuft nicht* | Script startet nicht | Log unter „Scripts“ prüfen; häufig zu wenig Speicher oder falsche Geräte-IPs |
| *⚠️ Nur … Bytes frei* | Speicher knapp | andere Scripte entfernen |
| *Das ist eine Config im alten Format …* | Config von zenDash-API 2.x / Watchdog 1.x, nicht unterstützt | Controller-Config einlesen, Rest im Assistenten ergänzen; alte Scripte beim Upload löschen lassen bzw. stoppen und Autostart aus |
| *Konnte nicht erkennen, zu welchem Produkt diese Config gehört* | unvollständig kopiert | ganzen Block von `let CONFIG = {` bis `};` einfügen |
| *Controller-Shelly und Dashboard-Shelly müssen zwei verschiedene Geräte sein* | zweimal dieselbe IP | zwei Shellys verwenden |
| *Fehler: … Internetverbindung prüfen …* beim Script-Download | GitHub nicht erreichbar | Internet prüfen |

### Probleme mit dem Helfer

| Situation | Abhilfe |
| --- | --- |
| Fenster schließt sofort bzw. *Auf Port 8787 laeuft schon ein Helfer* (ab 3.4.5, öffnet dessen Seite) oder *konnte nicht auf 127.0.0.1:8787 lauschen* | Helfer läuft bereits – vorhandenes Fenster nutzen oder schließen und neu starten. Vor 3.4.5 konnte unter Windows ein zweiter Helfer unbemerkt mitlaufen |
| Browser öffnet sich nicht | `http://127.0.0.1:8787` aufrufen |
| Windows/macOS blockiert den Start | siehe [Helfer herunterladen](#2-helfer-herunterladen-exe) |
| Falsche Shelly-IPs vorgeschlagen | IP überschreiben oder [zurücksetzen](#gemerkte-ips-zurücksetzen) |

## 13. How-Tos

### Konfiguration einlesen

Schritt „Funktionen“ → **„Bestehende Config einlesen“**:

- Block `let CONFIG = { ... };` einfügen **oder** per **„📂 Datei laden…“** eine CONFIG-Datei bzw. ein komplettes Script laden,
- mit Helfer: **„📡 Vom Controller-Shelly lesen“** / **„📡 Vom Dashboard-Shelly lesen“** (oben eingetragene IP),
- dann **„Einlesen & übernehmen“**.

Der Configurator erkennt das Script selbst. Beide Scripte nacheinander einlesen, Reihenfolge beliebig. Die Shelly-IPs werden mit übernommen.

### Script von Hand hochladen

1. Im Ergebnis „🔗 Komplettes Script von GitHub speichern“.
2. IP des Shelly im Browser öffnen (z. B. `http://192.168.1.50`), „Scripts“.
3. Altes Script stoppen und löschen, **andere Scripte ebenfalls** (siehe [Mehrere Scripte](#mehrere-scripte-auf-einem-shelly)).
4. „Create script“, Namen vergeben, speichern.
5. Datei im Texteditor öffnen, Inhalt in den Code-Editor kopieren.
6. „Save“, „Start“, **„Run on startup“** aktivieren.
7. Log auf Fehler prüfen.

### Speicher eines Shelly prüfen

Startseite → **„Speicher prüfen“** aufklappen → IP eintragen → **„🔍 Speicher prüfen“** (nur mit Helfer). Angezeigt werden Gesamtspeicher (frei + belegt), Belegung und Spitze eines laufenden Scripts. Ausreichend: **ab 25 000 Bytes Gesamtspeicher**. Funktioniert auch ohne Script.

### Script ein- und ausschalten

Startseite → **„Deine Shellys“**: je Shelly ein **Schalter** mit Zustand („läuft“/„gestoppt“), nur mit Helfer. Geschaltet wird nur das Script der Suite.

- Vor jedem Schalten eine **Sicherheitsabfrage** („Starten“ bzw. „Stoppen“).
- **Ein** = Script starten + Autostart an, **Aus** = Script stoppen + Autostart aus; gilt auch nach Neustart.
- **Controller aus:** keine Regelung. **Dashboard-Shelly aus:** keine Dashboard-Daten, Regelung läuft weiter.
- Abweichender Autostart wird angezeigt, z. B. „läuft · Autostart aus“.
- Kein oder mehrere passende Scripte: „kein passendes Script“, kein Schalter.
- IPs aus dem letzten Upload (siehe [Gemerkte IPs zurücksetzen](#gemerkte-ips-zurücksetzen)).

### Konfiguration sichern

Nach jeder Änderung „💾 Nur CONFIG-Block speichern“ oder „🔗 Komplettes Script von GitHub speichern“ und die Datei aufbewahren (komplettes Script mit Version im Dateinamen). Wiederherstellen per „📂 Datei laden…“, siehe [einlesen](#konfiguration-einlesen).

### Gemerkte IPs zurücksetzen

Die IPs stehen in `zendure_helper_config.json` neben der Helfer-Datei oder, ohne Schreibrecht dort, unter:

- **Windows:** `%APPDATA%\ZendureHelper\`
- **macOS:** `~/Library/Application Support/ZendureHelper/`

Datei löschen; beim nächsten Start fragt der Configurator neu.

### Integrität des Downloads prüfen

Zu jeder Datei gibt es auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) eine `.sha256`-Datei.

**Windows (PowerShell)** – Ausgabe `True` oder `False`:

```powershell
(Get-FileHash .\Installer_smdc.exe -Algorithm SHA256).Hash -eq (Get-Content .\Installer_smdc.exe.sha256).Split(' ')[0]
```

32 Bit: `Installer_smdc-x86.exe` einsetzen.

**macOS (Terminal):**

```bash
shasum -a 256 -c Installer_smdc-macos.sha256
```

`OK` = in Ordnung. `FAILED` = Datei **nicht** ausführen, neu herunterladen.

## 14. Download

Im Configurator: Startdialog → **„Downloads“** (Helfer, Dashboard-Proxy, Home-Assistant-Apps; eigenes Betriebssystem hervorgehoben).

| Was | Links |
| --- | --- |
| Helfer Windows (64 Bit) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe.sha256) |
| Helfer Windows (32 Bit) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe.sha256) |
| Helfer macOS (Apple Silicon) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos.sha256) |
| Dashboard-Proxy Windows | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe.sha256) |
| Dashboard-Proxy macOS | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos.sha256) |
| Alle Versionen | [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) |
| Web-Configurator | [im Browser öffnen](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |

Quelldateien – **Ansehen** auf GitHub, **Download** als reine Datei (bei Textanzeige: Rechtsklick → „Link speichern unter …“).

| Datei | Wofür | Links |
| --- | --- | --- |
| `zendure-multi-configurator_multilang.html` | Configurator als HTML-Datei | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |
| `zendure_local_helper.py` | Helfer als Python-Script | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) |
| `proxy_start.cmd` | Helfer per Python starten (Windows) | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) |
| `CHANGELOG.md` | Änderungen je Version | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/CHANGELOG.md) |
