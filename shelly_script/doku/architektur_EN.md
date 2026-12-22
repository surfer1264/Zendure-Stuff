<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](architektur.md) · :gb: **English** · [:fr: Français](architektur_FR.md)

# How the parts work together

The suite separates seven areas – each has its own colour in the diagram:

| Colour | Area | What belongs to it |
|---|---|---|
| Amber | **Hardware being controlled** | your Zendure batteries |
| Blue | **Hardware for operation** | Shelly 1, Shelly 2, smart meter |
| Teal | **Software for operation** | Controller script, zendash_watch script |
| Pink | **Software for the schedule** | schedule in the proxy: charge and discharge windows, minSoc reserve, auto calibration, cold wake-up; electricity price with price plan (switching off by default) |
| Purple | **Software for the user interface** | dashboard, dashboard proxy |
| White, grey frame | **Third-party systems** (optional, not part of the suite) | Home Assistant, statistics (ThingSpeak, ThingsBoard), notifications (Signal, WhatsApp, webhook) |
| Grey | **Software for installation** | Configurator with helper, `auto_update.py` |
| Green | **Software for analysis** | Script Poller, log analysis, report statistics in the proxy, simplemon |

Regulation needs only amber, blue and teal. Purple is convenience and may fail. Pink switches by time of day and price without you – for that the proxy must run **around the clock**, see [What must run around the clock](#what-must-run-around-the-clock). Grey is only needed for setup and updates, green only for troubleshooting. Everything runs in your home network – no cloud needed.

The dotted frame shows that dashboard page, proxy, schedule and report statistics are **one program**. With its web server it belongs to the user interface, with the schedule to automation and with the report statistics to analysis. The label "also as executable and HA app" marks the two programs that exist, besides Python, as a ready-made executable (Windows, Mac) and as a Home Assistant app – see [Home Assistant](#home-assistant).

![Shelly Suite architecture](../img/architektur_EN.svg)

## What must run around the clock

Schedule, price plan and statistics run in the **dashboard proxy**, not on the Shellys. They only work while the proxy is running. If you use any of them, you need **hardware that runs 24/7**: Home Assistant (app), NAS, Raspberry Pi or an [old Android phone](../zendash_watch_API_ZenSDK/termux_EN.md). A PC or laptop that is off or asleep at night is not enough.

| Module | runs on | when the device is off |
|---|---|---|
| **Schedule** (windows, minSoc reserve, auto calibration, cold wake-up) | proxy | stops switching, the last written state stays, e.g. "discharge blocked" |
| **Electricity price with price plan** | proxy | no new prices, no decisions, gaps in the trial run. With "Switch" on: same as the schedule |
| **Cloud statistics** (ThingSpeak, ThingsBoard) | proxy | no readings, gaps in the history |
| **Report statistics** | proxy | gaps in the log, days without full data are missing from the report |
| Regulation, watchdog, notifications | Shellys | keep running, need no proxy |

Just viewing and operating the dashboard also works with a proxy that only runs now and then, e.g. as an EXE on the PC.

## Hardware being controlled: the batteries

Your Zendure batteries have a built-in local interface, the **zenSDK**. The scripts talk to it directly via its IP address:

- `/properties/report` returns state of charge, power values, cell voltage, temperature and limits such as `minSoc`.
- `/properties/write` accepts commands, e.g. charge or discharge and with how many watts. The Controller sets `smartMode: 1` so the frequent commands are not written to the device's flash memory.

The batteries do not need internet access for normal operation. You can block it in your router.

## Hardware for operation: Shellys and smart meter

**Smart meter** – The Controller needs to know how much power is currently drawn from or fed into the grid. The simplest option is a **Shelly Pro 3EM** – smart meter and Shelly 1 are then the same device. Alternatively, another smart meter is read over the network (`http_json`), see [Controller](../Controller/readme_EN.md).

**Shelly 1 (controller Shelly)** – hosts the Controller script and its settings (KVS).

**Shelly 2 (dashboard Shelly)** – hosts the zendash_watch script.

**Exactly one script** runs on each Shelly. Shellys have little script memory; two scripts on one device can crash each other. That is why there are always two Shellys.

Tip: give the batteries and Shellys fixed IP addresses in your router.

### Two variants

**With a Shelly Pro 3EM** – The Pro 3EM is smart meter and Shelly 1 at the same time. Shelly 2 is added.

<img width="350" alt="IMG_1246" src="https://github.com/user-attachments/assets/c8821089-7e87-437f-ad29-6715f1554cfb" />

**With another smart meter** – Shelly 1 is any Shelly and reads the smart meter over the network. Shelly 2 is added – so here too, two Shellys.

<img width="600" alt="IMG_1247" src="https://github.com/user-attachments/assets/4758a842-f361-47d7-8260-c23fc1ae1bde" />

## Software for operation: two scripts

The **Controller script** (on Shelly 1) regulates. Every few seconds it reads the grid power from the smart meter and distributes charging and discharging across your batteries so that as little as possible is fed in or drawn. It works completely on its own.

**KVS** – The settings you change during operation (setpoint, reserve, discharge allowed …) are stored in the KVS of Shelly 1. The Controller script reads them in every control cycle, so changes take effect within a few seconds, without a restart. The KVS is the only place where the user interface and the schedule affect regulation.

The **zendash_watch script** (on Shelly 2) displays and watches. It reads the battery reports, provides the data for the dashboard and writes changes from the dashboard to the Controller's KVS (`KVS.Set`). As a watchdog it monitors your batteries and reports battery full, overtemperature, undervoltage or failure. If the cell voltage drops below the threshold, it also blocks discharging.

## Software for the schedule

The **[schedule](../zendash_watch_API_ZenSDK/dashboard_EN.md#schedule)** is part of the dashboard proxy (`zeitplan.py`). It switches by time of day, without anyone having the dashboard open:

- **Charge and discharge windows** – per window zero feed-in, discharge with fixed power, charge from the grid or blocked; outside the windows blocked or zero feed-in.
- **minSoc reserve per month** – e.g. more reserve in winter than in summer.
- **Auto calibration** – charges a device to 100 % if it has not been full for too long.
- **Cold wake-up** – briefly charges a device in cold protection from the grid so it starts heating again.
- **[Electricity price with price plan](../zendash_watch_API_ZenSDK/dashboard_EN.md#electricity-price)** (`preise.py`) – fetches exchange prices and works out when charging, discharging or waiting pays off. With "Switch" (off by default) the schedule carries this out and its windows rest.

The schedule never writes directly to Shellys or batteries. Via the zendash_watch script (`kvs_set_api`) it sets the same KVS values you can change in the dashboard. It needs the watchdog and only switches monitored devices (`watch: true`).

**Important:** Schedule and price plan run in the proxy, not on the Shellys. If the proxy is off, the last written state stays – e.g. "discharge blocked" or grid charging that then only ends at 100 %. If you use the schedule or price plan, run the proxy around the clock on hardware that runs 24/7 (Home Assistant app, NAS, Raspberry Pi or [old Android phone](../zendash_watch_API_ZenSDK/termux_EN.md)).

## Software for the user interface

**Dashboard proxy** – a small program on a PC, Mac, Raspberry Pi, NAS, Android phone or as a Home Assistant app. It serves the [dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md) and forwards its requests to the zendash_watch script. The browser never talks to the Shellys directly. The schedule, the statistics upload and the log report view run in the same program.

**Dashboard (SMDC)** – the web page in the browser or as an app on your phone's home screen: live values, setpoint, reserve, manual charging.

## Third-party systems (optional)

The suite does not provide these services. You bring them yourself, they are not required.

**Notifications** – The zendash_watch script sends alerts via Signal, WhatsApp or webhook.

**Cloud statistics (optional)** – On request, the proxy sends the readings every minute to [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md) and/or [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md) (German) – also self-hosted in your home network. Only readings are transferred, no names, addresses or serial numbers. If no upload is enabled, the proxy does not poll anything. For gap-free history it must run around the clock (Home Assistant, NAS, Raspberry Pi).

**Home Assistant · REST (optional)** – Home Assistant itself reads and writes the Controller's KVS directly via REST (`KVS.GetMany`, `KVS.Set`). This lets you control setpoint, reserve and more from your own automations. This has nothing to do with the two HA apps, see [Home Assistant](#home-assistant).

## Software for installation

The **[Configurator](../Multiconfigurator/readme_EN.md)** with the helper runs on your computer (EXE, Python or Home Assistant app). It checks the free memory of the Shellys, creates the settings, downloads the scripts from GitHub and uploads them to both Shellys. For updates it compares the versions on the Shellys with the current ones on GitHub. It is not needed in everyday operation.

- **Install on this computer** – fetches Configurator, dashboard proxy, Script Poller and log analysis into one folder, with start files.
- **[`auto_update.py`](../Multiconfigurator/readme_EN.md#9-auto-update-auto_updatepy)** – does the same as "Update", but without a browser, e.g. weekly via Task Scheduler or cron. With `--suite` it also updates the installation on the computer.

## Software for analysis

Regulation does not need these tools. They help with troubleshooting and fine-tuning.

- **[Script Poller](../Script_poller/readme.md)** (German) – measures memory and CPU of the Shelly scripts and records their log for hours. Short recordings up to 15 minutes can also be made with the Configurator.
- **[Log analysis](../stat/auswertung/readme.md)** (German) – statistical analysis of the Controller logs (control quality). The proxy shows the report at `/bericht_zendure`.
- **[Report statistics](../zendash_watch_API_ZenSDK/dashboard_EN.md#report-statistics)** – part of the dashboard proxy (`statistik.py`), so also in the executable and the HA app. Records the Controller log via WebSocket and builds the report every night with the log analysis. One switch, no setup.
- **[simplemon](../simplemon/readme.md)** (German) – standalone logger: reads the batteries directly via zenSDK and writes to a database, CSV or ThingsBoard. Needs no Shelly and controls nothing.

## Home Assistant

Home Assistant plays two separate roles in the suite.

![Home Assistant in the Shelly Suite](../img/architektur_ha_EN.svg)

**As a platform for two apps** – the main focus. Each app bundles what otherwise runs separately on the PC:

| App | contains | runs |
|---|---|---|
| **[Zendure Dashboard Proxy](../zendash_watch_API_ZenSDK/dashboard_EN.md#as-an-app-in-home-assistant)** | dashboard page and proxy in one, plus schedule, statistics upload and report statistics | permanently (automatic start) – so the schedule is covered |
| **[Zendure Multi-Configurator](../Multiconfigurator/readme_EN.md#6-home-assistant-app)** | Configurator page and helper in one | only when needed; stop it afterwards, the scripts keep running |

You open both via **"Open Web UI"** in Home Assistant (Ingress) – in the browser or in the HA Companion app, with your Home Assistant sign-in. You do not need ports 8000 or 8787 for this. The Configurator's port 8787 is off on purpose: without HA sign-in, anyone in the home network could otherwise write scripts to the Shellys.

**Via REST on the KVS** – independent of this. Home Assistant itself reads and writes the Controller's KVS with REST commands, e.g. in your own automations. Neither app is needed for this.

## What happens if something fails?

| If this fails … | Area | Result |
|---|---|---|
| Proxy or PC | user interface, schedule | No dashboard, no statistics, no price plan. The schedule stops switching, the last state stays. **Regulation continues.** |
| Internet | – | No statistics, no Signal/WhatsApp notifications. Regulation and dashboard continue. |
| Shelly 2 (zendash_watch) | operation | No dashboard, no notifications, no schedule. **Regulation continues.** |
| One battery | controlled | The Controller keeps regulating with the others, the watchdog reports the failure. |
| Shelly 1 (Controller) | operation | No more regulation. Dashboard and schedule can no longer change settings. |

## Read more

- [What the suite can do](szscs_EN.md)
- [Controller](../Controller/readme_EN.md)
- [zenDash API + Watchdog](../zendash_watch_API_ZenSDK/readme_EN.md) · [API reference](../zendash_watch_API_ZenSDK/API.md) (German)
- [Compatible devices](kompatible_geraete_EN.md) · [Memory requirements](zendash_speichermodell.md) (German)
