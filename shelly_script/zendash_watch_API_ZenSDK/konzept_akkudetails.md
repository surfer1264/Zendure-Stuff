# Konzept: Alle Daten der Speicher und Akkupacks anzeigen

Stand 27.12.2026. Entschieden: Variante A (Proxy holt den Report auf Abruf), nur Momentansicht, keine Warnungen, kein Home Assistant,
Takt 32 s. Noch nicht gebaut. Anlass: Wunsch aus der Nutzergruppe, alle Werte der SolarFlows sichtbar zu machen, vor allem die der
Akkupacks. Arbeitspapier, nicht Teil der Nutzer-Doku (auf der Doku-Seite ausgeschlossen über `konzept_*.md`).

## Ziel

- Im Dashboard je Speicher den **vollständigen Report** ansehen: alle Hub-Werte und je Akkupack alle Werte.
- Packs eines Speichers nebeneinander sehen (Ladestand, Zellspannung, Temperatur), damit Unterschiede auffallen.
- **Ohne Mehrbelastung der Shellys** und mit möglichst wenig zusätzlicher Last auf den Speichern.

## Entscheidungen (27.12.2026)

| Frage | Entscheidung |
| --- | --- |
| Weg der Daten | Variante A: Proxy holt den Report direkt vom Speicher, nur auf Abruf |
| Verlauf | nein, Momentansicht reicht |
| Home Assistant | nein |
| Warnungen (Zellspreizung, Temperatur) | nein, nur anzeigen |
| Takt | 32 s, im bestehenden `config_api`-Abgleich des Dashboards (`CONFIG_SEC`) |

## Ausgangslage (geprüft)

**Abfragen der Speicher heute** (`GET /properties/report`):

| Wer | Takt | Wann |
| --- | --- | --- |
| Controller | 4 s (`interval: 4000`) | immer |
| zendash | 8 s (`api.pollIntervalSec`, mindestens 4) | nur bei offenem Dashboard (letzte Anfrage höchstens 15 s her), bei manuellem Laden oder einmalig für den Cloud-Upload |
| zendash, Watchdog | 120 s (`watchdog.intervalSec`, mindestens 60) | sonst, nur Speicher mit `watch` |
| Proxy | – | fragt Speicher heute nur für den HEMS-Status direkt (`POST /rpc`, höchstens alle 300 s) und in der Diagnose |

**Takte im Dashboard:** `status_api` alle 4 s (`POLL_SEC`), `config_api` alle 32 s (`CONFIG_SEC`). Im 32-s-Abgleich holt das Dashboard auch
den HEMS-Status vom Proxy (`updateHems()`, Endpunkt `/hems`). Bei verborgenem Tab hält das Dashboard alle Abfragen an.

**Was zendash schon weitergibt** (`status_api`, je Hub): Ladestand, Leistungen, Grenzen, Temperatur, `minVol` (kleinste Zellspannung aller
Packs), `packTempLow` (kühlstes Pack), `isError`, `heatState` und `packs` als kompakte Liste `[[maxTemp °C, minVol roh], …]`. Das Dashboard
zeigt das im Block „Technische Details“ der Speicherkarte (Schalter im Menü „Ansicht“). Ladestand, `maxVol`, Leistung, Zustand und Firmware je
Pack fehlen.

**Der Proxy kennt die IPs der Speicher schon.** `config_api` liefert je Gerät `id`, `ip`, `label`. `hems_ips_merken()` übernimmt die IPs aus
jeder `config_api`-Antwort, die durch den Proxy läuft (`zendure_proxy.py`, Abschnitt „HEMS-Status“). Dort gibt es auch das passende Muster:
Abfrage nur auf Anfrage des Dashboards, mit Mindestabstand, Gerät für Gerät in einem eigenen Thread, bei Aussetzern bleibt der letzte Stand.

**Proxy vorhanden?** Das Dashboard erkennt es heute an der Antwort auf `/hems`: ohne Proxy 404, dann bleibt die HEMS-Anzeige leer.

**Reports der Geräte** (Beispiele in `shelly_script/CLAUDE.md`, SF800, SF800 Pro, SF2400 Pro, Report-`version` 3 und 4):

- Je Pack immer dieselben Felder: `sn`, `packType`, `socLevel`, `state`, `power`, `maxTemp`, `totalVol`, `batcur`, `maxVol`, `minVol`,
  `softVersion`. Beim SF800 mit `version` 3 zusätzlich `heatState`.
- Am Hub unterscheiden sich die Geräte: `gridOffPower`, `gridOffMode`, `Fanmode`, `Fanspeed` nur bei den Pro-Geräten, `solarPower1…4` je
  nach Zahl der PV-Eingänge. `version` 4 bringt neue Felder unbekannter Bedeutung (`chargeAvailPower`, `dischargeAvailPower`, `derateFlag`,
  `acReverse`, `reset`, `offGridSurplus`).
