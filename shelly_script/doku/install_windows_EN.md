<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_windows.md) · :gb: **English** · [:fr: Français](install_windows_FR.md)

# Windows

[← back to installation](installation_EN.md) · [Downloads](downloads_EN.md)

For Windows, the helper and the dashboard proxy are ready-made programs (EXE), without Python and without installation.

## Helper with configurator

1. Download the file: [Installer_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) (64-bit, fits almost all PCs) or [Installer_smdc-x86.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) (only older 32-bit Windows).
2. Start it with a **double-click**. The file is not signed, Windows warns with "Windows protected your PC": **"More info" → "Run anyway"**.
3. The browser opens the configurator at `http://127.0.0.1:8787`. Continue with [Setting up the Shellys](shellys_einrichten_EN.md).

Good to know:

- Keep the helper window open while setting up or updating. To stop: close the window or `Ctrl+C`.
- The helper can only be reached from this computer, not from the network.
- After an upload it only remembers the **IP addresses** of the two Shellys. Shelly passwords stay in memory only until it is closed.

## Dashboard proxy

1. Download the file: [Dashboard_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe).
2. Put it into a **folder of its own with write access**, e.g. `C:\Users\<name>\zendure\` – not under `C:\Program Files`.
3. Start it with a **double-click**, SmartScreen as above. Keep the console window open.
4. Windows firewall on first start: **"Allow access"** (private network). Then the dashboard can also be reached from your phone.
5. The browser opens the setup page: continue with [Setting up the dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md#setting-up).

To stop: close the console window or `Ctrl+C`. Start options such as `-q` (quiet) work when you start the program from a console: [Start options](../zendash_watch_API_ZenSDK/dashboard_EN.md#start-options).

For schedule, electricity price and statistics the proxy must run around the clock. If the PC is not always on, use another device for this: [Installation → What must run when](installation_EN.md#what-must-run-when).

## Without the EXE

If you prefer Python or automatic updates: choose **"Install on this computer"** in the helper, see [Python](install_python_EN.md). Checking the download: [Downloads](downloads_EN.md#checking-the-download).
