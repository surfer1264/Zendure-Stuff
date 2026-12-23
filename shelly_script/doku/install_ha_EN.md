<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_ha.md) · :gb: **English** · [:fr: Français](install_ha_FR.md)

# Home Assistant

[← back to installation](installation_EN.md)

On Home Assistant OS, the helper and the dashboard proxy are available as apps. Both come from the same repository, no download needed.

[![Add repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Or by hand: Settings → Apps → App Store → three dots → **Repositories** → `https://github.com/surfer1264/ha-zendure-apps`.

| App | For | runs | Guide (German) |
| --- | --- | --- | --- |
| **Zendure Dashboard Proxy** | dashboard, schedule, electricity price, statistics | permanently, starts with Home Assistant and restarts after a crash | [Guide](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md) |
| **Zendure Multi-Configurator** | setting up and updating the Shellys | only when needed, stop it afterwards | [Guide](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md) |

You open both via **"Open Web UI"** in Home Assistant. After the proxy's first start: [Setting up the dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md#setting-up).

> **Caution:** always install updates via **Update**, do **not** uninstall. Uninstalling deletes the setup including credentials.

Independently of the apps, Home Assistant can also read and write the Controller's settings itself via REST, e.g. in your own automations: [Architecture → Home Assistant](architektur_EN.md#home-assistant).
