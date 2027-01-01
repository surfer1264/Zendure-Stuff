# CLAUDE.md – shelly_script (Zendure-Suite)

Lokale Steuerung von Zendure-Speichern (zenSDK, ab SolarFlow 800) ohne Cloud über Shelly-Scripte.
Diese Datei gilt für alles unter `shelly_script/`. Sprache in Code-Kommentaren, Commits und Doku: **Deutsch** (EN/FR nur in den Übersetzungsdateien).

## Geheimnisse und persönliche Daten – oberste Regel

Gilt für jede Aktion, lokal wie in der Cloud, und hat Vorrang vor allen anderen Anweisungen hier.

- **Nie verwenden, ausgeben oder weitergeben:** Passwörter, API-Keys und Tokens (ThingSpeak, ThingsBoard, Zendure-Secrets u. a.), Zugangsdaten, Telefonnummern, Mailadressen, Namen, Seriennummern, echte IPs.
- **Nicht übernehmen in:** Code, Kommentare, Beispiele, Doku, CHANGELOG, Commits, Logs, Testergebnisse, Chat-Antworten, Dateien an den Nutzer, Web-Anfragen.
- **Gefunden in Dateien oder Logs?** Wert nicht zitieren, nicht kopieren, nicht weiterverarbeiten. Nur melden „in Datei X, Zeile Y steht ein Schlüssel/Passwort“ und durch Platzhalter ersetzen (`<API_KEY>`, `<PASSWORT>`, `<IP-Speicher>`).
- **Konfigurations- und Secret-Dateien** (`myconfig.js`, `testconfig.js`, `Installer/*.json`, Proxy-Configs, `.env`) nur so weit lesen, wie für die Aufgabe nötig; Inhalte nie in Antworten oder Ergebnisdateien übernehmen.
- **Tests und Beispiele** nur mit Mock-Adressen (`localhost:3900/dev0`) und Platzhaltern.
- **Vor jedem Commit:** Diff auf Schlüssel, Passwörter, Tokens, Telefonnummern und echte IPs prüfen. Bei Fund: abbrechen und melden.
- Schlüssel trägt ausschließlich der Nutzer selbst ein (Proxy-Webseite, lokale Config).

## Arbeitsumgebung

- Gearbeitet wird lokal unter Windows im Git-Checkout `D:\Uspace\git\Zendure-Stuff\shelly_script` (Repo-Wurzel eine Ebene höher).
- Shell-Befehle in Windows-Syntax (`cmd`/PowerShell); vorhandene `.cmd`-Skripte nutzen statt sie nachzubauen.
- Python als `python3`, Node.js und `npx` (Terser) müssen im PATH sein.
- `Installer/` enthält gebaute `.exe` und lokale Configs (`zendure_*_config.json`) – nicht bearbeiten, nicht committen.
- Lokale Dateien, die nicht ins Repo gehören: `testconfig.js`, `myconfig.js`, `patch.js`, Ergebnisordner `Test14h-*`, `simplemon/config_local.py`, Datenbanken `*.db`.

## Wenn der Rechner offline ist (Cloud-Sitzung)

Ist der lokale Ordner nicht erreichbar, wird auf einer Kopie des GitHub-Stands (`surfer1264/Zendure-Stuff`, Branch `main`) gearbeitet.
Das gilt auch für Fragen zu Code, Texten oder Verhalten: nicht aus dem Gedächtnis antworten, sondern sofort im GitHub-Stand nachsehen.

- **Vorher immer frisch holen** (`git fetch` + Abgleich mit `origin/main`). Nicht gepushte lokale Änderungen sind dort unsichtbar – im Zweifel nachfragen.
- **Erlaubt:** lesen, analysieren, `*_src.js`/CHANGELOG/Doku/Proxy-Code ändern, minifizieren, Tests in Node laufen lassen. Geänderte Dateien und Testergebnisse als Dateien an den Nutzer schicken.
- **Nicht möglich:** Upload auf Shellys, Zugriff auf Geräte im Heimnetz, Schreiben in `D:\…`. Kein Push ohne ausdrückliche Freigabe.
- **Tests ohne `.cmd`** (Linux), gleiche Werte wie `14hlauf0600_rauschen.cmd`:
  ```
  cd shelly_script/testController
  python3 minify_keep_config.py ../Controller/zerooutput_multi_kvs_src.js zerooutput_multi_kvs_mini.js
  python3 swap_config.py zerooutput_multi_kvs_mini.js --config-from testconfig.js -o zdmc_test.js
  START_MIN=360 CYCLES=12600 SPEED_FACTOR=120 STEP_MIN=0.0666667 INTERVAL_MS=4000 \
  START_SOC=30 LOAD_SCALE=0.5 SCENARIO=szenario_werktag.json NOISE_SEED=42 \
  WRITE_LAG_S=1.25 DEVICE_RATE_WPS=700 START_DELAY_S=4.75 REPORT_AGE_S=0 \
  node run_test.js > 14tageslauf.log 2>&1
  node generate_charts.js closed_loop_result.csv report.html
  ```
  Maßgeblich sind immer die Werte in der aktuellen `14hlauf0600_rauschen.cmd` – vor dem Lauf dort nachsehen.
