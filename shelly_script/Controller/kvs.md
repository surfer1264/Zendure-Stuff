<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# Live-Einstellungen per KVS (Home Assistant)

[← zurück zur Gesamtdokumentation](gesamtdoku.md) · [Controller](readme.md) · [Dashboard](../zendash_watch_API_ZenSDK/dashboard.md)

Einzelne Regelparameter des Controllers lassen sich im laufenden Betrieb von außen ändern – über den KVS (Key-Value-Store), einen kleinen eingebauten Speicher im Shelly. Kein Neustart, keine Code-Änderung, kein neuer Deploy. Typisch: ein Gerät kurz vom Entladen ausschließen, den Sollwert oder die Reserve (`minSoc`) ändern oder ein Gerät mit fester Leistung aus dem Netz laden.

Ist ein Wert im KVS ungültig oder der KVS nicht erreichbar, bleibt der zuletzt gültige Wert stehen – die Regelung läuft immer weiter.

## Voraussetzungen

- Controller mit `kvsEnabled: true` im CONFIG-Block. Im Configurator: Frage „Regelparameter später live ändern?“ mit **Ja** beantworten. Dashboard und Zeitplan brauchen das.
- Die Keys liegen im KVS des **Controller-Shellys** (Shelly 1). zendash_watch schreibt über `kvsHost` dorthin.

Zwei Schalter steuern das Feature selbst (nur im `CONFIG`-Block, nicht per KVS):

