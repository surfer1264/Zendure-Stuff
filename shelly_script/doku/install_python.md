<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](install_python_EN.md) · [:fr: Français](install_python_FR.md)

# Python (Windows, Linux, Mac, Raspberry Pi)

[← zurück zur Installation](installation.md) · [Downloads](downloads.md)

Helfer und Dashboard-Proxy als Python-Scripte. Für Rechner, auf denen die fertigen Programme nicht laufen (Linux, Mac mit Intel, Raspberry Pi), und für alle, die automatische Updates wollen.

**Voraussetzung:** Python 3.8 oder neuer ([python.org](https://www.python.org/downloads/)). Weitere Pakete sind nicht nötig. Unter Windows heißt der Befehl oft `python` oder `py` statt `python3`.

## Am einfachsten: „Auf diesem Rechner installieren“

Läuft der Helfer schon (als EXE, Mac-Programm oder Python-Script wie unten), holt er alle Python-Teile selbst: Startdialog → **„Auf diesem Rechner installieren“**, Teile ankreuzen, Zielordner wählen. Er legt Start-Dateien an (`start_configurator`, `start_dashboard`, `start_auto_update`) und aktualisiert später mit [`auto_update.py --suite`](../Multiconfigurator/readme.md#9-auto-update-auto_updatepy). Einzelheiten: [Configurator → Auf diesem Rechner installieren](../Multiconfigurator/readme.md#5-auf-diesem-rechner-installieren).

## Helfer von Hand starten

`zendure_local_helper.py` und `zendure-multi-configurator_multilang.html` ([Downloads → Python-Fassung](downloads.md#python-fassung)) in einen Ordner legen, dort ein Terminal öffnen:

```bash
python3 zendure_local_helper.py
```

Das Fenster offen lassen, beenden mit `Strg+C`. Auf einem Rechner mit Bildschirm öffnet sich der Browser automatisch, weiter mit [Shellys einrichten](shellys_einrichten.md).

**Ohne Bildschirm** (Raspberry Pi, Server): Der Helfer nimmt nur Anfragen vom selben Gerät an. Vom PC aus per SSH-Tunnel verbinden und dann im Browser des PCs `http://127.0.0.1:8787` öffnen:

```bash
ssh -L 8787:127.0.0.1:8787 benutzer@<IP-des-Geräts>
ZENDURE_HELPER_NO_BROWSER=1 python3 zendure_local_helper.py
```

## Dashboard-Proxy von Hand starten

Diese Dateien aus dem [Ordner auf GitHub](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/zendash_watch_API_ZenSDK) in einen Ordner legen:

- `zendure_proxy.py` – Proxy
- `zendure-dashboard-neu.html` – Dashboard-Seite, im selben Ordner oder eine Ebene höher
- optional `zeitplan.py` ([Zeitplan](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md)), `preise.py` ([Strompreis](../zendash_watch_API_ZenSDK/dashboard_strompreis.md)), `ts_bridge.py` (ThingSpeak/ThingsBoard), `statistik.py` ([Berichtsstatistik](../zendash_watch_API_ZenSDK/dashboard.md#berichtsstatistik), dazu der Ordner `stat/auswertung`), `konsole.py` ([Speicherkonsole](../zendash_watch_API_ZenSDK/dashboard.md#speicherkonsole), dazu `zen_konsole/zen_konsole.py`)

Einfacher ist es mit dem Paket [zendure_suite.zip](downloads.md#python-fassung) oder „Auf diesem Rechner installieren“, da ist alles dabei.

Im Ordner ein Terminal öffnen:

```bash
python3 zendure_proxy.py
```

Das Fenster bleibt offen, beenden mit `Strg+C`. Die Startübersicht zeigt die gefundene Dashboard-Seite, den Speicherort der Konfiguration und unter **Im Netz** die Adresse für andere Geräte, z. B. `http://<Proxy-IP>:8000/`. Weiter mit [Dashboard einrichten](../zendash_watch_API_ZenSDK/dashboard.md#einrichten). Optionen wie `-q` (leise): [Startoptionen](../zendash_watch_API_ZenSDK/dashboard.md#startoptionen).

## Dauerbetrieb und Updates

- Für Zeitplan, Strompreis und Statistik muss der Proxy rund um die Uhr laufen, z. B. auf einem Raspberry Pi. Den Start beim Hochfahren richtest du mit den Mitteln deines Systems ein (Aufgabenplanung, cron `@reboot`, systemd).
- Updates ohne Browser, z. B. jede Woche: [Auto-Update](../Multiconfigurator/readme.md#9-auto-update-auto_updatepy).
- Synology ohne Paket (DSM 6): [Synology → Ohne Paket](install_synology.md#ohne-paket-dsm-6).