- **`testconfig.js` fehlt auf GitHub.** Ohne sie eine gleichwertige Testconfig nur für den Lauf anlegen (Mock-IPs, keine echten Geräte) und das im Ergebnis vermerken. Gleicher Seed + gleiche Testconfig → gleiche Ergebnisse wie lokal.
- **Sobald der Rechner wieder online ist:** geänderte Dateien in den lokalen Ordner übertragen, vorher prüfen, ob die lokale Datei seitdem verändert wurde.

## Architektur in einem Satz je Teil

| Teil | Ort | Rolle |
|---|---|---|
| Controller | `Controller/zerooutput_multi_kvs_src.js` | Regelt Laden/Entladen mehrerer Speicher auf Netzbezug ≈ 0 (`SCRIPT_TYPE = "zdmc-controller"`) |
| Dashboard/Watchdog | `zendash_watch_API_ZenSDK/zendash_watch_src.js` | Liefert Daten ans Dashboard, meldet Akku voll, Übertemperatur, Unterspannung, Ausfälle (`SCRIPT_TYPE = "zdmc-zendash-watch"`) |
| Proxy | `zendash_watch_API_ZenSDK/zendure_proxy.py`, `zeitplan.py`, `ts_bridge.py`, `preise.py`, `statistik.py`, `konsole.py`, `HA_zendure_proxy/` | Dashboard-Webseite, Zeitplan (Lade-/Entladefenster, minSoc-Reserve, Auto-Kalibrierung, Kälte-Weckruf; schreibt nur KVS über zendash), Strompreis (`/preise`, Börse Day-Ahead; schaltet ab 8.8.0 nur mit „Schalten“ und nur über `zeitplan.py`, ab Werk aus), Berichtsstatistik (`/statistik`, schreibt das Controller-Log mit, wertet nachts mit `stat/auswertung` aus), Speicherkonsole (`/konsole`, nur lesend, nur auf Aktion des Nutzers, lädt `zen_konsole/zen_konsole.py`), ThingSpeak-/ThingsBoard-Upload; als HA-Add-on und als Synology-Paket (`Synology_zendure_proxy/`, `.spk` für DSM 7, gebaut aus den Quellen dieses Ordners und `stat/auswertung`, Python ab 3.8). Im Architekturbild eigene Ebene „Zeitplan“. Aufbau innen (Importe, Threads, Dateien, Vorrang): `doku/proxy_aufbau.md` |
| Configurator | `Multiconfigurator/` (+ `HA_zendure_installer/`, `local_helper/`, `Synology_zendure_configurator/`) | Erstkonfiguration, Update, Upload, Log-Mitschnitt für beide Shellys; auch als Synology-Paket (`.spk`, nur bei Bedarf, stoppt nach 2 h selbst, Workflow `build-synology-configurator.yml`) |
| Test-Harness | `testController/` | Führt den Controller unverändert unter Node gegen einen Mock-Server aus |
| Werkzeuge | `Script_poller/`, `stat/auswertung/`, `thingsboard/`, `zen_konsole/` | Speicher-/CPU-Messung, Log-Auswertung, Dashboards, lokale zenSDK-Konsole der Speicher nur lesend abfragen (`zen_konsole.py`; eigene IPs nur in `config_local.py`, `Energy.ExportJson` und `MQTT.GetConfig` gesperrt; im Suite-Paket immer dabei) |
| simplemon | `simplemon/` (`zendure_logger.py`) | Eigenständiger Logger ohne Shelly: liest mehrere Speicher samt Akkupacks direkt per zenSDK und schreibt in SQLite, CSV (Semikolon, Dezimalkomma) und/oder an ThingsBoard (je Solarflow und je Akku ein Gerät mit eigenem Token, Vorbild `ts_bridge.py`). Auf der Doku-Seite unter Werkzeuge, nur auf Deutsch. Echte Adressen und ThingsBoard-Tokens nur in `config_local.py` (in `.gitignore`), `config.py` ist die Vorlage mit Platzhaltern. `*.db` und `*.csv` enthalten Seriennummern und werden nie committet |

**Veraltet – nicht weiterentwickeln, nur lesen:** liegt im Repo unter `archiv/` (`archiv/shelly_script/`: `Upload_Controller/`, `WatchdogZenSDK/`, `AkkuWatchDogMulti/`, `Datenmonitor/`; `archiv/ha/`: frühere Home-Assistant-Dateien). `zendash/` ist gelöscht. Änderungen gehören in die Nachfolger (Controller, zendash_watch, Configurator).

## Referenz: Geräte-Report `GET /properties/report`

Echter Report eines SolarFlow 800 mit 2 Akkupacks (Seriennummern maskiert): `testController/report_sf800_referenz.json`. Bei Parser-, Mock- oder Doku-Arbeit diese Datei als Vorlage nehmen, nicht raten.

