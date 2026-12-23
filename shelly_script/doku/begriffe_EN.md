<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](begriffe.md) · :gb: **English** · [:fr: Français](begriffe_FR.md)

# Terms

[← back to the start page](../readme_EN.md) · [What the suite can do](szscs_EN.md)

The words that mean the same thing throughout the documentation.

## Devices and programs

| Term | Meaning |
|---|---|
| **Battery** | your Zendure device (SolarFlow 800, SolarFlow 2400 Pro …), controlled via **zenSDK**, the devices' local interface |
| **Battery pack** | one pack on the battery; a battery can have several |
| **Controller Shelly** | the Shelly the Controller runs on, ideally a Shelly Pro 3EM |
| **Dashboard Shelly** | the second Shelly, running zenDash API + watchdog |
| **Controller** | the control script `zerooutput_multi_kvs` |
| **zenDash API + watchdog** | the script `zendash_watch` on the dashboard Shelly: delivers the data for the dashboard and reports battery full, overtemperature, undervoltage or failures |
| **Smart meter** | measures the grid power, e.g. a Shelly Pro 3EM |
| **Helper** | small program for your computer that starts the configurator and uploads the scripts to the Shellys |
| **Configurator** | the page in the browser that asks for all settings and creates the scripts |
| **Dashboard proxy** | program on a PC, NAS or Home Assistant that serves the dashboard; schedule, electricity price and statistics also run in it |
| **KVS** | store in the Shelly for settings you change during operation (e.g. from the dashboard). Takes effect within seconds, without a restart |

## Control and settings

| Term | Meaning |
|---|---|
| **Zero feed-in** | the Controller keeps the grid power close to 0 W: draw nothing from the grid, feed nothing in unused |
| **Setpoint** (`setpoint`) | the grid value the Controller regulates to, usually 0 W |
| **Reserve** (`minSoc`) | discharging stops at this state of charge at the latest |
| **Charge limit** (`maxSoc`) | charging stops at this state of charge at the latest |
| **SoC** | state of charge in percent |
| **HEMS** | energy management in the Zendure app. The batteries must be **removed** from it, otherwise the cloud interferes |

## Protection and automation

| Term | Meaning |
|---|---|
| **Discharge lock on undervoltage** | the watchdog blocks discharging when a cell drops below the warning threshold and releases it after recovery ([more](../zendash_watch_API_ZenSDK/readme_EN.md#discharge-lock-on-undervoltage)) |
| **Cold protection** | protective state in the cold: from frost on, the device reports an error (`is_error`) and stays in it until the battery packs are warm again. The suite detects it by the error together with a battery pack below 10 °C. Some devices then do not accept solar power |
| **Cold wake-up** | the schedule briefly charges a device in cold protection from the grid so it starts heating again ([more](../zendash_watch_API_ZenSDK/dashboard_zeitplan_EN.md)) |
| **Auto calibration** | the schedule charges a battery to 100 % if it has not been full for too long ([more](../zendash_watch_API_ZenSDK/dashboard_zeitplan_EN.md)) |
| **SoC calibration** | not the same: the battery firmware aligns its state of charge by itself (`socStatus` = 1). Meanwhile the Controller takes the device out of the distribution |
