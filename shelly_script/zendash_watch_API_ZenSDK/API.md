<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# zenDash-API – Schnittstelle und Technik

[← zurück zu zenDash-API + Watchdog](readme.md) · [Dashboard einrichten](dashboard.md)

Diese Seite richtet sich an alle, die eigene Anbindungen bauen (Home Assistant, Node-RED …) oder verstehen wollen, wie Script und Dashboard zusammenarbeiten. Für Einrichtung und Bedienung reicht die [Dashboard-Anleitung](dashboard.md).

Beschrieben sind die drei JSON-Endpunkte des Scripts `zendash_watch` (API-Modul). Sie liefern
Messwerte und Einstellungen für das Dashboard und schreiben Sollwerte in die
Shelly-KVS des Controller-Shelly, aus der der Controller (`zerooutput_multi_kvs`) seine Vorgaben liest.

Die Schnittstelle hat keine eigene Versionsnummer, sie trägt die Version des Scripts (`version` in `config_api`). Dashboard und Proxy haben eine eigene Nummer; das Dashboard prüft nur, ob das Script mindestens die Version hat, die es braucht (`MIN_SCRIPT`, derzeit 4.1.0). Änderungen stehen im [Changelog](CHANGELOG.md).

## Basisadresse

```link
http://<shelly-ip>/script/<script-id>/<endpunkt>
```

Die Script-ID steht in der Shelly-Scripts-Übersicht. Direkt im Browser aufgerufen
funktionieren die Endpunkte; ein `fetch()` aus einer Webseite heraus wird von der
Shelly-Firmware mit `403` abgewiesen, unabhängig von den CORS-Headern des Scripts.
Deshalb läuft der Zugriff über `zendure_proxy.py`, der serverseitig abfragt und
same-origin weiterreicht:

```link
http://<proxy-host>:8000/<endpunkt>
```

Alle Endpunkte antworten mit `Content-Type: application/json` und
`Access-Control-Allow-Origin: *` und beantworten `OPTIONS`-Preflights.

## `status_api`

Messwerte. Ändert sich laufend, wird vom Dashboard alle 4 s geholt.

Optionaler Parameter `bg` (für den Cloud-Upload des Proxys):

| Aufruf | Wirkung im Script |
| --- | --- |
| `status_api` | schneller Takt (`pollIntervalSec`) für 15 s |
| `status_api?bg=wake` | genau **ein** Poll beim nächsten Tick, kein schneller Takt |
| `status_api?bg=read` | nur lesen – kein Poll, kein schneller Takt |

Die Antwort ist in allen drei Fällen der zuletzt abgefragte Stand.

```json
{
  "grid": { "power": -180, "online": true },
  "hubs": [
    {
      "id": 0,
      "soc": 67,
      "power": 351,
      "acMode": 2,
      "socLimit": 0,
      "gridReverse": 1,
      "pv": 240,
      "minVol": 325,
      "online": true,
      "home": 351,
      "gridIn": 0,
      "packIn": 111,
      "packOut": 0,
      "socSet": 100,
      "minSocHw": 15,
      "temp": 19,
      "offGrid": 0,
      "gridOffModeHw": 0,
      "heatState": 0,
      "packTempLow": 17,
      "isError": 0,
      "packs": [[17, 325], [18, 326]]
    }
  ]
}
```

