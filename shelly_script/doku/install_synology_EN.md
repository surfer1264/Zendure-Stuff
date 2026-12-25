<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_synology.md) · :gb: **English** · [:fr: Français](install_synology_FR.md)

# Synology

[← back to installation](installation_EN.md) · [Downloads](downloads_EN.md)

There are two packages for DSM 7 on the DiskStation. You install both in Package Center via **Manual Install**, without a terminal.

| Package | For | runs | Guide |
| --- | --- | --- | --- |
| **Zendure Proxy** (`zendureproxy.spk`) | dashboard, schedule, electricity price, statistics | permanently, starts with the DiskStation | [Guide](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_EN.md) |
| **Zendure Configurator** (`zendureconfigurator.spk`) | setting up and updating the Shellys | only when needed, stops by itself after 2 hours | [Guide](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_EN.md) |

The files are under [Downloads](downloads_EN.md#programs). The DiskStation is a good device for running the proxy permanently.

## Without a package (DSM 6)

Start the proxy via Task Scheduler:

1. **Check Python:** `which python3 && python3 --version` (3.8 or newer). If missing, install **Python 3** in Package Center (path `/var/packages/Python3*/target/bin/python3`).
2. **Place the files:** `zendure_proxy.py`, `zeitplan.py` and `zendure-dashboard-neu.html` in a folder of their own, e.g. `/volume1/homes/<user>/zendure` – not in the `web` folder.
3. **Create a task:** Control Panel → Task Scheduler → Create → **Triggered Task** → User-defined script. Event **Boot-up**, user **root**:

    ```bash
    /bin/python3 /volume1/homes/<user>/zendure/zendure_proxy.py -q
    ```

4. **Start:** select the task → **Run**. It stays shown as "running".
5. **Firewall:** if the firewall is active, add a rule for TCP **8000**.
6. **Set up:** open `http://<IP-of-the-Synology>:8000/`, continue with [Setting up the dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md#setting-up).

The configuration file belongs to `root`. After a crash, Task Scheduler does not restart the proxy; alternatively use a container in Container Manager (`python:3-slim`, folder as volume, port 8000, restart policy "always").
