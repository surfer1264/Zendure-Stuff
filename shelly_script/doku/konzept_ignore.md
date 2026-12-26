# Konzept: Gerät ignorieren (`ignore` statt `dryRun`)

Ein Speicher soll im Geräteblock stehen bleiben können, ohne dass der Controller ihn sieht. Dafür wird der Testmodus `dryRun` zu `ignore` umgebaut. Weder Controller noch zendash fragen das Gerät ab. Dashboard und Diagnose führen es nur noch als „Ignore“, Zeitplan und Strompreis lassen es aus.

Stand: Konzept vom 26.12.2026, Entscheidungen eingearbeitet (siehe letzter Abschnitt). Noch nichts umgesetzt.

## Anforderungen

Diese Punkte stammen vom Nutzer:

- `dryRun` wird nicht mehr gebraucht. Es wird in `ignore: true/false` im Geräteblock umbenannt, und die Logik wird entsprechend umgebaut.
- Bei `ignore: true` ist das Gerät für den Controller unsichtbar. Es fließt nicht in Lade- und Entladestrategien ein.
- Der Configurator bietet `ignore` als Parameter an. Bei einem Update wird aus `dryRun: Wert` automatisch `ignore: Wert`.
- Beide Scripte bekommen den gleichen Geräteblock.
- Kopplung an `watch` (Watchdog):

  | `ignore` | `watch` | gültig? |
  |---|---|---|
  | true | false | ja |
  | true | true | **nein** → wird zu `watch: false` |
  | false | true | ja (Standard) |
  | false | false | ja |

- Das Controller-Log zeigt `IGNORE` statt `DRYRUN`.
- zendash gibt `ignore` über `config_api` aus. Das Dashboard kennzeichnet das Gerät mit „Ignore“.
- Zeitplan und Strompreis berücksichtigen ignorierte Geräte nicht.
- Die Diagnose (Selbstcheck) zeigt `ignore` an.
- Auf Auswirkungen zu prüfen: `bericht.py`, `analyse.py`, Controller, zendash.

## Was „unsichtbar“ heißt

Ein ignoriertes Gerät bleibt im Geräteblock **an seiner Stelle**. Der Index `i` muss gleich bleiben, denn über ihn hängen die KVS-Schlüssel `zdmc_dev{i}_…` von Controller, zendash und Proxy zusammen. Würde man das Gerät beim Start aus der Liste entfernen, verschöben sich alle folgenden Indizes.

Der Controller tut für ein ignoriertes Gerät **nichts**:

- Er fragt es nicht ab (kein HTTP, kein Fehlerzähler, keine Meldung „nicht erreichbar“).
- Er schreibt nichts darauf: kein `outputLimit`/`inputLimit`, kein `acMode`, kein `gridReverse`, keine SoC-Grenzen, kein `inputLimit`- oder `gridOffMode`-Abgleich.
- Bei Gewichtung, Verteilung, Konzentrieren/Verteilen, Rebalancing und der Flottensperre für `gridReverse` zählt es nicht mit.

Das Gerät selbst läuft weiter, gesteuert von der Zendure-App, von Home Assistant oder von gar nichts. Gibt es Leistung ab oder nimmt es welche auf, sieht der Controller das nur über den Zähler, wie jeden anderen Verbraucher im Haus, und regelt mit den übrigen Speichern dagegen. Das gehört so in die Benutzerdoku.

## Unterschied zum bisherigen `dryRun`

| | `dryRun: true` (bisher) | `ignore: true` (neu) |
|---|---|---|
| Abfrage durch Controller | ja | nein |
| Gewichtung/Verteilung | ja, als ob es geregelt würde | nein |
| Schreiben aufs Gerät | nein, nur Log „würde schreiben“ | nein |
| Fehler/Meldung „nicht erreichbar“ | ja | nein |
| Zweck | Testen mit echten Daten | Gerät vorübergehend herausnehmen |

**Folge für die Übernahme:** Wird aus `dryRun: true` beim Update `ignore: true`, verhält sich das Gerät danach anders: Es wird nicht mehr mitgerechnet. Das ist gewollt (siehe Anforderungen), muss aber im Changelog und im Configurator-Hinweis stehen.

