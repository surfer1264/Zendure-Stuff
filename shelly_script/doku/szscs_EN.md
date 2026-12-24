<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](szscs.md) · :gb: **English** · [:fr: Français](szscs_FR.md)

# Simple Zendure Shelly Cloudless System

<img width="1000" alt="image" src="https://github.com/user-attachments/assets/0267db3d-7941-472e-87de-e134ada66dea" />

* You have **one** or **several** SolarFlows (SF800 or newer, zenSDK-capable)?
* You have a Shelly Pro 3EM or another smart meter with a local interface? See [Compatible devices](kompatible_geraete_EN.md)
* You want local control – without the cloud?
* You want little effort and something that simply works?
* Home Assistant & co. are not (yet) an option for you?

_Principle_: **Install** – **Run** – **Forget**

🎉 HERE YOU ARE 🎉

<img width="400" alt="Shelly Suite: features, platforms, Shellys and batteries at a glance" src="../img/shelly-suite_EN.svg" />

## Three functions on two Shellys – without the cloud

The **Controller Shelly** runs the control, the **Dashboard Shelly** runs the zenDash API and watchdog – both functions there can be switched off individually. Which script goes where and how the parts interact: [How the parts work together](architektur_EN.md).

### 1. The controller – the control

* controls to a **setpoint** (e.g. 0 W grid draw)
* with **hysteresis** and **damping**, so nothing oscillates
* **charging & discharging**, distributed across all SolarFlows
* settings can be changed during operation (KVS) – from the dashboard or e.g. from Home Assistant

📖 [Getting started](../Controller/readme_EN.md) · [Day-to-day use](../Controller/benutzerdoku.md) (German) · [All the details](../Controller/gesamtdoku.md) (German)

### 2. The dashboard – the overview

* **live display** of grid power, state of charge and power per SolarFlow
* **take action:** setpoint, reserve (minSoc), allow discharging/charging, fixed discharge power
* **manual charging with auto-stop** – once the battery is full, the SolarFlow goes back to control by itself (even with the dashboard closed)
* **"100 %: N days ago"** – shows when each battery was last completely full
* in German, English and French, on PC, tablet or phone

The dashboard is a web page that runs through a small **proxy** – as a ready-made program for Windows and Mac (see [Downloads](#downloads)), as a Python script, on a Synology or as an app in Home Assistant.

📖 [Setting up and using the dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md)

### 3. The watchdog – the notifications

* **morning and evening summary** with state of charge, temperature and cell voltage
* notification when a **battery is full**
* **warning** when a cell voltage is too low or the temperature too high
* notification when a SolarFlow is **unreachable** – and an all-clear as soon as it's back
* notice when a battery **hasn't been full for 20 days**
* delivery via **Signal**, **WhatsApp** or **webhook**; configurable per SolarFlow whether it is monitored

📖 [zenDash API + watchdog](../zendash_watch_API_ZenSDK/readme_EN.md)

## Also in the dashboard proxy – automation and analysis

These parts run in the dashboard proxy, not on the Shellys. For them to switch and record without you, the proxy must run **around the clock**, e.g. as a Home Assistant app or on a Synology ([what must run around the clock](architektur_EN.md#what-must-run-around-the-clock)).

### 4. The schedule – the automation

* **Charge and discharge windows** by time of day, also tied to sunrise and sunset
* **Reserve (minSoc) per month** – e.g. more in winter than in summer
* **Auto calibration** – charges a battery to 100 % if it has not been full for too long
* **Cold wake-up** – briefly charges a battery in cold protection from the grid so it starts heating again

📖 [Schedule](../zendash_watch_API_ZenSDK/dashboard_zeitplan_EN.md)

### 5. The electricity price – when it pays off

* fetches the **exchange prices** (day-ahead) and shows when charging, discharging or waiting pays off
* **Trial run** to follow along; it only switches by itself with "Switch" (off by default, experimental)

📖 [Electricity price](../zendash_watch_API_ZenSDK/dashboard_strompreis_EN.md)

### 6. The statistics – how well it regulates

* **Report statistics:** records the Controller log and builds a report on control quality every night
* **History** on request in [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md) or [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md) (German)

📖 [Report statistics](../zendash_watch_API_ZenSDK/dashboard_EN.md#report-statistics)

## 👉 How to get started

Download the helper, answer the questions, upload – after 10 minutes your control is running. The three steps are on the **[start page](../readme_EN.md#-start-here)**, the detailed instructions with the **[Configurator](../Multiconfigurator/readme_EN.md)**.

## What you need

Two Shellys (ideally one of them a **Shelly Pro 3EM**, which measures the grid power as well), a smart meter and zenSDK-capable SolarFlows in the same network. The SolarFlows must be removed from **HEMS** in the Zendure app. All details: **[Requirements and compatible devices](kompatible_geraete_EN.md)**.

## Downloads

All programs with guides, also for Synology, Home Assistant and Python: **[Downloads](downloads_EN.md)**.

## Update

Start the helper, choose **"Update"** – your settings are kept. What else needs updating and whether the versions match: **[Update](update_EN.md)**.

---

**Attention:** The configurator is no substitute for reading the documentation – especially for the control parameters.

## Conclusion

* Everything local
* no cloud
* no more excuses: "My system isn't working, the cloud is broken again"
* for all hubs with zenSDK