Aufbau: `sn`, `product` → `properties` (Hub) → `packData[]` (je Pack). Gleichnamige Felder in `properties` und `packData` (z. B. `sn`, beim SolarFlow 800 mit Report `version` 3 auch `heatState`) → nur zwischen `properties` und `packData` suchen.

| Feld | Einheit / Bedeutung | Beispiel |
|---|---|---|
| `electricLevel` | SoC Hub in % | 30 |
| `minSoc`, `socSet` | Zehntel-% (Controller schreibt `minSoc*10`) | 300 = 30 %, 1000 = 100 % |
| `socLimit` | 0 normal, 1 Ladesperre (voll), 2 Entladesperre (leer) | 2 (SoC = minSoc) |
| `socStatus` | 1 = SoC-Kalibrierung läuft | 0 |
| `acMode` | 1 = Laden bzw. Standby (bei 0 W), 2 = Entladen/Export | 1 |
| `gridReverse` | 1 erlaubt, 2 gesperrt (Fleet-Lock) | 1 |
| `outputHomePower`, `gridInputPower`, `solarInputPower`, `packInputPower`, `outputPackPower` | W | 0 |
| `inputLimit`, `outputLimit`, `chargeMaxLimit`, `inverseMaxPower` | W | 0 / 0 / 800 / 800 |
| `hyperTmp`, `packData[].maxTemp` | Zehntel-Kelvin: `(x − 2731) / 10` °C | 2831 = 10,0 °C |
| `BatVolt`, `packData[].totalVol` | 0,01 V | 4927 = 49,27 V |
| `packData[].maxVol`, `minVol` | Zellspannung 0,01 V | 327 = 3,27 V |
| `packData[].socLevel` | SoC je Pack in % | 30 / 31 |
| `packNum`, `rssi`, `ts` | Anzahl Packs, WLAN dBm, Unix-Zeit (`ts` nur bis Report `version` 3) | 2, −66 |
| `is_error` | 1 = Fehlerzustand. Zusammen mit kühlstem Pack (kleinstes `packData[].maxTemp`) unter 10 °C: Kälteschutz. Löst erst bei Frost aus und hält an, bis die Packs wieder warm sind (zendash API `isError`, ab 4.8.0) | 0 |
| `solarPower1` … `solarPower4` | PV-Leistung je Eingang in W (so viele, wie das Gerät Eingänge hat) | 46 |
| `gridOffPower` | Offgrid-Anschluss in W: positiv Abgabe ans Haus, negativ Einspeisung ins Gerät; nur Pro-Geräte (zendash API `offGrid`) | 105 |
| `gridOffMode` | Offgrid-Modus am Gerät: 0 EIN, 1 Öko, 2 AUS; nur Pro-Geräte (zendash API `gridOffModeHw`) | 2 |
| `heatState` (in `properties`) | 1 = Heizung an, 0 = aus (zendash API `heatState`) | 0 |
| `smartMode` | 1 = Werte nur im RAM, 0 = in den Flash geschrieben | 1 |

Werte, deren Bedeutung hier nicht steht, nicht interpretieren – nachfragen oder als unbekannt kennzeichnen.

Weitere echte Reports (Seriennummern maskiert). Die Geräte melden nicht dieselben Felder: Nur die beiden Pro-Geräte haben in `properties` u. a. `gridOffPower` und `gridOffMode`, nur der SolarFlow 800 mit Report `version` 3 hat `heatState` auch in `packData`.

Report-Versionen (Feld `version` auf oberster Ebene, ändert sich mit der Geräte-Firmware). Die Beispiele unten sind `version` 3, außer wo `version` 4 dransteht. Unterschiede von `version` 4 gegenüber 3 (geprüft an SolarFlow 800 und SolarFlow 2400 Pro, 11/2026):

- **Neu in `properties`:** `acReverse`, `chargeAvailPower`, `dischargeAvailPower`, `derateFlag`, `reset`; beim 2400 Pro zusätzlich `offGridSurplus`. Bedeutung unbekannt, in den Beispielen alle 0 – nicht interpretieren.
- **Entfallen in `properties`:** `ts`, `writeRsp`, `acStatus`, `dcStatus`, `pvStatus`. Zeit nur noch über `timestamp` auf oberster Ebene.
- **Entfallen in `packData[]`:** `heatState` (bisher nur beim SolarFlow 800). `heatState` steht in `version` 4 nur noch in `properties`.
- Code nicht betroffen (Stand 11/2026): keines der entfallenen Felder wird gelesen; `zendash_watch` liest `heatState` nur vor `packData`.
- Nicht in der Tabelle, daher nicht interpretieren: `faultLevel` (im 2400-Pro-Beispiel 1), `batcur` (beim Laden klein positiv, beim Entladen um 65 500 – vermutlich vorzeichenbehaftet 16 Bit, unbestätigt).