| CONFIG-Parameter | Standard | Wirkung |
| --- | --- | --- |
| `kvsEnabled` | `false` | Hauptschalter. `false` deaktiviert das Feature komplett – kein Seeding, kein Einlesen, kein Status-Handler. Alle Live-Override-Parameter (`setpoint`, `dischargeResetMargin`, `dischargeFixed`, je Gerät `dischargeAllowed`, `reverse`, `minSoc`, `inputLimit`, `gridOffMode`) bleiben fest auf den CONFIG-Werten, ein `KVS.Set` von außen hat keine Wirkung. |
| `kvsForceReseed` | `false` | Nur bei `kvsEnabled: true` relevant. `true` überschreibt bei **jedem** Start alle Keys mit CONFIG – siehe [Flash-Verschleiß](#flash-verschleiß) und die Matrix in [Wann schreibt das Script](#wann-schreibt-das-script-welche-kvs-werte). |

## Bedienung

Am bequemsten über das [Dashboard](../zendash_watch_API_ZenSDK/dashboard.md) oder den [Zeitplan](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md) des Proxys. Ohne Proxy geht es direkt per curl oder aus Home Assistant.

### Flash-Verschleiß

> ⚠️ Der KVS liegt im **Flash-Speicher** des Shelly – der verträgt nur eine
> begrenzte Anzahl an Schreibzyklen. Betroffen sind ausschließlich
> **Schreibvorgänge** (`KVS.Set`); Lesen schadet dem Flash nicht.
>
> **Kritisch wird es, wenn etwas regelmäßig automatisch schreibt** – z. B.
> sekündlich per Polling oder bei jedem Sensor-Update – statt nur bei
> echter Bedienung durch dich.
>
> **Daher:**
>
> - `KVS.Set` nur bei echter Nutzer-Interaktion auslösen (siehe Beispiele
>   unten), nie zyklisch/automatisch.
> - `kvsForceReseed` nur kurz auf `true` setzen, einmal neu starten lassen,
>   danach sofort wieder auf `false` – sonst schreibt jeder künftige
>   Neustart (Redeploy, Stromausfall, Watchdog) unnötig alle Keys neu.
> - Feature ungenutzt? `kvsEnabled: false` setzen – dann passiert gar nichts.
>
> Die Suite selbst schreibt nur bei Bedarf: das Dashboard bei Bedienung, der
> Zeitplan des Proxys nur bei einem Wechsel (Fenster, Preisentscheidung,
> Reserve) und nur abweichende Werte, zendash_watch `lastFull` nur am Tag
> einer Vollladung.

### Nutzung per Kommandozeile (curl)

Direkt im LAN gegen die Shelly-eigene RPC-API, ganz ohne Home Assistant:

```bash
# Sollwert setzen
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_setpoint","value":-50}'

# Entlade-Sperre: nach Entladen bis minSoc erst ab minSoc + 10 % wieder entladen (seit 5.2.4)
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json"   -d '{"key":"zdmc_dischargeResetMargin","value":10}'

# Fix-Entladeleistung aktivieren (ersetzt die Netzsaldo-Regelung im Entladepfad)
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dischargeFixed","value":800}'

# Fix-Entladeleistung wieder ausschalten (zurueck zur Netzsaldo-Regelung)
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dischargeFixed","value":0}'

# Geraet 1: Entladen sperren / wieder freigeben
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dev1_dischargeAllowed","value":0}'
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dev1_dischargeAllowed","value":1}'

# Geraet 1: Laden vom Netz erlauben / sperren
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dev1_reverse","value":1}'
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dev1_reverse","value":0}'

# Geraet 1: minSoc auf 25% setzen
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dev1_minSoc","value":25}'

# Geraet 1: manuelles AC-Laden mit 500 W starten
# (vorher reverse=0 und dischargeAllowed=0 setzen, siehe Live-überschreibbare Werte)
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dev1_inputLimit","value":500}'

# Geraet 1: manuelles AC-Laden beenden
curl -X POST "http://<shelly-ip>/rpc/KVS.Set" -H "Content-Type: application/json" \
  -d '{"key":"zdmc_dev1_inputLimit","value":0}'
```

Kontrolle, ob ein Wert angekommen ist:

```bash
curl "http://<shelly-ip>/rpc/KVS.Get?key=zdmc_setpoint"
```

Der neue Wert wird **sofort** übernommen: Der Shelly meldet die KVS-Änderung
über den Status-Handler, das Script liest daraufhin neu ein – unabhängig vom
Regelintervall. Läuft gerade ein Regelzyklus, wartet das Einlesen bis zu
dessen Ende (seit 5.3.4, siehe [Wann liest das Script](#wann-liest-das-script)). Im Shelly-Log erscheint dazu
`KVS-Aenderung erkannt (Rev: N) - Lade Overrides...`.

### Nutzung über Home Assistant

**Drei Bausteine, sauber getrennt:** ein gemeinsam genutzter REST-Sensor-Block
(liest alle `zdmc_*`-Keys **in einem einzigen HTTP-Request**), genau **ein**
generischer `rest_command` (schreibt beliebige Keys) und darauf aufbauende
`number`-/`switch`-Template-Entities. Kein `input_number`-Helfer nötig – der
Zustand kommt als echte Rückmeldung vom Shelly, nicht optimistisch aus dem
zuletzt geklickten Wert.

**Einbindung in `configuration.yaml`:**

https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/yaml/configuration.yaml

```yaml
template: !include_dir_merge_list templates/
rest_command: !include rest_commands.yaml
rest: !include rest.yaml
```

**1) `rest.yaml` – ein `resource:`-Block für alle Keys.** Ein einzelner
`KVS.GetMany?match=zdmc_*`-Aufruf liefert alle Live-Override-Werte auf
einmal; darunter ein `sensor:`-Eintrag pro Key, der seinen Wert per Jinja
`selectattr()` aus der gemeinsamen Antwort herausfiltert. Alle Sensoren
teilen sich denselben Poll – nicht ein HTTP-Request je Parameter:

```yaml
- resource: "http://<shelly-ip>/rpc/KVS.GetMany?match=zdmc_*"
  scan_interval: 600
  timeout: 10
  sensor:
    - name: "ZDMC dischargeFixed"
      unique_id: zdmc_kvs_dischargefixed
      unit_of_measurement: "W"
      value_template: >
        {% set m = value_json['items'] | selectattr('key','eq','zdmc_dischargeFixed') | list %}
        {{ m[0].value if m else none }}
    # ... je ein weiterer sensor:-Eintrag für setpoint, devN_minSoc,
    #     dischargeResetMargin, devN_inputLimit, devN_dischargeAllowed, devN_reverse
```

https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/yaml/rest.yaml

**2) `rest_commands.yaml` – ein generischer Befehl für alle Keys**, Key und
Wert werden beim Aufruf als Parameter übergeben statt je Parameter einen
eigenen `rest_command` zu pflegen:

```yaml
zdmc_kvs_set:
  url: "http://<shelly-ip>/rpc/KVS.Set"
  method: POST
  content_type: "application/json"
  payload: '{"key":"{{ key }}","value":{{ value }}}'
```

https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/yaml/rest_commands.yaml

**3) `kvs.yaml` (unter `templates/`) – `number`/`switch`-Entities.** `state`
liest direkt den zugehörigen Sensor aus 1); `set_value`/`turn_on`/`turn_off`
ruft den generischen `rest_command` aus 2) mit dem passenden Key auf, wartet
1 s und stößt danach per `homeassistant.update_entity` einen Re-Poll des
betroffenen Sensors an. Da alle Sensoren denselben `resource:`-Block teilen,
aktualisiert dieser eine Aufruf **alle** elf Werte neu, nicht nur den
geänderten:

