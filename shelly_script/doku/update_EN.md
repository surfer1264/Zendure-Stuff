<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](update.md) · :gb: **English** · [:fr: Français](update_FR.md)

# Update

[← back to the start page](../readme_EN.md) · [Downloads](downloads_EN.md) · [Setting up the Shellys](shellys_einrichten_EN.md)

What to update and how. Your settings are kept everywhere.

## Shelly scripts

1. Start the helper (EXE, installed configurator, Home Assistant app or Synology package).
2. Choose **"Update"** in the start dialog. The configurator compares the versions on the Shellys with GitHub and shows the changes.
3. Tick the scripts → **"Update now"** → **"⚡ Upload directly"**.

Details, how settings are carried over and updating without the helper: [Configurator → Update](../Multiconfigurator/readme_EN.md#4-update). Scheduled without a browser: [auto-update](../Multiconfigurator/readme_EN.md#9-auto-update-auto_updatepy). Switching from the old separate scripts: [dashboard Shelly → switching](../zendash_watch_API_ZenSDK/readme_EN.md#switching-from-the-old-scripts).

## Programs on your computer

| What | How to update |
| --- | --- |
| Helper or dashboard proxy as a program (Windows, Mac) | get the new file from [Downloads](downloads_EN.md#programs) and replace the old one |
| Python version | in the helper, run **"Install on this computer"** again into the same folder, or [`auto_update.py --suite`](../Multiconfigurator/readme_EN.md#9-auto-update-auto_updatepy) |
| Home Assistant apps | click **Update** in Home Assistant, do **not** uninstall: [configurator app](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md#updates) · [dashboard app](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md#updates) (German) |
| Synology packages | new `.spk` via **Manual Install**: [proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_EN.md#update) · [configurator](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_EN.md#update) |
| Proxy on an Android phone | [update script](../zendash_watch_API_ZenSDK/termux_EN.md#5-update-script) |

A running dashboard proxy only uses new files after a restart.

## Do the versions match?

The dashboard proxy and the Shelly scripts have **their own version numbers**. A new script may require a newer proxy. So after a script update, check the proxy as well:

- The dashboard footer shows both versions. **Yellow** means script and proxy do not match.
- If there is a newer version, the dashboard shows **"⬆ update … available"** at the bottom, the configurator shows a notice at the top.
