<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](installation_EN.md) · [:fr: Français](installation_FR.md)

# Installation

[← zurück zur Startseite](../readme.md) · [Voraussetzungen und kompatible Geräte](kompatible_geraete.md) · [Downloads](downloads.md)

Zwei Programme laufen auf einem Gerät in deinem Heimnetz: der **Helfer mit Configurator** zum Einrichten und Aktualisieren der Shellys und der **Dashboard-Proxy** für das Dashboard. Wähle die Zeile, die zu deinem Gerät passt.

<img width="320" alt="Shelly Suite: die vier Installationswege in der Mitte" src="../img/shelly-suite.svg" />

## Welcher Weg passt?

| Dein Gerät | Helfer mit Configurator | Dashboard-Proxy | Anleitung |
| --- | --- | --- | --- |
| Windows-PC | Programm (EXE) | Programm (EXE) | [Windows](install_windows.md) |
| Mac mit Apple Silicon (M1 oder neuer) | Programm | Programm | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) |
| Mac mit Intel, Linux, Raspberry Pi, Windows | Python | Python | [Python](install_python.md) |
| Synology mit DSM 7 | Paket, nur bei Bedarf | Paket, Dauerbetrieb | [Synology](install_synology.md) |
| Home Assistant OS | App | App, Dauerbetrieb | [Home Assistant](install_ha.md) |
| altes Android-Handy | – | Termux, Dauerbetrieb | [Android](../zendash_watch_API_ZenSDK/termux.md) |

Du kannst die Wege mischen, z. B. den Helfer als EXE auf dem PC und den Proxy als App in Home Assistant. Ohne Helfer geht es auch mit dem [Web-Configurator](../Multiconfigurator/readme.md#8-web-configurator) im Browser, die Scripte lädst du dann von Hand hoch.

## Was wann laufen muss

- **Helfer:** nur beim Einrichten und bei Updates. Danach kannst du ihn beenden, die Scripte laufen auf den Shellys weiter.
- **Dashboard-Proxy:** solange du das Dashboard nutzen willst. Für **Zeitplan, Strompreis und Statistik** muss er **rund um die Uhr** laufen – ein PC, der nachts schläft, reicht dafür nicht ([warum](architektur.md#was-rund-um-die-uhr-laufen-muss)).

## Danach

1. [Shellys einrichten](shellys_einrichten.md) – die Scripte mit dem Configurator auf die Shellys bringen.
2. [Dashboard einrichten](../zendash_watch_API_ZenSDK/dashboard.md#einrichten) – Proxy aufrufen, IP und Script-Nummer des Dashboard-Shellys eintragen.
