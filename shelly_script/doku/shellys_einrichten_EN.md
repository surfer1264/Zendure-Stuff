<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](shellys_einrichten.md) · :gb: **English** · [:fr: Français](shellys_einrichten_FR.md)

# Setting up the Shellys

[← back to the start page](../readme_EN.md) · [Requirements and compatible devices](kompatible_geraete_EN.md) · [Downloads](downloads_EN.md)

How the two scripts get onto their Shellys: the [Controller](../Controller/readme_EN.md) onto the controller Shelly, [zenDash API + watchdog](../zendash_watch_API_ZenSDK/readme_EN.md) onto the dashboard Shelly. The steps are the same for both.

| Shelly | Script | File | Name on the Shelly |
| --- | --- | --- | --- |
| Controller Shelly | Controller | `zerooutput_multi_kvs_mini.js` | `ctrl` |
| Dashboard Shelly | zenDash API + watchdog | `zendash_watch_mini.js` | `zd` |

Each Shelly runs **exactly one script**. Stop and delete any other scripts on the device first.

## With the configurator (recommended)

1. **Get and start the helper** – the file for your computer is under [Downloads](downloads_EN.md#programs). The configurator opens in the browser.
2. Choose **"Configure from scratch or update manually"** and answer the questions: batteries, grid source, notifications, control parameters. The individual steps are explained in [Configurator → Configure from scratch](../Multiconfigurator/readme_EN.md#3-configure-from-scratch-initial-setup).
3. In the result step, click **"⚡ Upload both"** (or "⚡ Upload directly" per script). The helper uploads the scripts, starts them and enables autostart.
4. **Check** that everything runs: [Controller → Start & check](../Controller/readme_EN.md#start--check) and [Dashboard Shelly → After starting](../zendash_watch_API_ZenSDK/readme_EN.md#after-starting).

Without the helper, the [web configurator](../Multiconfigurator/readme_EN.md#8-web-configurator) creates the finished scripts. You then upload them by hand (next section).

## Uploading by hand

1. **Get the script:**
    - from the configurator: in the result step "🔗 Save complete script from GitHub" – the file already contains your settings, **or**
    - the minified version (`…_mini.js`) from [Downloads → Shelly scripts](downloads_EN.md#shelly-scripts), and adjust the block `let CONFIG = { … };` at the top of the script yourself: [Controller](../Controller/readme_EN.md#adjusting-the-config-block) · [Dashboard Shelly](../zendash_watch_API_ZenSDK/readme_EN.md#configuration).

    Only the minified version fits into the Shelly. The source version (`…_src.js`) is meant for reading.

2. Open the Shelly's web interface in the browser (`http://<IP-of-the-Shelly>`) → **Scripts**.
3. Stop and delete the old script and **all other scripts**.
4. Create a new script ("Create script", on older firmware "Add script"), name `ctrl` or `zd`.
5. Open the file in a text editor, copy the whole content into the code editor, **Save**.
6. Switch on **Start** and **"Run on startup"**.
7. Check the log for errors and continue as under **Check** above.

With pictures: [Install and Run Shelly Script](https://github.com/surfer1264/Zendure-Stuff/wiki/Install-and-Run-Shelly-Script) (wiki).

## For advanced users: with `deploy.cmd`

Each script has a `Deploy` folder with tools for Windows (Python 3 required) that insert your own configuration, minify the script and upload it: [Controller/Deploy](../Controller/Deploy) · [zendash_watch_API_ZenSDK/Deploy](../zendash_watch_API_ZenSDK/Deploy).

1. In the `Deploy` folder (next to `deploy.cmd`) **create the file `myconfig.js` yourself**. It contains only your block `let CONFIG = { ... };`. Easiest via "💾 Save CONFIG block only" in the [configurator](../Multiconfigurator/readme_EN.md#result-step), otherwise copy the block from the `…_src.js` and adjust it. Comment lines before or after do no harm.
2. In `deploy.cmd` enter `SHELLY_IP` and `SKRIPTNAME` (default `ctrl` or `zd`). `MEINE_CONFIG` already points to `myconfig.js`.
3. Run `deploy.cmd`. Sequence: insert CONFIG (`swap_config.py`) → minify (`minify_keep_config.py`) → upload and start (`upload_shelly.py`).

> **Important:** `deploy.cmd` always takes the CONFIG block from **your** `myconfig.js`, settings in the `…_src.js` are overwritten. The result with your configuration is in `Deploy\upload_mini.js`. `myconfig.js` and `upload_mini.js` are in `.gitignore`, so your IPs and credentials do not end up in a commit. `minify.cmd` only creates the minified version without your own configuration.

## Afterwards

- Updating to a new version: [Configurator → Update](../Multiconfigurator/readme_EN.md#4-update)
- Moving a script to another Shelly or replacing a battery: [Configurator → Replacing](../Multiconfigurator/readme_EN.md#11-replacing-a-shelly-or-battery)
- Dashboard in the browser: [Dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md)