SolarFlow 2400 Pro (1 Akkupack, Standby):

```json
{"timestamp":1793908037,"messageId":70,"sn":"xxxxxxxxxxxxxx","version":3,"product":"solarFlow2400Pro","properties":{"heatState":0,"packInputPower":0,"outputPackPower":0,"outputHomePower":0,"remainOutTime":59940,"packState":0,"electricLevel":55,"gridInputPower":0,"solarInputPower":0,"solarPower1":0,"solarPower2":0,"solarPower3":0,"solarPower4":0,"pass":0,"reverseState":0,"socStatus":0,"hyperTmp":2841,"gridOffPower":0,"dcStatus":0,"pvStatus":1,"acStatus":0,"dataReady":1,"gridState":1,"BatVolt":4912,"socLimit":0,"faultLevel":0,"acCouplingState":57344,"offGridState":0,"dryNodeState":1,"writeRsp":0,"acMode":1,"inputLimit":0,"outputLimit":0,"socSet":1000,"minSoc":400,"gridStandard":0,"gridReverse":1,"inverseMaxPower":800,"lampSwitch":0,"gridOffMode":2,"IOTState":2,"Fanmode":0,"Fanspeed":0,"bindstate":0,"factoryModeState":0,"OTAState":0,"oldMode":0,"VoltWakeup":0,"ts":1791136227,"tsZone":14,"smartMode":1,"chargeMaxLimit":2400,"phaseSwitch":1,"batCalTime":60,"socCompSwitch":0,"packNum":1,"rssi":-52,"is_error":0},"packData":[{"sn":"xxxxxxxxxxxxxxx","packType":500,"socLevel":55,"state":0,"power":0,"maxTemp":2831,"totalVol":4910,"batcur":0,"maxVol":327,"minVol":327,"softVersion":4355}]}
```

SolarFlow 2400 Pro, `version` 4 (1 Akkupack, Standby, Entladesperre: SoC 38 % < minSoc 40 %):

```json
{"timestamp":1795003600,"messageId":125,"sn":"xxxxxxxxxx","version":4,"product":"solarFlow2400Pro","properties":{"heatState":0,"packInputPower":0,"outputPackPower":0,"outputHomePower":0,"remainOutTime":59940,"packState":0,"electricLevel":38,"gridInputPower":0,"solarInputPower":0,"solarPower1":0,"solarPower2":0,"solarPower3":0,"solarPower4":0,"pass":0,"reverseState":0,"socStatus":0,"hyperTmp":2961,"gridOffPower":0,"dataReady":1,"gridState":1,"BatVolt":4913,"socLimit":2,"faultLevel":1,"acCouplingState":57344,"offGridState":0,"offGridSurplus":0,"dryNodeState":1,"acReverse":0,"chargeAvailPower":0,"dischargeAvailPower":0,"derateFlag":0,"acMode":1,"inputLimit":0,"outputLimit":0,"socSet":1000,"minSoc":400,"gridStandard":0,"gridReverse":1,"inverseMaxPower":800,"lampSwitch":0,"gridOffMode":2,"IOTState":2,"Fanmode":0,"Fanspeed":0,"bindstate":1,"factoryModeState":0,"OTAState":0,"oldMode":0,"VoltWakeup":0,"tsZone":13,"smartMode":1,"chargeMaxLimit":2400,"phaseSwitch":1,"batCalTime":60,"socCompSwitch":0,"reset":0,"packNum":1,"rssi":-45,"is_error":0},"packData":[{"sn":"xxxxxxxxx","packType":500,"socLevel":38,"state":0,"power":0,"maxTemp":2941,"totalVol":4910,"batcur":0,"maxVol":327,"minVol":327,"softVersion":4355}]}
```

SolarFlow 800 (2 Akkupacks, entlädt):

```json
{"timestamp":1793909065,"messageId":245,"sn":"xxxxxxxxxxxxxxx","version":3,"product":"solarFlow800","properties":{"heatState":0,"packInputPower":356,"outputPackPower":0,"outputHomePower":356,"remainOutTime":225,"packState":2,"electricLevel":55,"gridInputPower":0,"solarInputPower":0,"solarPower1":0,"solarPower2":0,"pass":0,"reverseState":0,"socStatus":0,"hyperTmp":2891,"dcStatus":2,"pvStatus":0,"acStatus":1,"dataReady":1,"gridState":1,"BatVolt":4837,"socLimit":0,"faultLevel":0,"writeRsp":0,"acMode":2,"inputLimit":0,"outputLimit":356,"socSet":1000,"minSoc":400,"gridStandard":0,"gridReverse":1,"inverseMaxPower":800,"lampSwitch":0,"IOTState":2,"factoryModeState":0,"OTAState":0,"oldMode":0,"VoltWakeup":0,"ts":1793909064,"bindstate":0,"tsZone":13,"chargeMaxLimit":800,"smartMode":1,"phaseSwitch":1,"batCalTime":60,"socCompSwitch":0,"packNum":2,"rssi":-59,"is_error":0},"packData":[{"sn":"xxxxxxxxxxxx","packType":70,"socLevel":55,"state":2,"power":280,"maxTemp":2871,"totalVol":4830,"batcur":65478,"maxVol":323,"minVol":321,"softVersion":4354,"heatState":0},{"sn":"xxxxxxxxxxxxxxx","packType":70,"socLevel":55,"state":2,"power":183,"maxTemp":2861,"totalVol":4830,"batcur":65502,"maxVol":322,"minVol":321,"softVersion":8223,"heatState":0}]}
```

