<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# simplemon – Logger für Zendure-Speicher

simplemon liest einen oder mehrere Zendure-Speicher samt Akkupacks jede Minute aus und schreibt die Werte mit. Es ist ein einzelnes Python-Script und braucht weder Shelly noch die übrige Suite. Es **steuert nichts** und schreibt nichts auf die Speicher.

## Was simplemon macht

- Fragt jeden Speicher über die lokale zenSDK-Schnittstelle ab (`GET /properties/report`), alle gleichzeitig. Ein Speicher, der nicht antwortet, hält die anderen nicht auf.
- Liest auf Wunsch zusätzlich die Netzleistung von einem Smartmeter.
- Rechnet Temperaturen in °C, Spannungen in V und Prozentwerte in % um.
- Schreibt die Werte in Datenbank, CSV und/oder ThingsBoard.

Gedacht für einen Rechner, der im Heimnetz durchläuft, z. B. NAS oder Raspberry Pi. Ausgewertet wird mit eigenen Werkzeugen, etwa einem SQLite-Browser oder Excel. Für Regelung, Dashboard und Meldungen gibt es die [Suite](../readme.md).

## Was simplemon liefert

| Ausgabe | Datei / Ziel | Standard | Besonderheit |
|---|---|---|---|
| **Datenbank** (SQLite) | `zendure_log.db` | an | Tabellen `device`, `packs`, `site`. Alte Zeilen werden nach `RETENTION_DAYS` gelöscht |
| **CSV** | `zendure_log.csv`, `zendure_packs.csv`, `zendure_site.csv` | an | für Excel: Semikolon, Dezimalkomma, Einheit im Spaltenkopf. Wächst unbegrenzt |
| **ThingsBoard** | dein ThingsBoard-Server | aus | je Solarflow und je Akkupack ein Gerät mit eigenem Token |

Jede Ausgabe lässt sich einzeln ein- und ausschalten, eine muss an sein.

## Starten

1. **Python 3** installieren. Zusatzpakete braucht es nicht.
2. **Dateien** in einen Ordner legen:

    | Datei | Wofür | Links |
    |---|---|---|
    | `zendure_logger.py` | das Programm | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/simplemon/zendure_logger.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/simplemon/zendure_logger.py) |
    | `config.py` | Vorlage der Einstellungen | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/simplemon/config.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/simplemon/config.py) |
    | `simplemon.cmd` | Start unter Windows (optional) | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/simplemon/simplemon.cmd) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/simplemon/simplemon.cmd) |

    Öffnet der Browser eine Datei nur als Text: Rechtsklick → „Link speichern unter …“.

3. **`config.py` kopieren** als `config_local.py` in denselben Ordner.
4. In `config_local.py` bei `DEVICES` **Name und Adresse jedes Speichers** eintragen:

    ```python
    DEVICES = [
        {"name": "SF800 Pro", "url": "http://192.168.x.x/properties/report"},
        {"name": "SF800",     "url": "http://192.168.x.y/properties/report"},
    ]
    ```

    Akkupacks musst du nicht eintragen, simplemon findet sie im Report. Der Name muss eindeutig sein.

5. **Starten:** `python3 zendure_logger.py`, unter Windows auch Doppelklick auf `simplemon.cmd`. Beenden mit Strg+C.

Die Startmeldung nennt Version, Einstellungsdatei, Zahl der Speicher und die Ausgaben. Danach meldet die Konsole jede Runde, mit `QUIET = True` nur noch Fehler.

### Geht es mit den Standardeinstellungen?

Ja. Nötig sind nur die Adressen in `DEVICES`. Mit allem anderen unverändert schreibt simplemon jede Minute (jeweils bei Sekunde 50) in Datenbank und CSV und hält in der Datenbank die letzten 31 Tage. Smartmeter und ThingsBoard sind aus.

Gibt es `config_local.py`, liest simplemon nur diese Datei, sonst `config.py`. Bei einem Update ersetzt du nur `zendure_logger.py`, deine Einstellungen bleiben.

## Was du anpassen kannst

