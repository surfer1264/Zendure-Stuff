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

    For this, run the proxy permanently: as a [Home Assistant app](#as-an-app-in-home-assistant), on a [Synology](#continuous-operation-on-a-synology), a Raspberry Pi or an [old Android phone](termux_EN.md). For the dashboard alone it's enough to start it when needed – control (controller) and notifications (watchdog) run on the Shellys without the proxy.

## Operation

The dashboard runs at `http://<proxy-address>:8000/`.

### Page layout

| Area | Content |
| --- | --- |
| **Header** | status dot with time and date, next to it sunrise and sunset. **Padlock**, **⚙ View** menu |
| **Overview – Now** | grid import/export and Solarflow power (sum of all batteries), each with a history curve |
| **Overview – Control** | setpoint, discharge lock and fixed discharge for all batteries |
| **Devices / Energy flow** | switch between [device cards](#device-card) and [energy flow](#energy-flow), next to it the **Details** button |
| **Footer** | version, update notice, request errors, **Help**. **More ▾** shows setup (IP/script ID, ThingSpeak, ThingsBoard, log report), history and last update |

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
| **Feed-in** | additional feed-in in the energy flow, see [Feed-in in the energy flow](#feed-in-in-the-energy-flow) |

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

The **Devices | Energy flow** switch changes the view. The round **Details** button (`</>`) next to it shows KVS keys (e.g. `zdmc_setpoint`), IP addresses and raw codes (`acMode`, `socLimit`, `gridReverse`). Both settings apply per browser.

| Area | Content |
| --- | --- |
| **Head** | name, online dot, flame while the heater is on (`heatState` = 1), snowflake while the device is in cold protection because a battery was below 0 °C (`is_error` = 1 and coolest battery pack below 10 °C, from zendash 4.8.0). State at the AC connection: "feeding in", "charging from grid", "off-grid" (only off-grid output ≥ 5 W), "standby" (PV may charge meanwhile). On a fault "unreachable" or "stale" |
| **Power** | power at the AC connection |
| **Charge bar** | state of charge (SOC). Hatched: below the reserve (`minSoc`) and above the charge limit. Below it the working range, e.g. `Range 15–100 %`, and the usable share. On the right "100 %: N days ago", tap shows the date ([Last full charge](readme_EN.md#last-full-charge)) |
| **Values** | PV, battery (+ charging, − discharging) and off-grid. Below them temperature and weakest cell |
| **Notices** | deviations only: full or empty blocked, `socSet`/`minSoc` differing, export blocked, discharge disabled (from 6.8.0 with zendash 4.7.0 with the reason: voltage lock / schedule / by hand / external, e.g. Home Assistant; a weakest cell below the watchdog warning threshold `minVoltWarn` shows in red as "cell below warning threshold", even if discharging is allowed), manual charging active, part of HEMS (from 8.11.0, see [HEMS](#hems)). Otherwise "No notices" |
| **Schedule** | only with an active [schedule](#schedule): state and next change, e.g. "Schedule · blocked until 17:00", below it a bar for today (teal = zero feed-in, orange = fixed discharge, blue = charge, red line = now). Tap opens the schedule |
| **Settings** | tabs **Control · Off-grid · Charge**, only when unlocked. "Off-grid" only for devices with an off-grid output. After loading the page and after unlocking each card shows "Control"; drafts not applied are discarded |
| **Technical details** | raw values, only with **Details**. From zendash_watch 4.9.0 also per battery pack "Battery 1", "Battery 2" …: warmest reading and weakest cell. `outputHomePower` is the output to the home as reported by the device (from 8.0.3). The power shown on the card is calculated from PV, battery and off-grid instead. From 8.2.0 that value is shown below it as "calculated": if the two differ permanently, the value is stuck in the device |

### HEMS

From 8.11.0 the device card shows the notice **"In HEMS – Zendure also regulates"** when a storage is part of HEMS in the Zendure app. HEMS then regulates in addition to the controller. For control by the controller, switch HEMS off for this storage in the Zendure app.

- The proxy asks the local console of the storage (newer firmware): `POST http://<storage-IP>/rpc` with `{"method":"HEMS.GetLcnStatus"}`. What counts is `sysState`: 0 = not in HEMS, any other value = in HEMS.
- It only asks while the dashboard is open, at most every 5 minutes per storage. The answer is about 600 bytes. The Shellys are not involved.
- If a storage does not answer or its firmware has no console yet, there is no notice.
- **Details** always shows the HEMS row (from 8.11.1): the raw value, e.g. `3 · HEMS_MASTER_LCN_METER_CTRL_SURPLUS · ID …`, "not available (firmware without local console)" or `–` as long as there is no data.
- The **diagnosis** for support queries each storage freshly when it is created and writes the result to the "HEMS" section: in HEMS or not, firmware without console, not reachable (from 8.11.1). HEMS does not appear in the self-check.

### Energy flow

Shows PV, device, battery, home, grid and off-grid. Dots run in the direction of flow, faster and thicker with more power. Grid and home always cover all devices (home = grid balance + sum of outputs + [feed-in](#feed-in-in-the-energy-flow)). Off-grid only appears if a device in the selection has an off-grid socket; if it is off, it reads "socket off".

| Control | Effect |
| --- | --- |
| **Device selection** (top left) | Total or a single device. If it does not fit on one line, it can be swiped sideways. Remembered |
| **Background** (round button, top right) | steps through **Off → Picture → Motion**, the icon shows the state. Default: Off. Hidden without a location on the Shelly |
| **Full screen** (button with four corners) | phone and tablet in landscape only: energy flow on the whole display. Exit with the same button, the back gesture or by turning to portrait |

**Background:** sun, moon and sky follow time of day, season and moon phase, calculated from sunrise and sunset. If PV delivers clearly less than on the best days of the last two weeks at the same time, the sky gets hazier. Depending on the month: snow (December–February), blossom (April/May), grain field (late summer), autumn leaves; shifted by half a year in the southern hemisphere. "Motion" makes clouds drift and stars twinkle, with shooting stars in midsummer. In light mode the energy flow switches to dark-mode colours when the sky is dark. With "reduce motion" on the device everything stands still.

**Full screen:** the display stays on if the browser allows it (https only, e.g. Home Assistant). On an iPhone, Safari keeps its bars; as a home screen app it does not.

On narrow screens the energy flow scrolls sideways.

#### Feed-in in the energy flow

For another feed-in in the household (e.g. balcony power plant) measured by a Shelly. Without it, the energy flow shows the home consumption too low by this power. Control is not affected.

Set up under **View → Feed-in**:

| Field | Effect |
| --- | --- |
| **Switch** | on/off, saves immediately |
| **Name** | label of the node, at most 24 characters |
| **IP address Shelly 1 / 2** | up to two Shellys, values are added |
| **Save** | queries each address as a test. On error nothing is saved and the message names the address. On success the confirmation shows the current power |

- Stored on the proxy (`zendure_einspeisung_config.json`), applies to all browsers.
- The proxy queries the Shellys only while someone views the energy flow. Supported: Plug/1PM/2PM (`Switch`, channel 0), PM Mini (`PM1`), EM (`EM1`, channel 0), Pro 3EM (`EM`, total), Gen1 (`/status`, 3EM as total). No password protection on the Shelly.
- The absolute value of the power counts; below 5 W counts as 0.
- The node only appears for **Total**. If one Shelly is offline it shows "1 of 2 offline"; if all are offline the node turns grey and is left out of the home calculation.

### Schedule

The proxy enables and blocks discharging by time of day and charges from the grid at set times. You plan **discharge windows** and **charge windows**. What applies outside the windows is chosen below the window list (**Outside the windows**, from 6.6.0): **Blocked** (default, as before) or **Zero feed-in**. A plan applies to all devices. Windows must not overlap, but may directly follow each other. If charging and discharging directly follow each other (including zero feed-in outside the windows), the first minute stays blocked: at the planned time the old window is closed, a minute later the new one starts. This way the proxy never writes ending and starting to the KVS at the same time, and the device changes direction via standby.

Mode per window:

- **Zero feed-in** – the controller follows the meter.
- **Fixed discharge** – fixed power (`zdmc_dischargeFixed`), from `dischargeStartupPower` up to the sum of `maxOutput` of all devices.
- **Charge** – from the grid, optionally with a **power** per device (from 6.5.0, 50 W up to max) and **to %** (1–99). Power empty = full power (`maxInputPower` per device); a device with a lower `maxInputPower` charges at its maximum. "To %" empty = until the window ends or the battery is full. Power and "to %" sit side by side, the explanation below.
- **Blocked** (from 6.6.0) – no discharging. Useful with "Outside the windows: zero feed-in" to set blocked times.

**Sun times** (from 8.0.0): At the top of the **Windows** block you choose **Fixed times** or **Sun times**. With sun times there is exactly **one** window that starts or ends at sunrise or sunset, optionally with an **offset** of up to ±60 min (e.g. "Sunset +30 min – Sunrise"). The window moves with the sun through the year; outside it, the **Outside the windows** setting applies. As there is only this one window, nothing can overlap.

- **Next day or same day:** The window only ends the next day if it runs from sunset (or from 12:00) until sunrise (or until 12:00), e.g. "Sunset – Sunrise" or "Sunset – 06:00". Everything else ends the same day, e.g. "Sunset – 22:00" or "Sunrise – 08:00" (from 8.0.0).
- **Days without a window** (from 8.0.0): If, for a same-day window, the start is not before the end – say because the sun sets after 22:00 in midsummer – there is no window that day. The window list then shows "no window today" and, for the saved window, on how many days a year and in which periods this happens, e.g. "skipped on 37 days a year: 07.06.–13.07.".
- **Switching** between fixed times and sun times deletes the existing windows after confirmation.
- **Location:** Sun times come from the Shelly's location (as for the daily reserve check). Without a location, sun times can neither be chosen nor saved. If the location can't be read for a while, the last known one is used. If it is missing entirely (e.g. after a proxy restart without a location in the Shelly), 06:00 applies for sunrise and 18:00 for sunset, each with the offset; this is noted once a day in the proxy log and on `/zeitplan`.
- The window list shows today's times, e.g. "today 16:43–08:15"; the proxy log names them once a day (`[zeitplan] Sonnenfenster heute …`).

Open via **View → Schedule**, key **Z** or `http://<proxy-address>:8000/zeitplan`. Back to the dashboard with **←** or **Z** again.

**Requirement:** watchdog on in the zendash script (`watchdog.enabled: true`). Only monitored devices (`watch: true`) are switched.

| Area | Content |
| --- | --- |
| **Schedule active** | schedule on/off, the windows are kept |
| **Timeline** | **one** for all devices (from 8.1.0): at the top what the schedule currently sets, then the days **Mon to Sun** (today underlined) and the bar (teal = zero feed-in, orange = fixed discharge, blue = charge, grey = blocked, red line = now). Tapping a day shows its plan. The same times are listed as text below. The timeline shows changes even before saving. It stays in place while scrolling as long as the "Windows" block is open (from 8.2.0, always in 8.1.0) |
| **Devices** | per device state and the **follows plan** switch. Devices that do not follow are never switched by the proxy (e.g. to supply an off-grid socket) |
| **Collapsible blocks** | from 8.1.0: windows, minSoc reserve, auto-calibration, cold wake-up and "How the schedule works". Collapsed they show a short status, at most one is open. The explanations are at the bottom of each block under **Help** |
| **What do the windows follow?** | in the "Windows" block, from 8.0.0: **Fixed times** (several windows) or **Sun times** (one window, see above) |
| **Windows** | list of windows. Tap opens: from/to, mode (power for "fixed discharge", power and target "to %" for "charge"), weekdays, shortcuts "daily · Mon–Fri · Sat, Sun". Windows past midnight count for the start day |
| **Outside the windows** | from 6.6.0: **Blocked** (default) or **Zero feed-in**. With zero feed-in the timeline shows the gaps in teal |
| **Save schedule** | appears after a change, applies immediately |

**Switching rules:**

- Switching happens **only at the planned times**. Manual changes apply until the next change; the card shows "manual change · until …". Setting the switch back to the planned state hands the device back to the schedule.
- **Blocking** always works. **Enabling** only if the weakest cell is above `minVoltReset` (default 3.1 V); otherwise retry every 2 min ("waiting for cell voltage").
- **Manual charging** pauses the schedule for this device.
- **Full battery** (`socLimit` 1) while blocked: the device is enabled so that solar power gets through.
- **Device offline:** blocking still works, enabling only after it returns. Display "Schedule · device offline".

**Charge windows:**

- **Start** at the beginning of the window like **Start manual charging**: discharging and grid charging off, charging power the window's power or `maxInputPower` ("Max"). The device card shows "manual charging active" and e.g. "Schedule · charging until 06:00" or "Schedule · charging at 400 W to 80 %, at most until 06:00".
- **Changing the power during a running window:** after saving, the proxy writes only the new `zdmc_devN_inputLimit` per device; charging continues.
- **No start** if the device has already reached the target, is full (`socLimit` 1) or is already charging manually. If it is offline, charging starts as soon as it is reachable again within the window.
- **End** at the target, with a full battery (`socLimit` 1, regardless of `socSet`) or when the window ends. Then the state from before charging applies again, or what is set for outside the windows. A full battery or charging ended in the dashboard is recognised at once. Without such a signal, from 6.6.1 the schedule only accepts "no longer charging" after three checks in a row (about 2 minutes). A short network fault no longer takes the charge away from it; the proxy log reports it (`[zeitplan] … pruefe erneut`, with zendash 4.6.2 or later `zendash kann die KVS nicht lesen`).
- **Cancel:** **Stop manual charging** in the device card. The schedule does not restart it in the same window.
- **Proxy restart** within the window: a running charge is ended as planned, a new one only starts in the next charge window.

**Good to know:**

- The schedule runs in the proxy on its clock. If it differs from the phone's clock by more than 3 min, a note appears. If the proxy is off, the last state stays.
- Only `zdmc_devN_dischargeAllowed` and `zdmc_dischargeFixed` are written, in a charge window also `zdmc_devN_reverse` and `zdmc_devN_inputLimit`, with the minSoc reserve `zdmc_devN_minSoc`. Between planned times the proxy checks every 2 min, during a charge window every minute, using values that are fetched anyway.
- The fixed power applies to all devices allowed to discharge, including those that do not follow the schedule. If a device charges from surplus, the fixed power is shared by the others.
- Storage: `zendure_schedule_config.json` next to the proxy configuration (Home Assistant: `/data`), plus `zendure_minsoc_state.json` (last month applied by the minSoc reserve) and `zendure_calib_state.json` (running auto calibration) and `zendure_coldkick_state.json` (cold wake-up).

**minSoc reserve** (from 6.4.0):

- Separate section on `/zeitplan`: a switch and one reserve value (`minSoc`) per month, e.g. higher in winter than in summer. One value applies to all devices. The current month is highlighted. From 8.1.0 twelve bars above the fields show the course over the year; tapping one leads to that month's field. The bars go up to 50 %, or up to 100 % once a value is above 50 %.
- It is set at the change of month, when switched on, after saving changed values and after a proxy start if a change of month was missed.
- **Daily check at sunset:** the proxy compares the reserve of all devices with the month's value and writes only if it differs. A reserve you change by hand in the dashboard therefore applies until the next sunset. The time is calculated from the Shelly's location (like the display in the dashboard); if no location is set there, the proxy checks at 18:00. The page shows the time.
- One device after the other, a minute apart, and never in a minute in which the schedule writes. If a charge window starts at 00:00 on the first of the month, the reserve follows a minute later.
- Allowed are 10 % up to `maxSoc` − 5 (the device with the lowest `maxSoc` decides). If a device does not accept the value, it is skipped until the next change; the page shows a note.
- Every step is in the proxy log as `[zeitplan] minSoc-Reserve …`.

**Auto calibration** (from 6.7.0):

- Own section on `/zeitplan`: switch, **start from** (time, from 7.7.0 optionally **at sunset**), with several devices due **at the same time** or **one after another**, and per device a switch and the interval **5 to 29 days**.
- A device is **due** when it hasn't really been at 100 % for that interval (`lastFull` from zendash; a full charge from solar counts too). Without a recorded full charge the proxy counts from switching on. The page shows "last full" and "due" per device.
- On the due day, from the start time, the proxy charges the device from the grid at full power (`maxInputPower`) until zendash stops at 100 %. If the proxy isn't running at the start time, it starts later the same day.
- **At sunset** (tick box below "start from", from 7.7.0): starts from sunset at the Shelly's location, like the daily check of the reserve (minSoc). If the Shelly has no location, the set time is used instead; `/zeitplan` shows which time applies today. Advantage: after a sunny day the battery is usually fullest in the evening and needs the least grid power. Drawback: while calibrating, the device does not discharge in the evening.
- **Precedence:** while calibration runs, the device doesn't exist for the schedule, charge windows and discharge plan – like an excluded device. If a charge window is charging, calibration takes over without a break and charges at full power to 100 %. Afterwards whatever the schedule says for that time applies right away. Calibration also runs with the schedule switched off.
- **Dashboard:** the device card clearly shows "Calibration running – charging to 100 % (since …)", `/zeitplan` shows "Calibration running – schedules paused".
- **Cancel:** stop "Manual charging" in the dashboard. Next try the following day from the start time. After 12 hours without 100 % the proxy cancels by itself.
- **Not started** with a charge limit on the device (`socSet`) below 100 %, without watchdog or `watch: true`, and with a full battery. If manual charging is running, calibration waits until it ends.
- The state is kept in `zendure_calib_state.json`. After a proxy restart a running calibration continues (or restarts if the device stopped charging in between).
- Every step is in the proxy log, e.g. `[zeitplan] SF800: Kalibrierung faellig (zuletzt voll vor 14 Tagen) - aus dem Plan genommen, Laden mit 800 W` and `… Kalibrierung fertig (Akku voll nach 5 h 12 min) - zurueck im Plan`.
- **SoC recording** (from 7.8.0): once a day at sunset + 10 min the proxy stores the SoC of every device and the days since the last full charge, always for the last 30 days – for all devices, even without calibration switched on. Without a location in the Shelly, 18:10 is used. The values are kept in `zendure_calib_state.json` and appear in the diagnostics. They control nothing; they are for a later evaluation of when a calibration needs little grid power.

**Cold wake-up** (from 7.4.0, needs zendash 4.8.0):

- **What for:** some devices, observed on the SolarFlow 2400 Pro, accept no solar power in cold protection and therefore don't heat either. A short charge from the grid wakes heater and solar. Devices that start heating by themselves with the first sun don't need it.
- Own section on `/zeitplan`, **off by default**: switch, charging power (default 50 W), maximum duration (default 4 h), kickstart after sunrise (0 to 60 min, default 60, from 7.5.0) and a switch per device. Also runs with the schedule switched off.
- **Start:** when the device is in cold protection (`is_error` = 1 and coolest battery pack below 10 °C, same as the snowflake), at the earliest the set time after sunrise and only until sunset. Without a location in the Shelly the time counts from 08:00 (so from 09:00 with the default), ending at 18:00.
- **End:** when error and heater have been off for 2 min without a break, at the latest after the maximum duration. If cold protection is still active then, a second wake-up follows after 30 min. There are never more than two per device and day.
- **Precedence:** while it runs, no schedule switches the device and it feeds nothing into the house, not even solar power. Afterwards the schedule applies again right away.
- **Grid power:** if there isn't enough sun, power up to the set value comes from the grid or from another battery.
- **Not started** with a full battery, while charging or calibration is running, and without watchdog or `watch: true`.
- **Cancel:** stop "Manual charging" in the dashboard. No further wake-up starts that day.
- Every step is in the proxy log, e.g. `[zeitplan] Kaelte-Weckruf SF2400: gestartet (1/2 heute), Laden mit 50 W, kuehlstes Pack 0 Grad - aus dem Plan genommen`.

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
| **Weakest cell** | meaningful only under load. For monitored batteries with lock threshold ("lock < 2.90 V"): yellow below `minVoltReset`, red below `minVoltWarn`. Otherwise yellow below 3.0 V, red below 2.8 V |
| **Status** | plain text, e.g. "full, charging blocked", "empty, discharge blocked", "export blocked". With **Details** also the raw code (`socLimit 1`, `gridReverse 2`) |
| **Deviations** | device differs from the configuration, e.g. "Charge limit 90 % · differs, configuration 100 %", "Reserve on device 15 % · differs, KVS 20 %". Reserve and off-grid only after about 1 min. Cause is usually the app or Home Assistant |
| **Summary** | "Discharge: allowed · Grid charging: blocked" |
| **Footer** | versions (yellow if the script does not match), last update, **Help**, links to [ThingSpeak](thingspeak.md) and [ThingsBoard](thingsboard.md). `config_api` and `status_api` only with **Details** |

**Explanations:** terms with a dotted underline show a short explanation when tapped or hovered.

**Refresh:** readings every 4 s, settings changed elsewhere (e.g. Home Assistant) after about 30 s at most. In a background tab the requests pause.

**Connection problems:** a single dropout stays invisible. After two failed requests in a row the reason (e.g. "HTTP 502 for status_api (timeout)") and "Connection problem" appear; the cards fade ("stale"), animations stop. The proxy counts errors per day (timeout after 5 s, 10 s for `config_api`; "unreachable"; errors from the Shelly). If there were errors today, the footer shows **"Request errors today: …"**. Raw data: `/proxy_fehler`.

Request rate, interface and value ranges: [API description](API.md).

### Electricity price

From 8.2.0 the proxy shows the exchange electricity price (day-ahead, quarter hours) for today and tomorrow at `/preise`. From them it works out when charging, discharging or waiting pays off. By default this is only a preview; switching starts with "Switch" (from 8.8.0).

**Only for pure AC chargers:** the calculation ("Control by price") assumes the battery is charged only from the grid, i.e. at the exchange price. It does not fit storage that takes surplus from a rooftop system or charges from its own panels. Their energy in the battery costs practically nothing, and the calculation would need a solar forecast for them. That is not built in yet.

**Is it worth it?** The [price simulation 2026](https://surfer1264.github.io/Zendure-Stuff/zendash_watch_API_ZenSDK/preis_simulation/preis_simulation.html) (page in German) uses the real exchange prices from 1 January to 20 December 2026 to show what price control would have brought. Battery, surcharge, consumption and fixed price can be set, and each day can be viewed separately. Consumption and battery are assumed, so the result shows the order of magnitude.

- **Off by default.** While it is off, the proxy queries nothing on the internet. Switch it on at `/preise` under "Settings".
- **Source:** Energy-Charts (Fraunhofer ISE), no sign-up. The prices come from Bundesnetzagentur | SMARD.de under CC BY 4.0; the notice is at the bottom of the page. If Energy-Charts is down, the proxy gets the prices for DE-LU and AT directly from SMARD (from 8.3.1), nothing needs to be set. The bottom line then shows "via smard.de".
- **Bidding zone:** DE-LU, AT, CH, NL, BE, FR, CZ, PL, DK1, DK2, HU, SI, IT-NORTH, NO2 or SE4. Energy-Charts returns every zone in euro.
- **Fetching:** once for today and tomorrow. Prices for tomorrow come after the auction; the proxy asks from 13:30 every 15 min, from 20:00 every hour (from 8.3.0), until the prices are there. On errors it retries after 15 min, on "too many requests" after the server's waiting time. Stored in `zendure_prices.json` (yesterday, today, tomorrow), the settings in `zendure_preise_config.json`.
- **Final price:** (exchange price + surcharge) × (1 + VAT). The surcharge is everything the tariff adds to the exchange price (grid fees, levies, electricity tax, margin), net in ct/kWh. Without a surcharge the page shows only the exchange price. With a surcharge the final price is preselected, and the browser remembers the last choice “Exchange | Final” (from 8.7.4).
- **Display:** price now, a bar per quarter hour for today and tomorrow (cheap, medium, expensive, negative), min, max, average and number of negative quarter hours. Tapping a bar shows time and prices. Horizontal lines are drawn every 10 ct (from 8.3.0), every 5 or 2 ct for a small range, every 50 ct for a range above 100 ct.
- **Help for each setting:** next to each setting there is a "?". Hover over it, tap it or reach it with the keyboard to see what the setting does.
- **Decisions:** switch "Control by price" with charging from the grid (charge to, charging power, charge at or below) and saving the battery for expensive hours (discharge at or above, average discharge power). For charging from the grid, negative quarter hours are simply very cheap quarter hours; there is no discharging then. The proxy stores the values. The proxy calculates the preview from them (from 8.5.0, before that the page; `POST /prices/plan` calculates with values not saved yet): a colour strip under each day (charge, discharge, wait), the times and whether charging pays off. The evening price is given; it sets the highest sensible charge price: discharge price × efficiency − wear. If the cheapest period costs less, charging pays off (explained this way from 8.5.0). The preview assumes the battery is half full at midnight.
- **Values from the devices** (from 8.3.0): charging power (`maxInputPower`), reserve (`minSoc`) and charge limit (`maxSoc`) come from `config_api`. "Charging power" empty = sum of the devices, a value limits it. The devices do not report the capacity, it is entered under "Settings → Battery", as the total capacity of all batteries from 0 to 100 % (the calculation subtracts the reserve of each device itself); from 8.7.3 efficiency and wear are there too (they apply to charging and discharging). The proxy reads along with what is fetched anyway and only asks itself while the page is open, at most every 5 min.
- **When does it charge?** (fold-out help, from 8.3.0) The page looks for the cheapest continuous period and checks whether charging pays off with efficiency and wear. If the full amount does not pay off, it charges the part with the largest gain (from 8.7.1). Recommended efficiency: 81 % (90 % charging × 90 % discharging), empty field = 81 % (from 8.7.0). This applies as long as "Charge at or below" (`lade_max_ct`) is empty.
- **Fixed price limits** (from 8.5.0): "Charge at or below" (`lade_max_ct`) and "Discharge at or above" (`entlade_min_ct`) each work on their own. Empty = the calculation decides. With a value = fixed limit for every single quarter hour: charging in every quarter hour that costs at most this much, until "Charge to" or the charge limit (maxSoc) is reached. Discharging in every quarter hour that costs at least this much, until the reserve (minSoc) is reached. In between the battery waits. The "pays off" calculation is then shown for information only. If the two limits do not fit together, the page names the highest sensible charge price (discharge limit × efficiency − wear), otherwise it costs extra. Up to 8.4 the fields only added restrictions to the calculation.
- **Explain the decision** (button below the bars, from 8.4.0): explains step by step for today and tomorrow why the battery charges, discharges or waits, with the settings and numbers behind it. **Copy** puts the text on the clipboard, for example for a GitHub issue. It contains no addresses and no device names.
- **Trial run** (from 8.6.0): with "Control by price" on, the proxy checks every 30 s what it would do in the current quarter hour: charge, discharge or wait (from 8.7.3 price mode only knows these three; without a price rule, discharge means zero feed-in as usual). The page shows this with its reason under "Trial run". Each change is written with its reason to the proxy log (`[preise] Probelauf …`) and to `zendure_preise_probelauf.json` (14 days); the changes of the last 24 h also appear on the page, in "Explain the decision" and in the diagnosis. The link "Download decision log" saves all 14 days as a file (from 8.7.5). **Priority** (from 8.7.3): price or schedule, never both. With "Control by price" and "Switch" all schedule windows are paused (in the trial run the schedule keeps switching), only calibration and cold wake-up come first. With "Switch" the page no longer mentions the schedule (from 8.10.1); there is only the price then. In the dry run without "Switch" it says “The price would have decided differently” when a window does something else, because the window is in control (from 8.8.0). Without surcharge or without a price for now, wait applies, because no economic decision is possible. Without device data (reserve, charge limit) it does not decide and fetches the data from the Shelly itself (from 8.6.1). **Actual charge level** (from 8.7.0): the trial run and today's preview calculate from the current quarter hour with the charge level of the devices (`status_api`, read only). Once tomorrow's prices are there, they calculate across midnight up to tomorrow 24:00. Without a current charge level the trial run waits and the preview calculates the whole day as before. **Before charging** (from 8.7.2) it only discharges if the price is above charge price ÷ efficiency + wear, otherwise the energy would have to be recharged at a higher cost afterwards. A decision applies to the whole quarter hour unless settings, prices or device data change, the battery is empty or the charge target is reached. A change is only logged when the action changes (from 8.7.3). Today's charging may run past midnight once tomorrow's prices are there; if charging tomorrow starts at 00:00, it moves forward into cheaper quarter hours before midnight. The calculation does not know solar power. The trial run switches nothing. If the charge level does not arrive in the middle of a quarter hour, the last decision applies until the next one (from 8.8.0).
- **Switch** (from 8.8.0, no function before): **test mode, experimental.** So far only checked with simulated devices, please keep an eye on your storage units at first. The switch is below "Control by price" and off by default. When it is on, the proxy carries out the decisions. An "on" saved up to 8.7.5 is switched off during the update, please switch it on again.
  - **Requirement:** watchdog in the zendash script on (`watchdog.enabled: true`). All devices with `watch: true` are switched. The schedule's "follows" list does not apply here.
  - **Charge** (`charge`): from the grid up to "Charge to". The charging power is shared in proportion to the maximum powers, e.g. 3000 W on 800 W and 2400 W: 750 W and 2250 W. Empty = each device with its maximum.
  - **Discharge** (`zero`): zero feed-in. **Wait** (`locked`): discharging blocked, the power comes from the grid. A full battery waits too.
  - The devices are switched one after the other. There is one minute of standby between charging and discharging.
  - **Schedule:** all windows rest, the price also applies outside the windows. Calibration and cold wake-up take priority on their device, the others keep following the price. The minSoc reserve keeps running.
  - **A change by hand pauses the price plan for all devices.** This includes blocking or allowing discharging, starting or stopping manual charging and the fixed power, in the dashboard or in Home Assistant. The changed device stays as it is. On the others charging stops and discharging is allowed. If charging was stopped, that device is released too. The proxy notices changes from the dashboard within a minute, from elsewhere after three to four minutes. A full battery, voltage lock, a changed reserve or an offline device do not count.
  - **Resume:** the pause ends by itself as soon as the price plan changes to another action, or earlier with the button "Resume price plan" at `/preise`. Waiting only because data is missing does not end it. When resuming, the price takes over all devices again, including running manual charging. Until then the notice is shown at `/preise`, `/zeitplan` and on every device card. The pause survives a proxy restart.
  - **Device card:** "Price · charging", "· zero feed-in" or "· waiting, discharging blocked", with "until approx." for the expected next change. The price plan recalculates every quarter hour, so the time can shift.
  - **Switching off:** charging stops, discharging is allowed (with a voltage lock only after recovery), then the schedule applies again.
  - **Proxy restart:** the current decision applies again at once. If the proxy is down for longer, the last state stays: charging ends when the battery is full, discharging at the reserve, a block stays until the next start.
  - State in `zendure_preis_schalten.json` next to the proxy configuration.
- The "View" menu shows the entry **Electricity price** when the proxy has `preise.py`.

### Report statistics

From 8.10.0 the proxy builds the [log analysis report](../stat/auswertung/readme.md) itself. The log grabber, `analyse.cmd` and a computer running at night are no longer needed for it. This applies to every way of running the proxy: Python, program on Windows or macOS, and app in Home Assistant.

- **Off by default.** Turn it on in the "View" menu under **Report statistics** (page `/statistik`). While it is off, the proxy does not connect to the controller and creates no files.
- **Recording:** the proxy records the log of the controller Shelly, one file per day. It knows the controller's address from zendash (4.7.1 or newer). Serial numbers and keys are replaced before writing.
- **Requirement:** "WebSocket debug" must be on at the controller Shelly (Shelly web page → Settings → Debug). If it is off, the page says so and turns it on at the push of a button. A controller Shelly with a password is not supported yet.
- **Analysis every night at 00:20**, plus the **Analyse now** button. The report appears as before under **"Analysis: log report"** in the footer, key **B**.
- **Storage:** folder `statistik` next to the proxy configuration (Home Assistant: `/data/statistik`). Logs are kept for 60 days. Writing happens every 10 minutes, already compressed, a little over 300 KB per day (easy on SD cards).
- The analysis settings (period, devices, thresholds) are those of the template `analyse_config.json`. To change them, put `analyse_config_local.json` into the `statistik` folder.

## Installation

There is **one** proxy (`zendure_proxy.py`). Only the way of starting it differs:

| Option | Suitable for | Start | Browser opens |
| --- | --- | --- | --- |
| **Ready-made program** | Windows or Mac with Apple Silicon, no Python | double-click | yes |
| **Python script** | PC, laptop, Raspberry Pi | `python3 zendure_proxy.py` | yes (with a screen) |
| **Synology** | continuous operation on the NAS | as a package (from 8.10.2) or Task Scheduler | no |
| **Home Assistant** | Home Assistant OS | as an app | no |

Setup is the same everywhere: start the proxy, open it in the browser, enter IP and script number of the dashboard Shelly. For continuous operation use a device that is always on (NAS, Home Assistant, Raspberry Pi, mini PC).

### Requirements

- Script [zenDash API + Watchdog](readme_EN.md) on the dashboard Shelly with **`api.enabled: true`**.
- To **change settings**: `kvsEnabled: true` and `kvsForceReseed: false` in the Controller. Without KVS the dashboard only displays.
- For Python script and Synology: **Python 3.7 or newer** ([python.org](https://www.python.org/downloads/)), no extra packages.
- Except for the ready-made program, the files from [this folder](.):
  - [`zendure_proxy.py`](zendure_proxy.py) – proxy
  - [`zendure-dashboard-neu.html`](zendure-dashboard-neu.html) – dashboard page, in the same folder or one level up
  - [`zeitplan.py`](zeitplan.py) – [schedule](#schedule), optional
  - [`preise.py`](preise.py) – [electricity price](#electricity-price), optional
  - [`ts_bridge.py`](ts_bridge.py) – cloud upload, optional

> **Versions:** dashboard/proxy and script have their own version numbers; the footer shows both (e.g. "v6.0.2 · Script v4.6.0"). Yellow = script too old. A newer version on GitHub shows "⬆ Update … available" (turn off with `--no-update-check`).

### Start as a Python process

1. **Look up the script number:** dashboard Shelly web interface → **Scripts**, e.g. `id: 1`. Uploaded with the Configurator, the script is named `zd`.
2. **Test:** open `http://<IP-of-dashboard-Shelly>/script/<script-number>/status_api` in the browser. A line of data must appear.
3. **Start:** open a terminal in the folder with the files:

    ```bash
    python3 zendure_proxy.py
    ```

    On Windows often `python` or `py`. Keep the window open, stop with `Ctrl+C`. The start summary (German) shows the HTML file found, the configuration location and under **Im Netz** ("on the network") the address for other devices, e.g. `http://<proxy-IP>:8000/`.

4. **Set up:** on the first visit the setup page appears. Enter **Shelly IP** (of the **dashboard Shelly**, not the Controller) and **Script ID**, then **"Speichern & testen"** (save & test). On error nothing is saved. The settings are stored in `zendure_proxy_config.json`; change them at `http://<proxy-address>:8000/setup`.

Notes: always `http://`, not `https://`. Windows firewall on first start: **"Allow access"** (private network).

### As a program on Windows or macOS

Ready-made program with the dashboard page built in:

- [Windows](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe)
- [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) – Apple Silicon only (M1 or newer)

1. Put it into **its own folder with write access**, e.g. `C:\Users\<name>\zendure\` – not under `C:\Program Files`.
2. Start with a **double-click**. Keep the console window open; the browser opens the setup page.
3. Windows SmartScreen: **"More info" → "Run anyway"**. macOS: as for the helper, see the [macOS guide](../Multiconfigurator/local_helper/mcos_helper.md) (file name `Dashboard_smdc-macos`).
4. Windows firewall: **"Allow access"** (private network).
5. Set up as in [Start as a Python process](#start-as-a-python-process), step 4.

Stop: close the console window or `Ctrl+C`. Checksums (`.sha256`) on the [releases page](https://github.com/surfer1264/Zendure-Stuff/releases/latest), see [Verifying the download](../Multiconfigurator/readme_EN.md#verifying-the-download).

### Continuous operation on a Synology

From 8.10.2 the proxy is available as a **package for DSM 7**: install it in the Package Center, it starts at boot, start and stop with a button, with schedule, electricity price and report statistics.

👉 **[Guide for the Synology package](Synology_zendure_proxy/INSTALLATION_EN.md)**

Without the package (e.g. DSM 6) via the Task Scheduler:

1. **Check Python:** `which python3 && python3 --version` (3.7 or newer). If missing, install **Python 3** in the Package Center (path `/var/packages/Python3*/target/bin/python3`).
2. **Place the files:** `zendure_proxy.py`, `zeitplan.py` and `zendure-dashboard-neu.html` in their own folder, e.g. `/volume1/homes/<user>/zendure` – not in the `web` folder.
3. **Create a task:** Control Panel → Task Scheduler → Create → **Triggered Task** → User-defined script. Event **Boot-up**, user **root**:

    ```bash
    /bin/python3 /volume1/homes/<user>/zendure/zendure_proxy.py -q
    ```

4. **Start:** select the task → **Run**. It stays listed as "running".
5. **Firewall:** if active, add a rule for TCP **8000**.
6. **Set up:** open `http://<IP-of-Synology>:8000/`, continue as in [step 4](#start-as-a-python-process).

The configuration file belongs to `root`. After a crash the Task Scheduler does not restart the proxy; for that use a container in Container Manager instead (`python:3-slim`, folder as volume, port 8000, restart policy "always").

### As an app in Home Assistant

On Home Assistant OS the proxy runs as an app, starts with Home Assistant and restarts after a crash.

👉 **[Guide for the Home Assistant app](HA_zendure_proxy/INSTALLATION.md)**

[![Add repository to my Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

In short: add the repository `https://github.com/surfer1264/ha-zendure-apps` in the App Store, install and start "Zendure Dashboard Proxy", open `http://<IP-of-Home-Assistant>:8000/` and set it up. Home Assistant offers updates itself.

> **Note:** always install updates via **Update**. After uninstalling and reinstalling, the setup has to be repeated.

### Continuous operation on an Android phone

A retired phone without a SIM card can run the proxy around the clock with **Termux**, with access from outside through the Fritz!Box VPN.

👉 **[Guide: proxy on an old Android phone (Termux)](termux_EN.md)** – by [@romualdcz](https://github.com/romualdcz), from [GitHub discussion #170](https://github.com/surfer1264/Zendure-Stuff/discussions/170)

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

Home Assistant app: `/share/zendure/bericht.html`. With a report, the footer shows the link **"Analysis: log report"**.
If the [report statistics](#report-statistics) are on and already have a report, the proxy shows that one first.

## Proxy addresses

All addresses are relative to `http://<proxy-address>:8000/`, in Home Assistant to the app's address.

| Address | Content |
| --- | --- |
| `/` | dashboard (`/klassisch` and `/neu` redirect here) |
| `/setup` | setup: IP and script number |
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
| `/einspeisung` | read (GET, `?mess=1` with current power) and save (POST) the [feed-in](#feed-in-in-the-energy-flow) |
| `/versions` | versions and version manifest |
| `/hems` | [HEMS status](#hems) per storage as JSON (from 8.11.0) |
| `/standort` | location of the dashboard Shelly for the sun times |

## Good to know

- **No password protection:** anyone in the home network can open the dashboard and change settings, also under `/setup`. **Never** expose the proxy to the internet via port forwarding.
- **Script number:** stays the same when updating via the Configurator. If the script is created anew, it changes – then enter it under `/setup`, no restart needed.
- **New dashboard version:** Python script and Synology with Task Scheduler: replace `zendure-dashboard-neu.html` and reload the page. Program: download again. Synology package: install the new `.spk` via "Manual Install". Home Assistant: update the app.

## If it does not work

**First step: diagnostics** (from 7.0.0) – in the dashboard footer next to "Help", or directly `http://<proxy>:8000/diagnose`.

- **Self-check:** checks versions (from 7.1.0 with zendash 4.7.1 also the Controller's, and whether its script is running), reachability of the Shelly and the KVS, devices offline, watchdog, schedule, disabled discharging with its reason, cells below the warning and below the release threshold, devices and battery packs below 5 °C, access errors and (from 7.7.1) a missing location in the Shelly when the reserve, calibration at sunset or the cold wake-up needs it. Red = error, amber = warning, blue = note.
- **Diagnostics for support:** collects versions, findings, device values, schedule (from 7.7.1 with "location present/missing" and today's sun times, without coordinates; from 7.8.0 with the SoC at sunset for the last 30 days), `config_api`, `status_api`, (from 7.2.0) memory, errors and uptime of the zendash and Controller scripts and the last 300 lines of the proxy log in one text file. Addresses, serial numbers, keys, e-mail addresses and user names in paths are replaced, device names optionally too. Read it before passing it on – the page shows the full text. **Full log (14 days)** (from 8.9.0) also downloads all stored log lines, with the same replacements.
- **Ask a question:** opens a new question in the [GitHub discussions](https://github.com/surfer1264/Zendure-Stuff/discussions) with a template. Attach the diagnostics file there.

| Symptom | Solution |
| --- | --- |
| Empty page, "Failed to fetch" | HTML file opened by double-click. Open via `http://localhost:8000/` |
| Setup page instead of dashboard | proxy not set up, or `zendure_proxy_config.json` missing or damaged. Set it up again |
| "Speichern & testen" reports an error | IP or script number wrong – check with the test from [step 2](#start-as-a-python-process). Use the IP of the **dashboard Shelly** |
| "Error loading configuration" | Shelly unreachable or script number changed – check `/setup` |
| Version note in the footer is yellow | script too old – update the script |
| 404 at `http://localhost:8000/` | `zendure-dashboard-neu.html` missing next to the proxy and one level up. The start summary lists the search locations |
| Setup cannot be saved | no write access in the folder (e.g. `C:\Program Files`) |
| Settings have no effect | set `kvsEnabled: true` in the Controller |
| Settings gone after Controller restart | set `kvsForceReseed: false` in the Controller |
| No "Schedule" entry in the menu | `zeitplan.py` missing next to the proxy |
| No "Electricity price" entry in the menu | `preise.py` missing next to the proxy |
| No schedule line in the device card | schedule off, no windows, device does not follow the schedule or is not monitored by the watchdog (`watch: true`) |
| Schedule switches at the wrong time | check time or time zone of the proxy computer; `/zeitplan` shows the proxy time |
| Not reachable from the phone | `http://` instead of `https://`, IP from the "Im Netz" line, firewall permission |
| Nothing can be operated | page locked – tap the padlock |
| KVS keys, IP addresses, raw codes missing | **Details** button (`</>`) or key **T** |
| "Konnte Port 8000 nicht oeffnen" | proxy already running or port in use |