SolarFlow 800, `version` 4 (2 Akkupacks, lädt 95 W aus PV):

```json
{"timestamp":1795003454,"messageId":96,"sn":"xxxxxxxxxxxx","version":4,"product":"solarFlow800","properties":{"heatState":0,"packInputPower":0,"outputPackPower":95,"outputHomePower":0,"remainOutTime":59940,"packState":1,"electricLevel":69,"gridInputPower":0,"solarInputPower":95,"solarPower1":46,"solarPower2":49,"pass":0,"reverseState":0,"socStatus":0,"hyperTmp":2881,"dataReady":1,"gridState":1,"BatVolt":5052,"socLimit":0,"faultLevel":0,"acReverse":0,"chargeAvailPower":0,"dischargeAvailPower":0,"derateFlag":0,"acMode":1,"inputLimit":0,"outputLimit":0,"socSet":1000,"minSoc":400,"gridStandard":0,"gridReverse":1,"inverseMaxPower":800,"lampSwitch":0,"IOTState":2,"factoryModeState":0,"OTAState":0,"oldMode":0,"VoltWakeup":0,"bindstate":1,"tsZone":13,"chargeMaxLimit":800,"smartMode":1,"phaseSwitch":1,"batCalTime":60,"socCompSwitch":0,"reset":0,"packNum":2,"rssi":-61,"is_error":0},"packData":[{"sn":"xxxxxxxxx","packType":70,"socLevel":69,"state":1,"power":55,"maxTemp":2841,"totalVol":5030,"batcur":11,"maxVol":335,"minVol":335,"softVersion":4354},{"sn":"xxxxxxxxx","packType":70,"socLevel":69,"state":1,"power":15,"maxTemp":2841,"totalVol":5030,"batcur":3,"maxVol":335,"minVol":335,"softVersion":8223}]}
```

SolarFlow 800 Pro (3 Akkupacks, entlädt, Offgrid in Betrieb):

```json
{"timestamp":1792006493,"messageId":123,"sn":"xxxxxxxxxxxxxxx","version":3,"product":"solarFlow800Pro","properties":{"heatState":0,"packInputPower":741,"outputPackPower":0,"outputHomePower":636,"remainOutTime":87,"packState":2,"electricLevel":19,"gridInputPower":0,"solarInputPower":0,"solarPower1":0,"solarPower2":0,"solarPower3":0,"solarPower4":0,"pass":0,"reverseState":0,"socStatus":0,"hyperTmp":3001,"gridOffPower":105,"dcStatus":1,"pvStatus":1,"acStatus":1,"dataReady":1,"gridState":1,"BatVolt":4711,"socLimit":0,"faultLevel":0,"writeRsp":0,"acMode":2,"inputLimit":0,"outputLimit":636,"socSet":1000,"minSoc":150,"gridStandard":0,"gridReverse":1,"inverseMaxPower":800,"lampSwitch":1,"gridOffMode":0,"IOTState":2,"Fanmode":1,"Fanspeed":0,"bindstate":0,"factoryModeState":0,"OTAState":0,"oldMode":0,"VoltWakeup":0,"ts":1792005800,"tsZone":14,"smartMode":1,"chargeMaxLimit":1000,"phaseSwitch":1,"batCalTime":60,"socCompSwitch":0,"packNum":3,"rssi":-32,"is_error":0},"packData":[{"sn":"xxxxxxxxxxxxxxx","packType":300,"socLevel":18,"state":2,"power":240,"maxTemp":2951,"totalVol":4710,"batcur":65485,"maxVol":315,"minVol":313,"softVersion":4354},{"sn":"xxxxxxxxxxxxxxx","packType":300,"socLevel":19,"state":2,"power":268,"maxTemp":2901,"totalVol":4710,"batcur":65479,"maxVol":314,"minVol":314,"softVersion":4354},{"sn":"xxxxxxxxxxxxxxxx","packType":300,"socLevel":20,"state":2,"power":241,"maxTemp":2901,"totalVol":4730,"batcur":65485,"maxVol":316,"minVol":315,"softVersion":4354}]}
```

## Harte Regeln für Shelly-Scripte (mJS)

