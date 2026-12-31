<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](INSTALLATION_EN.md) · [:fr: Français](INSTALLATION_FR.md)

# Dashboard-Proxy als Synology-Paket

[← zurück zu Dashboard einrichten und bedienen](../dashboard.md#installation) · [Als App in Home Assistant](../HA_zendure_proxy/INSTALLATION.md)

Auf einer DiskStation mit DSM 7 läuft der Proxy als eigenes Paket: Installation im Paket-Zentrum, Start beim Hochfahren, Start und Stopp per Knopf. Dashboard, Zeitplan, Strompreis und Berichtsstatistik sind dieselben wie in der Home-Assistant-App. Neu ab 8.10.2, geprüft auf einer DS218 (ARM, DSM 7).

## Voraussetzungen

- **DSM 7.0 oder neuer**, jedes Modell. Das Paket ist reines Python und läuft auf ARM (z. B. DS218, DS220j) und Intel.
- **Python 3:** DSM 7 bringt Python 3.8 mit, das reicht. Ist im Paket-Zentrum **Python 3.9** oder **Python 3.11** installiert, nimmt das Paket dieses.
- Script [zenDash-API + Watchdog](../readme.md) auf dem Dashboard-Shelly mit **`api.enabled: true`**.

## Installieren

1. **Paket herunterladen:** 👉 [`zendureproxy.spk`](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk) (immer die neueste Version, auch auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest)). Die Version zeigt DSM beim Installieren an.
2. **Paket-Zentrum** öffnen → **Manuelle Installation** → Datei auswählen → **Weiter**.
3. DSM meldet, dass das Paket nicht von Synology stammt. **Fortfahren** bzw. **Ich stimme zu**. Lehnt DSM ab: Paket-Zentrum → **Einstellungen** → **Allgemein** → **Vertrauensebene** → **Jeder Herausgeber**, dann Schritt 2 wiederholen.
4. **Paket finden und starten:** Erscheint das Paket nicht gleich unter **Installiert**, die DSM-Seite im Browser neu laden (F5). Steht es auf „Angehalten“, beim Paket auf **Ausführen** klicken. Danach startet es bei jedem Hochfahren von selbst.
5. **Einrichten:** im DSM-Hauptmenü **Zendure Dashboard** wählen, im Paket-Zentrum beim Paket auf **Öffnen** klicken oder `http://<IP-der-DiskStation>:8000/` aufrufen. Den Eintrag im Hauptmenü und den Knopf **Öffnen** gibt es ab Paket-Version 8.10.2-2 (so zeigt sie DSM an). Beim ersten Aufruf erscheint die Einrichtungsseite: **Shelly-IP** (des Dashboard-Shellys) und **Script-ID** eintragen, **„Speichern & testen“**.

**Firewall:** Ist die Firewall der DiskStation an, eine Regel für TCP **8000** anlegen (Systemsteuerung → Sicherheit → Firewall).

## Bedienen

