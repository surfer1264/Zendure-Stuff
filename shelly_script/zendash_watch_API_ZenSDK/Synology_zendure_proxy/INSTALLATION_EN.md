<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

[:de: Deutsch](INSTALLATION.md) · :gb: **English** · [:fr: Français](INSTALLATION_FR.md)

# Dashboard proxy as a Synology package

[← back to Setting up and using the dashboard](../dashboard_EN.md#installation)

On a DiskStation with DSM 7 the proxy runs as its own package: install it in the Package Center, it starts at boot, start and stop with a button. Dashboard, schedule, electricity price and report statistics are the same as in the Home Assistant app. New in 8.10.2, tested on a DS218 (ARM, DSM 7).

## Requirements

- **DSM 7.0 or newer**, any model. The package is pure Python and runs on ARM (e.g. DS218, DS220j) and Intel.
- **Python 3:** DSM 7 comes with Python 3.8, which is enough. If **Python 3.9** or **Python 3.11** is installed from the Package Center, the package uses that one.
- Script [zenDash API + watchdog](../readme_EN.md) on the dashboard Shelly with **`api.enabled: true`**.

## Install

1. **Download the package:** 👉 [`zendureproxy.spk`](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk) (always the latest version, also on the [releases page](https://github.com/surfer1264/Zendure-Stuff/releases/latest)). DSM shows the version during installation.
2. Open the **Package Center** → **Manual Install** → choose the file → **Next**.
3. DSM warns that the package is not from Synology. Click **Continue** or **I agree**. If DSM refuses: Package Center → **Settings** → **General** → **Trust Level** → **Any publisher**, then repeat step 2.
4. **Find and start the package:** if the package does not show up under **Installed** right away, reload the DSM page in the browser (F5). If it says "Stopped", click **Run** at the package. From then on it starts by itself at every boot.
5. **Set up:** choose **Zendure Dashboard** in the DSM main menu, click **Open** at the package in the Package Center, or open `http://<IP-of-DiskStation>:8000/`. The main menu entry and the **Open** button exist from package version 8.10.2-2 (as DSM shows it). The first visit shows the setup page: enter the **Shelly IP** (of the dashboard Shelly) and the **script ID**, then **"Save & test"**.

**Firewall:** if the DiskStation firewall is on, add a rule for TCP **8000** (Control Panel → Security → Firewall).

## Use

- **Start/stop:** at the package in the Package Center. On stop the proxy saves its log and the report statistics.
- **After a crash** the Package Center shows "Stopped". Click **Run** once.
- **Report statistics:** switch on in the dashboard menu **View** under **Report statistics** ([more](../dashboard_EN.md#report-statistics)). The report is built every night at 00:20 on the DiskStation, no PC needed.

## Update

Download the new `.spk` from the releases page and install it via **Manual Install** as above. Settings, schedule, statistics and log are kept. The Package Center does not announce updates; the dashboard shows "⬆ Update … available" at the bottom when there is a new version.

## Where the data is stored

The package uses two folders. Both are links set by DSM to the volume the package is installed on (usually `volume1`). They are only visible via SSH, not in File Station.

| Folder | Points to | Content | On update | On uninstall |
| --- | --- | --- | --- | --- |
| `/var/packages/zendureproxy/target` | `/volume1/@appstore/zendureproxy` | program files | replaced | deleted |
| `/var/packages/zendureproxy/var` | `/volume1/@appdata/zendureproxy` | data (table below) | kept | deleted |

**Program files** in `target`: `zendure_proxy.py`, `ts_bridge.py`, `zeitplan.py`, `preise.py`, `statistik.py`, `konsole.py`, `zen_konsole.py`, `zendure-dashboard-neu.html` and, in the subfolder `auswertung/`, the log analysis (`analyse.py`, `bericht.py`, `analyse_config.json`, `zendure_fonts.css`).

**Data** in `var` (a file only appears once the feature is used):

| File / folder | Content |
| --- | --- |
| `zendure_proxy_config.json` | setup: address and script ID of the dashboard Shelly |
| `zendure_einspeisung_config.json` | additional feed-in in the energy flow (up to four Shellys from 9.2.0, e.g. balcony solar) |
| `zendure_thingspeak_config.json`, `zendure_thingsboard_config.json` | statistics upload (contain the keys or tokens) |
| `zendure_schedule_config.json` | schedule |
| `zendure_minsoc_state.json`, `zendure_calib_state.json`, `zendure_coldkick_state.json`, `zendure_preis_schalten.json` | state of monthly reserve, calibration, cold wake-up and switching by price |
| `zendure_preise_config.json` | electricity price settings |
| `zendure_prices.json`, `zendure_preise_probelauf.json` | prices (cache) and decision log (14 days) |
| `zendure_statistik_config.json` | switch of the report statistics |
| `statistik/logs/shelly_debug_YYMMDD.log.gz` | controller log, one file per day, 60 days |
| `statistik/bericht.html`, `statistik/*.csv`, `statistik/cache/` | report, daily values and cache of the analysis |
| `zendure_versions_cache.json` | versions last found on GitHub (update notice) |
| `zendure_proxy.log` | proxy log (about 1000 lines, at most 14 days) |
| `start.log`, `proxy.pid` | output of the last start, process number (from the start script) |

All files belong to the package user `zendureproxy`. To view them via SSH: `sudo ls -la /var/packages/zendureproxy/var/`.

**Backup:** to back up the settings, copy the `zendure_*.json` via SSH, e.g. `sudo cp /var/packages/zendureproxy/var/zendure_*.json /volume1/homes/<user>/`. Do not pass on the files with ThingSpeak or ThingsBoard keys.

**Uninstalling deletes the data folder.** To keep the settings, update instead of reinstalling.

## Moving from the Task Scheduler

If the proxy ran via the Task Scheduler so far ([old guide](../../doku/install_synology_EN.md#without-a-package-dsm-6)):

1. **Stop and disable** the task in the Task Scheduler. Otherwise port 8000 is taken and the package does not start.
2. Install the package as above and set it up again.
3. Optionally take over the old settings (via SSH, as administrator):

    ```bash
    sudo cp /volume1/homes/<user>/zendure/zendure_*.json /var/packages/zendureproxy/var/
    sudo chown zendureproxy:zendureproxy /var/packages/zendureproxy/var/zendure_*.json
    ```

    Then stop and start the package in the Package Center.

The report statistics also replace your own task for `analyse.py`. Please run only one of them.

## Good to know

- **Time:** with the DSM Python (3.8) the electricity price uses the DiskStation's clock. Set the time zone in DSM correctly (Control Panel → Regional Options).
- **Port:** fixed 8000.
- **Troubleshooting:** **Log** at the package in the Package Center shows the output of the last start. The proxy's own log can be downloaded on the [diagnosis](../dashboard_EN.md#if-it-does-not-work) page.