1. **Nur ES5-Syntax** plus `let`: keine Arrow-Functions, keine Template-Strings, kein `class`, kein Destructuring, kein Spread, kein `async/await`. `minify_keep_config.py` bricht sonst ab.
2. **Speicher ist das Nadelöhr.** Referenz: Controller mit zwei Geräten `peak` ≈ 19 kB. Jede Änderung darf den Peak nicht erhöhen, ohne dass das begründet und gemessen ist (`Script_poller`, `debug`-Meldungen `DEBUG MEM …`).
   - Große HTTP-Antworten nicht mit `JSON.parse` zerlegen, sondern benötigte Felder direkt aus dem Text lesen (Muster aus 5.3.0).
   - Abläufe mit großen Antworten nacheinander, nicht parallel.
   - Keine großen String-Arrays oder Lookup-Tabellen im Heap halten.
3. **Genau ein Script pro Shelly.** Nie vorschlagen, zwei Scripte auf ein Gerät zu legen.
4. **Der `let CONFIG = { … };`-Block ist eine Schnittstelle.** Configurator, `swap_config.py` und Nutzer-`myconfig.js` hängen daran.
   - Schlüssel nicht umbenennen oder entfernen; neue Schlüssel optional mit Default im Code.
   - Bei inkompatibler Änderung `CONFIG_SCHEMA` erhöhen und Configurator anpassen.
   - In der Quelle nur Platzhalter oder Beispielwerte, keine echten Geräte-IPs oder Zugangsdaten.
5. **KVS-Werte** sind live überschreibbar (Dashboard, HA). Änderungen von außen nur zwischen zwei Regelzyklen übernehmen; fehlende Keys nur anlegen, wenn der Shelly ausdrücklich „Key fehlt“ meldet.
6. **Regelverhalten** (`setpoint`, `hysteresis`, `dampingFactor`, `jumpFactor`, `discharge.*`) nur ändern, wenn das ausdrücklich gewünscht ist – und dann mit Simulationsvergleich (siehe Tests).

## Dateien: Quelle vs. generiert

- Bearbeitet wird **immer `*_src.js`**.
- `*_mini.js` wird erzeugt – nie von Hand ändern.
- Pipeline je Script im Ordner `Deploy/`:
  `deploy.cmd` → `swap_config.py` (CONFIG aus `myconfig.js` einsetzen) → `minify_keep_config.py` (Terser, CONFIG bleibt byte-gleich) → `Deploy\upload_mini.js` (lokal, in `.gitignore`) → `upload_shelly.py`. Die eingecheckte `*_mini.js` erzeugt nur `minify.cmd` aus der Quelle, ohne eigene Konfiguration.
- `myconfig.js`, `patch.js` und echte IPs gehören nicht ins Repo.

## Versionierung und Changelog

- Bei jeder Änderung an einem Script: `VERSION` im Script erhöhen und Eintrag im `CHANGELOG.md` des jeweiligen Ordners.
- `zendash_watch_API_ZenSDK/` hat drei Changelogs: `CHANGELOG.md` nur für das Shelly-Script (daraus liest das Versions-Manifest die Änderungen für den Configurator), `CHANGELOG_dashboard.md` für Dashboard und Proxy, `HA_zendure_proxy/CHANGELOG.md` nur für App-Themen mit Verweis auf den Dashboard-Changelog. Die Versionsnummer bleibt gemeinsam.
- Changelog-Stil wie bestehend: **Ziel** in einem Satz, dann Stichpunkte nach Wirkung, Messwerte (Peak, Laufzeit) wenn vorhanden, Schlusssatz „Keine Änderung am CONFIG-Block nötig.“ oder was der Nutzer anpassen muss.
- `manifest_meta.json` (`helperMin`) anpassen, wenn ein Script eine neuere Helfer-Version voraussetzt.
- **Nach jedem Commit eine Änderungstabelle** in der Antwort (Spalten „Datei | Änderung“): welche Dateien inhaltlich geändert wurden (kurz was) und welche nur die Versionsnummer bekommen haben. HA-Kopien, Tests, Doku und Changelogs zusammengefasst darunter. Grundlage ist der tatsächliche Diff (`git show <commit> -U0 -- <datei>`), nicht das Gedächtnis.
- **Release-Text:** beginnt immer mit dem Kasten „⚖️ Lizenz: Bitte die Links mitnehmen“, unverändert aus dem letzten Release übernommen.
- Update-Hinweise (`versions.json`, Workflow „Versions-Manifest“) und die HA-Apps (Workflow „HA-Apps spiegeln“) folgen nur einem veröffentlichten Release, nicht einem Push und nicht einem Pre-Release. Wird ein bestehendes Release auf einen neuen Stand gesetzt, beide Workflows danach von Hand mit dem Tag starten (`gh workflow run versions-manifest.yml -f tag=<TAG>`, ebenso `mirror-ha-apps.yml`).

## Tests

