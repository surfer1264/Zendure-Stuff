<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](termux.md) · :gb: **English** · [:fr: Français](termux_FR.md)

# Running the proxy permanently on an old Android phone (Termux)

[← back to the dashboard](dashboard_EN.md)

> **Source and thanks:** This guide was written by **[@romualdcz](https://github.com/romualdcz)**. He published it in the GitHub discussion **[#170 "Proxy auf Pixel 3a 24/7 als Server"](https://github.com/surfer1264/Zendure-Stuff/discussions/170)** (3 Dec 2026) and runs it himself with three SolarFlow 2400 AC+. Thank you!
>
> The content was taken over unchanged. What the suite added is marked as **Addition**. The author tested it on a Google Pixel 3a with LineageOS (Android 15) and a Fritz!Box. Other phones and routers work similarly, but their menus are named differently.

A retired phone without a SIM card uses little power and can run the dashboard proxy around the clock – without a PC, Home Assistant or NAS.

## Overview

- **Controller and dashboard Shelly** control the batteries locally without cloud and provide the data.
- **Android phone** (here Pixel 3a with LineageOS, no SIM) runs as a low-power mini server on the home network. It runs the proxy (`zendure_proxy.py`) including the dashboard.
- **Fritz!Box** gives the phone a fixed address on the home network and provides encrypted access from outside via WireGuard VPN.

## 1. Prepare the phone for permanent operation

**Install apps from F-Droid:**

- **Termux** – terminal with program packages
- **Termux:Boot** – runs scripts at boot. Tap it once after installing.

**Android / LineageOS settings:**

- **Battery protection:** Settings → Battery → limit charging control to **80 %**.
- **Power management:** Settings → Apps → Termux and Termux:Boot → battery **Unrestricted**.
- **Autostart:** Settings → Apps → Termux and Termux:Boot → "Display over other apps" **Allow**.
- **Screen lock:** Settings → Security → screen lock **None**, so the phone is unlocked right after a reboot.

## 2. Install proxy and dashboard in Termux

In Termux enter:

```bash
pkg update && pkg upgrade -y
pkg install python unzip curl -y
curl -L https://github.com/surfer1264/Zendure-Stuff/archive/refs/heads/main.zip -o zendure.zip
unzip zendure.zip -d ~/zendure
```

The proxy is then in `~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK`. It only needs Python, no further packages.

> **Addition:** Create a separate folder for setup and schedule:
>
> ```bash
> mkdir -p ~/zendure-daten
> ```
>
> Without it the proxy stores the Shelly address, cloud keys, schedule and calibration state next to the script – that is in `~/zendure`. The update in step 5 deletes that folder and everything would be gone. The boot script below points the proxy to the separate folder with `ZENDURE_DATA_DIR`.

## 3. Start automatically after a reboot (Termux:Boot)

Create a boot script with wake lock. The wake lock keeps CPU and Wi-Fi awake:

```bash
mkdir -p ~/.termux/boot
cat << 'EOF' > ~/.termux/boot/start-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
sleep 15
export ZENDURE_DATA_DIR=~/zendure-daten
cd ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK
python zendure_proxy.py -q --no-browser > ~/zendure.log 2>&1 &
EOF
chmod +x ~/.termux/boot/start-zendure.sh
```

> **Addition:** The line `export ZENDURE_DATA_DIR=…` and the options `-q --no-browser` are new compared to the original. `-q` leaves out the access log so `~/zendure.log` doesn't grow. Start message, errors and schedule are still in it. `--no-browser` doesn't try to open a browser on the phone. More under [Start options](dashboard_EN.md#start-options).

**Useful commands:**

- Show the log: `cat ~/zendure.log`
- Start by hand: `sh ~/.termux/boot/start-zendure.sh`
- Stop: `pkill -f zendure_proxy.py`

## 4. Fritz!Box and access from outside

1. **Fixed address:** On `http://fritz.box` under Home Network → Network → the phone, enable **"Always assign this network device the same IPv4 address"**.
2. **Wi-Fi devices among each other:** Under Wi-Fi → Security → Further security settings, tick **"The active Wi-Fi devices shown below may communicate with each other"**.
3. **WireGuard VPN:** Under Internet → Permit Access → VPN (WireGuard), create a single-device connection and scan the QR code with the WireGuard app on your own phone.
4. **Open** – at home and via VPN: `http://<address-of-the-phone>:8000/`. Add it to the home screen in the phone's browser as an app icon. On the first visit, set it up as described under [Start as a Python process](dashboard_EN.md#start-as-a-python-process), step 4.

> **Addition:** Don't expose port 8000 to the internet with port forwarding. The proxy has no login. From outside, only access it through the VPN.

## 5. Updates

When a new version is out, these commands in Termux are enough:

```bash
pkill -f zendure_proxy.py
rm -rf ~/zendure ~/zendure.zip
curl -L https://github.com/surfer1264/Zendure-Stuff/archive/refs/heads/main.zip -o zendure.zip
unzip zendure.zip -d ~/zendure
sh ~/.termux/boot/start-zendure.sh
```

> **Addition:** Setup, schedule and calibration state are kept because they are in `~/zendure-daten` (step 2).
>
> **Already set up without `~/zendure-daten`?** Before the first update, copy the files to the separate folder and adjust the boot script as in step 3:
>
> ```bash
> mkdir -p ~/zendure-daten
> cp ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK/zendure_*.json ~/zendure-daten/
> ```
>
> Afterwards the start message in the log is the quickest check: it names the versions, and the dashboard doesn't ask for the Shelly address again.
