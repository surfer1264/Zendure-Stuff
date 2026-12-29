<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](dashboard_zeitplan.md) · :gb: **English** · [:fr: Français](dashboard_zeitplan_FR.md)

# Schedule

[← back to the dashboard](dashboard_EN.md)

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
- **Full battery** (`socLimit` 1) while blocked: it is only enabled when **all** devices are full (from 9.2.2). Then the controller forbids feed-in (`gridReverse` 2), and without enabling, solar power would not reach the house. If only one device is full, it stays blocked: the firmware passes its solar power through, and the export charges the other devices. Each device is blocked again on its own as soon as it is no longer reported full and its battery gives more than 30 W.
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
