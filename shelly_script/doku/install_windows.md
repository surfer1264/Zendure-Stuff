<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](install_windows_EN.md) · [:fr: Français](install_windows_FR.md)

# Windows

[← zurück zur Installation](installation.md) · [Downloads](downloads.md)

Helfer und Dashboard-Proxy gibt es für Windows als fertige Programme (EXE), ohne Python und ohne Installation.

## Helfer mit Configurator

1. Datei herunterladen: [Installer_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) (64 Bit, passt für fast alle PCs) oder [Installer_smdc-x86.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) (nur ältere 32-Bit-Windows).
2. Per **Doppelklick** starten. Die Datei ist nicht signiert, Windows warnt mit „Windows hat den Computer geschützt“: **„Weitere Informationen“ → „Trotzdem ausführen“**.
3. Der Browser öffnet den Configurator unter `http://127.0.0.1:8787`. Weiter mit [Shellys einrichten](shellys_einrichten.md).

Gut zu wissen:

- Das Fenster des Helfers bleibt offen, solange du einrichtest oder aktualisierst. Beenden: Fenster schließen oder `Strg+C`.
- Der Helfer ist nur von diesem Rechner aus erreichbar, nicht aus dem Netzwerk.
- Er merkt sich nach einem Upload nur die **IP-Adressen** der beiden Shellys. Shelly-Passwörter hält er nur im Arbeitsspeicher, bis er beendet wird.

## Dashboard-Proxy

1. Datei herunterladen: [Dashboard_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe).
2. In einen **eigenen Ordner mit Schreibrecht** legen, z. B. `C:\Users\<name>\zendure\` – nicht unter `C:\Programme`.
3. Per **Doppelklick** starten, SmartScreen wie oben. Das Konsolenfenster offen lassen.
4. Windows-Firewall beim ersten Start: **„Zugriff zulassen“** (privates Netzwerk). Dann erreichst du das Dashboard auch vom Handy.
5. Der Browser öffnet die Einrichtungsseite: weiter mit [Dashboard einrichten](../zendash_watch_API_ZenSDK/dashboard.md#einrichten).

Beenden: Konsolenfenster schließen oder `Strg+C`. Startoptionen wie `-q` (leise) gehen, wenn du das Programm aus einer Konsole startest: [Startoptionen](../zendash_watch_API_ZenSDK/dashboard.md#startoptionen).

Für Zeitplan, Strompreis und Statistik muss der Proxy rund um die Uhr laufen. Läuft der PC nicht dauerhaft, nimm dafür ein anderes Gerät: [Installation → Was wann laufen muss](installation.md#was-wann-laufen-muss).

## Ohne EXE

Lieber mit Python oder automatischen Updates: Im Helfer **„Auf diesem Rechner installieren“** wählen, siehe [Python](install_python.md). Download prüfen: [Downloads](downloads.md#download-prüfen).
