<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](downloads.md) · :gb: **English** · [:fr: Français](downloads_FR.md)

# Downloads

[← back to the start page](../readme_EN.md)

All files of the suite in one place. The links always deliver the **latest version**. Older versions are on the [releases page](https://github.com/surfer1264/Zendure-Stuff/releases).

## Programs

Ready-made programs, no Python needed. You only need the file for your computer.

| What | For | File | Guide |
| --- | --- | --- | --- |
| Helper with configurator | Windows 64-bit (almost all PCs) | [Installer_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe.sha256) | [Windows](install_windows_EN.md) |
| Helper with configurator | Windows 32-bit (older PCs only) | [Installer_smdc-x86.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe.sha256) | [Windows](install_windows_EN.md) |
| Helper with configurator | Mac with Apple Silicon (M1 or newer) | [Installer_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos.sha256) | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) (German) |
| Dashboard proxy | Windows | [Dashboard_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe.sha256) | [Windows](install_windows_EN.md) |
| Dashboard proxy | Mac with Apple Silicon (M1 or newer) | [Dashboard_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos.sha256) | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) (German) |
| Dashboard proxy | Synology with DSM 7 | [zendureproxy.spk](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk.sha256) | [Synology package proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_EN.md) |
| Configurator | Synology with DSM 7, only when needed | [zendureconfigurator.spk](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk.sha256) | [Synology package configurator](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_EN.md) |

**Home Assistant:** the configurator and the dashboard proxy are available as apps from the repository `https://github.com/surfer1264/ha-zendure-apps`, no download needed. Guides (German): [configurator app](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md) · [dashboard app](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md).

**Without a download:** the [web configurator](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) runs directly in the browser. You then upload the script yourself ([web configurator](../Multiconfigurator/readme_EN.md#8-web-configurator)).

## Python version

For Linux, Intel Macs, Raspberry Pi, or if you prefer Python.

- **Easiest:** choose **"Install on this computer"** in the helper. It fetches the files itself and creates start files ([Configurator → Installing on this computer](../Multiconfigurator/readme_EN.md#5-installing-on-this-computer)).
- **Everything in one package:** [zendure_suite.zip](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_suite.zip) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_suite.zip.sha256) – configurator with helper, dashboard proxy, Script Poller, statistics analysis, both Shelly scripts and [zen_konsole](../zen_konsole/readme.md) (German only).
- **Single files** from the folder on GitHub: [Configurator](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/Multiconfigurator) · [Dashboard proxy](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/zendash_watch_API_ZenSDK) · [statistics analysis](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/stat/auswertung) · [zen_konsole](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/zen_konsole). Which files you need is listed under [Configurator → Python without the EXE](../Multiconfigurator/readme_EN.md#7-python-without-the-exe) and [Dashboard → Requirements](../zendash_watch_API_ZenSDK/dashboard_EN.md#requirements).

## Shelly scripts

Only needed if you upload a script to the Shelly **by hand**. With the configurator you don't need these files.

| File | Purpose | Links |
| --- | --- | --- |
| `zerooutput_multi_kvs_mini.js` | controller, to upload to the controller Shelly | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/zerooutput_multi_kvs_mini.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Controller/zerooutput_multi_kvs_mini.js) |
| `zerooutput_multi_kvs_src.js` | controller, readable source | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/zerooutput_multi_kvs_src.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Controller/zerooutput_multi_kvs_src.js) |
| `zendash_watch_mini.js` | zenDash API + watchdog, to upload to the dashboard Shelly | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) |
| `zendash_watch_src.js` | zenDash API + watchdog, readable source | [View](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) |

**View** opens the file on GitHub, **Download** delivers the plain file. If the browser only shows text: right-click → "Save link as …".

## Checking the download

Optional. Every program file has a `.sha256` file (links above). Put it in the same folder as the file.

**Windows (PowerShell)** – output `True` or `False`, use the matching file name:

```powershell
(Get-FileHash .\Installer_smdc.exe -Algorithm SHA256).Hash -eq (Get-Content .\Installer_smdc.exe.sha256).Split(' ')[0]
```

**Mac (Terminal)** and **Linux** (there `sha256sum` instead of `shasum -a 256`):

```bash
shasum -a 256 -c Installer_smdc-macos.sha256
```

`True` or `OK` = fine. `False` or `FAILED` = do **not** run the file, download it again.

## Changes

What changed in each version: [Configurator](../Multiconfigurator/CHANGELOG.md) · [Controller](../Controller/CHANGELOG.md) · [dashboard Shelly](../zendash_watch_API_ZenSDK/CHANGELOG.md) · [dashboard and proxy](../zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md).