```yaml
- number:
  - name: "Zendure Fixed"
    unique_id: zdmc_dischargefixed
    state: "{{ states('sensor.zdmc_dischargefixed') | float(0) }}"
    availability: "{{ states('sensor.zdmc_dischargefixed') not in ['unknown','unavailable'] }}"
    min: 0
    max: 1600
    step: 20
    unit_of_measurement: "W"
    set_value:
      - action: rest_command.zdmc_kvs_set
        data: { key: zdmc_dischargeFixed, value: "{{ value | int }}" }
      - delay: "00:00:01"
      - action: homeassistant.update_entity
        target: { entity_id: sensor.zdmc_dischargefixed }
```

https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/yaml/templates/kvs.yaml

Schalter (`switch`) folgen demselben Muster, nur mit `turn_on`/`turn_off`
statt `set_value` und Werten `1`/`0`.

**Aktuell konfigurierte Entities (Stand `kvs.yaml`):**

| Parameter | KVS-Key | HA `unique_id` | Typ | Grenzen laut `kvs.yaml` |
| --- | --- | --- | --- | --- |
| Sollwert | `zdmc_setpoint` | `zdmc_setpoint` | `number` | −40…40 W, Schritt 5 |
| Fix-Entladeleistung | `zdmc_dischargeFixed` | `zdmc_dischargefixed` | `number` | 0…1600 W, Schritt 20 |
| Entlade-Sperre | `zdmc_dischargeResetMargin` | `zdmc_dischargeresetmargin` | `number` | 3…79 %, Schritt 1 (seit Regler 5.2.4) |
| dev0 minSoc | `zdmc_dev0_minSoc` | `zdmc_dev0_minsoc` | `number` | 10…90 %, Schritt 1 |
| dev1 minSoc | `zdmc_dev1_minSoc` | `zdmc_dev1_minsoc` | `number` | 10…90 %, Schritt 1 |
| dev0 AC-Laden (inputLimit) | `zdmc_dev0_inputLimit` | `zdmc_dev0_inputlimit` | `number` | 0…1000 W, Schritt 50 |
| dev1 AC-Laden (inputLimit) | `zdmc_dev1_inputLimit` | `zdmc_dev1_inputlimit` | `number` | 0…1000 W, Schritt 50 |
| dev0 Entladen erlaubt | `zdmc_dev0_dischargeAllowed` | `zdmc_dev0_discharge_allowed` | `switch` | 0/1 |
| dev1 Entladen erlaubt | `zdmc_dev1_dischargeAllowed` | `zdmc_dev1_discharge_allowed` | `switch` | 0/1 |
| dev0 Laden erlaubt (reverse) | `zdmc_dev0_reverse` | `zdmc_dev0_charge_allowed` | `switch` | 0/1 |
| dev1 Laden erlaubt (reverse) | `zdmc_dev1_reverse` | `zdmc_dev1_charge_allowed` | `switch` | 0/1 |