| Feld | Bedeutung |
| --- | --- |
| `grid.power` | Netzsaldo in W. Positiv = Bezug, negativ = Einspeisung |
| `grid.online` | Netzzähler erreichbar |
| `id` | Index in `CONFIG.devices`, entspricht `{id}` in den KVS-Schlüsseln |
| `soc` | Ladestand in % (`electricLevel`) |
| `power` | Leistung des Hubs in W. Positiv = entlädt, negativ = lädt |
| `acMode` | `1` lädt über den AC-Eingang, `2` speist ins Haus, sonst Standby |
| `socLimit` | `0` frei, `1` voll (Laden gesperrt), `2` leer (Entladen gesperrt) |
| `gridReverse` | `1` Netzladen freigegeben, `2` vom Regel-Script gesperrt |
| `pv` | PV-Gesamteingang in W (`solarInputPower`). **`null`** = Gerät hat keinen PV-Eingang, z. B. reine AC-Lader. Nicht mit `0` verwechseln |
| `minVol` | Niedrigste Zellspannung über alle Packs, Rohwert. Faktor 0,01 V, also `325` → 3,25 V. Packs, die `0` melden, zählen nicht. `null`, wenn kein Pack einen Wert liefert |
| `online` | Hub erreichbar. Bei `false` sind alle Messwerte `null` bzw. `0` |
| `home` | Abgabe ans Haus in W (`outputHomePower`) |
| `gridIn` | Aufnahme aus dem Netz über den AC-Eingang in W (`gridInputPower`) |
| `packIn` | Leistung aus dem Akku, also Entladen, in W (`packInputPower`) |
| `packOut` | Leistung in den Akku, also Laden, in W (`outputPackPower`) |
| `socSet` | Am Gerät eingestellte obere Ladegrenze in % (Report `socSet` / 10, also `950` → 95) |
| `minSocHw` | Am Gerät eingestellte untere Entladegrenze in % (Report `minSoc` / 10, also `150` → 15). Das Regel-Script überträgt jede Änderung von `zdmc_dev{id}_minSoc` auf das Gerät; das Dashboard vergleicht beide Werte und meldet eine anhaltende Abweichung |
| `temp` | Gerätetemperatur in ganzen °C. Report `hyperTmp` in Zehntel-Kelvin, umgerechnet `(hyperTmp − 2731) / 10` und gerundet, also `2921` → 19 |
| `offGrid` | Leistung am Offgrid-Anschluss in W (`gridOffPower`): positiv = Abgabe ans Haus, negativ = Einspeisung ins Gerät (wie PV). `null` = Gerät hat keinen Offgrid-Ausgang |
| `gridOffModeHw` | Am Gerät eingestellter Offgrid-Modus (Report `gridOffMode`): `0` = EIN, `1` = Öko, `2` = AUS. Das Regel-Script schreibt nur Änderungen von `zdmc_dev{id}_gridOffMode` auf das Gerät; eine Änderung in der App wird erst über dieses Feld sichtbar |
| `heatState` | Wert `heatState` aus dem Report des Geräts (nicht der Akkupacks), `1` = Heizung an, `0` = aus |
| `packTempLow` | Kühlstes Pack in ganzen °C: der kleinste `maxTemp`-Wert aller Akkupacks. Die Packs melden nur ihren wärmsten Wert, die kälteste Zelle kann also darunter liegen; als Kälteschutz ist der Wert deshalb nicht geeignet. `null`, wenn kein Pack einen Wert meldet |
| `packs` | Je Akkupack `[maxTemp, minVol]` in der Reihenfolge von `packData` (ab 4.9.0): `maxTemp` in ganzen °C wie bei `packTempLow`, `minVol` als Rohwert wie oben, `0` = Pack schläft. Fehlt ein Wert, steht `null`. Ohne Seriennummern. `null`, wenn der Report keine `packData` hat |
| `isError` | Wert `is_error` aus dem Report des Geräts, `1` = Fehlerzustand, `0` = kein Fehler (ab 4.8.0). Zusammen mit `packTempLow` unter 10 °C zeigt das Dashboard eine Schneeflocke: Kälteschutz, ein Akku war unter 0 °C. Das Gerät hält den Fehler, bis die Akkus wieder warm sind |

Liefert ein Gerät ein Feld nicht, steht dort `null`, ebenso bei einem Hub, der offline ist.
`home`, `gridIn`, `packIn` und `packOut` sind die Rohwerte aus dem Report des Hubs,
ohne Umrechnung. `power` ist bei `acMode` 2 `home`, bei `acMode` 1 `gridIn` mit
negativem Vorzeichen, sonst `0`.

`socSet` ist der **tatsächliche** Wert am Gerät. Das Regel-Script schreibt ihn nur
beim Start (aus `maxSoc` der Konfiguration); wird er danach von außen geändert
(App, Home Assistant …), weicht er von `maxSoc` in `config_api` ab. Das Dashboard
zeigt die Abweichung als Hinweis an der Gerätekarte.

