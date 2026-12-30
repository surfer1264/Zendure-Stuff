# Konzept: Maximale Ausgangsleistung der ganzen Flotte

Heute begrenzt der Controller nur jedes Gerät einzeln (`maxOutput`). Dazu kommt eine Grenze für die Summe aller Speicher: `maxOutputTotal` in der CONFIG und `zdmc_maxOutputTotal` in der KVS. Ohne Eintrag bleibt alles wie bisher.

Stand: Konzept vom 30.12.2026. Noch nichts umgesetzt.

## Anforderungen

Diese Punkte stammen vom Nutzer:

- Eine maximale Ausgangsleistung für die ganze Flotte, einfach und sicher.
- Einstellbar in der CONFIG und zusätzlich über die KVS.
- Der CONFIG-Wert ist zunächst die Summe aller konfigurierten `maxOutput`.
- Der KVS-Wert ist zunächst `0`. `0` heißt: Summe aller Maximalwerte.
- Steht in der CONFIG eine kleinere Grenze, führt `0` in der KVS auf diese zurück und hebt sie nicht auf.

## Ausgangslage (Controller 5.4.2)

- `maxOutput` gilt je Gerät und steht fest in der CONFIG. Zwei Speicher mit 800 W und 2.000 W dürfen zusammen 2.800 W liefern.
- `zdmc_dischargeFixed` hat keine eigene Obergrenze, am Ende greift nur `maxOutput` je Gerät.
- Wer die Summe heute begrenzen will, muss sie aufteilen, z. B. 400 W + 400 W. Ist ein Speicher leer oder gesperrt, bleiben nur 400 W.

## Werte

| Ort | Wert | Bedeutung |
|---|---|---|
| CONFIG `maxOutputTotal` | fehlt oder `0` (Standard) | Summe aller `maxOutput`, beim Start berechnet |
| | z. B. `800` | feste Obergrenze der Flotte in W |
| | größer als die Summe | wirkt wie die Summe |
| KVS `zdmc_maxOutputTotal` | `0` (Standard) | keine zusätzliche Grenze, der CONFIG-Wert gilt |
| | `dischargeStartupPower` bis CONFIG-Wert | Grenze im laufenden Betrieb |
| | alles andere | wird ignoriert, der letzte gültige Wert bleibt |

**Grundsatz:** Die KVS kann die Grenze der CONFIG nur senken, nie anheben. Ein Tippfehler oder eine falsche Automation führt höchstens zu weniger Leistung.

**Die Summe wird berechnet und nicht als Zahl in die CONFIG geschrieben.** Sonst bliebe nach einem neuen Speicher oder einem höheren `maxOutput` die alte Summe als Grenze stehen.

### Beispiele (800 W + 2.000 W)

| CONFIG | KVS | wirksame Grenze |
|---|---|---|
| fehlt | `0` | 2.800 W, wie heute |
| fehlt | `1200` | 1.200 W |
| `800` | `0` | 800 W |
| `800` | `600` | 600 W |
| `800` | `1200` | 800 W, wenn vorher `0` galt (Wert wird ignoriert) |

## Controller (`zerooutput_multi_kvs_src.js`)

### Start

```javascript
let sumMax = 0;
for (let i = 0; i < CONFIG.devices.length; i++) sumMax += CONFIG.devices[i].maxOutput;
if (!(CONFIG.maxOutputTotal > 0 && CONFIG.maxOutputTotal < sumMax)) CONFIG.maxOutputTotal = sumMax;
if (CONFIG.maxOutputTotal < CONFIG.dischargeStartupPower) CONFIG.maxOutputTotal = CONFIG.dischargeStartupPower;
let kvsMaxTotal = 0; // Live-Wert aus der KVS, 0 = CONFIG-Wert gilt
```

Die letzte Prüfung verhindert, dass eine Grenze unter der Startschwelle das Entladen ganz blockiert. Dafür gibt es `dischargeAllowed`.

### Regelzyklus

Nach Dämpfung und Fix-Entladung, vor `distributeDischarge()`:

```javascript
let fleetMax = kvsMaxTotal > 0 ? kvsMaxTotal : CONFIG.maxOutputTotal;
if (dischargeTarget > fleetMax) dischargeTarget = fleetMax;
```

- Die Grenze gilt damit auch für `dischargeFixed`.
- Die gedämpfte Größe `state.smoothedOutput` bleibt ungekappt.
- Verteilung, Gerätewechsel und `maxOutput` je Gerät bleiben unverändert.
- Das Laden ist nicht betroffen.

### KVS

- Neuer globaler Schlüssel in `kvsKey()` und `kvsField()`. Aus drei globalen Schlüsseln werden vier, der Versatz `n - 3` wird in beiden Funktionen zu `n - 4`.
- Fehlt der Schlüssel, legt ihn der Controller beim Start mit `0` an, wie bei `zdmc_dischargeFixed`.
- Der Wert löst keinen Schreibvorgang am Speicher aus. Er ändert nur die Rechnung im Controller.

### Log

- Startblock: eine Zeile mit der wirksamen CONFIG-Grenze.
- Laufzeit: je eine Zeile, wenn die Grenze zu greifen beginnt und wenn sie nicht mehr greift, nicht in jedem Zyklus.
- Die Zeile `Netzsaldo: … | Regelsignal: …` bleibt unverändert. `analyse.py` erkennt dort nur den Zusatz `[FIX]`. Ein weiterer Zusatz würde dazu führen, dass ältere Auswertungen diese Zyklen überspringen.

