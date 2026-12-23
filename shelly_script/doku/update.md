<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](update_EN.md) · [:fr: Français](update_FR.md)

# Update

[← zurück zur Startseite](../readme.md) · [Downloads](downloads.md) · [Shellys einrichten](shellys_einrichten.md)

Was du wie auf eine neue Version bringst. Deine Einstellungen bleiben dabei überall erhalten.

## Shelly-Scripte

1. Helfer starten (EXE, installierter Configurator, Home-Assistant-App oder Synology-Paket).
2. Im Startdialog **„Updaten“** wählen. Der Configurator vergleicht die Versionen auf den Shellys mit GitHub und zeigt die Änderungen.
3. Scripte anhaken → **„Jetzt updaten“** → **„⚡ Direkt hochladen“**.

Einzelheiten, Übernahme der Einstellungen und Update ohne Helfer: [Configurator → Update](../Multiconfigurator/readme.md#4-update). Zeitgesteuert ohne Browser: [Auto-Update](../Multiconfigurator/readme.md#9-auto-update-auto_updatepy). Umstieg von den alten Einzelscripten: [Dashboard-Shelly → Umstieg](../zendash_watch_API_ZenSDK/readme.md#umstieg-von-den-alten-scripten).

## Programme auf deinem Rechner

| Was | So aktualisierst du |
| --- | --- |
| Helfer oder Dashboard-Proxy als Programm (Windows, Mac) | neue Datei unter [Downloads](downloads.md#programme) holen und die alte ersetzen |
| Python-Fassung | im Helfer erneut **„Auf diesem Rechner installieren“** in denselben Ordner oder [`auto_update.py --suite`](../Multiconfigurator/readme.md#9-auto-update-auto_updatepy) |
| Home-Assistant-Apps | in Home Assistant **Aktualisieren**, **nicht** deinstallieren: [Configurator-App](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md#updates) · [Dashboard-App](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md#updates) |
| Synology-Pakete | neue `.spk` über **Manuelle Installation**: [Proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION.md#aktualisieren) · [Configurator](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION.md#aktualisieren) |
| Proxy auf dem Android-Handy | [Update-Skript](../zendash_watch_API_ZenSDK/termux.md#5-update-skript) |

Läuft der Dashboard-Proxy, nutzt er neue Dateien erst nach seinem Neustart.

## Passen die Versionen zusammen?

Dashboard-Proxy und Shelly-Scripte haben **eigene Versionsnummern**. Ein neues Script kann einen neueren Proxy voraussetzen. Deshalb nach einem Script-Update auch den Proxy prüfen:

- Die Fußzeile des Dashboards zeigt beide Versionen. **Gelb** heißt: Script und Proxy passen nicht zusammen.
- Gibt es eine neuere Version, zeigt das Dashboard unten **„⬆ Update … verfügbar“**, der Configurator oben einen Hinweis.
