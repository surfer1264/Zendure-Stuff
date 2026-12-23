<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

[:de: Deutsch](INSTALLATION.md) · :gb: **English** · [:fr: Français](INSTALLATION_FR.md)

# Dashboard proxy as a Synology package

[← back to Setting up and using the dashboard](../dashboard_EN.md#installation)

On a DiskStation with DSM 7 the proxy runs as its own package: install it in the Package Center, it starts at boot, start and stop with a button. Dashboard, schedule, electricity price and report statistics are the same as in the Home Assistant app. New in 8.10.2.

## Requirements

- **DSM 7.0 or newer**, any model. The package is pure Python and runs on ARM (e.g. DS218, DS220j) and Intel.
- **Python 3:** DSM 7 comes with Python 3.8, which is enough. If **Python 3.9** or **Python 3.11** is installed from the Package Center, the package uses that one.
- Script [zenDash API + watchdog](../readme_EN.md) on the dashboard Shelly with **`api.enabled: true`**.

## Install

1. **Download the package:** the file `zendureproxy-<version>-noarch.spk` from the [releases page](https://github.com/surfer1264/Zendure-Stuff/releases/latest).
2. Open the **Package Center** → **Manual Install** → choose the file → **Next**.
3. DSM warns that the package is not from Synology. Click **Continue** or **I agree**. If DSM refuses: Package Center → **Settings** → **General** → **Trust Level** → **Any publisher**, then repeat step 2.
4. After installation the proxy starts by itself.
5. **Set up:** click **Open** at the package in the Package Center, or open `http://<IP-of-DiskStation>:8000/`. The first visit shows the setup page: enter the **Shelly IP** (of the dashboard Shelly) and the **script ID**, then **"Save & test"**.

**Firewall:** if the DiskStation firewall is on, add a rule for TCP **8000** (Control Panel → Security → Firewall).

## Use

- **Start/stop:** at the package in the Package Center. On stop the proxy saves its log and the report statistics.
- **After a crash** the Package Center shows "Stopped". Click **Run** once.
- **Report statistics:** switch on in the dashboard menu **View** under **Report statistics** ([more](../dashboard_EN.md#report-statistics)). The report is built every night at 00:20 on the DiskStation, no PC needed.

## Update

Download the new `.spk` from the releases page and install it via **Manual Install** as above. Settings, schedule, statistics and log are kept. The Package Center does not announce updates; the dashboard shows "⬆ Update … available" at the bottom when there is a new version.

## Where the data is stored

Everything the proxy stores is in `/var/packages/zendureproxy/var`: settings (`zendure_*.json`), report statistics (`statistik/`), log (`zendure_proxy.log`) and the output of the last start (`start.log`). The folder belongs to the package user `zendureproxy`.

**Uninstalling deletes this folder.** To keep the settings, update instead of reinstalling.

## Moving from the Task Scheduler

If the proxy ran via the Task Scheduler so far ([old guide](../dashboard_EN.md#continuous-operation-on-a-synology)):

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
