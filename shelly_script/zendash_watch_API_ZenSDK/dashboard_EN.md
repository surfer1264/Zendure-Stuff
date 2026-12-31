<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](dashboard.md) · :gb: **English** · [:fr: Français](dashboard_FR.md)

# Setting up and using the dashboard

[← back to zenDash API + Watchdog](readme_EN.md)

The dashboard shows live grid import, state of charge and power of the batteries. It can also change Controller settings and charge a battery manually from the grid.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/ef6db2a0-6913-443e-af8f-65e0b327064c" />

🎬 **Video:** [The dashboard in action](../videos/suite_dashboard.mp4) (1¼ min, German) · [all videos](../doku/videos.md)

## How it fits together

The Shelly firmware rejects requests from a foreign web page. A **proxy** therefore runs in the home network: it serves the dashboard page and queries the Shelly on its behalf.

```text
Browser  ──►  Proxy (PC/NAS/HA/Raspi)  ──►  Dashboard Shelly (zenDash API)  ──►  Controller Shelly (KVS)
```

!!! danger "❗ For the schedule and ThingSpeak/ThingsBoard the proxy must ALWAYS run"
    The **schedule** (charge and discharge windows, auto calibration, minSoc reserve, cold wake-up) and the upload to **ThingSpeak/ThingsBoard** run in the proxy, not on the Shellys.

    **If the proxy is off, the schedule no longer switches.** The last state written simply stays – e.g. "discharging blocked" or charging from the grid that then only ends at 100 %. Nothing is uploaded in that time.

    For this, run the proxy permanently: as a [Home Assistant app](../doku/install_ha_EN.md), on a [Synology](../doku/install_synology_EN.md), a Raspberry Pi or an [old Android phone](termux_EN.md). For the dashboard alone it's enough to start it when needed – control (controller) and notifications (watchdog) run on the Shellys without the proxy.

## Operation

The dashboard runs at `http://<proxy-address>:8000/`.

### Page layout

