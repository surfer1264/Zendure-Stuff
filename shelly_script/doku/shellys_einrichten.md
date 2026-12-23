<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](shellys_einrichten_EN.md) · [:fr: Français](shellys_einrichten_FR.md)

# Shellys einrichten

[← zurück zur Startseite](../readme.md) · [Voraussetzungen und kompatible Geräte](kompatible_geraete.md) · [Downloads](downloads.md)

So kommen die beiden Scripte auf ihre Shellys: der [Controller](../Controller/readme.md) auf den Controller-Shelly, [zenDash-API + Watchdog](../zendash_watch_API_ZenSDK/readme.md) auf den Dashboard-Shelly. Der Weg ist für beide gleich.

| Shelly | Script | Datei | Name auf dem Shelly |
| --- | --- | --- | --- |
| Controller-Shelly | Controller | `zerooutput_multi_kvs_mini.js` | `ctrl` |
| Dashboard-Shelly | zenDash-API + Watchdog | `zendash_watch_mini.js` | `zd` |

Auf jedem Shelly läuft **genau ein Script**. Andere Scripte auf dem Gerät vorher stoppen und löschen.

## Mit dem Configurator (empfohlen)

1. **Helfer holen und starten** – Datei für deinen Rechner unter [Downloads](downloads.md#programme). Der Configurator öffnet sich im Browser.
2. **„Neu konfigurieren oder manuell updaten“** wählen und die Fragen beantworten: Speicher, Netzquelle, Benachrichtigungen, Regelparameter. Die einzelnen Schritte erklärt [Configurator → Neu konfigurieren](../Multiconfigurator/readme.md#3-neu-konfigurieren-erstkonfiguration).
3. Im Ergebnis **„⚡ Beide hochladen“** (oder je Script „⚡ Direkt hochladen“). Der Helfer lädt die Scripte hoch, startet sie und schaltet den Autostart ein.
4. **Prüfen**, ob alles läuft: [Controller → Starten & prüfen](../Controller/readme.md#starten--prüfen) und [Dashboard-Shelly → Nach dem Start](../zendash_watch_API_ZenSDK/readme.md#nach-dem-start).

Ohne Helfer erzeugt der [Web-Configurator](../Multiconfigurator/readme.md#8-web-configurator) die fertigen Scripte. Hochladen musst du sie dann von Hand (nächster Abschnitt).

## Von Hand hochladen

1. **Script holen:**
    - aus dem Configurator: im Ergebnis „🔗 Komplettes Script von GitHub speichern“ – die Datei enthält deine Einstellungen schon, **oder**
    - die verkleinerte Fassung (`…_mini.js`) aus [Downloads → Shelly-Scripte](downloads.md#shelly-scripte) und den Block `let CONFIG = { … };` oben im Script selbst anpassen: [Controller](../Controller/readme.md#config-block-anpassen) · [Dashboard-Shelly](../zendash_watch_API_ZenSDK/readme.md#konfiguration).

    Nur die verkleinerte Fassung passt in den Shelly. Die Quellfassung (`…_src.js`) ist zum Lesen gedacht.

2. Weboberfläche des Shelly im Browser öffnen (`http://<IP-des-Shelly>`) → **Scripts**.
3. Altes Script und **alle anderen Scripte** stoppen und löschen.
4. Neues Script anlegen („Create script“, bei älterer Firmware „Add script“), Name `ctrl` bzw. `zd`.
5. Datei im Texteditor öffnen, den ganzen Inhalt in den Code-Editor kopieren, **Save**.
6. **Start** und **„Run on startup“** einschalten.
7. Log auf Fehler prüfen und wie oben unter **Prüfen** weitermachen.

Mit Bildern: [Install and Run Shelly Script](https://github.com/surfer1264/Zendure-Stuff/wiki/Install-and-Run-Shelly-Script) (Wiki).

## Für Fortgeschrittene: mit `deploy.cmd`

Jedes Script hat einen Ordner `Deploy` mit Werkzeugen für Windows (Python 3 nötig), die deine eigene Konfiguration einsetzen, das Script verkleinern und hochladen: [Controller/Deploy](../Controller/Deploy) · [zendash_watch_API_ZenSDK/Deploy](../zendash_watch_API_ZenSDK/Deploy).

1. Im Ordner `Deploy` (neben `deploy.cmd`) die Datei **`myconfig.js` selbst anlegen**. Sie enthält nur deinen Block `let CONFIG = { ... };`. Am einfachsten über „💾 Nur CONFIG-Block speichern“ im [Configurator](../Multiconfigurator/readme.md#ergebnis-schritt), sonst den Block aus der `…_src.js` kopieren und anpassen. Kommentarzeilen davor oder danach stören nicht.
2. In `deploy.cmd` `SHELLY_IP` und `SKRIPTNAME` eintragen (Standard `ctrl` bzw. `zd`). `MEINE_CONFIG` steht schon auf `myconfig.js`.
3. `deploy.cmd` starten. Ablauf: CONFIG einsetzen (`swap_config.py`) → verkleinern (`minify_keep_config.py`) → hochladen und starten (`upload_shelly.py`).

> **Wichtig:** `deploy.cmd` nimmt immer den CONFIG-Block aus **deiner** `myconfig.js`, Einstellungen in der `…_src.js` werden überschrieben. Das Ergebnis mit deiner Konfiguration steht in `Deploy\upload_mini.js`. `myconfig.js` und `upload_mini.js` stehen in der `.gitignore`, deine IPs und Zugangsdaten landen so nicht in einem Commit. `minify.cmd` erzeugt nur die verkleinerte Fassung ohne eigene Konfiguration.

## Danach

- Update auf eine neue Version: [Configurator → Update](../Multiconfigurator/readme.md#4-update)
- Script auf einen anderen Shelly umziehen oder Speicher tauschen: [Configurator → Wechsel](../Multiconfigurator/readme.md#11-wechsel-eines-shelly-oder-speichers)
- Dashboard im Browser: [Dashboard](../zendash_watch_API_ZenSDK/dashboard.md)