`socLimit` ist auch die Grundlage für den automatischen Stopp des manuellen Ladens
(siehe [„Manuelles Laden“](#manuelles-laden) weiter unten): Meldet ein Gerät im
manuellen Modus `socLimit: 1`, beendet das API-Script den Modus von selbst.

Die Antwort kommt aus einem Zwischenspeicher, der einmal je Hintergrund-Durchlauf
gebaut wird (Standard alle 8 s, `CONFIG.api.pollIntervalSec`). Der Endpunkt selbst
fragt nichts ab und ist entsprechend billig.

**Alter der Daten:** Fragt längere Zeit niemand an, pausiert der Hintergrund-Durchlauf
(`IDLE_MS`, 15 s). Die erste Antwort nach so einer Pause enthält noch den alten
Stand; frische Werte gibt es erst nach dem nächsten Durchlauf. Ein Altersfeld gibt
es nicht.

## `config_api`

Einstellungen und Stammdaten. Wird vom Dashboard beim Laden der Seite und danach alle 32 s geholt, nach einer
eigenen Eingabe zusätzlich sofort.

```json
{
  "version": "4.6.2",
  "kvs": true,
  "setpoint": -20,
  "hysteresis": 12,
  "dischargeFixed": 0,
  "dischargeStartupPower": 40,
  "dischargeResetMargin": 3,
  "watchdog": { "enabled": true, "minVoltWarn": 2.9, "minVoltReset": 3.1 },
  "kvsHost": "<IP-Controller-Shelly>",
  "devices": [
    {
      "id": 0,
      "ip": "192.168.1.51",
      "label": "SF2400",
      "minSoc": 15,
      "maxSoc": 100,
      "maxOutput": 800,
      "maxInputPower": 1000,
      "inputLimit": 0,
      "dischargeAllowed": true,
      "reverse": true,
      "watch": true,
      "lastFull": 20260926,
      "gridOffMode": null
    }
  ]
}
```

| Feld | Herkunft |
| --- | --- |
| `version` | Version des Scripts. Ist sie älter als `MIN_SCRIPT`, färbt das Dashboard den Hinweis in der Fußzeile gelb |
| `kvs` | ab 4.6.2. `false`: Das Script konnte die KVS nicht lesen (z. B. Netz zum Regel-Shelly gestört). Dann stehen in allen KVS-Feldern nur die Vorgaben aus `CONFIG`, nicht der echte Stand – nicht danach schalten. Der Zeitplan im Proxy lässt solche Antworten aus. Ältere Scripte liefern das Feld nicht |
| `setpoint` | KVS (`zdmc_setpoint`), Zielwert für den Netzsaldo in W. Fehlt der Key: `0` (Nulleinspeisung) |
| `hysteresis` | `CONFIG`, **nicht** über die KVS änderbar. Nur zur Anzeige — muss mit dem Wert im Regel-Script übereinstimmen |
| `dischargeFixed` | KVS, globaler Fix-Sollwert für die Entladeleistung in W. `0` = aus, ebenso wenn der Key fehlt |
| `dischargeStartupPower` | `CONFIG`, **nicht** über die KVS änderbar. Untere Grenze für `dischargeFixed` — muss mit dem Wert im Regel-Script übereinstimmen |
| `dischargeResetMargin` | KVS (`zdmc_dischargeResetMargin`), Entlade-Sperre in Prozentpunkten, auf 3 … 79 begrenzt. Fehlt der Key: `3` |
| `watchdog` | `CONFIG` (`watchdog.enabled`, `watchdog.minVoltWarn`, `watchdog.minVoltReset`), nur zur Anzeige. `minVoltWarn` ist die Sperrschwelle: Fällt die schwächste Zelle eines überwachten Geräts darunter, meldet der Watchdog und setzt `dischargeAllowed` auf `0` |
| `kvsHost` | ab 4.7.1, `CONFIG` (`api.kvsHost`): Adresse des Controller-Shellys, dessen KVS das Script liest. `null` bei lokaler KVS. Die Diagnose des Proxys liest dort Version und Zustand des Controller-Scripts. Ältere Scripte liefern das Feld nicht |
| `ip`, `label`, `maxSoc`, `maxOutput`, `maxInputPower` | `CONFIG`, zur Laufzeit unveränderlich |
| `minSoc`, `inputLimit`, `dischargeAllowed`, `reverse` | KVS, mit den Vorgaben aus `CONFIG` als Rückfallwert. `minSoc` ist auf 10 … `maxSoc − 5` begrenzt wie im Regel-Script |
| `watch` | `CONFIG`, ob der Watchdog dieses Gerät überwacht |
| `lastFull` | KVS (`zdmc_dev{id}_lastFull`), Datum der letzten echten 100 % als JJJJMMTT (lokales Datum des Shelly). `0` = noch nie erfasst |
| `gridOffMode` | KVS (`zdmc_dev{id}_gridOffMode`), Offgrid-Modus `0` = EIN, `1` = Öko, `2` = AUS. Kein Rückfallwert aus `CONFIG`: fehlt der Key, `null` |
| `daBy` | ab 4.7.0, nur bei `dischargeAllowed: false`: wer das Entladen gesperrt hat. `"volt"` Spannungssperre des Watchdogs (`minVoltWarn`), `"plan"` Zeitplan des Proxys, `"dash"` Dashboard, `"ext"` anderer Aufrufer von `kvs_set_api` oder direkter Schreibzugriff auf die KVS. `null` = unbekannt (nach einem Neustart des Scripts bis zum nächsten Schreiben). Manuelles Laden ändert den Grund nicht: Danach gilt wieder der Grund von vorher. Nur im Speicher des Scripts |

Ist die KVS nicht erreichbar, antwortet der Endpunkt trotzdem — dann mit den
Vorgabewerten aus `CONFIG`, statt die Anfrage hängen zu lassen.

Mehrere gleichzeitige Anfragen (mehrere offene Dashboards, Reload-Sturm) werden zu
**einem** `KVS.GetMany` zusammengefasst. Ist gerade eine Abfrage oder ein
Schreibvorgang aktiv, wartet der Endpunkt bis zu 2 s (10 × 200 ms) auf einen freien
Slot und antwortet danach auf jeden Fall.

## `kvs_set_api`

Schreibt Werte in die KVS.

```link
GET kvs_set_api?data={"zdmc_setpoint":-20}
```

Optionaler Parameter `by` (ab 4.7.0): Absender, `dash` (Dashboard) oder `plan` (Zeitplan des Proxys). Ohne oder mit anderem Wert gilt der Aufruf als `ext`. Das Script merkt sich so, wer das Entladen gesperrt hat (`daBy` in `config_api`). Ältere Scripte ignorieren den Parameter.

Der `data`-Parameter ist ein URL-kodiertes JSON-Objekt. Mehrere Schlüssel sind
erlaubt und werden **nacheinander** geschrieben, nicht parallel — mit einer
kurzen Pause dazwischen (500 ms, `KVS_STEP_PAUSE_MS`), damit mehrere `KVS.Set`,
der laufende Hintergrund-Poll und die Reaktion des Regel-Scripts nicht alle
gleichzeitig auf demselben Shelly landen und dessen knappen Variablenpool
sprengen. Bei drei Schlüsseln (z. B. beim Start des manuellen Ladens) dauert ein
Aufruf entsprechend rund eine Sekunde.

```json
{ "success": true, "written": 1 }
```

| Antwort | Bedeutung |
| --- | --- |
| `200` mit `success: true` | alle Schlüssel geschrieben |
| `200` mit `written: 0` | kein Schlüssel mit Präfix `zdmc_` dabei, nichts geschrieben |
| `400` | `data` fehlt oder ist kein gültiges JSON-Objekt |
| `400` | `zdmc_dischargeFixed` ist weder `0` noch ≥ `dischargeStartupPower` – dann wird **kein** Schlüssel geschrieben |
| `400` | `zdmc_dischargeResetMargin` ist keine ganze Zahl von 3 bis 79 – dann wird **kein** Schlüssel geschrieben |
| `400` | `zdmc_dev{id}_gridOffMode` ist weder `0`, `1` noch `2` – dann wird **kein** Schlüssel geschrieben |
| `500` mit `success: false` | mindestens ein Schreibvorgang fehlgeschlagen bzw. interner Fehler |

Fehlerantworten enthalten zusätzlich ein Feld `error` mit einem kurzen Text, z. B.
`{"success":false,"error":"invalid json"}`.

Nur Schlüssel mit dem Präfix `zdmc_` werden angenommen, alle anderen stillschweigend
übergangen. Werte müssen numerisch sein (Ziffern, Minus, Punkt, höchstens 12 Zeichen) —
ein anderer Wert wird nicht geschrieben, die übrigen Schlüssel schon; die Antwort ist
dann `500` mit `success: false`. Das schützt beim entfernten Schreiben davor, dass ein
Wert die URL zerlegt.

Ist gerade eine Abfrage oder ein anderer Schreibvorgang aktiv, wartet der Endpunkt
bis zu 2 s (10 × 200 ms) auf einen freien Slot und schreibt danach auf jeden Fall.

### Schlüssel und Wertebereiche

Die Grenzen entsprechen dem Clamping in `readKvsOverrides()` des Regel-Scripts.
Werte außerhalb werden dort **kommentarlos verworfen** — die KVS enthält sie dann,
die Regelung ignoriert sie.

| Schlüssel | Bereich | Wirkung |
| --- | --- | --- |
| `zdmc_setpoint` | −40 … 40 | Zielwert für den Netzsaldo in W |
| `zdmc_dischargeFixed` | `0` oder ≥ `dischargeStartupPower` | Feste Entladeleistung in W statt Netzsaldo-Regelung. `0` schaltet zurück auf die normale Regelung. Werte zwischen `1` und der unteren Grenze lehnt `kvs_set_api` mit `400` ab (das Regel-Script würde sie verwerfen) |
| `zdmc_dischargeResetMargin` | 3 … 79, ganzzahlig | Entlade-Sperre für alle Geräte: Ein bis zur Reserve (`minSoc`) entladenes Gerät entlädt erst ab Reserve + Wert wieder. Das Regel-Script wendet je Gerät höchstens `maxSoc − minSoc − 11` an, bei kleinerem Fenster `3`. Das Dashboard begrenzt zusätzlich auf das kleinste Fenster (mit `socSet`) |
| `zdmc_dev{id}_dischargeAllowed` | `0` / `1` | Entladen erlaubt |
| `zdmc_dev{id}_reverse` | `0` / `1` | Laden aus dem Netz erlaubt |
| `zdmc_dev{id}_minSoc` | 10 … `maxSoc − 5` | Reserve in %. Wird zusätzlich als Schutzgrenze auf die Hardware geschrieben. Ein KVS-Wert über `maxSoc − 5` wird ignoriert |
| `zdmc_dev{id}_inputLimit` | 0 … `maxInputPower` | Manuelle Ladeleistung in W |
| `zdmc_dev{id}_gridOffMode` | `0` / `1` / `2` | Offgrid-Modus: `0` = EIN, `1` = Öko, `2` = AUS. Das Regel-Script schreibt den Wert nur bei einer Änderung auf das Gerät, nicht beim Start. Andere Werte lehnt `kvs_set_api` mit `400` ab |

Zusätzlich schreibt das Script selbst:

- `zdmc_dev{id}_lastFull` (Datum der letzten Vollladung, JJJJMMTT) – höchstens einmal je Gerät und Tag. Der Controller wertet diesen Schlüssel nicht aus.
- `zdmc_dev{id}_dischargeAllowed = 0`, wenn der Watchdog bei einem überwachten Gerät eine Zelle unter `minVoltWarn` sieht ([Entladesperre](readme.md#entladesperre-bei-unterspannung)). Zurückgesetzt wird nur von außen.
- `inputLimit`, `dischargeAllowed` und `reverse` beim [automatischen Stopp](#automatischer-stopp-bei-voller-batterie) des manuellen Ladens.

**`inputLimit` setzt eine Reihenfolge voraus.** Erst `dischargeAllowed` und `reverse`
auf `0`, dann die Ladeleistung — sonst überschreibt das Regel-Script den Wert im
nächsten Zyklus. Beim Beenden reicht `inputLimit` auf `0` allein: Ist das Gerät zu
diesem Zeitpunkt im manuellen Modus und werden `dischargeAllowed`/`reverse` nicht im
selben Request mitgeschickt, ergänzt das API-Script sie selbst aus dem gespeicherten
Vorzustand (siehe [„Manuelles Laden“](#manuelles-laden)). Bei einem kombinierten
Aufruf mit mehreren Schlüsseln übernimmt das API-Script die Schreibreihenfolge
selbst — die Schlüssel innerhalb eines `data`-Objekts müssen dafür nicht in einer
bestimmten Reihenfolge stehen.

## Manuelles Laden

„Manueller Lademodus“ ist kein eigener Schalter, sondern die Kombination
`dischargeAllowed=0`, `reverse=0`, `inputLimit>0` für ein Gerät. Das API-Script
erkennt diesen Zustand an jedem über `kvs_set_api` geschriebenen Wert und hält ihn
in einem eigenen Zustandsspeicher fest (rein im Arbeitsspeicher, nicht in der KVS).

**Start und Beenden jeweils als EIN kombinierter Aufruf.** Das API-Script sichert den
Vorzustand (für die Wiederherstellung beim Beenden bzw. beim automatischen Stopp)
genau in dem Moment, in dem ein Request das Gerät von automatisch auf manuell
umschaltet. Kämen `dischargeAllowed`, `reverse` und `inputLimit` in getrennten
Requests an, würde der erste Teilschritt den gesicherten Vorzustand verfälschen.

### Aufruf (ein Gerät, ein Request)

Alle drei Schlüssel eines Geräts in einem `data`-Objekt, URL-kodiert:

```link
GET kvs_set_api?data={"zdmc_dev1_dischargeAllowed":0,"zdmc_dev1_reverse":0,"zdmc_dev1_inputLimit":500}
```

```bash
curl -g 'http://<shelly-ip>/script/<script-id>/kvs_set_api?data={"zdmc_dev1_dischargeAllowed":0,"zdmc_dev1_reverse":0,"zdmc_dev1_inputLimit":500}'
```

Antwort: `{"success":true,"written":3}`

Beenden — nur noch `inputLimit=0` nötig:

```link
GET kvs_set_api?data={"zdmc_dev1_inputLimit":0}
```

```bash
curl -g 'http://<shelly-ip>/script/<script-id>/kvs_set_api?data={"zdmc_dev1_inputLimit":0}'
```

Antwort: `{"success":true,"written":3}` — das API-Script ergänzt `dischargeAllowed`
und `reverse` selbst aus seinem gespeicherten Vorzustand (`preManual`, siehe unten)
und meldet sie im `written`-Zähler mit, auch wenn nur ein Schlüssel geschickt wurde.

Werden `dischargeAllowed`/`reverse` stattdessen explizit mitgeschickt (z. B.
`{"zdmc_dev1_inputLimit":0,"zdmc_dev1_dischargeAllowed":1,"zdmc_dev1_reverse":1}`),
gilt das als bewusste Vorgabe des Aufrufers und wird unverändert übernommen — dann
**nicht** aus `preManual` ergänzt. Für den Normalfall („zurück in die Regelung, wie
davor“) reicht `inputLimit=0` allein.

Das funktioniert unabhängig davon, ob der Aufruf vom Dashboard, curl, einer
Shelly-Automation oder Home Assistant kommt — entscheidend ist nur, dass er über
`kvs_set_api` läuft und nicht die KVS am Script vorbei direkt beschreibt (siehe
Warnung unten).

### Automatischer Stopp bei voller Batterie

Meldet der Hub für ein Gerät im manuellen Modus `socLimit: 1` (siehe `status_api`),
beendet das API-Script den manuellen Modus von selbst — gleiche Schreibreihenfolge
und derselbe Rückfallmechanismus wie beim Beenden mit bloßem `inputLimit=0` (siehe
oben): `inputLimit` zuerst, danach die beiden Schalter, aus `preManual` ergänzt.
Zurückgesetzt wird auf den Zustand unmittelbar vor dem Start des manuellen Modus,
sofern das API-Script seither nicht neu gestartet ist; andernfalls auf
`dischargeAllowed=1` / `reverse=1`.

Damit das funktioniert:

- **Der Start muss über `kvs_set_api` laufen.** Ein Schreiben direkt per Shelly-RPC
  (`KVS.Set`, lokal oder entfernt) am API-Script vorbei wird nicht erkannt — der
  interne Zustandsspeicher bleibt dann auf „automatisch“ stehen, und weder der
  automatische Stopp noch die folgende Ausnahme greifen.
- **Die Hintergrundabfrage pausiert nicht,** solange irgendein Gerät im
  manuellen Modus ist — auch wenn 15 s lang kein Dashboard aufgerufen wurde. Ohne
  diese Ausnahme würde die Abfrage (und damit die Kenntnis von `socLimit`) genau
  dann einschlafen, wenn niemand mehr zuschaut.

## Betriebsverhalten

**Hintergrundabfrage.** Ein Timer fragt alle `pollIntervalSec` Netzzähler und Hubs ab —
aber nur, solange in den letzten 15 s ein Endpunkt aufgerufen wurde **oder** mindestens
ein Gerät im manuellen Lademodus ist (siehe [„Manuelles Laden“](#manuelles-laden)).
Trifft beides nicht zu, ruht diese Abfrage und `status_api` wird nicht mehr aktualisiert.
`status_api?bg=wake` löst ausnahmsweise genau einen Durchlauf aus, `?bg=read` zählt
nicht als Aufruf (siehe [`status_api`](#status_api)).
Unabhängig davon fragt der Watchdog (falls eingeschaltet) alle `watchdog.intervalSec`
(Standard 120 s) die überwachten Hubs ab – ohne Netzzähler.

**Überlappungsschutz.** Ein gemeinsamer Zähler verhindert, dass Hintergrundabfrage,
`config_api`, `kvs_set_api`, Auto-Stop, Entladesperre, `lastFull`-Schreiben und
Nachrichtenversand gleichzeitig laufen; ein eigener Riegel schützt den Durchlauf gegen
sich selbst. `config_api` und `kvs_set_api` warten bis zu 2 s auf einen freien Slot und
laufen danach trotzdem. Zwei gleichzeitig verarbeitete Hub-Antworten von je etwa 1,3 kB
würden den Variablenpool des Scripts sprengen.

**Keine JSON-Auswertung der Hub-Antworten.** Die benötigten Zahlen werden aus dem
Rohtext gelesen, weil ein `JSON.parse` von `/properties/report` mehrere hundert
Variablen belegt. Ändert Zendure die Feldnamen, fällt das erst im Betrieb auf — jede
Extraktion liefert dann `null`, und ein fehlendes `electricLevel` gilt als „Hub nicht
auswertbar“.

**KVS entfernt (Normalfall).** `CONFIG.api.kvsHost` enthält die IP des Controller-Shelly. Das Script
greift über dessen native RPC zu (`/rpc/KVS.GetMany`, `/rpc/KVS.Set`). Die Anfragen werden
dort von der Firmware bedient und belasten den Variablenpool des Controllers nicht. Den Wert
`"local"` (Zugriff per `Shelly.call` auf dem eigenen Gerät) gibt es technisch noch; er ist
nicht vorgesehen, weil Controller und dieses Script nie auf demselben Shelly laufen.

**Speicher beobachten.** Den Speicher des Scripts zeigt `Script.GetStatus` der Firmware: `mem_used` (belegt), `mem_peak` (höchster Wert seit dem Script-Start) und `mem_free`. Der Gesamtspeicher eines Scripts liegt bei etwa 25,2 kB.

Unter **Shelly-Firmware 2.2** räumt die Firmware den Speicher eines Scripts erst auf, wenn sein Variablenpool voll ist (jedes Script hat dort einen eigenen Pool). Solange das Dashboard abfragt, steigt `mem_used` deshalb stetig an, gemessen etwa 1,3 kB pro Minute, bis der Pool voll ist. Dann springt `mem_peak` auf 25.200 und `mem_used` fällt auf den tatsächlichen Bedarf zurück, gemessen 15,6 kB bei 2 Geräten. Das ist kein Speicherüberlauf, das Script läuft normal weiter. Unter 2.2 zeigen `mem_peak` und ein hohes `mem_used` daher nicht den echten Bedarf; aussagekräftig ist `mem_used` direkt nach dem Abfall. Unter Firmware 1.x und 2.1 räumt die Firmware laufend auf, dort pendelt `mem_used` (gemessen 15,0 bis 15,7 kB) und `mem_peak` zeigt die echte Spitze.

## Die Dashboard-Seite

Ergänzend zur [Bedienung](dashboard.md#bedienung) – wie die Seite mit der Schnittstelle umgeht.

**Abfragetakt.** Die Seite holt `status_api` fest alle 4 s (`POLL_SEC`) und `config_api` beim Laden einmal, danach alle 32 s sowie sofort nach einer eigenen Eingabe. Der 4-s-Takt muss unter `IDLE_MS` (15 s) im Script bleiben, sonst pausiert dort die Hintergrundabfrage zwischen zwei Seitenaufrufen. Das Script selbst fragt Netzzähler und Hubs nur alle `pollIntervalSec` (Standard 8 s) ab – die Anzeige ist also bis zu 8 s alt.

**Verdeckter Tab.** Ist der Tab verdeckt oder das Fenster minimiert, pausiert die Seite alle Abfragen (Page Visibility API). Das Script schläft dann nach `IDLE_MS` ein, statt für eine Seite zu pollen, die niemand ansieht. Wird die Seite wieder sichtbar, fragt sie sofort `status_api` und `config_api` ab. Die erste Anzeige danach kann noch einen Takt lang den alten Stand zeigen, bis das Script aufgewacht ist. Ein Fenster, das nur hinter anderen liegt, gilt je nach Browser weiter als sichtbar.

**Manuelles Laden.** Start und Beenden sind jeweils **ein** kombinierter `kvs_set_api`-Aufruf (siehe [Manuelles Laden](#manuelles-laden)). Die Reihenfolge der Schreibvorgänge und die Pause von 500 ms dazwischen übernimmt das Script. Die Seite setzt während des Vorgangs ihre eigene Abfrage aus und wartet danach noch 1,5 s (`SETTLE_MS`), damit der Controller seinen Zyklus abschließen kann. Ob manuell geladen wird, leitet die Seite aus dem Live-Zustand ab (beide Schalter aus **und** `inputLimit > 0`); den Vorzustand hält das Script, deshalb übersteht ein Reload der Seite einen laufenden Ladevorgang.

**Sperren.** Nach einer Eingabe ist das Bedienelement 4 s gesperrt (`LOCK_MS`), damit der frisch gesetzte Wert nicht vom nächsten `config_api`-Abgleich überschrieben wird. Schlägt das Schreiben fehl, wird sofort wieder freigegeben. Die ganze Seite sperrt sich nach 60 s ohne Eingabe (`RELOCK_MS`); der Zustand wird nicht gespeichert.

**Reserve-Obergrenze.** Die Seite begrenzt `minSoc` auf die obere Ladegrenze − 5, höchstens 95 %. Maßgeblich ist der kleinere Wert aus `maxSoc` und `socSet` am Gerät. Bei aktiver Entlade-Sperre kann die Grenze niedriger liegen; die Seite meldet dann, welcher Wert höchstens geht. Wer direkt in die KVS schreibt, umgeht diesen Schutz (siehe [Schlüssel und Wertebereiche](#schlüssel-und-wertebereiche)).

**Verlauf.** Die Kurven werden in der Seite geführt (`MAX_POINTS`, 30 Werte à 4 s = 2 Minuten). Ein Ringpuffer im Script würde einen Reload überleben, sprengte aber den Speicher des Shelly.

**Anzeigewerte.** Die Zellspannung ist `minVol` aus `status_api`. Ist `pv` `null` (z. B. bei reinen AC-Ladern), entfällt die PV-Angabe, statt „0 W“ zu zeigen. Geräteliste, Sollwert und Reglerstände kommen ausschließlich aus `config_api` – in der HTML-Datei steht keine Geräte-Konfiguration.

## ThingSpeak- und ThingsBoard-Upload

`zendure_proxy.py` kann die Messwerte aus `status_api` jede Minute an ThingSpeak
und/oder ThingsBoard senden. Solange ein Dashboard offen ist, liest er dabei nur mit;
ohne Dashboard fragt er selbst ab. Sind beide Uploads aus, stellt er keine einzige
Anfrage an die API.

Optional sendet er den Sollwert aus `config_api` (`setpoint`) als Attribut an das
ThingsBoard-Gerät „Netz“, nur bei Änderung. Dafür liest er die `config_api`-Antworten
von Dashboard und Zeitplan mit; ohne beide fragt er `config_api` höchstens alle
15 Minuten selbst ab.

Einrichtung und Verhalten: [ThingSpeak-Upload](thingspeak.md) ·
[ThingsBoard-Upload](thingsboard.md).