## Verhalten im Fehlerfall

| Fall | Verhalten |
|---|---|
| KVS beim Start nicht lesbar | CONFIG-Grenze gilt |
| KVS im Betrieb nicht lesbar | letzter gültiger Wert bleibt |
| Wert ungültig oder zu hoch | wird ignoriert, letzter gültiger Wert bleibt |
| Schlüssel im Betrieb gelöscht | letzter Wert bleibt bis zum Neustart, dann `0` |
| CONFIG-Grenze gesenkt, KVS-Wert liegt darüber | KVS-Wert wird beim Start ignoriert, CONFIG-Grenze gilt |

## Grenzen der Funktion

Die Grenze ist ein **Regelziel, keine Schutzfunktion**. Sie ersetzt weder die Einspeisegrenze am Gerät (`inverseMaxPower`) noch den Leitungsschutz. Das gehört so in die Benutzerdoku.

- **Bypass:** Ein voller Speicher gibt PV-Leistung ungesteuert ab. `applyBypassExcessCorrection()` nimmt dafür die anderen Speicher zurück. Liefert der Bypass allein mehr als die Grenze oder können die anderen nichts mehr zurücknehmen, liegt die Summe darüber.
- **Gerätewechsel:** Fährt ein Speicher hoch, während der andere noch herunterfährt, kann die Summe kurz über der Grenze liegen.
- **Schreib-Hysterese:** Änderungen unter `hysteresis` werden nicht geschrieben. Kleine Abweichungen sind deshalb möglich.
- **Nicht erreichbarer Speicher:** Er zählt nicht mit, auch wenn er noch liefert.
- **Verteilung:** Liegt die Grenze nicht über `spreadAbove` (Standard 800 W), arbeitet meist nur ein Speicher, sofern dessen `maxOutput` reicht.

## Übrige Teile

| Teil | Änderung |
|---|---|
| zendash_watch | `maxOutputTotal` in der CONFIG (gleicher Wert wie im Controller); `config_api` liefert CONFIG- und KVS-Wert; `kvs_set_api` lehnt ungültige Werte mit `400` ab. Der Versatz `3 + i * 5` in `configRespond()` ändert sich mit |
| Dashboard | Zahlenfeld neben der Fix-Entladung: „0 = aus · sonst {min} bis {max} W“; Texte DE/EN/FR |
| Zeitplan (`zeitplan.py`) | `_limits()` nimmt den kleineren Wert aus Summe `maxOutput` und CONFIG-Grenze. Eine höhere Fix-Leistung wird beim Speichern abgelehnt |
| Bericht (`statistik.py`, `analyse.py`) | `konfig_merken()` merkt sich die wirksame CONFIG-Grenze statt der Summe, sonst zählen Zyklen am Deckel als schlecht geregelt |
| Configurator | ein optionales Feld, das in beide Configs schreibt; leer = Summe. `maxOutputTotal` in `CFG_KNOWN` bei `ctrl` und `zdw` eintragen; Texte DE/EN/FR |
| Kopien | `HA_zendure_proxy/`, `HA_zendure_installer/` mitziehen |

Fehlt `maxOutputTotal` in `config_api` (ältere zendash-Version), blendet das Dashboard das Feld aus. Zeitplan und Bericht rechnen dann wie heute mit der Summe.

## Tests

1. **Ohne neuen Wert:** Simulationsvergleich mit 5.4.2 (`compare_runs.js`, gleicher Seed). Alle Stellbefehle müssen gleich bleiben.
2. **CONFIG 800 W, KVS `0`:** Summe der Stellwerte nie über 800 W (Rundung ±1 W je Gerät).
3. **KVS im Lauf:** `0` → `600` → `0`; dazu ungültige Werte (`-1`, `20`, Text, über CONFIG).
4. **Fix-Entladung über der Grenze:** wird gekappt.
5. **Bypass:** ein voller Speicher mit PV, der andere nimmt zurück.
6. **Speicher auf dem Shelly:** `mem_peak` vor und nach der Änderung messen, vor allem beim Start mit KVS.
7. **Proxy:** `zeitplan_tests/run_all.py` mit neuen Fällen für `_limits()`.

## Reihenfolge der Umsetzung

1. Controller mit KVS, Simulationsvergleich und Speichermessung.
2. zendash_watch (`config_api`, `kvs_set_api`).
3. Dashboard, Zeitplan und Bericht.
4. Configurator.
5. Doku in drei Sprachen (`kvs.md`, `gesamtdoku.md`, `API.md`, Dashboard-Seiten), Changelogs.

## Offene Punkte

1. **Bericht bei KVS-Grenze:** `konfig_merken()` hält nur einen Wert je Tag fest. Wird die Grenze tagsüber über die KVS gesenkt, zählen Zyklen am Deckel als schlecht geregelt. Vorschlag: zunächst hinnehmen und in der Doku nennen.
2. **Zeitplan:** Soll ein Zeitfenster die Grenze selbst setzen können? Vorschlag: nein, erst bei Bedarf.

## Entscheidungen (30.12.2026)

1. Der CONFIG-Wert ist zunächst die Summe aller `maxOutput`.
2. Der KVS-Wert ist zunächst `0`, das entspricht der Summe aller Maximalwerte.
3. `0` in der KVS führt auf den CONFIG-Wert zurück und hebt eine dort gesetzte kleinere Grenze nicht auf.