- Größe: etwa 1,5 kB (1 Pack) bis 2,5 kB (3 Packs), geschätzt aus den Beispielen. Für Python unerheblich, für den Shelly viel.

## Varianten

### A – Proxy holt den Report auf Abruf (entschieden)

```text
Dashboard: Fenster „Alle Werte“ offen und Tab sichtbar
   │  GET /report?dev=<id>   beim Öffnen sofort, danach im config_api-Abgleich (32 s)
   ▼
Proxy ── GET http://<IP-Speicher>/properties/report ──► Speicher
   │  Zwischenspeicher je Gerät (25 s), höchstens eine Abfrage je Gerät gleichzeitig
   ▼
Rohreport an den Browser, Aufbereitung im Browser
```

- **Shellys:** unverändert. Kein zusätzlicher Speicher, kein Risiko für Regelung und Watchdog.
- **Speicher:** eine zusätzliche Abfrage je 32 s, und nur für das Gerät, dessen Fenster offen ist. Zum Vergleich: Der Controller fragt im
  selben Zeitraum 8-mal. Mehrere offene Browser teilen sich den Zwischenspeicher (25 s, knapp unter dem Takt, damit jeder Abgleich frische
  Werte bekommt).
- **Proxy:** reicht den Text nur durch (Größe begrenzt, z. B. 16 kB), speichert nichts dauerhaft.
- **IPs:** wie beim HEMS-Status aus `config_api`. Nur bekannte Geräte-IDs, keine freie Adresse von außen (sonst wäre der Proxy ein offenes
  Tor ins Heimnetz).
- **Fehler:** Antwortet der Speicher nicht, liefert der Proxy den letzten Stand mit Alter und Hinweis.
- **Alle Plattformen:** lokaler Proxy, Home-Assistant-App und Synology-Paket gleich, nur Python 3.8.

### B – zendash gibt mehr Pack-Werte weiter (nicht weiter verfolgt)

zendash liest `packData` ohnehin für den Watchdog. Die Liste `packs` ließe sich um `socLevel`, `maxVol` und `power` erweitern. Das kostet
Speicher im Shelly und bringt nur einen Teil der Werte. Den ganzen Report durch den Shelly zu reichen ist ausgeschlossen: Die Antwort müsste
beim Senden ganz in seinem Speicher liegen. Nicht weiter verfolgt (Entscheidung 27.12.2026). Die Ansicht gibt es nur mit Proxy.

### C – Browser fragt den Speicher direkt (verworfen)

zenSDK sendet vermutlich keine CORS-Kopfzeilen (nicht geprüft), und von außen wäre der Speicher nicht erreichbar.

## Designkonzept

### Wo es sitzt

Die Speicherkarten sind schmal (Raster ab 18rem je Karte) und stehen nebeneinander auf gleicher Höhe. Ein vollständiger Report mit bis zu
vier Packs passt dort nicht hinein, ohne alle Karten einer Reihe in die Länge zu ziehen. Deshalb:

- **Einstieg:** im Block „Technische Details“ der Speicherkarte, unter der letzten Zeile, ein Knopf **„Alle Werte“** (Nebenaktion,
  umrandet, `.btn.sec`). Nur sichtbar, wenn ein Proxy da ist (`/hems` antwortet), sonst entfällt er ohne Hinweis.
- **Anzeige:** ein **Fenster über dem Dashboard** (`<dialog>`, modal), breit genug für Packs nebeneinander. Auf dem Handy füllt es den
  Bildschirm.
- **Abfrage** nur, solange das Fenster offen ist: beim Öffnen sofort, danach im 32-s-Abgleich. Schließen, Tab verbergen oder Abbruch des
  Pollings beendet sie.

Verworfen: Klappblock in der Karte (zu schmal, Karten springen in der Höhe) und eigene Proxy-Seite wie `/preise` (Wechsel weg vom
Dashboard, kein Bezug zur Karte).

### Aufbau des Fensters

