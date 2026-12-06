<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](termux.md) · :gb: **English** · [:fr: Français](termux_FR.md)

# Running the proxy permanently on an old Android phone (Termux)

[← back to the dashboard](dashboard_EN.md)

> **Source and thanks:** This guide was written by **[@romualdcz](https://github.com/romualdcz)**. He published it in the GitHub discussion **[#170 "Proxy auf Pixel 3a 24/7 als Server"](https://github.com/surfer1264/Zendure-Stuff/discussions/170)** (3 Dec 2026) and runs it himself with three SolarFlow 2400 AC+. Thank you!
>
> The content was taken over unchanged, as of his version 2 (12/2026) with log recording and daily statistics. What the suite added is marked as **Addition**. The author tested it on a Google Pixel 3a with LineageOS (Android 15) and a Fritz!Box. Other phones and routers work similarly, but their menus are named differently.

A retired phone without a SIM card uses little power and can run the dashboard proxy around the clock, record the Controller log and evaluate the statistics every night – without a PC, Home Assistant or NAS.

## Overview

| Part | Task |
| --- | --- |
| **Controller Shelly** | controls the batteries locally without the cloud and supplies the log for the statistics |
| **Dashboard Shelly** | provides the data for the dashboard |
| **Android phone** (here Pixel 3a with LineageOS, no SIM) | low-power mini server in the home network: proxy with dashboard (`zendure_proxy.py`), log recording ([log grabber](../Script_poller/readme.md)) and nightly [analysis](../stat/auswertung/readme.md) |
| **Fritz!Box** | fixed addresses in the home network and encrypted access from outside via WireGuard VPN |

The commands below contain placeholders: replace `<IP-Controller-Shelly>`, `<IP-Dashboard-Shelly>` and `<IP-Handy>` (phone) with your own addresses.

## 1. Prepare the phone and the Shellys

**Install apps from F-Droid:**

- **Termux** – terminal with software packages
- **Termux:Boot** – runs scripts at startup. Tap it once after installing.

**Settings in Android or LineageOS:**

- **Battery protection:** Settings → Battery → charging control, limit to **80 %**.
- **Power management:** Settings → Apps → Termux and Termux:Boot → Battery to **Unrestricted**.
- **Autostart:** Settings → Apps → Termux and Termux:Boot → "Display over other apps" to **Allow**.
- **Screen lock:** Settings → Security → Screen lock to **None**, so the phone runs again right after a power cut.

**Enable log recording on the Controller Shelly:** open `http://<IP-Controller-Shelly>` in a browser → Settings → Debug → switch on **Enable WebSocket debug**. Or with a command:

```bash
curl -X POST -d '{"id":1,"method":"Sys.SetConfig","params":{"config":{"debug":{"websocket":{"enable":true}}}}}' http://<IP-Controller-Shelly>/rpc
```

> **Addition:** The original command says `"ws"`. The Shelly expects `"websocket"`.

## 2. Install packages and the suite in Termux

```bash
# 1. Add the TUR package source (provides ready-made pandas for Android)
cat << 'EOF' > /data/data/com.termux/files/usr/etc/apt/sources.list.d/tur.sources
Components: tur tur-on-device tur-continuous
Signed-By: /data/data/com.termux/files/usr/etc/apt/trusted.gpg.d/tur.gpg
Suites: tur-packages
Types: deb
URIs: https://tur.kcubeterm.com
EOF

# 2. Install system and Python packages
pkg update && pkg upgrade -y
pkg install -y python python-pandas python-numpy git cronie
pip install websocket-client

# 3. Get the repository with Git (makes later updates easy)
cd ~
git clone https://github.com/surfer1264/Zendure-Stuff.git ~/zendure/Zendure-Stuff-main

# 4. Create the folder for the statistics logs
mkdir -p ~/zendure/Zendure-Stuff-main/shelly_script/stat
```

`pandas` and `numpy` are only needed by the statistics (`analyse.py`), `websocket-client` only by the log grabber. The proxy itself needs nothing but Python.

> **Addition:** The original also installs `requests`. None of the programs uses it, it can be left out.

## 3. Set up the proxy and the log grabber

Both settings files are listed in `.gitignore`. Updates with Git (step 5) leave them unchanged.

**A) Dashboard proxy:**

```bash
cat << 'EOF' > ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy_config.json
{
  "shelly_ip": "<IP-Dashboard-Shelly>",
  "shelly_script_id": 1
}
EOF
```

`shelly_script_id` is the number of the script on the Dashboard Shelly (in the Shelly web interface under Scripts).

> **Addition:** You can also skip this step. If the file is missing, the dashboard opens the setup page on the first visit; enter address and script there.

**B) Log grabber for the Controller Shelly:**