- **Takt:** `POLL_INTERVAL` (Sekunden, Standard 60).
- **Ausgaben:** `WRITE_DB`, `WRITE_CSV`, `WRITE_TB` ein- oder ausschalten.
- **Aufbewahrung:** `RETENTION_DAYS` – wie viele Tage die Datenbank behält, 0 = alles behalten.
- **Konsole:** `QUIET = True` zeigt nur Start- und Fehlermeldungen.
- **Smartmeter:** `USE_SMARTMETER = True` und Typ und Adresse eintragen, siehe [Smartmeter](#smartmeter).
- **ThingsBoard:** `WRITE_TB = True` und Tokens eintragen, siehe [ThingsBoard](#thingsboard).

## Technik: Welche Daten gespeichert werden

Gespeichert wird eine Auswahl aus dem Report. Datenbank und CSV enthalten dieselben Werte. Felder, die ein Modell nicht liefert (z. B. Offgrid beim SolarFlow 800), bleiben leer.

| Tabelle / CSV | eine Zeile je | Felder |
|---|---|---|
| `device` / `zendure_log.csv` | Runde und Speicher | `ts`, `dt`, `name`, `hub_sn`, `dev_ts` (Zeit laut Gerät), `product`, `version` (Report-Version) und aus `properties`: `electricLevel`, `packInputPower`, `outputPackPower`, `outputHomePower`, `gridInputPower`, `solarInputPower`, `solarPower1`–`4`, `packState`, `packNum`, `hyperTmp`, `heatState`, `BatVolt`, `outputLimit`, `inputLimit`, `socSet`, `minSoc`, `socLimit`, `socStatus`, `acMode`, `gridReverse`, `chargeMaxLimit`, `inverseMaxPower`, `gridOffPower`, `gridOffMode`, `faultLevel`, `rssi`, `is_error` |
| `packs` / `zendure_packs.csv` | Runde und Akkupack | `ts`, `dt`, `name`, `hub_sn`, `packIndex` und aus `packData`: `sn`, `packType`, `softVersion`, `socLevel`, `state`, `power`, `maxTemp`, `totalVol`, `batcur`, `maxVol`, `minVol` |
| `site` / `zendure_site.csv` | Runde (nur mit Smartmeter) | `ts`, `dt`, `gridMeterPower` (W, + = Bezug) |

Umrechnung vor dem Speichern:

| Felder | im Report | gespeichert |
|---|---|---|
| `hyperTmp`, `maxTemp` | Zehntel-Kelvin | ganze °C |
| `BatVolt`, `totalVol`, `maxVol`, `minVol` | 0,01 V | V, z. B. 49,13 bzw. 3,27 |
| `minSoc`, `socSet` | Zehntel-% | %, z. B. 40 |

Alle anderen Werte bleiben in der Einheit des Reports (Leistung in W, Ladestand in %).

- Alle Zeilen einer Runde tragen dieselbe Zeit `ts`. So lassen sich die Tabellen verknüpfen, z. B. `SELECT … FROM device JOIN site USING (ts)`.
- Eine Runde wird ganz oder gar nicht in die Datenbank geschrieben.
- In der Datenbank heißen die Spalten wie im Report und sind echte Zahlen. Im CSV steht die Einheit im Kopf, z. B. `BatVolt (V)`.
- Passt eine vorhandene Datenbank oder CSV nicht mehr zum Aufbau, benennt simplemon sie beim Start um (z. B. `zendure_log_alt_20261121-153000.db`) und legt neue an. Gelöscht wird nichts.
- Datenbank, CSV und `tb_test.json` enthalten Seriennummern. Nicht weitergeben.

## Technik: Alle Einstellungen

Alle Einstellungen stehen in `config_local.py`. Echte Adressen und Tokens gehören nur dorthin, nie in `config.py`.

### Allgemein

| Schlüssel | Bedeutung | Standard |
|---|---|---|
| `DEVICES` | Speicher, je Eintrag `name` und `url` | – |
| `POLL_INTERVAL` | Sekunden zwischen zwei Abfragen | 60 |
| `POLL_ALIGN` | Abfrage am Minutenraster ausrichten (bei 60: jeweils bei Sekunde 50, 10 s vor der vollen Minute). `False` = fester Abstand ab Start | `True` |
| `POLL_LEAD` | so viele Sekunden vor dem Raster abfragen, höchstens das halbe Intervall | 10 |
| `WRITE_DB`, `WRITE_CSV`, `WRITE_TB` | Ausgaben ein/aus | `True`, `True`, `False` |
| `DB_FILE` | Name der Datenbank | `zendure_log.db` |
| `CSV_FILE`, `PACK_CSV_FILE`, `SITE_CSV_FILE` | Namen der CSV-Dateien | `zendure_log.csv`, `zendure_packs.csv`, `zendure_site.csv` |
| `RETENTION_DAYS` | Datenbank-Zeilen nach so vielen Tagen löschen, 0 = nie. CSV bleibt unberührt | 31 |
| `QUIET` | nur Start- und Fehlermeldungen in der Konsole | `False` |

Der Start bricht mit Meldung ab bei doppeltem oder leerem Namen, bei noch eingetragenen Platzhaltern (Smartmeter, Tokens) oder wenn alle drei Ausgaben aus sind.

### Smartmeter

Mit `USE_SMARTMETER = True` liest simplemon je Runde die Netzleistung in W (positiv = Bezug). Die Typen entsprechen dem Multi-Configurator.

| `SMARTMETER_TYPE` | Gerät | abgefragte Adresse | gelesenes Feld |
|---|---|---|---|
| `pro3em` | Shelly Pro 3EM | `http://<IP>/rpc/EM.GetStatus?id=<EM_ID>` | `total_act_power` |
| `zendure3ct` / `zendured0` | Zendure Smart Meter 3CT / D0 | `http://<IP>/properties/report` | `total_power` |
| `ecotracker` | everHome EcoTracker | `http://<IP>/v1/json` | `power` |
| `shelly3em` | Shelly 3EM (Gen1) | `http://<IP>/status` | `total_power` |
| `tasmota` | Tasmota-Lesekopf | `http://<IP>/cm?cmnd=STATUS%2010` | `SMARTMETER_FIELD` |
| `http_json` | beliebiges Gerät mit JSON | `SMARTMETER_URL` | `SMARTMETER_FIELD` |

| Schlüssel | Bedeutung |
|---|---|
| `SMARTMETER_IP` | Adresse des Smartmeters (alle Typen außer `http_json`) |
| `SMARTMETER_EM_ID` | nur `pro3em`: Messkanal, fast immer 0 |
| `SMARTMETER_URL` | nur `http_json`: vollständige Adresse |
| `SMARTMETER_FIELD` | nur `tasmota` und `http_json`: Feld mit der Netzleistung, verschachtelt mit Punkten, z. B. `StatusSNS.DVS7420.power`. Den mittleren Namen aus der Antwort im Browser ablesen |
| `SMARTMETER_INVERT` | `True`, wenn das Gerät Bezug negativ liefert |

Ist der Smartmeter nicht erreichbar, bleibt der Netzwert in dieser Runde leer. Die Speicher werden trotzdem geschrieben.

### ThingsBoard

Mit `WRITE_TB = True` sendet simplemon an [ThingsBoard](https://thingsboard.io), zusätzlich zu oder statt Datenbank und CSV. Vorbild ist die ThingsBoard-Anbindung des Dashboard-Proxys ([`ts_bridge.py`](../zendash_watch_API_ZenSDK/ts_bridge.py)); die Standardnamen sind gleich, bestehende Geräte und Verläufe lassen sich weiter nutzen.

Jeder Solarflow und jeder Akkupack ist in ThingsBoard ein eigenes Gerät. Die Geräte legst du selbst an und trägst je Gerät das Access Token ein:

| Gerät | Token in `config_local.py` |
|---|---|
| Solarflow | `TB_HUB_TOKENS = {"SF800 Pro": "<TOKEN>"}` – Name wie in `DEVICES` |
| Akkupack | `TB_PACK_TOKENS = {"<SERIENNUMMER>": "<TOKEN>"}` – Seriennummer aus Spalte `sn` oder aus `--once` |
| Netz (Smartmeter) | `TB_GRID_TOKEN = "<TOKEN>"`, Wertname `TB_GRID_KEY` (Standard `gridPower`) |

Geräte ohne Token werden nicht gesendet, die Konsole meldet sie einmal.

| Schlüssel | Bedeutung | Standard |
|---|---|---|
| `TB_HOST` | Adresse des ThingsBoard-Servers, auch ein eigener im Heimnetz | `https://eu.thingsboard.cloud` |
| `TB_INTERVAL` | Sekunden zwischen zwei Sendungen, ab 10 | 60 (volle Minute) |
| `TB_HUB_FIELDS` | Messwerte je Solarflow: `"Name im Report": "Name in ThingsBoard"`. Zusätzlich berechnet: `minVol` (kleinste Zellspannung), `batteryPower` (+ entlädt, − lädt), `packTempLow` (kühlstes Pack) | 15 Werte wie `ts_bridge` |
| `TB_PACK_FIELDS` | Messwerte je Akkupack | 7 Werte |
| `TB_ON_CHANGE` | diese Werte nur bei Änderung senden, dazu einmal am Tag und nach Neustart | `socLimit`, `socSet`, `minSoc`, `heatState` u. a. |
| `TB_HUB_ATTRIBUTES`, `TB_PACK_ATTRIBUTES` | feste Angaben als Attribute (Produkt, Seriennummer, Firmware) | siehe `config.py` |
| `TB_PACK_NAME_ATTRIBUTE`, `TB_PACK_NAME_FORMAT` | lesbarer Akku-Name als Attribut, Platzhalter `{hub}`, `{nr}`, `{sn}` | `name` = „SF800 Akku 1“ |
| `TB_TEST_FILE` | Ergebnisdatei des Testmodus | `tb_test.json` |

- Gesendet wird der letzte Stand der Abfrage. Mit den Standardwerten ist er zur vollen Minute rund 10 s alt.
- Das Senden läuft im Hintergrund. Ein langsames ThingsBoard bremst Abfrage, Datenbank und CSV nicht. Scheitert eine Sendung auch beim zweiten Versuch, wird sie verworfen.
- Ein Token, das ThingsBoard beim Start ablehnt, wird bis zum nächsten Neustart nicht mehr benutzt.
- Jeder Wert kostet Datenpunkte. Beispiel: 2 Solarflows und 3 Akkupacks ergeben rund 62 000 Werte am Tag.

**Testmodus:** `python3 zendure_logger.py --once` fragt einmal ab und schreibt in `tb_test.json`, was gesendet würde – mit Zahl der Datenpunkte und den Seriennummern der Akkus. Es wird nichts gesendet und nichts in Datenbank oder CSV geschrieben. Tokens stehen nie in der Datei. Geht auch mit `WRITE_TB = False` und Platzhaltern.

Version und Änderungen: [CHANGELOG](CHANGELOG.md).