```text
┌──────────────────────────────────────────────────────────────────────────┐
│ Alle Werte · Speicher Garage                                      [ ✕ ]  │
│ solarFlow800Pro · Report-Version 3 · Stand vor 12 s                      │
│                                        Seriennummern ganz zeigen  (○──)  │
├──────────────────────────────────────────────────────────────────────────┤
│ AKKUPACKS                                                                │
│                     Pack 1          Pack 2          Pack 3               │
│ Seriennummer        …4711           …0815           …2342                │
│ Ladestand           18 %            19 %            20 %                 │
│ Zelle min / max     3,13 / 3,15 V   3,14 / 3,14 V   3,15 / 3,16 V        │
│ Spreizung           20 mV           0 mV            10 mV                │
│ Temperatur          22,0 °C         17,0 °C         17,0 °C              │
│ Spannung            47,10 V         47,10 V         47,30 V              │
│ Leistung            240 W           268 W           241 W                │
│ Zustand             2 · entlädt     2 · entlädt     2 · entlädt          │
│ Typ / Firmware      300 / 4354      300 / 4354      300 / 4354           │
├──────────────────────────────────────────────────────────────────────────┤
│ SPEICHER                                                                 │
│ Leistung                   │ Akku und Grenzen        │ Zustand           │
│ Ins Haus        636 W      │ Ladestand     19 %      │ acMode   2 · …    │
│ Vom Netz          0 W      │ Reserve       15 %      │ socLimit 0 · …    │
│ PV gesamt         0 W      │ Ladegrenze   100 %      │ is_error 0        │
│ PV 1 … 4    0/0/0/0 W      │ Akkuspannung 47,11 V    │ Temperatur 27,0 °C│
│ Offgrid         105 W      │ Laden max   1000 W      │ WLAN    −32 dBm   │
├──────────────────────────────────────────────────────────────────────────┤
│ ▸ Weitere Felder (n)                                                     │
└──────────────────────────────────────────────────────────────────────────┘
```

(Werte aus dem Beispiel SF800 Pro in `CLAUDE.md`, Seriennummern erfunden. Der Text bei `acMode`, `socLimit`, Zustand ist hier gekürzt.)

1. **Kopf:** Titel mit Name des Speichers (`label`), darunter Gerät (`product`), Report-`version` und Alter („Stand vor 12 s“, zählt
   sekündlich hoch). Rechts oben Schließen. Darunter rechts der Schalter „Seriennummern ganz zeigen“ (Zustand an/aus → `.sw-btn`,
   `role="switch"`), Standard aus.
2. **Akkupacks als Tabelle, Packs in Spalten.** Werte stehen in einer Zeile nebeneinander, so fallen Unterschiede ohne Farbe auf.
   - Zeilen in dieser Reihenfolge: Seriennummer, Ladestand, Zelle min/max, Spreizung (`maxVol − minVol` in mV, gerechnet), Temperatur
     (`maxTemp`), Spannung (`totalVol`), Leistung (`power`), Zustand (`state`), Typ/Firmware (`packType`, `softVersion`), bei Bedarf
     `heatState`.
   - `minVol` 0 = Pack schläft: Zelle und Spreizung als „schläft“, wie heute in „Technische Details“.
   - Bei einem Pack bleibt es eine Tabelle mit einer Spalte (gleiches Bild bei allen Geräten).
   - Schmaler Bildschirm: Tabelle waagerecht verschiebbar, erste Spalte (Bezeichnung) bleibt stehen.
3. **Speicher (Hub):** bekannte Felder in drei Gruppen nebeneinander, auf dem Handy untereinander. Nur Felder, die der Report hat
   (Pro-Felder erscheinen nur bei Pro-Geräten).
   - Leistung: `outputHomePower`, `gridInputPower`, `solarInputPower`, `solarPower1…4`, `packInputPower`/`outputPackPower`, `gridOffPower`.
   - Akku und Grenzen: `electricLevel`, `minSoc`, `socSet`, `BatVolt`, `inputLimit`, `outputLimit`, `chargeMaxLimit`, `inverseMaxPower`.
   - Zustand: `acMode`, `socLimit`, `socStatus`, `gridReverse`, `smartMode`, `is_error`, `hyperTmp`, `heatState`, `rssi`, `packNum`,
     `gridOffMode`.
4. **Weitere Felder:** eingeklappt (`<details>`), mit Anzahl. Alle übrigen Felder alphabetisch, Rohwert, bei unbekannten Feldern der Zusatz
   „Bedeutung unbekannt“. Auch die Felder aus 2 und 3 nicht doppelt, nur der Rest.

### Darstellung der Werte

- **Umgerechnet, mit Einheit,** nach dem Wörterbuch der Felder (siehe unten). Der Rohwert steht im Tooltip (`title`) und in „Weitere
  Felder“ nicht noch einmal.
- **Schrift:** Werte in IBM Plex Mono wie die Tabelle „Technische Details“ (`.kv`), Bezeichnungen in `--text-muted`. Zahlen rechtsbündig,
  damit Stellen untereinander stehen.
- **Zustände als Zahl und Text** wie in „Technische Details“: `2 · entlädt`. Text nur, wo die Bedeutung belegt ist (`acMode`, `socLimit`,
  `socStatus`, `gridReverse`, `is_error`). `state` je Pack und `packState`: Bedeutung nicht in `CLAUDE.md` → nur die Zahl, bis sie belegt ist.