**`dryRun` fällt ganz weg (entschieden).** Davon betroffen:

- `doku/konzept_mqtt_adapter.md` setzt `dryRun` als Sicherheitsmodus für den Adapter voraus („Bis A1 bis A6 erfüllt sind: Adapter nur mit `dryRun` …“). Wird umgeschrieben auf „Adapter nur unter Aufsicht bzw. im Mock-Test (`testController`)“.
- `gesamtdoku.md` Kapitel 4c (Test mit zweitem `dryRun`-Eintrag für dieselbe IP) entfällt und wird durch „Gerät ignorieren“ ersetzt.

## Gemeinsamer Geräteblock

Heute unterscheiden sich die Blöcke: Der Controller hat `dryRun`, zendash hat `inputLimit` und `watch`. Künftig haben beide Scripte denselben Block:

```js
{
  ip: "192.168.178.143",
  label: "SF2400",
  minSoc: 15,
  maxSoc: 100,
  dischargeAllowed: true,
  reverse: true,
  maxInputPower: 1000,
  maxOutput: 800,
  inputLimit: 0,
  ignore: false,
  watch: true
}
```

- Der Controller liest `inputLimit` schon heute mit Standardwert 0. `watch` liest er nicht, der Schlüssel stört ihn aber nicht.
- zendash liest `ignore` neu. Ein mitkopiertes `dryRun` hat zendash schon bisher übergangen; das bleibt so.
- Der Configurator schreibt in beiden Scripten denselben Block (`buildControllerConfig`, `buildZdwConfig`, `CFG_KNOWN.ctrl.devices` und `.zdw.devices`).
- Das Speicherprinzip bleibt. Zwei Bool-Schlüssel mehr je Gerät im Controller fallen im Heap kaum ins Gewicht. Trotzdem vor/nach messen (Startphase `DEBUG MEM`).

## CONFIG-Schnittstelle und Rückwärtsverträglichkeit

`dryRun` ist Teil der CONFIG-Schnittstelle (CLAUDE.md, Regel 4). Damit ein von Hand gepflegtes `myconfig.js` nicht bricht:

- Der Controller wertet `ignore` aus. Fehlt `ignore` und steht `dryRun: true` im Block, gilt das Gerät ebenfalls als ignoriert. Beim Start erscheint dann eine Hinweiszeile: „dryRun ist ersetzt durch ignore“.
- `CONFIG_SCHEMA` bleibt bei 1, weil alte Blöcke weiter funktionieren.
- Der Configurator legt beim Einlesen `ignore = old.ignore ?? old.dryRun ?? false` an. `dryRun` kommt in die Liste der Alt-Schlüssel, die nicht weitergereicht werden (`CFG_NEVER_PASS`), damit es nicht doppelt auftaucht.
- Die Kopplung an `watch` erzwingt der Configurator. zendash erzwingt sie beim Start zusätzlich (`if (d.ignore) d.watch = false;`), damit auch ein von Hand geschriebener Block stimmt.
- `testController/testconfig.js` (nur lokal) und `Controller/Deploy/myconfig.js` sind auf `ignore` umzustellen. Die Mock-Tests müssen einen Fall mit `ignore: true` bekommen.

## Controller (`zerooutput_multi_kvs_src.js`)

Fundstellen von `dryRun` heute: Banner, Sollzeile, `applyOutputs`, `setGridReverseDevice`, `syncPropDevice`, `syncInputLimitDevice`, `syncSocLimitsDevice`.

Vorgeschlagener Umbau:

