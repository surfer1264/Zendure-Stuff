<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](readme_EN.md) · [:fr: Français](readme_FR.md)

# Die Suite - Zendure-Speicher lokal steuern

Deine Zendure-Speicher (zenSDK-fähige Geräte ab SolarFlow 800) werden damit ohne Cloud geregelt: Ein Shelly hält deinen Netzbezug auf null, ein zweiter liefert die Daten für ein Dashboard und meldet sich, wenn etwas nicht stimmt. Was die Suite im Einzelnen kann: **[Was die Suite kann](doku/szscs.md)**.

<img width="800" alt="Shelly-Zendure-Multi-Device-Controller: mehrere SolarFlow-Geräte, ein Shelly, Netzbezug ≈ 0 W" src="img/shelly_zendure_hero.gif" />

🎬 **Videos:** [Warum die Suite?](videos/suite_warum.mp4) · [Systemüberblick](videos/suite_ueberblick.mp4) · [alle Videos](doku/videos.md)

## 👉 Hier starten

1. **Helfer herunterladen** – nur **eine** Datei, passend zu deinem Rechner – und starten:
    - [Windows (64 Bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows.exe) – `zendure_local_helper-windows.exe`, passt für fast alle Windows-PCs
    - [Windows (32 Bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows-x86.exe) – `zendure_local_helper-windows-x86.exe`, nur für ältere 32-Bit-Windows
    - [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-macos) – `zendure_local_helper-macos`, nur Macs mit Apple Silicon (M1 oder neuer); Start siehe [macOS-Anleitung](Multiconfigurator/local_helper/mcos_helper.md)

    Warnt Windows mit „Windows hat den Computer geschützt“: **„Weitere Informationen“ → „Trotzdem ausführen“**. Die übrigen Dateien auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) brauchst du dafür nicht: `zendure_proxy-…` ist der Proxy für das [Dashboard](zendash_watch_API_ZenSDK/dashboard.md) (erst später, optional), die `.sha256`-Dateien dienen zum [Prüfen des Downloads](Multiconfigurator/readme.md#integrität-des-downloads-prüfen).

2. Im Browser öffnet sich der Configurator. **„Neu konfigurieren oder manuell updaten“** wählen und die Fragen beantworten.
3. Am Ende **„⚡ Direkt hochladen“** – fertig.

Die ausführliche Anleitung (auch zu Update, Shelly-Wechsel und Fehlermeldungen) steht beim **[Configurator](Multiconfigurator/readme.md)** · [English](Multiconfigurator/readme_EN.md) · [Français](Multiconfigurator/readme_FR.md)

## Was du brauchst

Zwei Shellys, ein Smartmeter und zenSDK-fähige Speicher – welche Geräte passen, steht unter **[Kompatible Geräte](doku/kompatible_geraete.md)**. Wie viele Speicher das Dashboard-Script verkraftet, zeigt die [Speicherbedarfsbetrachtung](doku/zendash_speichermodell.md).

## So ist das System aufgebaut

![Architektur der Shelly Suite](img/architektur.svg)

Ausführlich erklärt – Bereich für Bereich und was bei einem Ausfall passiert: **[So arbeiten die Teile zusammen](doku/architektur.md)**.

| Shelly | Script | Aufgabe |
|---|---|---|
| **Controller-Shelly** | [Controller](Controller/readme.md) | regelt Laden und Entladen deiner Speicher |
| **Dashboard-Shelly** | [zenDash-API + Watchdog](zendash_watch_API_ZenSDK/readme.md) | liefert die Daten fürs Dashboard und meldet Akku voll, Übertemperatur, Unterspannung oder Ausfälle |

Dazu kommt der **[Configurator](Multiconfigurator/readme.md)** mit Helfer auf deinem Rechner: Er übernimmt Erstkonfiguration, Update und Log-Aufzeichnung für beide Shellys.

Auf jedem Shelly läuft **genau ein Script**. Shellys haben wenig Script-Speicher – zwei Scripte auf einem Gerät können sich gegenseitig zum Absturz bringen.

Das **[Dashboard](zendash_watch_API_ZenSDK/dashboard.md)** selbst ist eine Webseite, die du über einen kleinen Proxy auf PC, NAS oder Home Assistant öffnest. Dort legst du auch einen [Zeitplan](zendash_watch_API_ZenSDK/dashboard.md#zeitplan) für das Entladen fest.

## Weitere Werkzeuge

| Ordner | Wofür |
|---|---|
| [Script_poller](Script_poller/readme.md) | Langzeit-Messung von Speicher und CPU eines Shelly-Scripts, Log-Mitschnitt über Stunden (für Fehlersuche und Entwicklung) |
| [thingsboard](thingsboard) | fertige Dashboards und Regelketten zum Import in ThingsBoard, passend zum [ThingsBoard-Upload](zendash_watch_API_ZenSDK/thingsboard.md) |
| [Einordnung](doku/Einordnung.md) | Vergleich mit anderen Multi-Device-Lösungen (ioBroker, Z-HA, EMS SolarFlow …) |

## Begriffe

| Begriff | Bedeutung |
|---|---|
| **Speicher** | dein Zendure-Gerät (SolarFlow 800, SolarFlow 2400 Pro …) |
| **Controller** | das Regel-Script `zerooutput_multi_kvs` |
| **Helfer** | kleines Programm für deinen Rechner, das den Configurator startet und die Scripte auf die Shellys lädt |
| **KVS** | Ablage im Shelly für Einstellungen, die du im laufenden Betrieb ändern kannst (z. B. aus dem Dashboard) |

Mehr Hintergrund steht im [Systemüberblick (S-Z-S-C-S)](doku/szscs.md).

## Hinweise zur Nutzung

- Die Suite ist ein privates Community-Projekt, kein Produkt von Zendure oder Shelly. Sie wird kostenlos und ohne Gewährleistung bereitgestellt ([MIT-Lizenz](https://github.com/surfer1264/Zendure-Stuff/blob/main/LICENSE)).
- Sie steuert echte Lade- und Entladeleistungen. Du setzt sie auf eigene Verantwortung ein und prüfst nach der Einrichtung, ob sich deine Anlage wie erwartet verhält.
- Regeln zum Netzanschluss und zur Einspeisung (z. B. Anmeldung, Einspeisegrenzen) gelten weiter. Die Suite entbindet dich nicht davon.
- Ob der Betrieb mit fremder Software die Herstellergarantie berührt, klärst du im Zweifel mit dem Hersteller.
- Eine Haftung der Autoren besteht nur, soweit sie gesetzlich nicht ausgeschlossen werden kann (z. B. bei Vorsatz oder grober Fahrlässigkeit).
