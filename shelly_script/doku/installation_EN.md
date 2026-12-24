<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](installation.md) · :gb: **English** · [:fr: Français](installation_FR.md)

# Installation

[← back to the start page](../readme_EN.md) · [Requirements and compatible devices](kompatible_geraete_EN.md) · [Downloads](downloads_EN.md)

Two programs run on a device in your home network: the **helper with configurator** for setting up and updating the Shellys, and the **dashboard proxy** for the dashboard. Pick the row that matches your device.

<img width="320" alt="Shelly Suite: the four installation options in the middle" src="../img/shelly-suite_EN.svg" />

## Which way fits?

| Your device | Helper with configurator | Dashboard proxy | Guide |
| --- | --- | --- | --- |
| Windows PC | program (EXE) | program (EXE) | [Windows](install_windows_EN.md) |
| Mac with Apple Silicon (M1 or newer) | program | program | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) (German) |
| Mac with Intel, Linux, Raspberry Pi | Python | Python | [Python](install_python_EN.md) |
| Synology with DSM 7 | package, only when needed | package, permanent | [Synology](install_synology_EN.md) |
| Home Assistant OS | app | app, permanent | [Home Assistant](install_ha_EN.md) |
| old Android phone | – | Termux, permanent | [Android](../zendash_watch_API_ZenSDK/termux_EN.md) |

You can mix the ways, e.g. the helper as EXE on the PC and the proxy as an app in Home Assistant. Without the helper, the [web configurator](../Multiconfigurator/readme_EN.md#8-web-configurator) works in the browser; you then upload the scripts by hand.

## What must run when

- **Helper:** only while setting up and updating. Afterwards you can close it, the scripts keep running on the Shellys.
- **Dashboard proxy:** as long as you want to use the dashboard. For **schedule, electricity price and statistics** it must run **around the clock** – a PC that sleeps at night is not enough ([why](architektur_EN.md#what-must-run-around-the-clock)).

## Afterwards

1. [Setting up the Shellys](shellys_einrichten_EN.md) – get the scripts onto the Shellys with the configurator.
2. [Setting up the dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md#setting-up) – open the proxy, enter IP and script number of the dashboard Shelly.