1. **Beim Start** einmal `cfg.ignore = !!(cfg.ignore || cfg.dryRun)` setzen (in der bestehenden Schleife für `minSoc`/`maxSoc`). Danach fragt nur noch `cfg.ignore` ab.
2. **Abfrage überspringen:** `buildPollOrder()` nimmt ignorierte Geräte nicht auf. Sie bleiben `available = false`, ohne Fehler und ohne Meldung. Damit fallen sie automatisch aus Gewichtung, Verteilung und Summen heraus, denn diese Stellen prüfen schon `ds.available`.
3. **Flottensperre korrigieren:** `allDevicesAtChargeLimit()` liefert heute `false`, sobald ein Gerät nicht verfügbar ist. Ein ignoriertes Gerät würde die Sperre also dauerhaft verhindern. Ignorierte Geräte müssen dort übersprungen werden statt zu blockieren.
4. **Schreiben:** Die bisherigen `cfg.dryRun`-Abfragen in `setGridReverseDevice`, `syncPropDevice`, `syncInputLimitDevice` und `syncSocLimitsDevice` werden zu `cfg.ignore`, als reines Überspringen ohne Logzeile. Der DRYRUN-Zweig in `applyOutputs` („würde schreiben“) entfällt.
5. **Watchdog-Zeit:** `CONFIG.watchdog = … CONFIG.devices.length * 9000 …` zählt nur nicht ignorierte Geräte.
6. **KVS:** Die Schlüssel `zdmc_dev{i}_…` bleiben für alle Indizes bestehen (Index-Stabilität, zendash erwartet sie). Für ignorierte Geräte übernimmt der Controller Werte nur in seine CONFIG und gleicht nichts mit dem Gerät ab (kein `s`-Sync).
7. **Alle Geräte ignoriert:** Der Controller startet. Beim Start erscheint die Warnung „kein Gerät aktiv – es wird nichts geregelt“, danach wird nur der Zähler gelesen. Er bricht nicht ab, damit KVS und Banner weiter funktionieren.

**Log (Anforderung „IGNORE statt DRYRUN“):**

- Banner: `- [dev2] SF800 (192.168.178.150): IGNORE – wird nicht geregelt`. Die übrigen Werte des Geräts entfallen, sie sind ohne Bedeutung.
- Im Regelzyklus erscheint **keine** Zeile für ein ignoriertes Gerät. Eine Zeile je Zyklus wäre nur Rauschen und kostet Zeit auf dem Shelly. Beim Start sagt das Banner einmal, welches Gerät ignoriert wird. Das reicht.
- Die Sollzeile verliert den Anhang `[DRYRUN - wird nicht geschrieben]`.

**Prüfung:** Referenzlauf 14 h, Seed 42, mit 5.4.2 gegen die neue Version.

- Ohne ignoriertes Gerät müssen die Stellbefehle identisch sein.
- Ein zweiter Lauf mit einem dritten Gerät `ignore: true` muss dieselben Stellbefehle für die beiden anderen ergeben und keinen HTTP-Aufruf an das dritte. Dafür im Mock die Aufrufe je Gerät zählen.

## zendash_watch (`zendash_watch_src.js`)

- **Start:** `ignore` normalisieren, bei `ignore` gilt `watch = false`. Ein ignoriertes Gerät zählt nicht in `WATCH_COUNT`.
- **Abfrage (entschieden): gar nicht**, auch nicht bei offenem Dashboard. `pollHubsSeq` überspringt das Gerät. Das spart Abfragen und Heap auf dem Dashboard-Shelly.
- **Letzte Vollladung (`lastFull`):** wird für ein ignoriertes Gerät nicht mehr gepflegt, der alte KVS-Wert bleibt stehen.
- **`config_api`:** Neues Feld `ignore: true|false` je Gerät in `buildDeviceDefaults()`. Ältere Proxys übersehen es, das Feld ist also abwärtsverträglich.
- **`status_api`:** Der Eintrag in `hubs[]` bleibt an seiner Stelle (gleiche `id`), aber nur mit `{id, ignore:true}` ohne Messwerte und **nicht** mit `online:false`. Sonst würden Dashboard, Diagnose und Proxy das Gerät als ausgefallen melden.
- **Auto-Stop beim manuellen Laden:** Gilt nicht für ignorierte Geräte. Den manuellen Ladebefehl setzt der Controller um, und der rührt das Gerät nicht an.
- **`kvs_set_api`:** Schlüssel `zdmc_dev{i}_…` eines ignorierten Geräts ablehnen (`success:false`, Grund „ignoriert“). So können auch Home Assistant und andere Programme keine Werte setzen, die ohnehin wirkungslos blieben.
- **Watchdog-Meldungen** (voll, Temperatur, Unterspannung, offline, 20 Tage nicht voll) entfallen automatisch über `watch: false`.
- **Log-Zeile beim Start:** Hinter dem Gerätenamen `[I]` statt `[W]`.

