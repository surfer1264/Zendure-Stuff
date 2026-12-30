<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](historie.md) · :gb: **English** · [:fr: Français](historie_FR.md)

# History

[← back to the start page](../readme_EN.md) · [Downloads](downloads_EN.md)

From a script for one battery to the complete suite, in the order of development. The dates come from the GitHub history, as of 30.12.2026.

## At a glance

| Step | Start | What was new |
|---|---|---|
| 1. Watchdog | 01.05.2026 | monitor batteries and send messages |
| 2. Controller, one battery | 10.07.2026 | zero feed-in on the Shelly, without the cloud |
| 3. Controller, several batteries (AC chargers) | 19.07.2026 | several batteries act like one large one |
| 4. KVS | 23.07.2026 | change settings during operation |
| 5. Dashboard | 25.07.2026 | see and operate everything in the browser |
| 6. Controller, several batteries with PV | 03.08.2026 | handle solar surplus and full batteries correctly |
| 7. Configurator and helper | 20.08.2026 | set up and upload without programming |
| 8. Home Assistant app | 19.09.2026 | dashboard and configurator directly in Home Assistant |
| 9. EXE and Mac program | 20.09.2026 | start without Python |
| 10. The suite | 23.09.2026 | first joint release |
| 11. Operating statistics | 07.10.2026 | measure and evaluate control quality |
| 12. Reports | 24.10.2026 | evaluation as a finished page |
| 13. Schedule | 11.11.2026 | charge and discharge by time of day |
| 14. Price plan | 17.12.2026 | charge and discharge by electricity price |
| 15. Synology app | 23.12.2026 | dashboard and configurator on the DiskStation |
| 16. Everything in one release | 23.12.2026 | all components bundled, including operating statistics |

## 1. Watchdog

The oldest building block of today's suite.

- **01.05.2026:** First version for one battery. It reports a full battery and low cell voltage, plus the status at sunrise and sunset.
- **28.07.2026:** Multi watchdog for several batteries.
- **23.09.2026:** Watchdog and dashboard interface become one script (`zendash_watch`).
- **03.10.2026:** Undervoltage lock: if a cell drops too low, the watchdog blocks discharging.
- **06.11.2026:** Message when a battery's heating switches on.

## 2. Controller: one battery (single device)

- **10.07.2026:** First zero feed-in as a Shelly script (`zerooutput.js`), fully local and without the cloud.
- **11.07.2026:** Damping, so that the power does not jump.
- **15.07.2026:** Charging from the grid becomes possible.
- **06.09.2026:** The old single-device script is deleted. The multi-device Controller also handles a single battery.

## 3. Controller: several batteries, AC chargers first

- **19.07.2026:** `zerooutput_multi.js` treats all batteries like one large one. The fuller battery delivers more, the emptier one charges more.
- **22.07.2026:** Smart meters with a Tasmota reading head can be used as well.
- **26.07.2026:** Version 2.0 with protection against switching too quickly between charging and discharging.

In this phase, the control mainly suited batteries that charge via the socket. Solar modules connected to the battery itself were not yet fully taken into account.

## 4. KVS: settings during operation

The KVS is the Shelly's small data store. The dashboard, Home Assistant and the schedule use it to talk to the Controller.

- **23.07.2026:** First KVS version (1.2.0), the setpoint can be changed without uploading again.
- **24.07.2026:** Allow or block discharging and charging per battery.
- **29.07.2026:** Version 2.2.0: the Controller notices changes in the KVS immediately.
- **September 2026:** Charging power and fixed discharge power are added.
- **02.11.2026:** The off-grid mode can also be controlled via the KVS.

## 5. Dashboard

- **25.07.2026:** First dashboard with a proxy in Python.
- **05.09.2026:** Version 2 with its own script for the interface.
- **31.10.2026:** Version 4.0: new design with the energy flow as the start page.
- **18.11.2026:** Additional feed-in, for example from a balcony power plant, appears in the energy flow.
- **05.12.2026:** Version 7.0 with a diagnostics page for troubleshooting.
- **27.12.2026:** "All values" window with all data of a battery and its battery packs.
- **28.12.2026:** Set up all Shellys on one page, with a network search.

## 6. Controller: several batteries with PV

A battery with its own solar modules keeps delivering power when it is full (bypass). This cannot be controlled and has to be included in the calculation.

- **03.08.2026:** Version 2.3.1: one battery charges from the surplus while another one with PV keeps supplying the house.
- **06.08.2026:** Version 2.3.2: several batteries with their own PV. A full battery no longer prevents the others from charging.
- **09.08.2026:** Version 2.4.0: the Controller decides whether a full battery may feed into the grid (`gridReverse`).
- **22.08.2026:** Version 4.0.0: a minifier shrinks the script so that more space remains on the Shelly.
- **26.08.2026:** Version 4.2.2: bypass distributed correctly with more than two batteries.
- **17.10.2026:** Version 5.2.0: calmer at constant load, fast on load jumps.
- **26.10.2026:** Version 5.3.0: less memory needed for each query.
- **25.12.2026:** Version 5.4.2: batteries behind a bridge as well, for example the Hyper.