| Area | Content |
| --- | --- |
| **Header** | status dot with time and date, next to it sunrise and sunset. **Padlock**, **⚙ View** menu |
| **Overview – Now** | grid import/export and Solarflow power (sum of all batteries), each with a history curve |
| **Overview – Control** | setpoint, discharge lock and fixed discharge for all batteries |
| **Devices / Energy flow** | switch between [device cards](#device-card) and [energy flow](#energy-flow), next to it the **Details** button |
| **Footer** | version, update notice, request errors, **Help**, **Diagnostics** and **Report** (only if a report exists, from 9.0.0). **More ▾** shows setup (IP/script ID, ThingSpeak, ThingsBoard), history and last update |

**Status dot:** green = last request (every 4 s) succeeded. Red with "Connection problem" = at least two requests in a row failed. On narrow screens only the dot turns red; tapping it shows the explanation.

**"▾ Overview"** collapses the overview. When collapsed, a summary is shown, e.g. `Target 0 W · Grid 12 W · Storage 340 W`.

**Sun times:** once a day the proxy reads the location from the dashboard Shelly's configuration (`Sys.GetConfig`). Without a location on the Shelly the display is hidden; set it in the Shelly web interface under location/time zone. Hidden on narrow screens.

### Locking and unlocking

<img width="800" alt="image" src="https://github.com/user-attachments/assets/86987a45-4b82-4e8b-be50-9265ecce5c3d" />

The page starts **locked** and only displays ("View only"). The **padlock** enables the controls. After 60 s without input and after every reload it locks again.

### "View" menu

| Entry | Effect |
| --- | --- |
| **View size** (A1–A3) | text and controls: Normal, Large (default), Extra large |
| **Day/night view** | switches between **Automatic**, **Light** and **Dark** (from 8.3.0). Automatic is the default: the dashboard follows the device setting, even while the page is open. When it changes is set on the device (iPhone, iPad and Mac: appearance "Automatic", Android: schedule for the dark theme). The choice applies per device and browser, also to schedule, electricity price and diagnostics |
| **Language** | DE → EN → FR. Default: browser language |
| **Full screen** | hides the browser bars, only if the browser supports it |
| **Reset view** ↺ | size, day/night, details, overview and background back to default. The language is kept |
| **Schedule** | opens the [schedule](#schedule), only if the proxy provides it |
| **Electricity price** | opens the [electricity price](#electricity-price), only if the proxy provides it |
| **Report statistics** | opens the [report statistics](#report-statistics), only if the proxy provides them (from 8.10.0) |
| **Storage console** | opens the [storage console](#storage-console), only if the proxy provides it (from 9.4.0) |
| **Set up Shellys** | opens the `/setup` page: dashboard Shelly, feed-in, search for Shellys (from 9.2.0), see [Setup](#setting-up) |
| **Feed-in** | shows or hides the additional feed-in in the energy flow, link “set up” to `/setup`, see [Feed-in in the energy flow](#feed-in-in-the-energy-flow) |

All settings except **Feed-in** apply **per browser** and survive a reload. The lock is not remembered.

### Keyboard shortcuts

Not while typing in an input field and not with Ctrl, Alt or Cmd.

| Key | Effect |
| --- | --- |
| **Z** | opens the [schedule](#schedule) |
| **P** | opens the [electricity price](#electricity-price), where **P** leads back to the dashboard |
| **B** | opens the report of the log analysis (if there is one), where **B** leads back to the dashboard |
| **S** | opens the [report statistics](#report-statistics) (if the proxy has them), where **S** leads back to the dashboard |
| **T** | **Details** on/off |
| **O** | expand/collapse the **overview** |
| **H** | opens this guide (help) |
| **?** | briefly shows the shortcuts |
| **Esc** | closes the "View" menu |

### Device card

The **Devices | Energy flow** switch changes the view. The round **Details** button (`</>`) next to it shows KVS keys (e.g. `zdmc_setpoint`), IP addresses and the **Technical details** block on each device card. Both settings apply per browser.

| Area | Content |
| --- | --- |
| **Head** | name, online dot, flame while the heater is on (`heatState` = 1), snowflake while the device is in cold protection because a battery was below 0 °C (`is_error` = 1 and coolest battery pack below 10 °C, from zendash 4.8.0). State at the AC connection: "feeding in", "charging from grid", "off-grid" (only off-grid output ≥ 5 W), "standby" (PV may charge meanwhile). On a fault "unreachable" or "stale". To the right the icon for [All values](#all-values) (only with the proxy, from 9.1.0) |
| **Power** | power at the AC connection |
| **Charge bar** | state of charge (SOC). Hatched: below the reserve (`minSoc`) and above the charge limit. Below it the working range, e.g. `Range 15–100 %`, and the usable share. On the right "100 %: N days ago", tap shows the date ([Last full charge](readme_EN.md#last-full-charge)) |
| **Values** | PV, battery (+ charging, − discharging) and off-grid. Below them temperature and weakest cell |
| **Notices** | deviations only: full or empty blocked, `socSet`/`minSoc` differing, export blocked, discharge disabled (from 6.8.0 with zendash 4.7.0 with the reason: voltage lock / schedule / by hand / external, e.g. Home Assistant; a weakest cell below the watchdog warning threshold `minVoltWarn` shows in red as "cell below warning threshold", even if discharging is allowed), manual charging active, part of HEMS (from 8.11.0, see [HEMS](#hems)). Otherwise "No notices" |
| **Schedule** | only with an active [schedule](#schedule): state and next change, e.g. "Schedule · blocked until 17:00", below it a bar for today (teal = zero feed-in, orange = fixed discharge, blue = charge, red line = now). Tap opens the schedule |
| **Settings** | tabs **Control · Off-grid · Charge**, only when unlocked. "Off-grid" only for devices with an off-grid output. After loading the page and after unlocking each card shows "Control"; drafts not applied are discarded |
| **Technical details** | only with **Details**: target value and value on the device (`minSoc`, `maxSoc` / `socSet`, off-grid), number of battery packs (from zendash_watch 4.9.0), coolest pack, lowest `minVol`, cell lock threshold, HEMS, KVS keys and IP. **Yellow** means: target and device differ (`minSoc` and off-grid only after 75 s). `outputHomePower` is the output to the home as reported by the device, "calculated" below it is the output from PV, battery and off-grid. If the two differ permanently, the value is stuck in the device. From 9.4.1 `acMode`, `socLimit`, `gridReverse`, `heatState` and the values per battery pack are only in [All values](#all-values). Matching rows sit side by side in all cards; a label that is too long is shortened with "…" (in full on hover) |

### HEMS

From 8.11.0 the device card shows the notice **"In HEMS – Zendure also regulates"** when a storage is part of HEMS in the Zendure app. HEMS then regulates in addition to the controller. For control by the controller, switch HEMS off for this storage in the Zendure app.

- The proxy asks the local console of the storage (newer firmware): `POST http://<storage-IP>/rpc` with `{"method":"HEMS.GetLcnStatus"}`. What counts is `sysState`: 0 = not in HEMS, any other value = in HEMS.
- It only asks while the dashboard is open, at most every 5 minutes per storage. The answer is about 600 bytes. The Shellys are not involved.
- If a storage does not answer or its firmware has no console yet, there is no notice.
- **Details** always shows the HEMS row: "yes", "no", "not available" (firmware without local console) or `–` as long as there is no data.
- The **diagnosis** for support queries each storage freshly when it is created and writes the result to the "HEMS" section: in HEMS or not, firmware without console, not reachable (from 8.11.1). HEMS does not appear in the self-check.

### All values

From 9.1.0 the icon on the right of the device card head shows all values of a battery in a window of its own: the device at the top, below it one module per battery pack with state of charge, power (▲ discharging, ▼ charging), cell voltage min.–max., spread and temperature. Tapping the device or a pack shows all its values on the right (below on a phone).

- Only with the proxy. Without the proxy the icon is missing. It also works while the controls are locked, because it changes nothing.
- The proxy asks the battery (`GET http://<IP-battery>/properties/report`) only while the window is open: when opening and then every 32 s. Switching between device and packs does not ask again. The Shellys are not involved.
- Only values with a known meaning are shown, converted and with unit, the raw value on hover. Serial numbers only with their last 4 characters.
- If the battery does not answer, the last known values stay with a note and their age.

### Storage console

From 9.4.0 the page `/konsole` ("View" menu → **Storage console**) shows what the local console of the batteries knows in addition to the report: uptime since the last start, firmware per module, energy counters and battery packs. **Single command** queries further values, with a text filter.

- The battery needs network firmware 3.x. Without a local console the page shows a note.
- **Read only, only on request:** opening the page or tapping a battery fetches the overview once, **Query** exactly one command. After that the page asks nothing more, even if it stays open. The same query reaches the battery at most once a minute. The Shellys are not involved.
- Serial numbers, keys and IP addresses always appear as `***`. **Copy values for support** puts the overview on the clipboard. Have a quick look before sharing.
- When the energy counters started counting is unknown.
- The **diagnostics** contain the error state of each battery (`Device.GetError`) as the battery reports it.
- The same is available as a command line script: [zen_konsole](../zen_konsole/readme.md) (German).

### Energy flow

Shows PV, device, battery, home, grid and off-grid. Dots run in the direction of flow, faster and thicker with more power. Grid and home always cover all devices (home = grid balance + sum of outputs + [feed-in](#feed-in-in-the-energy-flow)). Off-grid only appears if a device in the selection has an off-grid socket; if it is off, it reads "socket off".

| Control | Effect |
| --- | --- |
| **Device selection** (top left) | Total or a single device. If it does not fit on one line, it can be swiped sideways. Remembered |
| **Background** (round button, top right) | steps through **Off → Picture → Motion**, the icon shows the state. Default: Off. Hidden without a location on the Shelly |
| **Full screen** (button with four corners) | phone and tablet in landscape only: energy flow on the whole display. Exit with the same button, the back gesture or by turning to portrait |

**Background:** sun, moon and sky follow time of day, season and moon phase, calculated from sunrise and sunset. If PV delivers clearly less than on the best days of the last two weeks at the same time, the sky gets hazier and up to four more clouds appear. By day the clouds cast shadows on the hills, and the solar roof shines more the more PV is coming in. Depending on the month: snow (December–February), blossom (April/May), grain field (late summer), autumn leaves; shifted by half a year in the southern hemisphere. "Motion" makes clouds and their shadows drift and stars twinkle, with shooting stars in midsummer. In light mode the energy flow switches to dark-mode colours when the sky is dark. With "reduce motion" on the device everything stands still.

**Full screen:** the display stays on if the browser allows it (https only, e.g. Home Assistant). On an iPhone, Safari keeps its bars; as a home screen app it does not.

On narrow screens the energy flow scrolls sideways.

#### Feed-in in the energy flow

For another feed-in in the household (e.g. balcony power plant) measured by a Shelly. Without it, the energy flow shows the home consumption too low by this power. Control is not affected.

Set up on the **Set up Shellys** page (`/setup`, from 9.2.0), card **Feed-in in the energy flow**. Under **View → Feed-in** only the switch for the display and the link “set up” remain.

| Field | Effect |
| --- | --- |
| **Show in the energy flow** | on/off, saves immediately (same switch as under **View → Feed-in**) |
| **Name in the energy flow** | label of the node, at most 24 characters |
| **Shelly 1 … 4** | up to four Shellys, values are added, one common node. Below each address: type, current power and the field read. ✕ clears the row |
| **Save & test** | queries each address as a test. On error nothing is saved and the message names the address |

Instead of looking up the address, use **Search for Shellys** on the same page (see [Setup](#setting-up)): **Use** enters a Shelly found into the next free row, then save with **Save & test**.

- Stored on the proxy (`zendure_einspeisung_config.json`), applies to all browsers.
- The proxy queries the Shellys only while someone views the energy flow. Supported: Plug/1PM/2PM (`Switch`, channel 0), PM Mini (`PM1`), EM (`EM1`, channel 0), Pro 3EM (`EM`, total), Gen1 (`/status`, 3EM as total). No channel choice: on devices with several channels, channel 0 counts. No password protection on the Shelly.
- The absolute value of the power counts; below 5 W counts as 0.
- The node only appears for **Total**. If one Shelly is offline it shows "1 of 2 offline"; if all are offline the node turns grey and is left out of the home calculation.

### Schedule

The proxy enables and blocks discharging by time of day and charges from the grid at set times. You plan **discharge windows** and **charge windows**. What applies outside the windows is chosen below the window list (**Outside the windows**, from 6.6.0): **Blocked** (default, as before) or **Zero feed-in**. A plan applies to all devices. Windows must not overlap, but may directly follow each other. If charging and discharging directly follow each other (including zero feed-in outside the windows), the first minute stays blocked: at the planned time the old window is closed, a minute later the new one starts. This way the proxy never writes ending and starting to the KVS at the same time, and the device changes direction via standby.

👉 Everything about the schedule: **[Schedule](dashboard_zeitplan_EN.md)**

### What you can set

<img width="800" alt="image" src="https://github.com/user-attachments/assets/37cd6a69-93e6-4e93-bd67-9ba32e7488b6" />

All settings go to the Controller and take effect at its next control cycle. A confirmation appears after saving. The control is then locked for 4 s.

**Overview → Control** (all batteries):

| Control | Effect | Range |
| --- | --- | --- |
| **Setpoint** | target for grid import. Negative = slight export, positive = slight import. Below it the tolerance (hysteresis) | −40 to +40 W, 5 W steps |
| **Discharge lock** | after discharging to the reserve (`minSoc`), a battery only delivers again from reserve + this value. After a Controller restart, effective only once the reserve is reached again. Confirm with ↵ or "Done". Locked (value 3) if for one battery charge limit (`maxSoc`) − reserve (`minSoc`) < 14 points. From Controller 5.2.4 | 3 to (smallest `maxSoc` − `minSoc`) − 11 % |
| **Fixed discharge** | fixed discharge power instead of control. Confirm with ↵ or "Done". While active, the setpoint tile shows a note | `0` = off, otherwise from `dischargeStartupPower` (default 40 W) |

**Device card → Control:**

| Control | Effect | Range |
| --- | --- | --- |
| **Discharge allowed** | battery may deliver to the home. After a [discharge lock on undervoltage](readme_EN.md#discharge-lock-on-undervoltage) switch it back on by hand | on/off |
| **Charging from grid allowed** | battery may take surplus from the grid | on/off |
| **Reserve (`minSoc`)** | no discharging below this state of charge; also set on the device. −/+ in 1 % steps (hold = fast), then **Apply** or **Discard**. Switching tabs or locking discards. An increase is rejected if the discharge lock no longer fits (`minSoc` ≤ `maxSoc` − 11 − discharge lock) | 10 % to 5 points below the effective charge limit (lower of `maxSoc` and `socSet`) |

**Device card → Charge:**

| Control | Effect | Range |
| --- | --- | --- |
| **Grid charging power** | selects the power, no effect yet | steps from `maxInputPower`, e.g. for 800 W: Off · 200 · 400 · 600 · Max |
| **Start / Stop manual charging** | starts or stops charging | – |

On start the dashboard switches "Discharge allowed" and "Charging from grid allowed" off for this battery, taking it out of control ("Active at … W"). On stop the previous state is restored. When the battery is full, the script stops charging itself, even with the dashboard closed ([Auto-stop](readme_EN.md#manual-charging-and-auto-stop)). If the process is interrupted, a warning appears; then check switches and charging power.

**Device card → Off-grid** (devices with an off-grid socket only):

| Control | Effect | Range |
| --- | --- | --- |
| **Off-grid mode (`gridOffMode`)** | switches the off-grid socket, saves immediately to `zdmc_devN_gridOffMode`. Marked = stored mode. "On device: …" shows the actual value, orange if different | Off (`2`) · On (`0`) · Eco (`1`, switches off when idle – not always reliable) |

The Controller only transfers the mode when it changes in the KVS, not at start and not after a change in the app. Without a stored mode the socket stays unchanged ("not yet in KVS"). To restore a mode changed in the app, briefly select another mode and then the desired one. Requires Controller 5.3.8 and dashboard script 4.1.0.

**Not changeable in the dashboard:** hysteresis and charge limit (`maxSoc`) – in the Configurator or CONFIG block.

### What the display shows

| Display | Meaning |
| --- | --- |
| **Grid import / export** | grid balance with direction and comparison to the setpoint, curve of the last 2 min |
| **Solarflow power** | sum of all batteries (+ delivering, − charging), average state of charge, curve. The curves restart after a reload |
| **Weakest cell** | meaningful only under load. For monitored batteries (threshold under **Details**): yellow below `minVoltReset`, red below `minVoltWarn`. Otherwise yellow below 3.0 V, red below 2.8 V |
| **Status** | plain text, e.g. "full, charging blocked", "empty, discharge blocked", "export blocked". The raw codes (`socLimit`, `gridReverse`) are in [All values](#all-values) |
| **Deviations** | device differs from the configuration, e.g. "Charge limit 90 % · differs, configuration 100 %", "Reserve on device 15 % · differs, KVS 20 %". Reserve and off-grid only after about 1 min. Cause is usually the app or Home Assistant |
| **Summary** | "Discharge: allowed · Grid charging: blocked" |
| **Footer** | versions (yellow if the script does not match), last update, **Help**, links to [ThingSpeak](thingspeak.md) and [ThingsBoard](thingsboard.md). `config_api` and `status_api` only with **Details** |

**Explanations:** terms with a dotted underline show a short explanation when tapped or hovered.

**Refresh:** readings every 4 s, settings changed elsewhere (e.g. Home Assistant) after about 30 s at most. In a background tab the requests pause.

**Connection problems:** a single dropout stays invisible. After two failed requests in a row the reason (e.g. "HTTP 502 for status_api (timeout)") and "Connection problem" appear; the cards fade ("stale"), animations stop. The proxy counts errors per day (timeout after 5 s, 10 s for `config_api`; "unreachable"; errors from the Shelly). If there were errors today, the footer shows **"Request errors today: …"**. Raw data: `/proxy_fehler`.

Request rate, interface and value ranges: [API description](API.md).

### Electricity price

From 8.2.0 the proxy shows the exchange electricity price (day-ahead, quarter hours) for today and tomorrow at `/preise`. From them it works out when charging, discharging or waiting pays off. By default this is only a preview; switching starts with "Switch" (from 8.8.0).

👉 Everything about the electricity price: **[Electricity price](dashboard_strompreis_EN.md)**

### Report statistics

From 8.10.0 the proxy builds the [log analysis report](../stat/auswertung/readme.md) itself. The log grabber, `analyse.cmd` and a computer running at night are no longer needed for it. This applies to every way of running the proxy: Python, program on Windows or macOS, and app in Home Assistant.

- **Off by default.** Turn it on in the "View" menu under **Report statistics** (page `/statistik`). While it is off, the proxy does not connect to the controller and creates no files.
- **Recording:** the proxy records the log of the controller Shelly, one file per day. It knows the controller's address from zendash (4.7.1 or newer). Serial numbers and keys are replaced before writing.
- **Requirement:** "WebSocket debug" must be on at the controller Shelly (Shelly web page → Settings → Debug). If it is off, the page says so and turns it on at the push of a button. A controller Shelly with a password is not supported yet. If the proxy runs as a Python script, Python 3.8 or newer is needed.
- **Analysis every night at 00:20**, plus the **Analyse now** button. The report appears in the footer under **Report**, key **B**. The page also has **Open report** and **Download** (saves `bericht_<date>.html`, from 9.0.0).
- **Download log** (from 9.0.2): the recorded controller log of the days **from** to **to** as one file `shelly_debug_<from>_<to>.log.gz`, preset to yesterday and today, plus the buttons **Today**, **Yesterday** and **Yesterday + today**. At most 7 days at once, days without a log are skipped. Today is complete: lines not yet on the card are included. A piece cut off by a power failure is left out, the file opens with any unpacking tool and suits the log analysis.
- **Storage:** folder `statistik` next to the proxy configuration (Home Assistant: `/data/statistik`). Logs are kept for 60 days, the daily values permanently in the subfolder `archiv` (from 9.3.0, do not delete). Writing happens every 10 minutes, already compressed, a little over 300 KB per day (easy on SD cards).
- The analysis settings (period, devices, thresholds) are those of the template `analyse_config.json`. To change them, put `analyse_config_local.json` into the `statistik` folder.

## Installation

There is **one** proxy (`zendure_proxy.py`): as a program for Windows and Mac, as a Python script, as a package for Synology, as an app in Home Assistant and on an Android phone. How to start it on your device: **[Installation](../doku/installation_EN.md)**.

### Requirements

- Script [zenDash API + Watchdog](readme_EN.md) on the dashboard Shelly with **`api.enabled: true`**.
- To **change settings**: `kvsEnabled: true` and `kvsForceReseed: false` in the Controller. Without KVS the dashboard only displays.

> **Versions:** dashboard/proxy and script have their own version numbers; the footer shows both (e.g. "v6.0.2 · Script v4.6.0"). Yellow = script too old. A newer version on GitHub shows "⬆ Update … available" (turn off with `--no-update-check`).

### Setting up

1. **Look up the script number:** dashboard Shelly web interface → **Scripts**, e.g. `id: 1`. Uploaded with the Configurator, the script is named `zd`.
2. **Test:** open `http://<IP-of-dashboard-Shelly>/script/<script-number>/status_api` in the browser. A line of data must appear.
3. **Start the proxy** as described under [Installation](../doku/installation_EN.md) for your device, and open it in the browser.
4. **Set up:** on the first visit the **Set up Shellys** page appears. Enter **IP address** (of the **dashboard Shelly**, not the Controller) and **Script ID**, then **"Save & test"**. On error nothing is saved. The settings are stored in `zendure_proxy_config.json`; change them later via **View → Set up Shellys** or at `http://<proxy-address>:8000/setup`.

**Search for Shellys** (from 9.2.0): on the same page, **Search** asks all 254 addresses in the network of the dashboard Shelly (before the first setup: the network of the proxy), about 10 seconds. The search only runs when you press the button and only in private networks (`10.x`, `172.16–31.x`, `192.168.x`); the network can be changed in the **Network** field, e.g. in the Home Assistant Docker network. Each result shows name, type, IP, power field and current power. If a Shelly runs the zendash_watch script, **Use as dashboard Shelly** takes over IP and script ID. Shellys without power metering and with a password are greyed out.

Notes: always `http://`, not `https://`. Windows firewall on first start: **"Allow access"** (private network).

## Technical details

### Start options

For the Python script and the program (started from a console):

| Option | Effect |
| --- | --- |
| *(none)* | everything as with `-q`, plus one line per request (access log) |
| `-q`, `--quiet` | without access log: start summary with versions, errors accessing the Shelly, schedule (`[zeitplan]`) and from 6.3.0 every action in the dashboard (`[dashboard]`, e.g. `SF800: Manuelles Laden gestartet (800 W)`). The Home Assistant app runs like this |
| `-s`, `--silent` | silent: only start errors (port in use, dashboard file missing, unknown option) and cloud upload errors |
| `--browser` / `--no-browser` | always / never open the browser on start. Default: open on Windows, macOS and Linux desktop |
| `--bericht=PATH` | location of `bericht.html` for `/bericht_zendure` |
| `--no-update-check` | no check for new versions |
| `-h`, `--help` | help |

Port (`PORT`, default 8000) and interface (`BIND_ADDRESS`) are set at the top of the Python script.

**Log file** (from 8.9.0): the proxy also writes its log to `zendure_proxy.log` next to the proxy configuration (Home Assistant: `/data`) and reads it again at startup, so it survives restarts and updates. It keeps the last 1000 to 1200 lines, at most 14 days, about 100 KB. Lines are written every 10 minutes and on exit. If the computer is switched off hard or the console window is closed, at most the last 10 minutes are missing. Single requests and uploads (only without `-q`) are not included. Download: the "Diagnostics" page (`/diagnose`).

### Log analysis report

At `http://<proxy-address>:8000/bericht_zendure` the proxy shows the report of the [log analysis](../stat/auswertung/readme.md) (`bericht.html` from `analyse.py`). It looks:

1. at the location from `--bericht=PATH` or the environment variable `ZENDURE_BERICHT`,
2. otherwise next to `zendure-dashboard-neu.html`, the configuration, the script or program, and in `stat/auswertung`.

Home Assistant app: `/share/zendure/bericht.html`. With a report, the footer shows the link **Report**.
If the [report statistics](#report-statistics) are on and already have a report, the proxy shows that one first.

### Proxy addresses

All addresses are relative to `http://<proxy-address>:8000/`, in Home Assistant to the app's address.

| Address | Content |
| --- | --- |
| `/` | dashboard (`/klassisch` and `/neu` redirect here) |
| `/setup` | set up Shellys: dashboard Shelly, feed-in, search (from 9.2.0) |
| `/setup/suche` | search for Shellys in the /24 network (POST, `{"netz": "192.168.178.0"}` optional, from 9.2.0) |
| `/zeitplan` | [schedule](#schedule), needs `zeitplan.py` |
| `/preise` | [electricity price](#electricity-price), needs `preise.py` (from 8.2.0) |
| `/diagnose` | [diagnostics](#if-it-does-not-work): self-check and diagnostics for support (from 7.0.0) |
| `/diag_api` | self-check and diagnostics as JSON (`?namen=1`: keep device names) |
| `/thingspeak`, `/thingsboard` | set up cloud upload ([ThingSpeak](thingspeak.md), [ThingsBoard](thingsboard.md)), needs `ts_bridge.py` |
| `/bericht_zendure` | [log analysis report](#log-analysis-report) |
| `/statistik` | [report statistics](#report-statistics), needs `statistik.py` (from 8.10.0) |
| `/statistik_status` | state of the report statistics as JSON; POST `/statistik` turns them on and off |
| `/proxy_fehler` | error counter as JSON |
| `status_api`, `config_api`, `kvs_set_api?data={…}` | readings, read and write settings, passed through from the Shelly ([API reference](API.md)) |
| `/schedule` | read (GET) and save (POST) the schedule |
| `/prices`, `/prices/config` | read electricity prices and settings (GET), save settings (POST) |
| `/prices/weiter` | Resume a paused price plan (POST, from 8.8.0) |
| `/prices/probelauf` | decision log of the last 14 days as a file (GET, from 8.7.5) |
| `/einspeisung` | read (GET, `?mess=1` with current power, `?detail=1` with type and field per Shelly) and save (POST) the [feed-in](#feed-in-in-the-energy-flow) |
| `/versions` | versions and version manifest |
| `/hems` | [HEMS status](#hems) per storage as JSON (from 8.11.0) |
| `/report?dev=<id>` | [All values](#all-values): report of one battery as JSON, only devices from `config_api` (from 9.1.0) |
| `/konsole` | [storage console](#storage-console), needs `konsole.py` and `zen_konsole.py` (from 9.4.0) |
| `/konsole_geraete`, `/konsole_api?dev=<id>&cmd=<command>` | batteries and allowed commands, one masked answer as JSON (from 9.4.0) |
| `/standort` | location of the dashboard Shelly for the sun times |

## Good to know

- **No password protection:** anyone in the home network can open the dashboard and change settings, also under `/setup`. **Never** expose the proxy to the internet via port forwarding.
- **Script number:** stays the same when updating via the Configurator. If the script is created anew, it changes – then enter it under `/setup`, no restart needed.
- **New dashboard version:** Python script and Synology with Task Scheduler: replace `zendure-dashboard-neu.html` and reload the page. Program: download again. Synology package: install the new `.spk` via "Manual Install". Home Assistant: update the app.

## If it does not work

**First step: diagnostics** (from 7.0.0) – in the dashboard footer next to "Help", or directly `http://<proxy>:8000/diagnose`.

- **Self-check:** checks versions (from 7.1.0 with zendash 4.7.1 also the Controller's, and whether its script is running), reachability of the Shelly and the KVS, devices offline, watchdog, schedule, disabled discharging with its reason, cells below the warning and below the release threshold, devices and battery packs below 5 °C, access errors and (from 7.7.1) a missing location in the Shelly when the reserve, calibration at sunset or the cold wake-up needs it. Red = error, amber = warning, blue = note.
- **Diagnostics for support:** collects versions, findings, device values, schedule (from 7.7.1 with "location present/missing" and today's sun times, without coordinates; from 7.8.0 with the SoC at sunset for the last 30 days), `config_api`, `status_api`, (from 7.2.0) memory, errors and uptime of the zendash and Controller scripts and the last 300 lines of the proxy log in one text file. From 9.1.1 without the routine requests of dashboard and browser such as `GET /status_api … 200` (so the lines reach back hours instead of minutes; requests with an error stay) and with all settings of the price control (line "Einstellungen" under the electricity price). Addresses, serial numbers, keys, e-mail addresses and user names in paths are replaced, device names optionally too. Read it before passing it on – the page shows the full text. **Full log (14 days)** (from 8.9.0) also downloads all stored log lines, with the same replacements.
- **Ask a question:** opens a new question in the [GitHub discussions](https://github.com/surfer1264/Zendure-Stuff/discussions) with a template. Attach the diagnostics file there.

General causes and troubleshooting of the other parts: **[If something does not work](../doku/fehlersuche_EN.md)**. Specific to the dashboard and proxy:

| Symptom | Solution |
| --- | --- |
| Empty page, "Failed to fetch" | HTML file opened by double-click. Open via `http://localhost:8000/` |
| Setup page instead of dashboard | proxy not set up, or `zendure_proxy_config.json` missing or damaged. Set it up again |
| "Speichern & testen" reports an error | IP or script number wrong – check with the test from [step 2](#setting-up). Use the IP of the **dashboard Shelly** |
| "Error loading configuration" | Shelly unreachable or script number changed – check `/setup` |
| 404 at `http://localhost:8000/` | `zendure-dashboard-neu.html` missing next to the proxy and one level up. The start summary lists the search locations |
| Setup cannot be saved | no write access in the folder (e.g. `C:\Program Files`) |
| No "Schedule" entry in the menu | `zeitplan.py` missing next to the proxy |
| No "Electricity price" entry in the menu | `preise.py` missing next to the proxy |
| No schedule line in the device card | schedule off, no windows, device does not follow the schedule or is not monitored by the watchdog (`watch: true`) |
| Schedule switches at the wrong time | check time or time zone of the proxy computer; `/zeitplan` shows the proxy time |
| Nothing can be operated | page locked – tap the padlock |
| KVS keys, IP addresses missing | **Details** button (`</>`) or key **T**. Raw codes such as `acMode`: [All values](#all-values) |
| "Konnte Port 8000 nicht oeffnen" | proxy already running or port in use |