## Dashboard (`zendure-dashboard-neu.html`)

- Das Gerät bekommt nur noch eine schmale Kachel: Name und das Kennzeichen **„Ignore“**, dazu ein Satz Hilfetext („Dieses Gerät wird nicht abgefragt und nicht geregelt – Einstellung im Configurator“). Keine Messwerte, keine Bedienelemente, kein Energiefluss-Strang. „Ignore“ steht wörtlich so in allen drei Sprachen, weil es der Name des Schalters ist.
- **Summen (entschieden):** In Speicher-Ausgang, Gesamt-SoC und Gesamtkapazität fließt ein ignoriertes Gerät **nicht** ein, gleich wie im Controller. Seine Leistung steckt im Hausverbrauch.
- Der „offline“-Zustand und dessen Hinweise dürfen für ein ignoriertes Gerät nicht erscheinen.
- **Zeitplan-Hinweis auf der Kachel:** Statt „Plan · …“ erscheint „Plan · ignoriert“, oder der Hinweis entfällt (wie heute bei `nowatch`).
- Design nach CLAUDE.md: Das Kennzeichen ist eine neutrale Marke (`--text-muted`), keine Warnfarbe, WCAG AA in hell und dunkel.

## Proxy: Zeitplan und Strompreis

- **Zeitplan (`zeitplan.py`):** Er schaltet schon heute nur Geräte mit `watch: true` (`_switch_ids` u. a.). Über die Kopplung `ignore` → `watch: false` sind ignorierte Geräte bereits ausgeschlossen. Zusätzlich anzupassen:
  - Grenzwert-Prüfungen beim Speichern (`_limits` Summe `maxOutput`, `charge_max`, `minsoc_ceiling`) nur über nicht ignorierte Geräte.
  - Kalibrierung und Kälte-Weckruf bieten ignorierte Geräte nicht zur Auswahl an. Steht ein ignoriertes Gerät noch in `calib.devices` oder `coldKick.devices`, wird es still übergangen.
  - Die Geräteliste der Zeitplan-Seite zeigt es ausgegraut mit „Ignore“. Der Hinweis „nicht überwacht“ wird dort nicht angezeigt.
- **Strompreis (`preise.py`):** Keine Änderung. Er betrachtet schon heute nur Geräte mit `watch: true`. Weil `ignore: true` immer `watch: false` bedeutet, fällt ein ignoriertes Gerät automatisch heraus.
- **`_preis_eingriff`** arbeitet auf den Geräten des Zeitplans und ist damit abgedeckt.
- **ThingSpeak/ThingsBoard (`ts_bridge.py`):** Für ein ignoriertes Gerät liefert `status_api` keine Werte. Die Bridge lässt dessen Felder aus und schreibt **keine Nullen**, sonst entstehen falsche Einbrüche in den Kurven. Dieselbe Prüfung gilt für die Mitschrift der Berichtsstatistik.

## Diagnose (Selbstcheck im Proxy)

- In `zendure_proxy.py` (Geräteschleife des Selbstchecks) neuer Befund `info` **`devIgnore`**: „Gerät X wird vom Controller ignoriert“.
- Für ignorierte Geräte entfallen alle übrigen Gerätebefunde (`devOffline`, `noWatch`, `daLocked`, `empty`, `cellLow`/`cellReset`, `devCold`, `packCold`, `packFrost`). Es gibt keine Messwerte, und Kälte oder Frost am Akku meldet für dieses Gerät niemand. Das gehört als Warnsatz in die Doku zu `ignore`.
- Diagnosepaket (Text für den Support): In der Geräteliste steht hinter dem Namen „(ignore)“.
- Texte in DE/EN/FR auf der Diagnoseseite ergänzen.

## Auswertung: `analyse.py` und `bericht.py`

