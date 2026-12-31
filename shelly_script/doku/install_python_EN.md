<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_python.md) · :gb: **English** · [:fr: Français](install_python_FR.md)

# Python (Windows, Linux, Mac, Raspberry Pi)

[← back to installation](installation_EN.md) · [Downloads](downloads_EN.md)

Helper and dashboard proxy as Python scripts. For computers on which the ready-made programs do not run (Linux, Intel Macs, Raspberry Pi), and for everyone who wants automatic updates.

**Requirement:** Python 3.8 or newer ([python.org](https://www.python.org/downloads/)). No further packages are needed. On Windows the command is often `python` or `py` instead of `python3`.

## Easiest: "Install on this computer"

If the helper is already running (as EXE, Mac program or Python script as below), it fetches all Python parts itself: start dialog → **"Install on this computer"**, tick the parts, choose the target folder. It creates start files (`start_configurator`, `start_dashboard`, `start_auto_update`) and later updates with [`auto_update.py --suite`](../Multiconfigurator/readme_EN.md#9-auto-update-auto_updatepy). Details: [Configurator → Installing on this computer](../Multiconfigurator/readme_EN.md#5-installing-on-this-computer).

## Starting the helper by hand

Put `zendure_local_helper.py` and `zendure-multi-configurator_multilang.html` ([Downloads → Python version](downloads_EN.md#python-version)) into one folder and open a terminal there:

```bash
python3 zendure_local_helper.py
```

Keep the window open, stop with `Ctrl+C`. On a computer with a screen the browser opens automatically, continue with [Setting up the Shellys](shellys_einrichten_EN.md).

**Without a screen** (Raspberry Pi, server): the helper only accepts requests from the same device. Connect from the PC via an SSH tunnel and then open `http://127.0.0.1:8787` in the PC's browser:

```bash
ssh -L 8787:127.0.0.1:8787 user@<IP-of-the-device>
ZENDURE_HELPER_NO_BROWSER=1 python3 zendure_local_helper.py
```

## Starting the dashboard proxy by hand

Put these files from the [folder on GitHub](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/zendash_watch_API_ZenSDK) into one folder:

- `zendure_proxy.py` – proxy
- `zendure-dashboard-neu.html` – dashboard page, in the same folder or one level up
- optional `zeitplan.py` ([schedule](../zendash_watch_API_ZenSDK/dashboard_zeitplan_EN.md)), `preise.py` ([electricity price](../zendash_watch_API_ZenSDK/dashboard_strompreis_EN.md)), `ts_bridge.py` (ThingSpeak/ThingsBoard), `statistik.py` ([report statistics](../zendash_watch_API_ZenSDK/dashboard_EN.md#report-statistics), plus the folder `stat/auswertung`), `konsole.py` ([storage console](../zendash_watch_API_ZenSDK/dashboard_EN.md#storage-console), plus `zen_konsole/zen_konsole.py`)

It is easier with the package [zendure_suite.zip](downloads_EN.md#python-version) or "Install on this computer", which contain everything.

Open a terminal in the folder:

```bash
python3 zendure_proxy.py
```

The window stays open, stop with `Ctrl+C`. The start summary (German) shows the dashboard page found, where the configuration is stored and under **Im Netz** the address for other devices, e.g. `http://<proxy-IP>:8000/`. Continue with [Setting up the dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md#setting-up). Options such as `-q` (quiet): [Start options](../zendash_watch_API_ZenSDK/dashboard_EN.md#start-options).

## Permanent operation and updates

- For schedule, electricity price and statistics the proxy must run around the clock, e.g. on a Raspberry Pi. Set up the start at boot with your system's tools (Task Scheduler, cron `@reboot`, systemd).
- Updates without a browser, e.g. weekly: [auto-update](../Multiconfigurator/readme_EN.md#9-auto-update-auto_updatepy).
- Synology without a package (DSM 6): [Synology → Without a package](install_synology_EN.md#without-a-package-dsm-6).
