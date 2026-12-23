<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](downloads_EN.md) · [:fr: Français](downloads_FR.md)

# Downloads

[← zurück zur Startseite](../readme.md)

Alle Dateien der Suite an einer Stelle. Die Links liefern immer die **neueste Version**. Ältere Versionen stehen auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases).

## Programme

Fertige Programme, ohne Python. Du brauchst nur die Datei für deinen Rechner.

| Was | Für | Datei | Anleitung |
| --- | --- | --- | --- |
| Helfer mit Configurator | Windows 64 Bit (fast alle PCs) | [Installer_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe.sha256) | [Configurator](../Multiconfigurator/readme.md#2-helfer-herunterladen-exe) |
| Helfer mit Configurator | Windows 32 Bit (nur ältere PCs) | [Installer_smdc-x86.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe.sha256) | [Configurator](../Multiconfigurator/readme.md#2-helfer-herunterladen-exe) |
| Helfer mit Configurator | Mac mit Apple Silicon (M1 oder neuer) | [Installer_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos.sha256) | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) |
| Dashboard-Proxy | Windows | [Dashboard_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe.sha256) | [Dashboard](../zendash_watch_API_ZenSDK/dashboard.md#als-programm-unter-windows-oder-macos) |
| Dashboard-Proxy | Mac mit Apple Silicon (M1 oder neuer) | [Dashboard_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos.sha256) | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) |
| Dashboard-Proxy | Synology mit DSM 7 | [zendureproxy.spk](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk.sha256) | [Synology-Paket Proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION.md) |
| Configurator | Synology mit DSM 7, nur bei Bedarf | [zendureconfigurator.spk](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk.sha256) | [Synology-Paket Configurator](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION.md) |

**Home Assistant:** Configurator und Dashboard-Proxy gibt es als Apps aus dem Repository `https://github.com/surfer1264/ha-zendure-apps`, kein Download nötig. Anleitungen: [Configurator-App](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md) · [Dashboard-App](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md).

**Ohne Download:** der [Web-Configurator](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) läuft direkt im Browser. Das Script lädst du dann selbst hoch ([Web-Configurator](../Multiconfigurator/readme.md#8-web-configurator)).

## Python-Fassung

Für Linux, Mac mit Intel, Raspberry Pi oder wenn du lieber Python nutzt.

- **Am einfachsten:** im Helfer **„Auf diesem Rechner installieren“** wählen. Er holt die Dateien selbst und legt Start-Dateien an ([Configurator → Auf diesem Rechner installieren](../Multiconfigurator/readme.md#5-auf-diesem-rechner-installieren)).
- **Alles in einem Paket:** [zendure_suite.zip](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_suite.zip) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_suite.zip.sha256) – Configurator mit Helfer, Dashboard-Proxy, Script Poller, Statistik-Auswertung und beide Shelly-Scripte.
- **Einzelne Dateien** aus dem Ordner auf GitHub: [Configurator](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/Multiconfigurator) · [Dashboard-Proxy](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/zendash_watch_API_ZenSDK) · [Statistik-Auswertung](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/stat/auswertung). Welche Dateien du brauchst, steht bei [Configurator → Python ohne EXE](../Multiconfigurator/readme.md#7-python-ohne-exe) und [Dashboard → Voraussetzungen](../zendash_watch_API_ZenSDK/dashboard.md#voraussetzungen).

## Shelly-Scripte

Nur nötig, wenn du ein Script **von Hand** auf den Shelly lädst. Mit dem Configurator brauchst du diese Dateien nicht.

| Datei | Wofür | Links |
| --- | --- | --- |
| `zerooutput_multi_kvs_mini.js` | Controller, zum Hochladen auf den Controller-Shelly | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/zerooutput_multi_kvs_mini.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Controller/zerooutput_multi_kvs_mini.js) |
| `zerooutput_multi_kvs_src.js` | Controller, lesbare Quellfassung | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/zerooutput_multi_kvs_src.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Controller/zerooutput_multi_kvs_src.js) |
| `zendash_watch_mini.js` | zenDash-API + Watchdog, zum Hochladen auf den Dashboard-Shelly | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) |
| `zendash_watch_src.js` | zenDash-API + Watchdog, lesbare Quellfassung | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) |

**Ansehen** öffnet die Datei auf GitHub, **Download** liefert die reine Datei. Zeigt der Browser nur Text: Rechtsklick → „Link speichern unter …“.

## Download prüfen

Optional. Zu jeder Programmdatei gibt es eine `.sha256`-Datei (Links oben). Lege sie in denselben Ordner wie die Datei.

**Windows (PowerShell)** – Ausgabe `True` oder `False`, Dateinamen passend einsetzen:

```powershell
(Get-FileHash .\Installer_smdc.exe -Algorithm SHA256).Hash -eq (Get-Content .\Installer_smdc.exe.sha256).Split(' ')[0]
```

**Mac (Terminal)** und **Linux** (dort `sha256sum` statt `shasum -a 256`):

```bash
shasum -a 256 -c Installer_smdc-macos.sha256
```

`True` bzw. `OK` = in Ordnung. `False` bzw. `FAILED` = Datei **nicht** ausführen, neu herunterladen.

## Änderungen

Was sich je Version geändert hat: [Configurator](../Multiconfigurator/CHANGELOG.md) · [Controller](../Controller/CHANGELOG.md) · [Dashboard-Shelly](../zendash_watch_API_ZenSDK/CHANGELOG.md) · [Dashboard und Proxy](../zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md).
