<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](readme.md) · :gb: **English** · [:fr: Français](readme_FR.md)

# Dashboard Shelly - API + Watchdog

Shelly script for the **dashboard Shelly** with two functions, each can be switched on or off:

| Function | Task |
| --- | --- |
| **API** | supplies the [dashboard](dashboard_EN.md) with grid import, state of charge and battery power, writes Controller settings, controls manual charging |
| **Watchdog** | notifies via Signal, WhatsApp or webhook: battery full, too warm, cell below minimum voltage, battery unreachable. An overview in the morning and evening. Blocks discharging on undervoltage |

One script queries the batteries and shares the data between both functions. This saves memory on the Shelly and requests to the Zendure devices.

Versions and changes: [Shelly script changelog](CHANGELOG.md) · [Dashboard and proxy changelog](CHANGELOG_dashboard.md) (German)

---

## Contents

- [Requirements](#requirements) · [Request rate](#request-rate) · [Installation](#installation) · [Configuration](#configuration)
- [Dashboard](#dashboard) · [Messages](#messages) · [Manual charging and auto-stop](#manual-charging-and-auto-stop)
- [Discharge lock on undervoltage](#discharge-lock-on-undervoltage) · [Last full charge](#last-full-charge)
- [Switching from the old scripts](#switching-from-the-old-scripts) · [Moving the script to another Shelly](#moving-the-script-to-another-shelly)
- [Memory usage](#memory-usage) · [Troubleshooting](#troubleshooting) · [Download](#download)

---

## Requirements

- **A separate Shelly** with script support (generation 2 or newer: Plus, Pro, Gen3 …). The Controller and this script do not fit on one Shelly together.
- **Zendure batteries with zenSDK**, reachable at `http://<IP-battery>/properties/report`. Tested with SolarFlow 2400 Pro and SolarFlow 800.
- **[Controller](../Controller/readme_EN.md)** on the Controller Shelly – needed only for the dashboard, not for the watchdog alone.
- **Messages** (optional): free API key from [CallMeBot](https://www.callmebot.com) for Signal/WhatsApp, or a webhook (e.g. Home Assistant).

> **Note:** the Controller Shelly must **not have password protection**, otherwise the script cannot read and write its settings.

---

## Request rate

| Situation | Requests |
| --- | --- |
| **Dashboard open** | grid meter and all batteries every 8 s; the watchdog checks these values as well |
| **Manual charging running** | every 8 s, even with the dashboard closed (for the auto-stop) |
| **Cloud upload without dashboard** | one run per minute, triggered by the proxy ([ThingSpeak/ThingsBoard](#history-in-thingspeak-or-thingsboard)) |
| **Otherwise** | watchdog only, every 120 s, monitored batteries only. The grid meter is not queried |

Requests, writes and messages always run one after another, never in parallel.

---

## Installation

### Recommended: with the Configurator

The [Configurator](../Multiconfigurator/readme_EN.md) takes the device list, grid source and notifications from the Controller configuration and uploads the script via the helper to the dashboard Shelly (script name `zd`). Updates work the same way.

### Manually via the Shelly web interface

1. Download [`zendash_watch_mini.js`](zendash_watch_mini.js). Only the minified version fits into the Shelly.
2. Adjust the `let CONFIG = { ... };` block ([Configuration](#configuration)).
3. Web interface of the dashboard Shelly → **Scripts**. Stop and delete other scripts.
4. Create a new script ("Create script" or "Add script"), name e.g. `zd`, paste the code, **Save**, **Start**.
5. Switch on **"Run on startup"**.

### For advanced users: with `deploy.cmd`

In the [Deploy](Deploy) folder:

1. **Create `myconfig.js` yourself** (not in the repository, listed in `.gitignore`). Content: only the `let CONFIG = { ... };` block, e.g. via "💾 Save CONFIG block only" in the [Configurator](../Multiconfigurator/readme_EN.md#functions-in-the-result-step).
2. Enter `SHELLY_IP` and `SKRIPTNAME` (default `zd`) in `deploy.cmd`.
3. Run `deploy.cmd`.

> **Important:** `deploy.cmd` always uses the CONFIG block from `myconfig.js`; changes in `zendash_watch_src.js` are overwritten. Result: `Deploy\upload_mini.js` (in `.gitignore`).

### After starting

The log shows a summary (German):

```text
--------------------------------
zenDash-API + Watchdog v4.6.0 (Dashboard/Proxy ab v5.0.0)
Module     : API AN | Watchdog AN
Geraete    : SF2400[W] SF800[W]
Watchdog   : alle 120 s, Offline-Alarm nach 10 min
Nachrichten: SIGNAL -> callmebot | Debug: AUS
--------------------------------
```

`[W]` = monitored by the watchdog. With messages enabled, **"✅ zenDash/Watchdog v… gestartet"** is also sent – this confirms the message path works.

---

## Configuration

All settings are in the `let CONFIG = { ... }` block at the top of the script. With the Configurator nothing needs to be changed by hand here.

### Devices (`devices`)

**The same batteries as in the Controller, in the same order** – the first device is "device 0" in the Controller.

```js
devices: [
  {
    ip: "<IP-battery>",
    label: "SF2400",
    minSoc: 15,
    maxSoc: 100,
    dischargeAllowed: true,
    reverse: true,
    maxInputPower: 1000,
    maxOutput: 800,
    inputLimit: 0,
    watch: true
  },
  // ... more devices
],
```

| Setting | Meaning |
| --- | --- |
| `ip` | IP address of the battery |
| `label` | name for display and messages; the morning/evening update uses the first 10 characters |
| `minSoc`, `maxSoc`, `maxInputPower`, `maxOutput`, `dischargeAllowed`, `reverse` | as in the Controller; start values and limits in the dashboard |
| `inputLimit` | grid charging power at start, normally `0` (in the Controller only via the KVS) |
| `watch` | `true` (default): monitored by the watchdog. `false`: dashboard only |

A `dryRun` copied from the Controller is ignored.

### API (`api`)

| Setting | Meaning | Default |
| --- | --- | --- |
| `enabled` | dashboard interface on/off | `true` |
| `kvsHost` | **IP of the Controller Shelly** (where the settings are stored) | – |
| `hysteresis` | display only; **same value** as in the Controller | `12` |
| `dischargeStartupPower` | smallest fixed discharge value (except 0); **same value** as in the Controller | `40` |
| `gridSource` | grid meter: `"remote"` (Shelly Pro 3EM in the network, usually the Controller Shelly), `"http_json"` (other meter with JSON), `"local"` (this Shelly is a Pro 3EM) | `"remote"` |
| `gridSourceIp`, `gridSourceEmId` | for `"remote"`: IP and channel; `gridSourceEmId` also for `"local"` | –, `0` |
| `gridSourceUrl`, `gridSourceField`, `gridSourceInvert` | for `"http_json"`: address, field of total power (nested as array, e.g. `["StatusSNS","SML","Watt_Summe"]`), invert sign | –, `"total_power"`, `false` |
| `pollIntervalSec` | request rate with the dashboard open in s; below 4 becomes 8 | `8` |

To **change settings** in the dashboard, the Controller needs `kvsEnabled: true` and `kvsForceReseed: false`. The **discharge lock** (`zdmc_dischargeResetMargin`) is not set here but in the [dashboard](dashboard_EN.md#what-you-can-set).

### Watchdog (`watchdog`)

| Setting | Meaning | Default |
| --- | --- | --- |
| `enabled` | watchdog on/off | `true` |
| `intervalSec` | check interval without an open dashboard in s (at least 60) | `120` |
| `vollSchwelle` / `entladeReset` | "full" message from this state of charge; again only after dropping below `entladeReset` | `99` / `90` |
| `minVoltWarn` / `minVoltReset` | warning and [discharge lock](#discharge-lock-on-undervoltage) when a cell drops below (V); again only after rising above `minVoltReset` | `2.9` / `3.1` |
| `tempWarn` / `tempReset` | warning when the device temperature is above (°C); again only after dropping below `tempReset` | `45` / `30` |
| `offlineAlarmMin` | message after this many minutes unreachable (at least 1) | `10` |
| `sunriseOffset` / `sunsetOffset` | shift of the morning/evening update relative to sunrise/sunset in min | `0` / `0` |

If a reset value is on the wrong side, the script sets at start: `entladeReset` = `vollSchwelle − 5`, `minVoltReset` = `minVoltWarn + 0.1`, `tempReset` = `tempWarn − 5`.

> For correct sun times the **location** must be set on the Shelly (Settings → Location or Time zone).

### Messages (`notify`)

| Setting | Meaning | Default |
| --- | --- | --- |
| `enabled` | messages on/off. All messages always appear in the log | `false` |
| `typ` | `"SIGNAL"`, `"WHATSAPP"` or `"WEBHOOK"` | `"WEBHOOK"` |
| `phone`, `apiKey` | Signal/WhatsApp: number with country code, CallMeBot key | – |
| `webhookUrl` | webhook: full address | – |
| `maxMessageLength` | longer messages are shortened; values up to 50 become 900 | `900` |
| `apiEvents` | also send messages about the auto-stop of manual charging | `true` |

In the Controller the block is called `signal`; `enabled`, `typ`, `phone`, `apiKey` and `webhookUrl` mean the same. Without `notify`, the script uses an existing `signal` block.

**Webhook:** POST with `{"message": "…"}`. In Home Assistant the text is available in an automation with a webhook trigger as `{{ trigger.json.message }}`.

### General

| Setting | Meaning | Default |
| --- | --- | --- |
| `httpTimeout` | maximum wait for a response in s (at least 3) | `5` |
| `debug` | detailed log ([Troubleshooting](#troubleshooting)) | `false` |

---

## Dashboard

The dashboard is a web page that gets its data from this script. It runs via a proxy on a PC, NAS, Home Assistant or Raspberry Pi; for Windows and Mac it is available as a ready-made program. The proxy can also set a [schedule](dashboard_EN.md#schedule) for discharging (needs the watchdog).

👉 **[Setting up and using the dashboard](dashboard_EN.md)** · Interface for your own integrations: [API description](API.md) (German)

### History in ThingSpeak or ThingsBoard

The proxy optionally sends the readings to ThingSpeak and/or ThingsBoard every minute (extra file `ts_bridge.py`). With a dashboard open, it reuses the dashboard's requests. Without a dashboard it triggers one run per minute (`status_api?bg=wake`) and collects the result (`?bg=read`). With the upload off, it does not query the script.

👉 **[Set up ThingSpeak](thingspeak.md)** · **[Set up ThingsBoard](thingsboard.md)**

---

## Messages

The script sends messages in German.

| Message | Trigger |
| --- | --- |
| ✅ zenDash/Watchdog v… gestartet (2/2 ueberwacht) | script start |
| 🔋 SF2400 voll (99%) | state of charge reaches `vollSchwelle` |
| 🔥 SF800 Temp hoch: 46.2C | device temperature above `tempWarn` |
| ♨️ SF800: Heizung an | heater on (`heatState` = 1); again only after 30 min continuously off |
| ⚠️ SF800 Zelle BO1234… nur 2.85V | cell below `minVoltWarn`, with serial number of the battery pack |
| ⛔ SF800: Entladen gesperrt wegen Unterschreitung minVol (2.85V) | right after: [discharge lock](#discharge-lock-on-undervoltage) set; omitted if discharging was already off |
| ❌ SF800: nicht erreichbar seit 10 min | battery does not respond |
| ❌ SF800: Report unlesbar seit 10 min | response incomplete or unusable |
| ✅ SF800: wieder erreichbar | after one of the two previous messages |
| ⚠️ SF800 seit 20 Tagen nicht voll | checked once a day with the morning update ([Last full charge](#last-full-charge)) |
| 🌅 Morgen-Update / 🌇 Abend-Update | sunrise/sunset; one line per monitored device, e.g. `SF800: 55%, Hub 15.8C, Pack 12C, 3.21V` (state of charge, device temperature, coolest battery pack, lowest cell voltage). `n/a` = no current values |
| ✅ SF2400: manuelles Laden beendet (voll) … | auto-stop successful (`apiEvents: true`) |
| ⚠️ SF2400: Auto-Stop fehlgeschlagen … | settings could not be reset – check in the dashboard |

- Each warning is sent **once** and again only after the value has returned to normal.
- Sent one after another; at most 5 wait, otherwise the oldest is dropped (log: "Nachrichten-Warteschlange voll").
- The morning/evening update also serves as a sign of life: if it does not arrive, the script is probably not running.

---

## Manual charging and auto-stop

In the dashboard a battery can be charged manually from the grid. The script switches off discharging and grid charging for this device in the Controller and sets a fixed charging power.

**Auto-stop:** when the battery reports "full", the script stops charging and restores the previous state – even with the dashboard closed.

- The previous state is kept in RAM only. If the Shelly restarts during charging, discharging and grid charging are switched **on** when stopping.
- Stopping by hand in the dashboard is possible at any time.

---

## Discharge lock on undervoltage

If the weakest cell of a monitored battery (`watch: true`) drops below `minVoltWarn`, the watchdog sets `zdmc_dev{number}_dischargeAllowed = 0` in the Controller and reports "⛔ … Entladen gesperrt". Charging remains possible.

- **Requirements:** watchdog on, `api.kvsHost` = IP of the Controller Shelly, Controller with `kvsEnabled: true`. `api.enabled` is not required.
- **Release by hand only** with "Discharge allowed" in the [dashboard](dashboard_EN.md#operation), preferably after recharging.
- If discharging was already off, the watchdog writes nothing and only reports the undervoltage.
- If manual charging is running, discharging stays blocked after it ends.
- For monitored batteries the dashboard shows the lock threshold, e.g. "min 3.31 V (lock < 2.90 V)".

---

## Last full charge

Lithium batteries should occasionally be fully charged so that the state of charge is estimated correctly. The script stores the date of the last **real 100 %** per battery:

- stored at most once a day on the Controller Shelly (`zdmc_dev{number}_lastFull`), survives restarts
- **dashboard:** "100 %: N days ago" – green under 7 days, yellow up to 20, red above; tap shows the date
- recorded only while queried: monitored batteries always, `watch: false` only with the dashboard open
- **watchdog:** one message after 20 days without a full charge; no message without a stored date

---

## Switching from the old scripts

From zenDash API 2.x and AkkuVolt Watchdog 1.x:

1. Switch with the Configurator: [Switching from the old separate scripts](../Multiconfigurator/readme_EN.md#switching-from-the-old-separate-scripts).
2. **Stop the old scripts and switch off "Run on startup"** (or delete them), otherwise messages arrive twice.
3. Dashboard: enter the new script number in the proxy under `/setup`.

---

## Moving the script to another Shelly

The watchdog creates two schedules on its Shelly for the morning and evening update. They belong to the **Shelly** and remain after stopping, deleting or moving the script. If an old schedule points to the script number of another script (e.g. Controller), that script aborts with `ReferenceError: "sendAstroStatus" is not defined`.

On the **old** Shelly:

1. Stop the script and switch off "Run on startup", or delete it.
2. Open `http://<IP-old-Shelly>/rpc/Schedule.List`. Entries with `sendAstroStatus` in the `code` field come from the watchdog.
3. Delete them: web interface → **Schedules** or `http://<IP-old-Shelly>/rpc/Schedule.Delete?id=<id>`.
4. If the Controller runs there, restart it.

On the new Shelly the script creates its schedules itself.

---

## Memory usage

A Shelly script has about **25 kB** of RAM. Measured with two batteries (version 3.1):

| | idle | peak |
| --- | --- | --- |
| Dashboard closed | approx. 13.5 kB | approx. 17.8 kB |
| Dashboard open | approx. 13.5 kB | approx. 17.7–18.0 kB |

Since version 3.4 the base load is about 0.9 kB lower; at the peak a good **7 kB** remain free. Measure yourself: "🔍 Check memory" in the [Configurator](../Multiconfigurator/readme_EN.md#checking-a-shellys-memory).

---

## Troubleshooting

### Debug output

Set `debug: true` and restart the script (or tick "Debug output (verbose)" in the Configurator when updating). Additionally in the log:

- calls to the dashboard interface with values
- writes to the Controller settings with result
- start and end of manual charging, switching between fast rate and idle
- sending of each message, memory usage
- per watchdog round one line per battery with all battery packs:

    ```text
    [DEBUG] SF800: SoC 91%, 26.0C | Packs: CO1234…:91%/3.31V, BO5678…:91%/3.31V
    ```

Switch it off again afterwards. To record: "Record log" in the [Configurator](../Multiconfigurator/readme_EN.md#recording-a-log).

### Common problems

| Problem | Cause / solution |
| --- | --- |
| The log shows a different message type than configured | changes apply only after a restart (Stop → Start). With `deploy.cmd`: change the setting in `myconfig.js`. `notify:` may appear only once |
| No messages | check the banner line "Nachrichten": `aus` = `notify.enabled` is `false` or `typ` unknown (then a WARNUNG above it). Signal/WhatsApp: check number with country code and API key. Webhook: is the address reachable from the Shelly? `debug: true` shows every send |
| Every message twice | old watchdog still running – stop it, "Run on startup" off |
| Dashboard shows a connection error | script running? IP **and** script number in the proxy under `/setup`? `api.enabled: true`? See [Dashboard – If it does not work](dashboard_EN.md#if-it-does-not-work) |
| Dashboard shows only default values, changes have no effect | Controller settings unreachable: `api.kvsHost`, `kvsEnabled: true` in the Controller, no password protection on the Controller Shelly. With `debug: true` the log shows `KVS NICHT lesbar` or `KVS.Set … -> FEHLER` |
| "Report unlesbar" | battery response incomplete; usually disappears by itself. Permanent: possibly a new data format after a firmware update – open an [issue](https://github.com/surfer1264/Zendure-Stuff/issues) with the response of `http://<IP-battery>/properties/report` (remove serial numbers) |
| Morning/evening update at the wrong time or not at all | check location and time zone on the Shelly |
| Controller or another script stops in the morning/evening with `ReferenceError: "sendAstroStatus" is not defined` | old schedules of a former watchdog, see [Moving the script to another Shelly](#moving-the-script-to-another-shelly) |

---

## Download

**View** opens the file on GitHub, **Download** delivers the file. If the browser only shows text: right-click → "Save link as …".

| File | Purpose | Links |
| --- | --- | --- |
| `zendash_watch_mini.js` | for upload to the dashboard Shelly | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) |
| `zendash_watch_src.js` | readable source | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) |
| `zendure_proxy.py` | proxy for the dashboard | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py) |
| `zendure-dashboard-neu.html` | dashboard page | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendure-dashboard-neu.html) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure-dashboard-neu.html) |
| `ts_bridge.py` | bridge to ThingSpeak/ThingsBoard | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/ts_bridge.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/ts_bridge.py) |
| `zeitplan.py` | discharge schedule (optional) | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zeitplan.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zeitplan.py) |
| `CHANGELOG.md` | changes Shelly script | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md) |
| `CHANGELOG_dashboard.md` | changes dashboard and proxy | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md) |

Proxy as a program: [Windows](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-windows.exe) · [macOS (Apple Silicon)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-macos) · [Releases page](https://github.com/surfer1264/Zendure-Stuff/releases/latest)