```bash
cat << 'EOF' > ~/zendure/Zendure-Stuff-main/shelly_script/Script_poller/config.json
{
  "shelly_ip": "<IP-Controller-Shelly>",
  "target_script_ids": [1],
  "only_script_logs": true,
  "log_to_file": true,
  "log_file_path": "/data/data/com.termux/files/home/zendure/Zendure-Stuff-main/shelly_script/stat/shelly_debug.log",
  "separate_log_files": false,
  "daily_log_rotation": true,
  "show_script_prefix": true,
  "auto_reconnect": true,
  "reconnect_delay": 5,
  "script_fd_base": 100,
  "show_fd_debug": false
}
EOF
```

`target_script_ids` is the number of the Controller script. The log grabber writes one file `shelly_debug_<YYMMDD>.log` per day into `shelly_script/stat`. That is exactly where the analysis looks.

## 4. Automatic start and daily analysis

**A) Boot script** – starts cron, proxy and log grabber. The wake lock keeps CPU and Wi-Fi awake:

```bash
mkdir -p ~/.termux/boot
cat << 'EOF' > ~/.termux/boot/start-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
sleep 15

# 1. Cron for the nightly analysis
pgrep -x crond >/dev/null || crond

# 2. Dashboard proxy
cd ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK
python zendure_proxy.py -q --no-browser > ~/zendure.log 2>&1 &

# 3. Log grabber (recording around the clock)
cd ~/zendure/Zendure-Stuff-main/shelly_script/Script_poller
python shelly_log_grabber.py > ~/grabber.log 2>&1 &
EOF
chmod +x ~/.termux/boot/start-zendure.sh
```

> **Addition:** The options `-q --no-browser` are new compared to the original. `-q` omits the access log so that `~/zendure.log` does not grow. Startup message, errors and schedule are still written to it. `--no-browser` does not try to open a browser on the phone. More under [Start options](dashboard_EN.md#start-options).

**B) Analysis every night at 01:05:**

```bash
(crontab -l 2>/dev/null; echo "5 1 * * * python /data/data/com.termux/files/home/zendure/Zendure-Stuff-main/shelly_script/stat/auswertung/analyse.py >> ~/analyse.log 2>&1") | crontab -
```

`analyse.py` reads the logs from `shelly_script/stat` and creates the report. A day counts once at least 22 hours are recorded, so daily values only appear after the first full day. Several batteries are evaluated individually and as a total.

## 5. Update script

Fetches the new version with Git in a few seconds. Settings, schedule and logs are kept:

```bash
cat << 'EOF' > ~/update-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
cd ~/zendure/Zendure-Stuff-main || exit 1
pkill -f zendure_proxy.py
pkill -f shelly_log_grabber.py
git fetch origin
git reset --hard origin/main
sh ~/.termux/boot/start-zendure.sh
echo "Update abgeschlossen!"
EOF
chmod +x ~/update-zendure.sh
```

> **Addition:** `git reset --hard` only overwrites files that belong to the repository. Your own files such as settings, schedule, calibration state and logs stay. Your own changes to files of the suite are lost, however.
>
> **Switching from version 1 of this guide (installation via ZIP):** `git clone` needs an empty target folder. First stop the proxy and rename the old folder:
>
> ```bash
> pkill -f zendure_proxy.py
> mv ~/zendure ~/zendure-alt
> ```
>
> Then set up from step 2. If you already use `~/zendure-daten` with `ZENDURE_DATA_DIR`, carry the line `export ZENDURE_DATA_DIR=~/zendure-daten` over into the new boot script before `cd …`. Setup and schedule are then kept, and step 3 A is not needed. Once everything runs, `~/zendure-alt` can go.

## 6. Fritz!Box and access from outside

1. **Fixed addresses:** On `http://fritz.box` under Home Network → Network, switch on **"Always assign this network device the same IPv4 address"** for the phone, both Shellys and all batteries.
2. **Wi-Fi devices among each other:** Under Wi-Fi → Security → Further security settings, tick **"The active Wi-Fi devices shown below may communicate with each other"**.
3. **WireGuard VPN:** Under Internet → Permit Access → VPN (WireGuard), create a single-device connection and scan the QR code with the WireGuard app on your own phone.
4. **Open** – at home and via VPN:
    - **Dashboard:** `http://<IP-Handy>:8000/`. In the phone browser use "Add to home screen" to place it as an app icon.
    - **Statistics report:** at the bottom of the dashboard via "Analysis: log report" or directly `http://<IP-Handy>:8000/bericht_zendure`.

> **Addition:** Do not expose port 8000 to the internet via port forwarding. The proxy has no login. From outside, only access it via the VPN.

## 7. Important commands

- **Install an update:** `sh ~/update-zendure.sh`
- **Start manually:** `sh ~/.termux/boot/start-zendure.sh`
- **Stop:** `pkill -f zendure_proxy.py; pkill -f shelly_log_grabber.py`
- **Calculate statistics now:** `python ~/zendure/Zendure-Stuff-main/shelly_script/stat/auswertung/analyse.py`
- **View logs:** `cat ~/zendure.log` · `cat ~/grabber.log` · `cat ~/analyse.log`