- **Keine Warnfarben,** auch nicht bei großer Spreizung oder Temperaturunterschied (Entscheidung). Die einzigen Farben: Text, gedämpfter
  Text, Rand. Keine Schrift auf `--teal-deep`.
- **Seriennummern** gekürzt auf die letzten 4 Zeichen (`…4711`), ganz nur mit dem Schalter. Der Schalter gilt für das ganze Fenster und wird
  nicht gespeichert (beim nächsten Öffnen wieder aus).
- **Hell und dunkel:** nur bestehende Variablen (`--surface`, `--surface-2`, `--text`, `--text-muted`, `--border`), damit WCAG AA wie im
  übrigen Dashboard gilt. Vor dem Einbau in beiden Modi ansehen (Edge headless `--screenshot`).

### Zustände des Fensters

| Zustand | Anzeige |
| --- | --- |
| Erste Abfrage läuft | Gerüst mit Bezeichnungen, Werte als „–“, im Kopf „wird geladen …“ |
| Werte da | wie oben, „Stand vor n s“ |
| Speicher antwortet nicht, letzter Stand vorhanden | letzter Stand, Werte gedämpft (`--text-muted`), im Kopf „keine Antwort vom Speicher · Stand vor n min“ |
| Speicher antwortet nicht, kein Stand | Hinweis „keine Antwort vom Speicher“, keine Tabelle |
| Proxy fehlt oder alt (404) | Knopf „Alle Werte“ erscheint gar nicht |
| Report ohne `packData` | Abschnitt Akkupacks mit Hinweis „Gerät liefert keine Packdaten“ |

### Bedienung und Zugänglichkeit

- `<dialog>` mit `aria-labelledby` auf den Titel. Öffnen per Knopf, Schließen mit ✕, Esc oder Klick neben das Fenster. Danach geht der Fokus
  zurück auf „Alle Werte“.
- Pack-Tabelle als echte `<table>` mit `<th scope="col">` (Pack 1 …) und `<th scope="row">` (Bezeichnungen).
- Alter und Fehlerhinweis in einem Bereich mit `aria-live="polite"`, aber nur bei Wechsel des Zustands, nicht bei jedem Hochzählen.
- Texte in DE, EN, FR über die bestehende Übersetzung des Dashboards (`t()`).

### Wörterbuch der Felder

- Statische JSON-Datei, vom Proxy ausgeliefert, vom Dashboard beim ersten Öffnen einmal geladen. Je Feld: Gruppe, Name (DE/EN/FR), Einheit,
  Umrechnung (`faktor`, `kelvin10`), Texte für belegte Zustandswerte.
- Inhalt nur aus der Tabelle in `CLAUDE.md`. Felder ohne Eintrag erscheinen roh mit „Bedeutung unbekannt“. Neue Firmware-Felder brauchen so
  keine Code-Änderung, und nichts wird geraten.
- Wörterbuch fehlt (älterer Proxy, Ladefehler): alle Felder roh, Fenster bleibt nutzbar.

## Was nicht gemacht wird

- Nichts davon auf die Shellys.
- Kein Abfragen im Hintergrund, nur weil die Seite existiert.
- Kein Verlauf, keine Warnungen, keine Anbindung an Home Assistant.
- Keine Deutung unbekannter Felder (`faultLevel`, `batcur`, `state`, `packState`, neue Felder aus `version` 4).
- Keine Schreibbefehle an die Speicher.

## Schritte

1. Design als Muster (statische HTML-Seite mit den Beispielreports aus `CLAUDE.md`), in hell und dunkel ansehen, abstimmen.
2. Proxy: `/report?dev=<id>` mit Zwischenspeicher (25 s) und Größenbegrenzung, IPs aus `config_api` (Muster HEMS). Gleich in
   `HA_zendure_proxy/` und Synology-Paket.
3. Wörterbuch der Felder (DE/EN/FR) aus der Tabelle in `CLAUDE.md`.
4. Dashboard: Knopf „Alle Werte“ und Fenster.
5. Test gegen den Mock (`testController`, Reports aus `report_sf800_referenz.json` und den Beispielen) und am echten Gerät.

## Offene Fragen

1. Fenster über dem Dashboard (Vorschlag) oder doch Klappblock in der Karte?
2. Reihenfolge und Auswahl der Zeilen in der Pack-Tabelle und der Hub-Gruppen so passend?
3. Bedeutung von `state` (Pack) und `packState` (Hub): belegt jemand die Werte (z. B. 0 Ruhe, 1 lädt, 2 entlädt, wie es die Beispiele
   nahelegen)? Bis dahin nur die Zahl.