- **Start/Stopp:** im Paket-Zentrum beim Paket. Beim Stopp sichert der Proxy Protokoll und Berichtsstatistik.
- **Nach einem Absturz** zeigt das Paket-Zentrum „Angehalten“. Dann einmal **Ausführen** klicken.
- **Berichtsstatistik:** im Dashboard im Menü **Ansicht** unter **Berichtsstatistik** einschalten ([mehr dazu](../dashboard.md#berichtsstatistik)). Der Bericht entsteht jede Nacht um 00:20 auf der DiskStation, ohne Rechner.

## Aktualisieren

Neue `.spk` von der Releases-Seite laden und wie oben über **Manuelle Installation** installieren. Einstellungen, Zeitplan, Statistik und Protokoll bleiben erhalten. Das Paket-Zentrum meldet keine Updates; das Dashboard zeigt unten „⬆ Update … verfügbar“, wenn es eine neue Version gibt.

## Wo die Daten liegen

Das Paket nutzt zwei Ordner. Beide sind Verweise von DSM auf das Volume, auf dem das Paket installiert ist (meist `volume1`). Sie sind nur per SSH sichtbar, nicht in der File Station.

| Ordner | Verweist auf | Inhalt | Bei Update | Bei Deinstallation |
| --- | --- | --- | --- | --- |
| `/var/packages/zendureproxy/target` | `/volume1/@appstore/zendureproxy` | Programmdateien | ersetzt | gelöscht |
| `/var/packages/zendureproxy/var` | `/volume1/@appdata/zendureproxy` | Daten (Tabelle unten) | bleibt | gelöscht |

**Programmdateien** in `target`: `zendure_proxy.py`, `ts_bridge.py`, `zeitplan.py`, `preise.py`, `statistik.py`, `konsole.py`, `zen_konsole.py`, `zendure-dashboard-neu.html` und im Unterordner `auswertung/` die Log-Auswertung (`analyse.py`, `bericht.py`, `analyse_config.json`, `zendure_fonts.css`).

**Daten** in `var` (eine Datei entsteht erst, wenn die Funktion genutzt wird):

| Datei / Ordner | Inhalt |
| --- | --- |
| `zendure_proxy_config.json` | Einrichtung: Adresse und Script-ID des Dashboard-Shellys |
| `zendure_einspeisung_config.json` | zusätzliche Einspeisung im Energiefluss (bis zu vier Shellys ab 9.2.0, z. B. Balkonkraftwerk) |
| `zendure_thingspeak_config.json`, `zendure_thingsboard_config.json` | Statistik-Upload (enthalten die Schlüssel bzw. Tokens) |
| `zendure_schedule_config.json` | Zeitplan |
| `zendure_minsoc_state.json`, `zendure_calib_state.json`, `zendure_coldkick_state.json`, `zendure_preis_schalten.json` | Zustand von Reserve je Monat, Kalibrierung, Kälte-Weckruf und Schalten nach Preis |
| `zendure_preise_config.json` | Einstellungen Strompreis |
| `zendure_prices.json`, `zendure_preise_probelauf.json` | Preise (Zwischenspeicher) und Entscheidungslog (14 Tage) |
| `zendure_statistik_config.json` | Schalter der Berichtsstatistik |
| `statistik/logs/shelly_debug_JJMMTT.log.gz` | Controller-Log, eine Datei pro Tag, 60 Tage |
| `statistik/bericht.html`, `statistik/*.csv`, `statistik/cache/` | Bericht, Tageswerte und Zwischenspeicher der Auswertung |
| `zendure_versions_cache.json` | zuletzt gefundene Versionen auf GitHub (Update-Hinweis) |
| `zendure_proxy.log` | Protokoll des Proxys (rund 1000 Zeilen, höchstens 14 Tage) |
| `start.log`, `proxy.pid` | Ausgabe des letzten Starts, Prozessnummer (vom Start-Skript) |

Alle Dateien gehören dem Paket-Benutzer `zendureproxy`. Zum Ansehen per SSH: `sudo ls -la /var/packages/zendureproxy/var/`.

**Sichern:** Wer die Einstellungen sichern will, kopiert die `zendure_*.json` per SSH, z. B. `sudo cp /var/packages/zendureproxy/var/zendure_*.json /volume1/homes/<benutzer>/`. Die Dateien mit ThingSpeak- oder ThingsBoard-Schlüsseln nicht weitergeben.

**Beim Deinstallieren löscht DSM den Datenordner.** Wer die Einstellungen behalten will, aktualisiert statt neu zu installieren.

## Umstieg vom Aufgabenplaner

Lief der Proxy bisher über den Aufgabenplaner ([alte Anleitung](../../doku/install_synology.md#ohne-paket-dsm-6)):

1. Die Aufgabe im Aufgabenplaner **beenden und deaktivieren**. Sonst ist Port 8000 belegt und das Paket startet nicht.
2. Paket installieren wie oben und neu einrichten.
3. Optional die alten Einstellungen übernehmen (per SSH, als Administrator):

    ```bash
    sudo cp /volume1/homes/<benutzer>/zendure/zendure_*.json /var/packages/zendureproxy/var/
    sudo chown zendureproxy:zendureproxy /var/packages/zendureproxy/var/zendure_*.json
    ```

    Danach das Paket im Paket-Zentrum stoppen und wieder starten.

Die Berichtsstatistik ersetzt auch eine eigene Aufgabe für `analyse.py`. Bitte nur eins von beiden betreiben.

## Gut zu wissen

- **Uhrzeit:** Mit dem Python von DSM (3.8) rechnet der Strompreis mit der Uhrzeit der DiskStation. Zeitzone in DSM daher richtig einstellen (Systemsteuerung → Regionale Optionen).
- **Port:** fest 8000.
- **Fehlersuche:** im Paket-Zentrum beim Paket **Protokoll** zeigt die Ausgabe des letzten Starts. Das Protokoll des Proxys selbst lädt die Seite [Diagnose](../dashboard.md#wenn-es-nicht-klappt) herunter.