> ℹ️ **Zwei Zeitachsen, nicht verwechseln.** Übernommen wird ein per
> `KVS.Set` gesetzter Wert im Script **sofort** (Status-Handler auf
> `sys.kvs_rev`, [Wann liest das Script](#wann-liest-das-script)) – unabhängig davon, ob der Aufruf von HA,
> curl oder sonstwo kommt. Die **Anzeige** in Home Assistant hinkt dagegen
> dem `scan_interval` von 600 s (10 min) hinterher, außer der Wert wurde
> über genau diese `number`/`switch`-Entity gesetzt (dann erzwingt der
> `homeassistant.update_entity`-Schritt einen sofortigen Re-Poll aller elf
> Sensoren). Wird ein Key extern (curl, ein anderes KVS-Tool) geändert,
> zeigt HA bis zu 10 Minuten den alten Wert.

### KVS Store im Shelly

![KVS Store im Shelly](gesamtdoku_kvs_store.png)

## Live-überschreibbare Werte

| KVS-Key | überschreibt | Gültigkeitsbereich | Besonderheit |
| --- | --- | --- | --- |
| `zdmc_setpoint` | `CONFIG.setpoint` | -40…40 (W) | – |
| `zdmc_dischargeResetMargin` | `CONFIG.dischargeResetMargin` | 3…79 (Prozentpunkte, ganzzahlig) | **Seit 5.2.4.** Entlade-Sperre: Ein Gerät, das bis `minSoc` entladen hat, entlädt erst ab `minSoc + Wert` wieder ([Gesamtdoku 8.6](gesamtdoku.md#86-soc-grenzwerte-start-synchronisierung--laufzeit-meldung-soclimit)). Wirksam je Gerät höchstens `maxSoc − minSoc − 11`, bei kleinerem Fenster `3`. Gilt für alle Geräte. |
| `zdmc_dischargeFixed` | `CONFIG.dischargeFixed` | `0` oder `≥ dischargeStartupPower` (W), keine Obergrenze | Globaler Fix-Sollwert für die Entladung. `0` = aus (normale Netzsaldo-Regelung). Ist der Wert aktiv (`> 0`), ersetzt er im Entladepfad die Netzsaldo-basierte Berechnung **komplett** – der Ladepfad (`chargeTarget`) bleibt unberührt. Löst **keinen** Schreibvorgang am Zendure-Gerät aus, reiner Software-Override der Regelung. In der Zyklus-Kopfzeile ([Gesamtdoku 12.2](gesamtdoku.md#122-zyklus-kopfzeile-netzsaldo-zeile)) am Suffix `[FIX]` hinter dem Regelsignal erkennbar. |
| `zdmc_devN_dischargeAllowed` | `CONFIG.devices[N].dischargeAllowed` | `0` / `1` | – |
| `zdmc_devN_reverse` | `CONFIG.devices[N].reverse` | `0` / `1` | `1` = Laden aus dem Netz erlaubt |
| `zdmc_devN_minSoc` | `CONFIG.devices[N].minSoc` | 10…`maxSoc − 5` (%, seit 5.2.1; vorher 10…99) | Löst zusätzlich sofort einen Schreibvorgang **am Zendure-Gerät selbst** aus (`syncPropDevice()`) – die Hardware-Schutzgrenze wird live mitaktualisiert. |
| `zdmc_devN_inputLimit` | `CONFIG.devices[N].inputLimit` | 0…`maxInputPower` (W) | **Seit 4.5.0.** Reine Zusatz-Schnittstelle für manuelles AC-Laden, **kein** Bestandteil der Regelung. Löst bei Änderung sofort `syncInputLimitDevice()` aus – ein POST mit `acMode 1`, `outputLimit 0`, `inputLimit` und `smartMode 1`, das Laden wird also explizit erzwungen. `0` = aus (Gerät geht in Standby). |
| `zdmc_devN_gridOffMode` | – (kein CONFIG-Wert) | `0` EIN, `1` Öko, `2` AUS | **Seit 5.3.8.** Offgrid-Ausgang, nur Pro-Geräte. Gesetzt vom Dashboard. Bei Änderung schreibt der Controller den Wert sofort aufs Gerät (`syncPropDevice()`), beim Start nie. Ohne Key bleibt das Gerät unangetastet. |

`N` = Array-Index des Geräts, siehe `[devN]` im Start-Banner ([Gesamtdoku 8.7](gesamtdoku.md#87-startprotokoll-banner)).
`hysteresis`, `dampingFactor` und `jumpFactor` bleiben reine `CONFIG`-Werte, nicht per
KVS überschreibbar. Ebenso `gridReverseMode`, `chargeResetMargin`, der
gesamte `idleSkip`-Block sowie alle Kapazitätsgrenzen (`maxOutput`,
`maxInputPower`, `maxSoc`).

> ℹ️ Ungültige oder außerhalb des Bereichs liegende KVS-Werte werden
> **ignoriert**, der zuletzt gültige Wert bleibt stehen. Mit `debug: true`
> wird das jeweils protokolliert (`KVS <key>: ... - ignoriert`). Übernommene
> Werte stehen immer im Log (`KVS <key>: Wert uebernommen (alt -> neu)`).
>
> Geräte mit `dryRun` oder ohne bekannte Seriennummer bekommen keine
> Geräte-Writes (`minSoc`, `gridOffMode`); der Wert gilt nur in der Regelung.

### Manuelles AC-Laden (`inputLimit`)

Der Wert wird gegen `CONFIG.devices[N].maxInputPower` geprüft (siehe Konfigurationsblock) – und
`maxInputPower` ist selbst **nicht** per KVS überschreibbar. Die Werte, die an die Schnittstelle gegeben werden sind also analog extern zu validieren.

> ⚠️ **Voraussetzung:** Das Gerät muss vorher aus der Lastverteilung
> genommen werden (`zdmc_devN_reverse` = `0` **und**
> `zdmc_devN_dischargeAllowed` = `0`). Sonst rechnet die Regelung weiter mit
> dem Gerät und überschreibt `inputLimit` beim nächsten eigenen
> Schreibvorgang – `planWrite()` setzt `inputLimit` immer mit
> (`0` bei Export/Standby, `|Zielwert|` beim geregelten Laden).

> ℹ️ **Seit 5.0.3** erzwingt `syncInputLimitDevice()` `acMode 1` (Laden)
> gleich mit – das Laden startet also unabhängig davon, in welchem Modus das
> Gerät gerade stand. Software-Cache (`acMode`/`outputLimit`/`smartMode`)
> und Richtungswechsel-Schutz werden danach nachgezogen.

> ℹ️ **Regelung pausiert:** Solange `dischargeAllowed = 0`, `reverse = 0`
> **und** `inputLimit > 0` gelten, wird das Gerät in `applyOutputs()`
> komplett übersprungen – kein Plan, kein Schreibvorgang (Log:
> `manuelles Laden aktiv (X W) - Regelung fuer dieses Geraet pausiert`).
> Seine Ladeleistung fließt weiter in die `Ist-Summe` ein; die übrigen
> Geräte gleichen sie daher **nicht** durch Entladen aus.

> ⚠️ **Neustart:** Steht im KVS beim Skriptstart `inputLimit > 0`, weicht der
> Wert vom CONFIG-Wert ab und löst beim initialen Einlesen sofort
> `syncInputLimitDevice()` aus (nach dem SoC-Sync). Ein manuelles Laden läuft
> nach einem Neustart also weiter.

**Beenden:** `zdmc_devN_inputLimit = 0` setzen (Gerät geht in Standby),
danach `zdmc_devN_reverse` bzw. `zdmc_devN_dischargeAllowed` wieder auf `1`,
damit das Gerät in die Regelung zurückkehrt.

## Technische Details

### Wie hält die Implementierung Zugriffe gering?

**Schreiben (`KVS.Set`):** Das Script selbst schreibt nur **einmal beim
Start** (Seeding) – und nur für Keys, die noch fehlen. Während des
laufenden Betriebs schreibt das Script **nie** von sich aus in den KVS.
Jeder weitere Schreibvorgang kommt von außen: Dashboard (über
zendash_watch), Zeitplan des Proxys, zendash_watch selbst (`lastFull`),
Home Assistant oder curl.

**Lesen (`KVS.Get` / `KVS.GetMany`):** Das Script liest **nicht** in jedem
Regelzyklus neu. Es liest nur:

- einmal beim Start (Overrides lesen und fehlende Keys anlegen in einem
  Durchlauf), und
- danach **ereignisgesteuert**: Der Shelly meldet über einen
  `Shelly.addStatusHandler` jede Änderung am KVS (`sys.kvs_rev`). Erst dann
  liest das Script die Keys neu ein.

Wie gelesen wird, hängt vom Zeitpunkt ab:

- **Beim Start** liest das Script jeden Key einzeln per `KVS.Get`,
  nacheinander (seit 5.3.2; 3 + 5 je Gerät, bei zwei Geräten 13 kurze
  Abfragen). Die
  `KVS.GetMany`-Antwort mit allen Keys und etags belegt etwa 2,3 kB auf
  einmal. Beim Start liegt der Grundstand noch höher als im Betrieb, das war
  bis 5.3.1 die höchste Speicherspitze.
- **Nach einer Änderung von außen** liest das Script alles mit einem
  einzigen `KVS.GetMany` (seit 5.3.5). Das passiert nur zwischen zwei
  Regelzyklen (seit 5.3.4), wenn kein Report im Speicher liegt, und bleibt
  so unter der Spitze des Regelzyklus. Die damals elf Einzelabfragen hätten den Shelly
  genau in dem Moment belastet, in dem das Dashboard dort schreibt: Beim
  manuellen Laden lief das `KVS.Set` des Watch-Scripts dadurch in Timeouts
  (5.3.2 bis 5.3.4).

Es wird also **kein Polling** betrieben – wie oft gelesen wird, hängt
allein davon ab, wie oft sich wirklich ein Wert ändert, nicht vom
Regelintervall.

#### Wann schreibt das Script welche KVS-Werte?

Maßgeblich sind die beiden CONFIG-Schalter `kvsEnabled` und
`kvsForceReseed`. Gelesen wird beim Start nach dem Banner, **vor** dem
SoC-Sync und vor dem Start des Regel-Timers (seit 5.3.7, Reihenfolge siehe
[Gesamtdoku 8.7](gesamtdoku.md#87-startprotokoll-banner)). Der SoC-Sync schreibt `minSoc` dadurch gleich mit
dem KVS-Wert aufs Gerät; ist der Key nicht lesbar oder ungültig, lässt er
`minSoc` auf dem Gerät unverändert. Ein abweichendes `inputLimit` wird erst
nach dem SoC-Sync aufs Gerät geschrieben.

| Zeitpunkt | `kvsEnabled: false` | `kvsEnabled: true`, `kvsForceReseed: false` (Standard) | `kvsEnabled: true`, `kvsForceReseed: true` |
| --- | --- | --- | --- |
| Start, vor dem Regelbetrieb | **kein KVS-Zugriff**, weder lesend noch schreibend. Log: `KVS-Funktion ist deaktiviert - KVS wird ignoriert.` | je Key 1× `KVS.Get`, `KVS.Set` **nur für fehlende Keys** – bestehende Live-Overrides bleiben erhalten | je Key 1× `KVS.Get`, danach `KVS.Set` für **alle** Keys – bestehende Live-Overrides werden überschrieben |
| Laufender Regelbetrieb | – | **nie** | **nie** |
| Bei KVS-Änderung von außen | – | nur **Lesen** (1× `KVS.GetMany`) | nur **Lesen** (1× `KVS.GetMany`) |
| Bei Skript-Neustart | – | erneut nur fehlende Keys (im Normalfall: keine) | erneut **alle** Keys |

Geschrieben werden immer genau diese Keys – insgesamt `3 + 4 × Geräteanzahl`
(bei zwei Geräten also 11). `zdmc_devN_gridOffMode` wird gelesen, aber nie
angelegt, denn es gibt keinen CONFIG-Wert dafür:

| Key | geschriebener Wert | Wertebereich der Quelle |
| --- | --- | --- |
| `zdmc_setpoint` | `CONFIG.setpoint` | −40 … 40 W |
| `zdmc_dischargeFixed` | `CONFIG.dischargeFixed` | `0` oder `≥ dischargeStartupPower` W |
| `zdmc_dischargeResetMargin` | `CONFIG.dischargeResetMargin` | 3 … 79 % (ganzzahlig) |
| `zdmc_devN_dischargeAllowed` | `1`, außer `dischargeAllowed: false` → `0` | `0` / `1` |
| `zdmc_devN_reverse` | `1` bei `reverse: true`, sonst `0` | `0` / `1` |
| `zdmc_devN_minSoc` | `CONFIG.devices[N].minSoc` | 10 … `maxSoc − 5` % |
| `zdmc_devN_inputLimit` | `CONFIG.devices[N].inputLimit` | 0 … `maxInputPower` |

> ℹ️ Geschrieben wird der **normalisierte** CONFIG-Wert, also der Stand
> *nach* der Klemmung beim Start ([Gesamtdoku 4a](gesamtdoku.md#4a-plausibilitätsprüfungen-config-validierung-beim-start)) – nicht zwingend das, was
> wörtlich im CONFIG-Block steht. Beispiel: `setpoint: -60` im CONFIG landet
> als `-40` im KVS.

> ℹ️ Angelegt wird ein Key nur, wenn `KVS.Get` ausdrücklich „Key fehlt“
> meldet (Fehlercode `-105`, „not found“). Bei jedem anderen Lesefehler bleibt
> der Key unangetastet. So überschreibt ein kurzzeitig nicht lesbarer KVS
> keinen bestehenden Live-Override. Am Ende steht dann
> `FEHLER (KVS/kvs): N Key(s) nicht lesbar - CONFIG dafuer unveraendert`.

Angelegt wird nur beim Start. Das Nachlesen nach einer KVS-Änderung von
außen schreibt nie (bis 5.3.1 war dafür eine eigene Seed-Funktion
zuständig, die nach dem Start freigegeben wurde).

#### Wann liest das Script?

| Auslöser | `kvsEnabled: false` | `kvsEnabled: true` |
| --- | --- | --- |
| Einlesen beim Start (inkl. Anlegen fehlender Keys) | – | 1× `KVS.Get` je Key (`Lade KVS-Overrides (fehlende Keys werden angelegt)...`) |
| Änderung an einem beliebigen KVS-Key | – | 1× `KVS.GetMany`, ausgelöst über `sys.kvs_rev`; mehrere Änderungen kurz nacheinander ergeben höchstens einen weiteren Durchlauf. Auch Keys, die der Controller nicht nutzt (z. B. `lastFull`), lösen das aus. Am Ende: `KVS-Overrides aktualisiert.` |
| Regelzyklus | – | **kein** Zugriff |

Der Status-Handler wird nur bei `kvsEnabled: true` überhaupt registriert
(`KVS Event-Listener aktiv.`).

> ℹ️ **KVS-Übernahme zwischen zwei Regelzyklen (seit 5.3.4).** Eine
> KVS-Änderung wird nur vorgemerkt. Gelesen wird, sobald kein Regelzyklus
> läuft, also sofort oder direkt nach dem Ende des laufenden Zyklus. Während
> der Übernahme (Lesen aller Keys und gegebenenfalls Schreiben von
> `minSoc`/`inputLimit`/`gridOffMode` aufs Gerät, siehe [Live-überschreibbare Werte](#live-überschreibbare-werte)) setzt der Regeltakt aus. Es
> läuft nie mehr als eine Übernahme gleichzeitig. Kommen mehrere Änderungen
> kurz nacheinander, etwa die drei Keys beim manuellen Laden aus dem
> Dashboard, folgt höchstens ein weiterer Durchlauf.
>
> Grund: Bis 5.3.3 startete jedes Ereignis sofort einen eigenen
> Lesedurchlauf, parallel zum Regelzyklus. Beim manuellen Laden liefen so
> drei Durchläufe plus der Geräte-Write gleichzeitig mit einem Report-Abruf.
> Die Speicherspitze stieg dabei von etwa 18,8 kB auf über 21 kB.
>
> Der neue Wert gilt ab dem nächsten Zyklus, spätestens etwa einen Zyklus
> nach der Änderung. Trotzdem: KVS-Werte bedienen, nicht takten.
>
> Hängt eine Übernahme länger als `watchdog`, regelt der Controller trotzdem
> weiter (Log: `KVS-Uebernahme haengt seit X ms - Regelung laeuft weiter`).
> Während des Starts heißt es im Log `KVS-Aenderung erkannt (Rev: N) - vorgemerkt`;
> übernommen wird dann direkt nach dem Start.

## Fehlersuche

Allgemein: [Fehlersuche](../doku/fehlersuche.md).

- **Wert kommt nicht an:** `kvsEnabled` prüfen, mit `debug: true` zeigt das Log ungültige Werte (`… - ignoriert`).
- **Dashboard ändert nichts:** zeigt `kvsHost` in zendash_watch auf den richtigen Shelly?

### Wann KVS-Keys gelöscht werden müssen

Die Live-Einstellungen eines Speichers hängen an seiner **Position** in `CONFIG.devices` (`zdmc_dev0_…` = erster Eintrag), nicht an IP oder Seriennummer. Ändert sich, welcher Speicher an welcher Position steht, bleiben die Keys stehen und gelten für den falschen Speicher – ohne Fehlermeldung. Den ganzen KVS-Speicher muss man nie löschen, nur die `zdmc_*`-Keys der Suite. Keys anderer Anwendungen bleiben unberührt.

**Welche Keys es gibt und was `kvsForceReseed` davon zurücksetzt:**

| Key | Herkunft | von `kvsForceReseed` überschrieben |
| --- | --- | --- |
| `zdmc_setpoint`, `zdmc_dischargeResetMargin`, `zdmc_dischargeFixed` | CONFIG, Dashboard, Zeitplan, HA | ja |
| `zdmc_devN_dischargeAllowed`, `_reverse`, `_minSoc`, `_inputLimit` | CONFIG, Dashboard, Zeitplan, HA | ja |
| `zdmc_devN_gridOffMode` | nur Dashboard/KVS, kein CONFIG-Wert | **nein** |
| `zdmc_devN_lastFull` | zendash_watch (Tag der letzten Vollladung) | **nein**, der Controller kennt den Key nicht |

`kvsForceReseed` reicht deshalb nur, wenn sich Werte im CONFIG-Block geändert haben – nicht, wenn sich die Zuordnung der Speicher ändert.

**Löschen nötig:**

| Fall | Was löschen | Was sonst passiert |
| --- | --- | --- |
| Reihenfolge der Speicher geändert | alle `zdmc_devN_*` | Reserve, Sperren, `gridOffMode` und `lastFull` gelten für den jeweils anderen Speicher. `gridOffMode` gibt es nur bei Pro-Geräten; was ein anderes Gerät mit dem Wert macht, ist nicht geprüft. |
| Speicher an einer Position gegen ein anderes Gerät getauscht | `zdmc_devN_*` dieser Position | Das neue Gerät erbt die Einstellungen des alten, z. B. eine Entladesperre. |
| Speicher entfernt und später wieder einer hinzugefügt | `zdmc_devN_*` ab der neuen Geräteanzahl | Die Keys entfernter Geräte bleiben liegen. Der Controller liest sie nicht, solange die Position leer ist – ein neues Gerät dort erbt sie. Am besten gleich beim Entfernen löschen. |
| Controller auf einen anderen Shelly verlegt | alle `zdmc_*` auf dem **alten** Shelly | Aufräumen. Zeigt `kvsHost` in zendash_watch versehentlich noch auf den alten Shelly, schreibt das Dashboard dorthin und der Controller sieht nichts davon. Auf dem neuen Shelly legt der Controller die Keys beim Start aus dem CONFIG-Block an; Live-Änderungen von vorher gehen dabei verloren. |

**Nicht nötig:** Script-Update, neue IP eines Speichers an gleicher Position, Namensänderung, geänderte Werte im CONFIG-Block (dafür `kvsForceReseed: true` einmal setzen), ungültige Werte in der KVS (werden ignoriert, siehe [Live-überschreibbare Werte](#live-überschreibbare-werte)).

**Am einfachsten:** Configurator ab 3.6.0, Startdialog → „Geräte entfernt oder umsortiert?“ ([Configurator → Geräte entfernt oder umsortiert?](../Multiconfigurator/readme.md#geräte-entfernt-oder-umsortiert)). Der Helfer stoppt zendash_watch und Controller, löscht **alle** `zdmc_*`-Keys auf dem Controller-Shelly (auch `gridOffMode` und `lastFull`) und startet beide wieder. Für den Fall „Controller verlegt“ (Keys auf dem **alten** Shelly) gilt weiter der Ablauf von Hand.

**Ablauf von Hand:**

1. **Controller-Script stoppen.** Sonst schreiben Dashboard, zendash_watch oder der Zeitplan des Proxys zwischendurch wieder Keys.
2. In der Weboberfläche des Controller-Shellys unter KVS (Bild unter [KVS Store im Shelly](#kvs-store-im-shelly)) die betroffenen `zdmc_*`-Keys löschen, oder per RPC je Key:

    ```
    curl "http://<IP-Controller-Shelly>/rpc/KVS.Delete?key=zdmc_dev1_minSoc"
    ```

3. **Controller-Script starten.** Fehlende Keys legt er aus dem CONFIG-Block neu an. `gridOffMode` und `lastFull` entstehen erst wieder, wenn jemand sie setzt.

**Folgen:** Die Meldung „seit X Tagen nicht voll“ zählt neu. Live-Einstellungen gelten wieder so, wie sie im CONFIG-Block stehen.

**Außerhalb der KVS** hängen ebenfalls am Index und müssen beim Umsortieren im Proxy von Hand neu zugeordnet werden: Zeitplan und Kalibrierplan je Gerät, ThingSpeak-Write-Keys und ThingsBoard-Tokens je Hub. Die Statistik vermischt ab dem Umsortieren beide Geräte.
