<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](install_ha_EN.md) · [:fr: Français](install_ha_FR.md)

# Home Assistant

[← zurück zur Installation](installation.md)

Unter Home Assistant OS gibt es Helfer und Dashboard-Proxy als Apps. Beide kommen aus demselben Repository, ein Download ist nicht nötig.

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Oder von Hand: Einstellungen → Apps → App Store → drei Punkte → **Repositories** → `https://github.com/surfer1264/ha-zendure-apps`.

| App | Wofür | läuft | Anleitung |
| --- | --- | --- | --- |
| **Zendure Dashboard Proxy** | Dashboard, Zeitplan, Strompreis, Statistik | dauerhaft, startet mit Home Assistant und nach einem Absturz neu | [Anleitung](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md) |
| **Zendure Multi-Configurator** | Shellys einrichten und aktualisieren | nur bei Bedarf, danach stoppen | [Anleitung](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md) |

Beide öffnest du über **„Web-UI öffnen“** in Home Assistant. Nach dem ersten Start des Proxys: [Dashboard einrichten](../zendash_watch_API_ZenSDK/dashboard.md#einrichten).

> **Achtung:** Updates immer per **Aktualisieren** einspielen, **nicht** deinstallieren. Deinstallieren löscht die Einrichtung samt Zugangsdaten.

Unabhängig von den Apps kann Home Assistant die Einstellungen des Controllers auch selbst per REST lesen und schreiben, z. B. in eigenen Automationen: [Architektur → Home Assistant](architektur.md#home-assistant).