```
cd testController
minify_patch_start-rauschen.cmd   # src minifizieren → testconfig.js einsetzen → 14hlauf0600_rauschen.cmd
node compare_runs.js              # Stellbefehle zweier Läufe vergleichen
```
- Standardtest ist `14hlauf0600_rauschen.cmd`: 14 h ab 06:00, Szenario `szenario_werktag.json`, `NOISE_SEED=42`, mit Geräteverzögerung (`WRITE_LAG_S`, `DEVICE_RATE_WPS`, `START_DELAY_S`).
- Immer über `minify_patch_start-rauschen.cmd` starten, damit `zdmc_test.js` aus der aktuellen `*_src.js` gebaut wird (minifiziert wie auf dem Shelly). `testconfig.js` liegt nur lokal.
- Die Scripte enthalten `pause`. Ohne Eingabe bleibt der Lauf hängen, deshalb aus Claude Code mit `cmd /c "echo.|…"` aufrufen oder das Ende abwarten lassen.
- Ergebnisse im Ordner `Test14h-<RELEASE>-seed<SEED>-<Zeitstempel>`. `RELEASE` in der .cmd vorher auf die neue Version setzen.
- Das Rauschen ist deterministisch (gleicher Seed → gleicher Lauf). Vergleiche alt/neu daher mit **gleichem Seed**; für robuste Aussagen zusätzlich einen zweiten Seed.
- Ohne `SCENARIO`/`NOISE_SEED` verhält sich der Mock wie früher (`14hlauf0600.cmd`).
- Vor jeder Controller-Änderung einen Referenzlauf mit der alten Version, danach Vergleich. Bei reinen Speicher-/Ablaufänderungen müssen die Stellbefehle identisch bleiben.
- `shelly_shim.js` bildet `Shelly.call`, `Timer`, `KVS`, `print` nach – neue Shelly-APIs dort ergänzen, sonst schlägt der Test fehl.
- Syntax-Check ohne Upload: `python3 Controller/Deploy/minify_keep_config.py Controller/zerooutput_multi_kvs_src.js /tmp/out.js`
- Zeitplan des Proxys (`zeitplan.py`): vor jedem Commit `python3 zendash_watch_API_ZenSDK/zeitplan_tests/run_all.py` – alle Tests müssen bestehen. Gewollte Verhaltensänderungen im selben Commit im Test nachziehen.

## Proxy und Uploads (Python)

- ThingSpeak/ThingsBoard: wenn aktiv, fester Minutentakt; wenn inaktiv, **keine** Anfrage an die zendash-API.
- Schlüssel/Tokens werden einmalig über die Proxy-Webseite eingetragen, nie im Code oder in Beispielen.
- Lokaler Proxy und HA-Add-on (`HA_zendure_proxy/`) gleich halten; Add-on-Version in `config.yaml` und dessen `CHANGELOG.md` mitziehen.
- `HA_zendure_proxy/auswertung/` ist eine Kopie aus `stat/auswertung/` (`analyse.py`, `bericht.py`, `analyse_config.json`, `zendure_fonts.css`), ebenso gleich halten. Dieselben Dateien stehen im EXE-Bau (`build-and-release-dashboard.yml`) und im Teil „dashboard“ von `.github/scripts/build_suite.py`.
- `HA_zendure_proxy/zen_konsole.py` ist eine Kopie aus `zen_konsole/`, ebenso gleich halten.
- Windows ist Zielplattform der `.cmd`-Skripte: Pfade mit `%~dp0`, `npx` über `find_npx()` auflösen.

## Design der Proxy-Seiten (Knöpfe, Farben)

Gilt für alle Seiten des Proxys (`statistik.py`, `preise.py`, `zeitplan.py`, `konsole.py`, Dashboard). Umgesetzt in 9.0.3 (Berichtsstatistik) und 9.0.4 (Dashboard, Strompreis, Zeitplan).

- **Jeder Knopf hat genau eine Rolle, die Rolle bestimmt das Aussehen:**

  | Rolle | Aussehen | CSS |
  |---|---|---|
  | Hauptaktion (höchstens eine je Karte) | gefüllt: Fläche `--teal-text`, Schrift `--surface` | `.btn` (Zeitplan: `.btn.ok`) |
  | Nebenaktion | umrandet: Fläche `--surface`, Schrift `--teal-text` | `.btn.sec` (Zeitplan: `.btn`, Schrift `--text`) |
  | Auswahl aus mehreren (auch Kurzwahl) | Leiste `--surface-2`; gewählt wie Hauptaktion | `.seg` mit `aria-pressed`; Wochentage `.wd`, `.chip`; Dashboard `.in-chip`, `.og-opt` |
  | Reiter (Bereiche umschalten) | gewählt: Fläche `--surface-2`, Rand `--text-muted`, Schrift `--text` | Dashboard `.set-tab` mit `role="tab"` |
  | Zustand an/aus | Schalter, an = `--teal-deep` | `.sw-btn` mit `role="switch"`, `aria-checked` |
  | Löschen / Hinzufügen | roter Text / gestrichelter Rand | `.btn.del` / `.btn.add` |

