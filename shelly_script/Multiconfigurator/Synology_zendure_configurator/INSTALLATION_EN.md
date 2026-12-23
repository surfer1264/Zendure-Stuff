<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

[:de: Deutsch](INSTALLATION.md) · :gb: **English** · [:fr: Français](INSTALLATION_FR.md)

# Configurator as a Synology package

[← back to the configurator](../readme_EN.md#7-python-without-the-exe) · [Dashboard proxy as a Synology package](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_EN.md)

On a DiskStation with DSM 7, the configurator and its helper run as a package of their own. You start it in Package Center, open it in your PC's browser and set up the Shellys. Then you stop it again. It works just like the EXE and the Home Assistant app.

## Only when needed

The helper can write scripts to any Shelly in your home network. As a package it can be reached on port **8787** from the whole home network, **without a login**. If you entered a Shelly password in the configurator, anyone in the home network can use that Shelly through the helper while it runs.

So:

- **Start it when you need it, stop it afterwards.** Like the EXE: open the window, set up, close the window.
- **It stops by itself after 2 hours**, even if you forget or the DiskStation restarts.
- Other websites cannot use the helper. It only accepts requests from its own page.
- Do **not** open port 8787 to the internet in your router.

For continuous operation on the DiskStation use the [dashboard proxy](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_EN.md), not the configurator.

## Requirements

- **DSM 7.0 or newer**, any model. The package is pure Python and runs on ARM (e.g. DS218, DS220j) and Intel.
- **Python 3:** DSM 7 comes with Python 3.8, which is enough. If **Python 3.9** or **Python 3.11** is installed from Package Center, the package uses that.
- The Shellys are in the same home network as the DiskStation.

## Install

1. **Download the package:** 👉 [`zendureconfigurator.spk`](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk) (always the latest version). The same file is also on the [releases page](https://github.com/surfer1264/Zendure-Stuff/releases/latest) with the version in its name (`zendureconfigurator-<version>-noarch.spk`).
2. Open **Package Center** → **Manual Install** → choose the file → **Next**.
3. DSM reports that the package is not from Synology. Click **Continue** or **I agree**. If DSM refuses: Package Center → **Settings** → **General** → **Trust Level** → **Any publisher**, then repeat step 2.
4. **Find the package:** if it does not show up under **Installed** right away, reload the DSM page in the browser (F5).

**Firewall:** if the DiskStation firewall is on, add a rule for TCP **8787** (Control Panel → Security → Firewall). Preferably for your home network only.

## Use

1. **Start:** in Package Center, click **Run** on the package.
2. **Open:** choose **Zendure Configurator** in the DSM main menu, click **Open** on the package in Package Center, or go to `http://<IP-of-the-DiskStation>:8787/`.
3. **Set up or update** as described for the [configurator](../readme_EN.md). The remembered Shelly addresses are kept for the next start.
4. **Stop:** in Package Center, click **Stop** on the package. Otherwise it stops by itself after 2 hours.

**Open it by the IP address or the name of the DiskStation**, e.g. `http://192.168.1.20:8787/` or `http://diskstation:8787/` (also `diskstation.local`). The name is the one DSM shows as server name under Control Panel → Network. Through other names, your own domain or QuickConnect the helper refuses uploads ("origin not allowed"). This protects against websites that sneak a foreign name into your home network. Then type the address with the IP by hand. The DiskStation name works from package 3.5.2.

**What the package does not have:** "Install on this computer" is not available. The configurator installs nothing on the DiskStation. The dashboard proxy has its [own package](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_EN.md).

## Update

Download the new `.spk` from the releases page and install it through **Manual Install** as above. The remembered Shelly addresses are kept. Package Center does not report updates. The configurator shows a notice at the top when a new version is available.

## Where the data is stored

The package uses two folders. Both are links from DSM to the volume the package is installed on (usually `volume1`). They are visible only over SSH, not in File Station.

| Folder | Points to | Content | On update | On uninstall |
| --- | --- | --- | --- | --- |
| `/var/packages/zendureconfigurator/target` | `/volume1/@appstore/zendureconfigurator` | program files: `zendure_local_helper.py`, `zendure-multi-configurator_multilang.html` | replaced | deleted |
| `/var/packages/zendureconfigurator/var` | `/volume1/@appdata/zendureconfigurator` | data (table below) | kept | deleted |

| File | Content |
| --- | --- |
| `zendure_helper_config.json` | remembered addresses of the controller and dashboard Shelly (created on the first upload) |
| `start.log`, `helper.pid` | output since the last start, process number (from the start script) |

The helper does not store Shelly passwords. They only apply while it runs.

## Good to know

- **Port:** fixed at 8787. The dashboard proxy uses 8000, both packages get along.
- **Troubleshooting:** in Package Center, **Log** on the package shows the output since the last start, including refused requests.
- **Main menu:** only administrators see the **Zendure Configurator** entry.
