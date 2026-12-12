<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](readme.md) · :gb: **English** · [:fr: Français](readme_FR.md)

# The Configurator

Setup, update and upload of the scripts for local control of your Zendure batteries.

> 🤖 This English version was translated from the [German original](readme.md) by Claude (Anthropic's AI). If anything is unclear or contradictory, the German version applies. The screenshots show the German interface.

Changes per version: [Changelog](CHANGELOG.md) (German).

## 1. Features

The configurator is a wizard: it asks for your devices, generates the configured scripts and uploads them to the Shellys.

| Shelly | Script | Task |
| --- | --- | --- |
| **Controller Shelly** | Controller (`zerooutput_multi_kvs`) | controls charging and discharging of the batteries, holds the live-editable settings (KVS) |
| **Dashboard Shelly** | zenDash-API + Watchdog (`zendash_watch`) | one script, both functions can be switched off individually |

- **Controller** – controls grid import/export via the batteries
- **zenDash-API** – provides the data for the dashboard; Controller settings can be changed through it
- **Watchdog** – reports battery full, temperature, cell voltage and device failure; summary in the morning and evening

The functions can be combined freely and added later. Shared input (device list, grid source, notifications) is asked for once and written into both scripts.

<img width="892" height="978" alt="image" src="https://github.com/user-attachments/assets/86350077-8c76-42a8-8348-90ed8662dd67" />

Languages: German, English, French.

## 2. Starting the configurator

Direct upload, update, memory check, on/off switch and log recording are only available with the **local helper** (`zendure_local_helper.py`). It works the same in all variants; only the way it is started differs:

| Variant | Suitable for | Start | Browser opens |
| --- | --- | --- | --- |
| **Ready-made program** | Windows, Mac with Apple Silicon | double-click | yes |
| **Home Assistant** | Home Assistant OS | as an app | no |
| **Python script** | PC, laptop, Raspberry Pi | `python3 zendure_local_helper.py` | yes (only with a screen) |
| **Web configurator** | any browser, without helper | link | – |

### Local helper (recommended)

Program without installation and without Python. Opens the configurator in the browser and connects it to the Shellys.

👉 **[Current version (latest release)](https://github.com/surfer1264/Zendure-Stuff/releases/latest)**

- [Windows (64-bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe)
- [Windows (32-bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe)
- [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) – Apple Silicon only (M1 or newer)

The file is not signed; the operating system warns on first start:

- **Windows:** SmartScreen "Windows protected your PC" → "More info" → "Run anyway".
- **macOS:** right-click → "Open" → "Open" again. If that fails (common from macOS Sequoia on): [macOS guide](local_helper/mcos_helper.md) (German).

[Verify](#verifying-the-download) the download (optional).

- The helper window must stay open during setup or update. To quit: close the window or `Ctrl+C`.
- The helper only listens on `http://127.0.0.1:8787` and cannot be reached from the network.
- After an upload it stores only the **IP addresses** of the two Shellys. Shelly passwords are kept in memory only until the helper is closed.

### Home Assistant app

Configurator and helper as an app under Home Assistant OS, also usable from a tablet or phone. All helper functions.

[![Add repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Add the repository `https://github.com/surfer1264/ha-zendure-apps` in the app store, install the app "Zendure Multi-Configurator", start it, "Open web UI".

👉 **[Guide for the Home Assistant app](HA_zendure_installer/INSTALLATION.md)** (German)

### Web configurator

👉 [Open the web configurator](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html)

Configure and download the script without installing anything. Upload [manually](#uploading-a-script-manually); update and memory check are not available. If the helper is running in the background, the web configurator enables its functions.

### Python script

For Windows, Mac and Linux with Python 3. Put the files from [8. Download](#8-download) into one folder and open a terminal there:

```bash
python3 zendure_local_helper.py
```

On Windows possibly `python` or `py`. Keep the window open, quit with `Ctrl+C`. On a computer with a screen the browser opens automatically.

Once the helper is running, [Installing on this computer](#installing-on-this-computer) fetches the other Python parts with start files.

## 3. Initial setup

Start the helper, choose **"Configure from scratch or update manually"** in the start dialog.

### Steps

1. **Start** – "Configure from scratch or update manually".
2. **Functions** – choose Controller, zenDash-API and/or Watchdog, enter the **IP addresses of both Shellys**. [Import](#importing-a-configuration) an existing configuration here.
3. **Devices** – batteries with IP, maximum power, minSoc/maxSoc and Watchdog monitoring. **"Test"** opens the battery's report (`/properties/report`) in a new tab.
4. **Grid source** – Controller on a Shelly Pro 3EM, another Pro 3EM in the network, or a meter with a JSON interface.
    - Templates: Zendure Smart Meter 3CT, Zendure D0, everHome EcoTracker, Shelly 3EM non-Pro, Tasmota.
    - D0: enable the local interface once via HEMS in the Zendure app (affects only the meter; the batteries stay removed from HEMS). EcoTracker: switch on "Local HTTP server" in the everHome app.
    - Meter IP in its own field; it is inserted into the URL. Tasmota: replace `<Gerät>` in the field name.
    - Nested fields with dots, e.g. `StatusSNS.DVS7420.power`. "Test" opens the URL; "How to find the field name" shows what to look for in the response.
5. **Charge from grid** – devices that take surplus from other systems.
6. **Notifications** – webhook, Signal or WhatsApp, shared by Controller and Watchdog.
7. **Watchdog thresholds** – Watchdog only: alert and re-arm values for battery full, cell voltage, temperature. Defaults 99/90 %, 2.9/3.1 V, 45/30 °C.
8. **Battery full / KVS** – grid export handling with full batteries; live settings (KVS) on/off.
9. **Control parameters** – setpoint, hysteresis, thresholds for power distribution, prefilled.
10. **Result** – summary with version numbers and the finished scripts.

Steps not needed are skipped.

- **Control parameters** come from the imported configuration or are calculated from the device list. They are **not** adjusted when devices change later. Details: [Controller documentation](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/readme_EN.md).
- **Without KVS** the dashboard only displays; changes have no effect on the Controller.

### Result step

1. **Overview** – script per Shelly with version (for an update "installed → new"), "Your choices" expandable.
2. **Before uploading** – control interval, debug output, for an update "Back up the current version".
3. **Upload** *(helper only)* – "⚡ Upload directly" per script, with two scripts "⚡ Upload both".
4. **Dashboard proxy** – links to the matching proxy (only with dashboard).
5. **Save script or configuration** – save or copy the complete script or the CONFIG block.
6. **How to upload the script to your Shelly** – instructions for manual upload, expanded without helper.

**⚡ Upload directly** *(helper only)*

Uploads the script to the matching Shelly, starts it and enables autostart. If there are other scripts on the Shelly, a confirmation follows, see [Several scripts on one Shelly](#several-scripts-on-one-shelly). **"⚡ Upload both"** uploads the Controller first, then zenDash-API + Watchdog, and stops on a confirmation or error. After the first upload the helper fills in the IPs itself on the next start.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/5082cdf4-1a6c-43a1-825c-8fc51bf18173" />

**🔗 Save complete script from GitHub**

Loads the current script from GitHub (internet required), inserts the configuration and saves it as a file, e.g. `zerooutput_multi_kvs_mini_v5.4.0.js` or `zendash_watch_mini_v4.6.0.js`. Then [upload it manually](#uploading-a-script-manually). The file can be [imported](#importing-a-configuration) again.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/d839f5b2-7433-4941-977c-a7c173ab7af2" />

**📋 Copy / 💾 Save CONFIG block only**

Only the `let CONFIG = { ... };` block – for inserting into your own script and as a backup to import again.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/1ccd9b90-9d83-42b8-892b-932ad12df4db" />

**🐞 Debug output**

Checkbox per script under "Before uploading". Can also be toggled via [Update](#4-update): choose Update, tick the box, upload. For troubleshooting only (e.g. with [Recording a log](#recording-a-log)), switch off again afterwards.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/49d74a5d-cfd2-4541-932f-54c40b60ff5b" />

## 4. Update

Brings the scripts to the latest version; settings are kept. Only with the [local helper](#local-helper-recommended).

### Update steps

1. Start the helper, choose **"Update"** in the start dialog.
2. Check the Shelly IPs (remembered from the last upload), at least one.
3. The configurator compares the installed versions with GitHub:

    | Status | Meaning |
    | --- | --- |
    | **Update available** | newer version, changes listed below, ticked automatically |
    | **up to date** | nothing to do |
    | **newer than GitHub** | test or pre-release version, nothing to do |
    | **not installed** / **no unique script** | update not possible, ["Configure from scratch or update manually"](#3-initial-setup) |
    | **Shelly not reachable** | see [Error messages](#6-error-messages) |

    Below, it shows whether a new configurator/helper is available (download link, or in the Home Assistant app the way to update). This note also appears at the top when the page opens (internet required).

4. Tick scripts → **"Update now"**. The configuration is read from the Shelly, the configurator jumps to the result.
5. **"⚡ Upload directly"**. The new script replaces the old one under the same script number and is started.
6. For "zenDash-API + Watchdog": check the **dashboard proxy**. Proxy and script have separate version numbers; a new script may require a newer proxy. The update table and the note after the upload give the download links or the way in Home Assistant.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/fb19b123-4555-4be9-bc5d-39c16310bf12" />

### Settings carried over

- All values are carried over, including those the wizard does not ask for (e.g. `dampingFactor`, `interval`, Watchdog thresholds). New settings get their default value.
- **Back up the current version:** checkbox "Back up the current version before uploading" (on by default, helper only). Saves the previous script as a file, e.g. `zerooutput_multi_kvs_v5.3.12_backup_261113-0915.js`. The file contains credentials (tokens, passwords, phone numbers) – do not share it. To go back: [upload the file manually](#uploading-a-script-manually).
- **Control interval (`interval`):** recommended 3000 ms + 500 ms per device (1 device 3500 ms, 2 devices 4000 ms, 3 devices 4500 ms), set on a new setup. The result page shows value and recommendation; can be set to the recommendation or a custom value of at least 3000 ms. If a carried-over value differs, "Keep" is offered as well; without a choice the previous value stays.

### Update without the helper

**"Configure from scratch or update manually"** → [import](#importing-a-configuration) the configuration → click through → save the script → [upload it manually](#uploading-a-script-manually).

<img width="800" alt="image" src="https://github.com/user-attachments/assets/e23c3b85-03a4-4502-9868-81c742d8e7c5" />

### Update without a browser (`auto_update.py`)

For Task Scheduler, cron or your own script. `auto_update.py` sits next to the helper (`Multiconfigurator/local_helper/`, also in the [installation package](#installing-on-this-computer)) and does the same as "Update" in the configurator:

- **Helper:** If none is running, it starts `zendure_local_helper.py` from the same folder without a browser and stops it afterwards. A running helper (including the EXE) is used as is.
- **New script:** as in the configurator, from the version manifest on GitHub, checksum verified. Without internet use `--lokal`: the mini scripts from the installation.
- **Settings:** The CONFIG block is read from the Shelly and kept unchanged. New settings of a new version use their default value; you can see and change them in the configurator.
- **Backup:** The old code is saved first in the folder `sicherung` next to the script (contains credentials, do not share).
- **Check:** Afterwards the script must be running and report the new version.
- **Installation on this computer (`--suite`):** First the Python and HTML files are updated as well, like with "Install on this computer": the installed version (`install.json`) is compared with the latest release and the same parts are reinstalled if needed. Your own `.json` files are kept. A helper started by the script is restarted afterwards, so the Shellys are already updated with the new helper. A running dashboard proxy uses the new files only after its restart.

```text
python3 auto_update.py                    both Shellys, IPs from the last upload
python3 auto_update.py --pruefen          show only, upload nothing
python3 auto_update.py --nur ctrl --ctrl 192.168.1.50
python3 auto_update.py --suite           installation first, then both Shellys
python3 auto_update.py --nur suite       installation only
python3 auto_update.py --nur suite --ziel ~/Zendure   installation in another folder
```

On Windows use `py -3` instead of `python3`. Messages are in German.

#### Requirements

- Python 3.7 or newer.
- Helper: `zendure_local_helper.py` in the same folder as `auto_update.py`, or a helper running on this computer (including the EXE).
- Shellys set up once with the configurator: `auto_update.py` only updates, the first setup including the CONFIG block is done by the configurator.
- Internet for the version manifest and the release. Without internet only `--lokal`, no `--suite`.
- For `--suite`: an installation with `install.json`, created via ["Install on this computer"](#installing-on-this-computer). Helper 3.4.0 or newer, not in the Home Assistant app.
- Shelly password, if set: environment variable `ZENDURE_SHELLY_PASSWORD`, otherwise it asks in the terminal.

#### Options

| Option | Values | Default | Effect |
| --- | --- | --- | --- |
| `--ctrl` | IP | remembered IP | controller Shelly |
| `--zdw` | IP | remembered IP | Shelly with zenDash API + watchdog |
| `--nur` | `ctrl`, `zdw`, `suite` | both Shellys | only this script or only the installation |
| `--suite` | – | off | update the installation on this computer first |
| `--ziel` | folder | installation the script is in | installation folder for `--suite` |
| `--lokal` | – | off | mini scripts of the installation instead of the version manifest |
| `--pruefen` | – | off | show only, change nothing |
| `--immer` | – | off | update even if already up to date |
| `--fremde` | `behalten` (keep), `loeschen` (delete) | stop | other scripts on the Shelly |
| `--sicherung` | folder | `sicherung` next to the script | where the old code is saved |
| `--helfer` | URL | `http://127.0.0.1:8787` | address of the helper |
| `--version` | – | – | show version |

It stops without changing anything when you need to step in: no or more than one matching script, other scripts without `--fremde`, password missing, with `--suite` no installation (`install.json` missing), or the new version has a different `CONFIG_SCHEMA` (then update via the configurator). Exit code: 0 up to date or updated, 1 error, 2 action needed.

**Better give the IPs explicitly.** The remembered IPs are stored in `zendure_helper_config.json` next to the helper that uploaded last. If that was the EXE in another folder, the helper of the installation does not find them ("Keine Shelly-IP bekannt"). With `--ctrl` and `--zdw` this cannot happen.

#### Windows

Requirements: Python 3.7 or newer and the [installation](#installing-on-this-computer) with the configurator part. The examples assume the suggested target folder `%USERPROFILE%\Zendure`.

Manually in the command prompt:

```bat
cd /d "%USERPROFILE%\Zendure\Multiconfigurator\local_helper"
py -3 auto_update.py --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51
py -3 auto_update.py --ctrl 192.168.1.50 --zdw 192.168.1.51
```

Automatically with Task Scheduler, here every Sunday at 3 am installation and Shellys, output in `auto_update.log`:

```bat
schtasks /Create /TN "Zendure Auto-Update" /SC WEEKLY /D SUN /ST 03:00 /TR "cmd /c py -3 \"%USERPROFILE%\Zendure\Multiconfigurator\local_helper\auto_update.py\" --suite --ctrl 192.168.1.50 --zdw 192.168.1.51 >> \"%USERPROFILE%\Zendure\auto_update.log\" 2>&1"
```

- The task runs while you are logged in and the computer is on. The helper starts without a window and is stopped afterwards.
- Test run right away: `schtasks /Run /TN "Zendure Auto-Update"`, remove: `schtasks /Delete /TN "Zendure Auto-Update"`.
- Shelly password, only if set: once `setx ZENDURE_SHELLY_PASSWORD "<PASSWORD>"`. Applies to programs started afterwards and is stored unencrypted in your user profile.
- Check the log: on "Eingriff noetig" (action needed, exit code 2) update once via the configurator. The output has no umlauts so that console and log stay readable.

#### Linux and Mac (cron)

```bash
cd ~/Zendure/Multiconfigurator/local_helper
python3 auto_update.py --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51
```

Entry with `crontab -e`, every Sunday at 3 am, installation and Shellys:

```text
0 3 * * 0  cd ~/Zendure/Multiconfigurator/local_helper && python3 auto_update.py --suite --ctrl 192.168.1.50 --zdw 192.168.1.51 >> ~/Zendure/auto_update.log 2>&1
```

Shelly password, if set, in front of the command: `ZENDURE_SHELLY_PASSWORD='<PASSWORD>' python3 …`. Only you can read your crontab.

## 5. Replacing a Shelly or battery

For a new Shelly or a new IP address:

1. **Back up the configuration:** use a saved CONFIG block or copy the `let CONFIG = { ... };` block from the old Shelly's web interface under "Scripts".
2. Start the helper, **"Configure from scratch or update manually"** (update does not work, the new Shelly has no script yet).
3. In the "Functions" step, **import** the configuration, Controller and zenDash-API + Watchdog one after the other.
4. **Then** enter the new Shelly's IP – importing overwrites the IPs.
5. Go through the wizard, **upload directly**. The helper remembers the new IP.
6. On the **old** Shelly, stop the script and switch off autostart, or delete the script, if it stays on the network.

Also note:

- **Controller Shelly is the Pro 3EM:** the grid measurement moves with it; check the "Grid source" step.
- **New IP of the Controller Shelly:** re-upload the script on the Dashboard Shelly too; the zenDash-API reads from the Controller Shelly.
- **New IP of a battery:** "Configure from scratch or update manually", import the configuration, change the IP in the "Devices" step, re-upload both scripts.
- Fixed IP addresses in the router for Shellys and batteries avoid the problem.

| ⚠️ **Caution: delete live settings (KVS)** |
|---|
| **Controller moved to another Shelly:** the live settings stay on the old Shelly. On the new one, the values from the CONFIG block apply at first. Delete the `zdmc_*` keys on the old Shelly. |
| **Batteries reordered, replaced by another device or removed:** the live settings belong to the **position in the device list, not to the device**. Delete the keys of these positions, **otherwise reserve, locks and "last full" apply to the wrong battery**. |
| How to: [When KVS keys must be deleted](../Controller/gesamtdoku.md#138-wann-kvs-keys-gelöscht-werden-müssen) (German) |

## 6. Error messages

### Several scripts on one Shelly

⚠️ **Exactly one script per Shelly.** Additional scripts – even stopped ones – can prevent start-up or operation. For the Controller this means control stops.

Before every direct upload the configurator lists existing scripts with status ("running"/"stopped") and asks:

- **"Yes, delete others and install"** – recommended.
- **"No, keep others and install"** – only with enough memory; [check memory](#checking-a-shellys-memory) first.
- **"Cancel"** – no change.

With several scripts **of the same type** (e.g. two Controllers), "keep" is not possible. Controller and zenDash-API + Watchdog **never** run on the same Shelly; the configurator requires two different IPs.

### Messages

| Message | Cause | Remedy |
| --- | --- | --- |
| "Update" greyed out: *Only possible with the local helper* | helper not running | start the [helper](#local-helper-recommended) |
| *Your local helper is older than this page …* | old helper version | close the helper, start the current version |
| *Shelly not reachable* | Shelly does not respond | check IP, power and network (not guest Wi-Fi) |
| Window *Password for Shelly …* | password protection active | enter password, user `admin`. Without helper: switch protection off briefly, upload manually, switch it back on |
| *Wrong password* | password does not match | enter the password from the Shelly app or web interface |
| *not installed – please use "Configure from scratch or update manually"* | no matching script | ["Configure from scratch or update manually"](#3-initial-setup) |
| *no unique script – please use "Configure from scratch or update manually"* | several scripts of the same type | "Configure from scratch or update manually", delete the others on upload |
| *Could not read the config from the Shelly* | CONFIG block not found | "Configure from scratch or update manually", import the backup |
| *Could not load versions from GitHub* / *GitHub version unknown* | no connection to GitHub | check internet, "Check versions" again |
| *The script "…" is already installed on … – … Are the IP addresses swapped?* | Controller and Dashboard IPs swapped | **Cancel**, check IPs |
| *There are n scripts on …* / *A different script is installed on …* | other scripts | see [Several scripts](#several-scripts-on-one-shelly) |
| *Upload aborted – the script on the Shelly is incomplete* | connection lost, **script not running** | "Upload directly" again immediately |
| *Uploaded to …, but the script is not running* | script does not start | check the log under "Scripts"; often too little memory or wrong device IPs |
| *⚠️ Only … bytes free* | memory tight | remove other scripts |
| *This is a config in the old format …* | config of zenDash-API 2.x / Watchdog 1.x, not supported | import the Controller config, add the rest in the wizard; let old scripts be deleted on upload, or stop them and switch off autostart |
| *Couldn't tell which product this config belongs to* | copied incompletely | paste the whole block from `let CONFIG = {` to `};` |
| *Controller Shelly and Dashboard Shelly must be two different devices* | same IP twice | use two Shellys |
| *Error: … check your internet connection …* when downloading the script | GitHub not reachable | check internet |

### Problems with the helper

| Situation | Remedy |
| --- | --- |
| Window closes immediately or *could not listen on 127.0.0.1:8787* | helper already running – use the existing window or close it and restart |
| Browser does not open | open `http://127.0.0.1:8787` |
| Windows/macOS blocks the start | see [Local helper](#local-helper-recommended) |
| Wrong Shelly IPs suggested | overwrite the IP or [reset](#resetting-remembered-ips) |

## 7. How-tos

### Importing a configuration

"Functions" step → **"Import an existing config to update it"**:

- paste a `let CONFIG = { ... };` block **or** load a CONFIG file or complete script via **"📂 Load file…"**,
- with helper: **"📡 Read from Controller Shelly"** / **"📡 Read from Dashboard Shelly"** (IP entered above),
- then **"Import & apply"**.

The configurator detects the script itself. Import both scripts one after the other, in any order. The Shelly IPs are taken over as well.

### Uploading a script manually

1. In the result, "🔗 Save complete script from GitHub".
2. Open the Shelly's IP in the browser (e.g. `http://192.168.1.50`), "Scripts".
3. Stop and delete the old script, **other scripts as well** (see [Several scripts](#several-scripts-on-one-shelly)).
4. "Create script", give it a name, save.
5. Open the file in a text editor, copy the content into the code editor.
6. "Save", "Start", enable **"Run on startup"**.
7. Check the log for errors.

### Checking a Shelly's memory

Start page → expand **"Check memory"** → enter IP → **"🔍 Check memory"** (helper only). Shows total memory (free + used), usage and peak of a running script. Sufficient: **25,000 bytes total memory or more**. Also works without a script.

### Switching a script on and off

Start page → **"Your Shellys"**: a **switch** with state ("running"/"stopped") per Shelly, helper only. Only the suite's script is switched.

- Every switch asks for **confirmation** ("Start" or "Stop").
- **On** = start script + autostart on, **Off** = stop script + autostart off; persists across restarts.
- **Controller off:** no control. **Dashboard Shelly off:** no dashboard data, control continues.
- Deviating autostart is shown, e.g. "running · autostart off".
- No or several matching scripts: "no matching script", no switch.
- IPs from the last upload (see [Resetting remembered IPs](#resetting-remembered-ips)).

### Backing up the configuration

After every change, "💾 Save CONFIG block only" or "🔗 Save complete script from GitHub" and keep the file (complete script with version in the file name). Restore via "📂 Load file…", see [importing](#importing-a-configuration).

### Installing on this computer

Gets the configurator, dashboard proxy, Script Poller and statistics analysis as Python version from the latest release into one folder, with start files. Only with the [helper](#local-helper-recommended) on this computer, as EXE or [Python script](#python-script); not in the web configurator and not in the Home Assistant app. The installed parts need Python, even if the helper runs as EXE – this is e.g. how to get from the EXE to the Script Poller.

1. Start dialog → **"Install on this computer"**.
2. Python is checked (3.7 or newer). If it is missing, the configurator shows a link to python.org; installing still works, starting needs Python.
3. Tick the parts: **Configurator with local helper**, **Dashboard proxy**, **Script Poller**, **Statistics analysis**.
4. Enter the target folder. Suggestion: `Zendure` in your user folder. Drives, system folders and other folders with content are rejected.
5. **"Install"**.

Afterwards the configurator shows the start files `start_configurator` and `start_dashboard` (Windows `.cmd`, Mac `.command`, Linux `.sh`) with a copy button. The dashboard proxy starts quietly (`-q`): start message yes, no line per request. Completely silent, errors only: `start_dashboard -s`.

- **Adding parts and updating:** simply install again into the same folder. Parts already installed are preselected.
- **Your settings stay:** existing `.json` files (helper, proxy and poller config) are not overwritten.
- **Shelly scripts:** Every installation includes `Controller/zerooutput_multi_kvs_mini.js` and `zendash_watch_API_ZenSDK/zendash_watch_mini.js`, without selection. They are templates without your own settings: to adapt them by hand, fill in the CONFIG block, then [upload manually](#uploading-a-script-manually). The configurator creates and uploads fully configured scripts.
- **Statistics analysis:** also needs `pandas` (Python 3.8 or newer). The configurator shows next to the Python line whether `pandas` is present, otherwise the matching command, e.g. `py -3 -m pip install pandas`. Put the logs into the `stat` folder, then start `stat\auswertung\analyse.cmd`. Details in the [analysis guide](../stat/auswertung/readme.md) (German).
- **Check:** the package `zendure_suite.zip` and every file in it are checked by SHA-256. No `.md` files are included.
- If a helper is already running on port 8787, the newly installed one does not start. Quit the old one first.

### Recording a log

Records a Shelly's messages. Only with the [helper](#local-helper-recommended).

1. Start dialog → **"Record log"**.
2. Enter IP (or click Controller/Dashboard Shelly) → **"Show scripts"**.
3. Select script.
4. Duration: **140 s** or **900 s** (15 min).
5. **"Start recording"**.

The helper restarts the script, records and saves the log as a file, e.g. `zerooutput_multi_kvs_v5.4.0_261010-1432.log`. The configurator shows the last lines and a note if the script is not running afterwards.

- **Filtered (default):** "Record only output of the selected script" – script output only.
- **Unfiltered:** untick – system messages as well (needed if the script does not start or memory is short). Script lines are marked `[Script 8]`.
- **Size:** 900 s ≈ 225 control cycles for the Controller, filtered about 150–450 KB.
- **Masking:** webhook IDs, tokens, API keys, passwords and phone numbers are replaced by `***`, serial numbers except the last 4 characters. IP addresses remain. Still review before sharing.
- ⚠️ For the Controller, control pauses for a few seconds during the restart. Keep the page and helper open. A switched-off debug log is switched on by the helper only for the recording.
- More detail: switch on [debug output](#result-step) beforehand. Recordings over hours: [WebSocket log grabber](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/Script_poller) (German).

### Resetting remembered IPs

The IPs are stored in `zendure_helper_config.json` next to the helper file or, without write access there, in:

- **Windows:** `%APPDATA%\ZendureHelper\`
- **macOS:** `~/Library/Application Support/ZendureHelper/`

Delete the file; the configurator asks again on the next start.

### Verifying the download

For every file the [releases page](https://github.com/surfer1264/Zendure-Stuff/releases/latest) has a `.sha256` file.

**Windows (PowerShell)** – prints `True` or `False`:

```powershell
(Get-FileHash .\Installer_smdc.exe -Algorithm SHA256).Hash -eq (Get-Content .\Installer_smdc.exe.sha256).Split(' ')[0]
```

32-bit: use `Installer_smdc-x86.exe`.

**macOS (Terminal):**

```bash
shasum -a 256 -c Installer_smdc-macos.sha256
```

`OK` = fine. `FAILED` = do **not** run the file, download it again.

## 8. Download

In the configurator: start dialog → **"Downloads"** (helper, dashboard proxy, Home Assistant apps; own operating system highlighted).

| What | Links |
| --- | --- |
| Helper Windows (64-bit) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe.sha256) |
| Helper Windows (32-bit) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe.sha256) |
| Helper macOS (Apple Silicon) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos.sha256) |
| Dashboard proxy Windows | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe.sha256) |
| Dashboard proxy macOS | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos.sha256) |
| All versions | [Releases page](https://github.com/surfer1264/Zendure-Stuff/releases/latest) |
| Web configurator | [open in browser](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |

Source files – **View** on GitHub, **Download** as raw file (if shown as text: right-click → "Save link as …").

| File | Purpose | Links |
| --- | --- | --- |
| `zendure-multi-configurator_multilang.html` | configurator as an HTML file | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |
| `zendure_local_helper.py` | helper as a Python script | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) |
| `proxy_start.cmd` | start the helper via Python (Windows) | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) |
| `CHANGELOG.md` | changes per version (German) | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/CHANGELOG.md) |