- `analyse.py` erkennt Geräte an der Logzeile `<Name>: SOC … | Soll … W` (`R_DEV`). Ein ignoriertes Gerät schreibt keine solche Zeile mehr und erscheint deshalb nicht in `geraete.csv`. Das ist richtig, denn es wurde nicht geregelt.
- Wird ein Gerät mitten im Zeitraum auf `ignore` gesetzt, endet seine Spalte. `bericht.py` zeigt dafür schon heute den Hinweis „Gerät kommt nicht über den ganzen Zeitraum im Log vor“. Keine Änderung nötig.
- Regelgüte und Netzsaldo bleiben richtig. Die Leistung des ignorierten Geräts steckt im Zähler, der „Speicher-Ausgang“ im Bericht enthält sie nicht. Das kommt als Satz in die Erklärung des Berichts.
- Neue Banner-Zeile `IGNORE`: `R_START` erkennt nur die Kopfzeilen, die Gerätezeilen des Banners werden nicht ausgewertet. Keine Änderung nötig, aber mit einem Testlog prüfen.
- Alte Logs mit `[DRYRUN …]` am Ende der Sollzeile werden weiter gelesen, denn `R_DEV` verlangt kein Zeilenende.

## Configurator

- Pro Gerät ein Schalter **„Controller ignoriert dieses Gerät“** (`ignore`), direkt neben „Watchdog überwacht dieses Gerät“.
- Ist `ignore` an, wird `watch` ausgeschaltet und gesperrt, mit Hinweis.
- Update-Weg: `ignore` aus `ignore` bzw. `dryRun` der eingelesenen Controller-Config. Ergebnisseite und Hinweis „aus dryRun wurde ignore“, wenn das passiert ist.
- `result_watch` und die Ergebniszusammenfassung führen ignorierte Geräte getrennt auf.
- Gilt gleich für `HA_zendure_installer/` (Kopie der Seite).
- Texte DE/EN/FR.

## Versionen und Doku

| Teil | Version (Vorschlag) | Grund |
|---|---|---|
| Controller | 5.5.0 | neues Verhalten, Schlüssel ersetzt |
| zendash_watch | 4.10.0 | neues Feld in `config_api`, Kopplung `watch` |
| Dashboard/Proxy | 9.1.0 | Kennzeichen, Zeitplan/Preis/Diagnose |
| Configurator | nächste Minor | neuer Schalter, Übernahme `dryRun` |

- `manifest_meta.json` (`helperMin`) prüfen. Dashboard und Proxy brauchen zendash ≥ 4.10.0 für das Feld `ignore`. Ohne das Feld verhalten sie sich wie heute.
- Doku in DE/EN/FR:
  - `Controller/readme*.md`: Beispiel-Block.
  - `gesamtdoku.md`: Parameter-Tabelle, Kapitel 4c ersetzen durch „Gerät ignorieren“, Ablaufbild Kapitel 12. Der Anker `#4c-testmodus-dryrun` wird in `benutzerdoku.md` und `controller.md` verlinkt, beide Links anpassen.
  - `zendash_watch_API_ZenSDK/readme*.md`: Satz zu `dryRun` streichen, `ignore` erklären.
  - `dashboard*.md`, `dashboard_zeitplan*.md`, `dashboard_strompreis*.md`: Kennzeichen, gesperrte Bedienung, Auswahl.
  - `doku/zendash_speichermodell.md`: Messfall A nennt `dryRun`, umbenennen.
  - `doku/begriffe.md`: Begriff „ignoriertes Gerät“.

## Reihenfolge der Umsetzung

1. Controller (inklusive Mock-Test mit `ignore`), Referenzlauf und Speichermessung.
2. zendash_watch (`config_api`, Kopplung, `kvs_set_api`).
3. Configurator (Schalter, Übernahme, gemeinsamer Block).
4. Proxy: Zeitplan, Diagnose, Dashboard. Danach `zeitplan_tests/run_all.py` mit neuen Fällen (ignoriertes Gerät in den Grenzwerten).
5. Doku in drei Sprachen, Changelogs.

## Entscheidungen (26.12.2026)

1. `dryRun` fällt ganz weg, auch als Entwicklerschalter. MQTT-Konzept und `gesamtdoku.md` 4c werden angepasst.
2. Ignorierte Geräte fließen nicht in die Summen des Dashboards ein.
3. zendash fragt ein ignoriertes Gerät gar nicht ab, auch nicht bei offenem Dashboard. Die Kachel zeigt nur „Ignore“.
4. `kvs_set_api` lehnt Schlüssel ignorierter Geräte ab.