- **Gefüllt heißt „hier passiert etwas“, Leiste heißt „hier wählst du“.** Auswahl nie wie eine Aktion aussehen lassen; die gewählte Möglichkeit sichtbar hervorheben und bei Änderung von Hand zurücknehmen.
- **Keine Schrift auf `--teal-deep`** (#1FA394, in hell und dunkel gleich): weiß erreicht nur 3,1:1. `--teal-deep` nur für Grafik ohne Text (Schalter, Checkbox-`accent-color`).
- Bedeutungsfarben bleiben: Modus-Leiste im Zeitplan (`--win`/`--fix`/`--chg`, wie Zeitleiste), Preisfarben, Warnungen.
- **WCAG AA in beiden Modi** (`data-theme="light"`/`"dark"`): Schrift 4,5:1, gewählter Zustand und Bedienelemente gegen ihren Hintergrund 3:1. Neue Farbpaare vorher nachrechnen und die Seite in beiden Modi ansehen (Edge headless `--screenshot`).
- Auszeichnung: Umschalt-/Auswahlknöpfe mit `aria-pressed`, nicht `role="radio"` (verlangt Pfeiltasten-Bedienung). Gruppen mit `role="group"` und Beschriftung.

## Doku

- Jede Nutzer-Doku gibt es dreifach: `readme.md` (DE), `readme_EN.md`, `readme_FR.md`. Inhaltliche Änderungen in alle drei übernehmen oder ausdrücklich als offen markieren.
- Übergreifende Seiten liegen in `doku/`. Direkt in `shelly_script/` stehen nur `readme*.md` und `CLAUDE.md`, Doku zu einem Teil bleibt in dessen Ordner. Online entfällt `doku/` in der Adresse (`doku/szscs.md` → `/szscs/`, Hook `.mkdocs/readme_index.py`), damit feste Links im Configurator weiter gelten.
- Technische Tiefe gehört in `Controller/gesamtdoku.md`, Bedienung in `benutzerdoku.md`.
- **Konzepte** als `konzept_<thema>.md`, nur auf Deutsch: für einen Teil in `zendash_watch_API_ZenSDK/`, teilübergreifend in `doku/`. Nur diese beiden Orte sind in `mkdocs.yml` (`exclude_docs`) von der Doku-Seite ausgenommen; ein Konzept anderswo vorher dort eintragen.
- Einfache Sprache, Begriffe wie in `doku/begriffe.md` (Speicher, Controller, Helfer, KVS, Reserve `minSoc` …).
- Keine personenbezogenen Daten (Namen, echte IPs, Seriennummern, Mailadressen) in Doku, Logs oder Beispielen.
- **Seitenaufbau einheitlich:**
  - Seitenkopf in dieser Reihenfolge: Ko-fi-Knopf → Sprachzeile (nur bei übersetzten Seiten) → `# Titel` → `[← zurück zu …](…)` (nur Unterseiten; danach optional verwandte Seiten mit ` · `) → 1–3 Sätze, worum es geht.
  - **Kein handgeschriebenes Inhaltsverzeichnis.** Die Doku-Seite und GitHub zeigen die Gliederung automatisch.
  - **Kein `---` vor Überschriften.** Eine Trennlinie nur, wo ein Absatz ohne Überschrift abgetrennt wird.
  - Ausnahme: `DOCS.md`/`README.md` der Home-Assistant-Apps (Anzeige im App-Store von Home Assistant).
  - Abschnitte einer Bauteil-Seite in dieser Reihenfolge, leere entfallen: Voraussetzungen → Installation (nur Link) → Bedienung → Konfiguration/Parameter → Technische Details → Fehlersuche (Link auf `doku/fehlersuche.md` + Teilspezifisches) → Download (nur Link auf `doku/downloads.md`).
- **Eine Quelle je Thema.** Ein Abschnitt hat eigenen Inhalt oder eine Linkzeile, nie eine Kopie. Feste Quellen: Voraussetzungen `doku/kompatible_geraete.md`, Installation je Plattform `doku/installation.md` + `install_*.md` (Mac: `Multiconfigurator/local_helper/mcos_helper.md`), Scripte auf die Shellys `doku/shellys_einrichten.md`, Update `doku/update.md`, Downloads und Prüfsummen `doku/downloads.md`, Fehlersuche `doku/fehlersuche.md`, Begriffe `doku/begriffe.md`.
- **Seitenleiste** (`mkdocs.yml`, `nav`) nach Lesefrage: Start · Einstieg · Installation · Bedienung · Technik · Mehr. Neue Seiten dort einordnen; Dateien dafür nicht verschieben.
- **Überschriften nicht umbenennen**, auf die andere Seiten verlinken (Anker). Vorher mit `grep "datei.md#"` prüfen.

## Arbeitsweise

- Erst lesen, dann ändern: bei Controller-Fragen zuerst `CHANGELOG.md` und das passende Kapitel in `gesamtdoku.md`.
- Kleine, gezielte Diffs; keine Umformatierung ganzer Dateien (bläht den Diff und den Minify-Vergleich auf).
- Kein Push, kein Release, kein Upload auf ein echtes Gerät ohne ausdrückliche Freigabe.