Since **18.08.2026** there has also been a simulator that tests the control without real devices.

## 7. Configurator and helper

- **20.08.2026:** First configurator as a web page.
- **13.09.2026:** Multi-configurator, multilingual from 19.09.
- **20.09.2026:** Local helper: upload a script to the Shelly with one click.
- **25.09.2026:** Version 2.0 also updates existing installations.
- **11.12.2026:** The suite can be installed on your own computer with a few clicks.
- **22.12.2026:** Batteries no longer have to be found and typed in by hand.

## 8. Home Assistant app

- **19.09.2026:** The dashboard with proxy runs as an app in Home Assistant.
- **20.10.2026:** The configurator also runs as an app, with a built-in helper.
- **23.10.2026:** A separate, slim app repository [ha-zendure-apps](https://github.com/surfer1264/ha-zendure-apps). It is filled automatically from the main repository.
- **20.12.2026:** Home Assistant only reports updates once there is a published release.
- **22.12.2026:** The operating statistics are included in the app.

## 9. EXE and Mac program

- **20.09.2026:** The configurator's helper as a ready-made program for Windows and Mac, without installing Python.
- **23.09.2026:** Plus a 32-bit version for older Windows computers and checksums for every file.
- **24.09.2026:** The dashboard with proxy is also available as a program.
- **12.12.2026:** New, clearer names: `Installer_smdc` for the configurator, `Dashboard_smdc` for the dashboard.
- **22.12.2026:** The operating statistics also run in the EXE, without an additional program.

## 10. Individual parts become the suite

- **23.09.2026:** Release 7.0, the first one named "Zendure Multi-Device Suite".
- **28./29.09.2026:** Connection to ThingSpeak and ThingsBoard.
- **16.10.2026:** Separate documentation site on GitHub Pages.
- **30.12.2026:** Separate license page, license notice in the source files.

## 11. Operating statistics

- **07.10.2026:** Control quality in ThingsBoard, live and as a daily value.
- **24.10.2026:** Separate evaluation of the Controller logs on the computer (`analyse.py`).
- **22.12.2026:** Operating statistics in the proxy, the page in the dashboard is called "Report statistics". The proxy records the log itself and evaluates it every night. One switch is enough.
- **29.12.2026:** Version 9.3.0: daily values are kept permanently. The control quality is based on the configured batteries.

## 12. Reports

- **24.10.2026:** First report as a single HTML page (`bericht.py`).
- **22.12.2026:** The report is created automatically and opens directly from the dashboard.
- **24.12.2026:** Report to download and pass on, also on a phone in the Home Assistant app.
- **29.12.2026:** The daily profile follows the selected period.

## 13. Schedule

- **11.11.2026:** Discharging only within defined time windows (Dashboard 5.5, release 11.0).
- **15.11.2026:** Zero feed-in or fixed power per window.
- **29.11.2026:** Charging from the grid at fixed times, plus a reserve per month.
- **02.12.2026:** Auto calibration: charge to 100 % regularly.
- **10.12.2026:** Cold wake-up for batteries in cold protection.
- **14.12.2026:** Version 8.0: windows based on sunrise and sunset.

## 14. Price plan (electricity price)

- **17.12.2026:** Exchange and final prices for today and tomorrow, at first for information only.
- **20.12.2026:** Trial run: the proxy decides live but does not switch anything yet.
- **21.12.2026:** Version 8.8.0: charging and discharging by price, as a test function and off by default.
- **24.12.2026:** Version 9.0: once started, charging runs through in one go.

## 15. Synology app

- **23.12.2026:** Package for the dashboard (DSM 7), with an entry in the DiskStation's main menu (release 11.36).
- **23.12.2026:** The package for the configurator follows on the same day (release 11.37).

Both packages are installed in the Package Center via "Manual Install" and are rebuilt with every release.

## 16. Everything in one release

The last big step: all components come bundled from one release, including the operating statistics.

- **11.12.2026:** The package `zendure_suite.zip` is part of the release. The helper uses it to install the selected parts on your own computer.
- **22.12.2026:** The operating statistics are a fixed part of the dashboard and therefore included everywhere (release 11.35).
- **23.12.2026:** Release 11.38 is the first to contain everything together:

| Component | How it reaches the user |
|---|---|
| Controller and watchdog | via the configurator onto the Shelly |
| Dashboard with schedule, price plan, operating statistics and reports | EXE, Mac program, Home Assistant app or Synology app |
| Configurator with helper | EXE, Mac program, Home Assistant app or Synology app |
| Installation on your own computer | `zendure_suite.zip`, set up via the helper |

## More details

- [All releases](https://github.com/surfer1264/Zendure-Stuff/releases)
- [Controller changelog](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/CHANGELOG.md)
- [zendash_watch changelog](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md)
- [Dashboard and proxy changelog](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md)
- [Configurator and helper changelog](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md)

*The dates come from commits, releases and changelogs. A feature may have been in the repository a few days before the corresponding release.*
