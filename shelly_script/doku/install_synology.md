<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](install_synology_EN.md) · [:fr: Français](install_synology_FR.md)

# Synology

[← zurück zur Installation](installation.md) · [Downloads](downloads.md)

Für die DiskStation gibt es zwei Pakete für DSM 7. Beide installierst du im Paket-Zentrum über **Manuelle Installation**, ohne Terminal.

| Paket | Wofür | läuft | Anleitung |
| --- | --- | --- | --- |
| **Zendure Proxy** (`zendureproxy.spk`) | Dashboard, Zeitplan, Strompreis, Statistik | dauerhaft, startet mit der DiskStation | [Anleitung](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION.md) |
| **Zendure Configurator** (`zendureconfigurator.spk`) | Shellys einrichten und aktualisieren | nur bei Bedarf, stoppt nach 2 Stunden selbst | [Anleitung](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION.md) |

Die Dateien stehen unter [Downloads](downloads.md#programme). Die DiskStation ist ein gutes Gerät für den Dauerbetrieb des Proxys.

## Ohne Paket (DSM 6)

Den Proxy über den Aufgabenplaner starten:

1. **Python prüfen:** `which python3 && python3 --version` (ab 3.8). Fehlt es, im Paketzentrum **Python 3** installieren (Pfad `/var/packages/Python3*/target/bin/python3`).
2. **Dateien ablegen:** `zendure_proxy.py`, `zeitplan.py` und `zendure-dashboard-neu.html` in einen eigenen Ordner, z. B. `/volume1/homes/<benutzer>/zendure` – nicht in den `web`-Ordner.
3. **Aufgabe anlegen:** Systemsteuerung → Aufgabenplaner → Erstellen → **Ausgelöste Aufgabe** → Benutzerdefiniertes Skript. Ereignis **Hochfahren**, Benutzer **root**:

    ```bash
    /bin/python3 /volume1/homes/<benutzer>/zendure/zendure_proxy.py -q
    ```

4. **Starten:** Aufgabe markieren → **Ausführen**. Sie bleibt dauerhaft als „läuft“ stehen.
5. **Firewall:** bei aktiver Firewall Regel für TCP **8000** anlegen.
6. **Einrichten:** `http://<IP-der-Synology>:8000/` aufrufen, weiter mit [Dashboard einrichten](../zendash_watch_API_ZenSDK/dashboard.md#einrichten).

Die Konfigurationsdatei gehört `root`. Nach einem Absturz startet der Aufgabenplaner den Proxy nicht neu; dafür alternativ einen Container im Container Manager nutzen (`python:3-slim`, Ordner als Volume, Port 8000, Neustartrichtlinie „immer“).
