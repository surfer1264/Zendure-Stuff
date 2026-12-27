# Konzept: Alle Daten der Speicher und Akkupacks anzeigen

Stand 27.12.2026. Entschieden: Variante A (Proxy holt den Report auf Abruf), nur Momentansicht, keine Warnungen, kein Home Assistant,
Takt 32 s. Gebaut in Dashboard/Proxy 9.1.0 (noch nicht veröffentlicht). Anlass: Wunsch aus der Nutzergruppe, alle Werte der SolarFlows sichtbar zu machen, vor allem die der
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
| Anzeige | Fenster über dem Dashboard; nicht Seitenleiste, nicht unter den Karten |
| Optik | A „Stapel“ (Gerät als Gehäuse, Packs als Module, Details zum gewählten Teil) |
| Einstieg | Symbol rechts im Kartenkopf, neben der Status-Pille |
| Seriennummern | nur die letzten 4 Stellen, kein Schalter |
| Weitere Felder (Rest, unbekannte Felder) | nein |
| Takt | Abfrage nur bei offenem Fenster und nur für dieses eine Gerät: beim Öffnen sofort, danach alle 32 s im bestehenden `config_api`-Abgleich des Dashboards (`CONFIG_SEC`). Fenster zu oder Tab verborgen: keine Abfrage, auch der Proxy fragt dann nichts von sich aus. Wechsel zwischen Gerät und Packs im Fenster holt nichts neu (alle Packs stehen im selben Report). Erneutes Öffnen innerhalb von 25 s bedient der Zwischenspeicher des Proxys, ohne den Speicher zu fragen |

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

- **Einstieg:** Symbol „Gerät mit Akkus“ im Kopf der Speicherkarte (Einzelheiten unter „Einstieg auf der Speicherkarte“). Nur sichtbar,
  wenn ein Proxy da ist (`/hems` antwortet), sonst entfällt es ohne Hinweis.
- **Anzeige:** ein **Fenster über dem Dashboard** (`<dialog>`, modal), breit genug für Packs nebeneinander. Auf dem Handy füllt es den
  Bildschirm.
- **Abfrage** nur, solange das Fenster offen ist: beim Öffnen sofort, danach im 32-s-Abgleich. Schließen, Tab verbergen oder Abbruch des
  Pollings beendet sie.

Verworfen (Entscheidung 27.12.2026 nach Prototyp): Seitenleiste von rechts und Bereich unter den Karten. Ebenso verworfen: Klappblock in
der Karte (zu schmal, Karten springen in der Höhe) und eigene Proxy-Seite wie `/preise` (Wechsel weg vom
Dashboard, kein Bezug zur Karte).

### Aufbau des Fensters: Optik A „Stapel“ (entschieden)

Aus dem Prototyp mit drei Optiken (A Stapel, B Reihe, C Tabelle) gewählt am 27.12.2026: A wirkt aufgeräumter und kompakter. Grund: A zeigt
die Details immer nur zu einem Teil, B und C alles gleichzeitig (beim SF800 Pro mit 3 Packs etwa 500 px Fensterhöhe statt über 900 px).

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ Alle Werte · Speicher Garage                                             ✕  │
│ solarFlow800Pro · Report-Version 3 · Stand vor 12 s                         │
├──────────────────────────────────┬──────────────────────────────────────────┤
│ ╭──────────────────────────────╮ │  Pack 1                           18 %   │
│ │ ||||||||||||||||||||||||||||| │ │  Seriennummer                    …1001   │
│ │ ● solarFlow800Pro      19 % › │ │  Zustand                   2 · entlädt   │
│ │ INS HAUS   PV     TEMP.       │ │  Leistung                     ▲ 240 W    │
│ │ 636 W      0 W    27,0 °C     │ │  Zelle min. / max.      3,13 – 3,15 V    │
│ ╰──────────────────────────────╯ │  Spreizung                       20 mV   │
│           ┆          ┆           │  Temperatur                    22,0 °C   │
│ ╭──────────────────────────────╮ │  Spannung                      47,10 V   │
│ │ Pack 1  18 %      ▲ 240 W  › │ │  Typ / Firmware             300 / 4354   │
│ │ ■■□□□□□□□□                   │ │                                          │
│ │ 3,13 – 3,15 V  Δ 20 mV 22,0 °C│ │                                          │
│ ╰──────────────────────────────╯ │                                          │
│   Pack 2 …   Pack 3 … (gleich)   │                                          │
│ Gerät oder Pack antippen für alle Werte                                     │
└──────────────────────────────────┴──────────────────────────────────────────┘
```

(Werte aus dem Beispiel SF800 Pro in `CLAUDE.md`, Seriennummern erfunden.)

1. **Kopf:** Titel mit Name des Speichers (`label`), darunter Gerät (`product`), Report-`version` und Alter („Stand vor 12 s“). Rechts der
   Schließen.
2. **Links der Stapel,** von oben nach unten:
   - **Gerät** als Gehäuse mit Lüftungsschlitzen und Zustandspunkt (grün = Report frisch, grau = keine Antwort), Name, Ladestand und drei
     Kurzwerte: Ins Haus, PV, Gerätetemperatur.
   - **Verbindung** zwischen Gerät und Stapel: laufende Punkte nach oben beim Entladen, nach unten beim Laden (`packState`), ruhend bei 0.
     Bei `prefers-reduced-motion` still.
   - **Ein Modul je Pack:** Nummer, Ladestand, Leistung mit Richtung (▲ entlädt, ▼ lädt), 10 Segmente für den Ladestand, darunter Zelle
     min–max, Spreizung, Temperatur. Das sind die Werte zum Vergleichen, ohne Klick.
   - Hinweis „Gerät oder Pack antippen für alle Werte“, an jedem Gehäuse und Modul ein „›“.
3. **Rechts die Details** des gewählten Teils (Standard: Pack 1, ohne Packdaten: Gerät):
   - **Pack:** Ladestand groß, dazu Seriennummer, Zustand, Leistung, Zelle min./max., Spreizung, Temperatur, Spannung, Typ/Firmware, bei
     Bedarf `heatState`.
   - **Gerät:** die drei Gruppen Leistung, Akku und Grenzen, Zustand (Felder wie bisher geplant, nur vorhandene).
   - Gewähltes Gehäuse oder Modul mit Rahmen in `--teal-text`.
4. **Keine weiteren Felder** (Entscheidung 27.12.2026): Felder außerhalb dieser Auswahl werden nicht angezeigt, auch keine unbekannten.

**Handy (bis 700 px Breite):** Fenster füllt den Bildschirm ohne Rand. Details stehen unter dem Stapel; nach dem Antippen eines Moduls
rollt die Ansicht zu den Details.

### Einstieg auf der Speicherkarte (entschieden: Symbol)

- **Symbol „Gerät mit Akkus“** rechts im Kartenkopf, direkt hinter der Status-Pille („speist ein“, „Bereitschaft“ …). Links oben bleiben wie
  heute Zustandspunkt und Name. Pille und Symbol bilden eine Gruppe; wird der Kopf zu schmal, rutschen beide zusammen in die zweite Zeile,
  rechtsbündig (auf dem Handy bei längeren Pillen wie „Bereitschaft“).
- Sichtbar ist es auf jeder Karte, sobald ein Proxy da ist, unabhängig von „Technische Details“.
- Größe 32 × 32 px, Trefferfläche 44 × 44 px. Umrandet wie eine Nebenaktion, Symbol in `--teal-text`. Tooltip „Alle Werte“, für Screenreader
  „Alle Werte von <Name>“.
- **Auch bei gesperrter Bedienung („Gesperrt“) nutzbar:** Das Dashboard schaltet dann alle Knöpfe in `.hub` ab (`controlElements()`).
  Ansehen ist keine Bedienung, das Symbol muss dort ausgenommen werden (im Prototyp zuerst übersehen).
- Verworfen: Knopf „Alle Werte“ in „Technische Details“ (nur sichtbar, wer den Schalter kennt).

**Nebenbefund (heutiges Dashboard, unabhängig vom Fenster, nur bei schmalen Karten):** In „Technische Details“ nimmt sich die Wertspalte
die Breite des längsten Werts (`grid-template-columns: minmax(0,1fr) auto`). Sind die Karten schmal (im Prototyp drei Karten nebeneinander
bei 1280 px, je etwa 375 px) und hat nur eine Karte einen langen Wert wie `2 · leer, Entladen gesperrt`, brechen dort die Bezeichnungen
mehrzeilig um. Weil die Blöcke bei gesperrter Bedienung unten bündig stehen (`margin-top:auto`), rutschen sie in den übrigen Karten der Reihe
nach unten. Bei breiten Karten (zwei nebeneinander) tritt das nicht auf, dort ist alles bündig (am echten Dashboard bestätigt 27.12.2026).
Abhilfe, falls nötig: Bezeichnungen nicht umbrechen lassen, lange Werte umbrechen. Niedrige Priorität.

**Entscheidung 27.12.2026: „Technische Details“ (und Einstellungen) stehen in jedem Fall oben bündig,** also direkt unter dem übrigen
Karteninhalt, nicht mehr unten bündig. Umsetzung im Dashboard: `margin-top:auto` bei `.hub-settings` und
`#app.hide-hub-controls .tech-block` entfernen. Im Prototyp geprüft. Mit dem Einbau des Fensters umsetzen (eigener Changelog-Eintrag).

**Ziel dabei: gleiche Zeilen stehen in allen Karten einer Reihe nebeneinander.** Im Prototyp gelöst (geprüft am PC mit drei Karten und in
Handybreite):

1. **Karte in drei Bereiche:** übriger Inhalt, Einstellungen, Technische Details. Per CSS-Subgrid (`grid-template-rows: subgrid`, Karte
   über drei Zeilen des Kartenrasters) sind die Bereiche in allen Karten einer Reihe gleich hoch. Dafür muss `buildHubCards()` den
   übrigen Inhalt in einen eigenen Behälter legen (im Prototyp per Script umgehängt).
2. **Jede Zeile einzeilig:** „Technische Details“ zeilenweise aufbauen (je Zeile ein Behälter mit Bezeichnung und Wert, statt eines Rasters
   über alle Zeilen). Der Wert bleibt immer ganz; wird es eng, kürzt sich die Bezeichnung mit „…“, ganz im Tooltip. So nimmt ein langer
   Wert in einer Zeile den anderen Zeilen keinen Platz mehr.
3. Weil alle Karten dieselben Zeilen haben (fehlende Werte als „–“, schon heute so), stehen sie damit genau nebeneinander.
4. Karten dürfen durch lange Zeilen nicht breiter werden (`min-width:0`).

**Zeile „Plan“ mit Zeitachse des Zeitplans** (`renderPlanLines()`, `.plan-line` mit `.plan-bar`, auch die Varianten für Strompreis,
Kalibrierung und Kälte-Weckruf): Sie bleibt, wo sie heute steht, im übrigen Inhalt (Bereich 1). Für Speicher, die nicht im Zeitplan sind
(Zustand aus, leer, ausgenommen, ohne Watchdog), blendet das Dashboard sie heute schon aus. Dann ist Bereich 1 in dieser Karte niedriger,
das Subgrid gleicht das aus: Einstellungen und Technische Details stehen trotzdem in allen Karten auf gleicher Höhe. Geprüft im Prototyp
mit Zeitplan im Mock (zwei Karten mit Plan-Zeile, eine ausgenommene ohne). Das Symbol im Kartenkopf ändert an der Plan-Zeile nichts.

Subgrid können alle aktuellen Browser (Chrome/Edge ab 117, Firefox ab 71, Safari ab 16). Ältere Browser zeigen die Karten wie heute.

Geprüft im Prototyp mit dem heutigen Dashboard (`zendure-dashboard-neu.html` unverändert, Ergänzung per Script, Daten aus einem Mock),
am PC und in Handybreite (390 px), hell und dunkel.

### Darstellung der Werte

- **Umgerechnet, mit Einheit,** nach dem Wörterbuch der Felder (siehe unten). Der Rohwert steht im Tooltip (`title`).
- **Schrift:** Werte in IBM Plex Mono wie die Tabelle „Technische Details“ (`.kv`), Bezeichnungen in `--text-muted`. Zahlen rechtsbündig,
  damit Stellen untereinander stehen.
- **Zustände als Zahl und Text** wie in „Technische Details“: `2 · entlädt`. Text nur, wo die Bedeutung belegt ist (`acMode`, `socLimit`,
  `socStatus`, `gridReverse`, `is_error`, `state` je Pack und `packState`: 0 Ruhe, 1 lädt, 2 entlädt, bestätigt am 27.12.2026).
- **Keine Warnfarben,** auch nicht bei großer Spreizung oder Temperaturunterschied (Entscheidung). Die einzigen Farben: Text, gedämpfter
  Text, Rand. Keine Schrift auf `--teal-deep`.
- **Seriennummern** nur mit den letzten 4 Zeichen (`…4711`), ohne Schalter (Entscheidung 27.12.2026). Reicht zum Unterscheiden der Packs.
- **Hell und dunkel:** nur bestehende Variablen (`--surface`, `--surface-2`, `--text`, `--text-muted`, `--border`), damit WCAG AA wie im
  übrigen Dashboard gilt. Vor dem Einbau in beiden Modi ansehen (Edge headless `--screenshot`).

### Zustände des Fensters

| Zustand | Anzeige |
| --- | --- |
| Erste Abfrage läuft | Gehäuse und leere Module, Werte als „–“, im Kopf „wird geladen …“ |
| Werte da | wie oben, „Stand vor n s“ |
| Speicher antwortet nicht, letzter Stand vorhanden | letzter Stand, Werte gedämpft (`--text-muted`), im Kopf „keine Antwort vom Speicher · Stand vor n min“ |
| Speicher antwortet nicht, kein Stand | Hinweis „keine Antwort vom Speicher“, kein Stapel |
| Proxy fehlt oder alt (404) | Symbol erscheint gar nicht |
| Report ohne `packData` | nur das Gehäuse, darunter Hinweis „Gerät liefert keine Packdaten“, Details zeigen das Gerät |

### Bedienung und Zugänglichkeit

- `<dialog>` mit `aria-labelledby` auf den Titel. Öffnen per Symbol, Schließen mit ✕ (erhält beim Öffnen den Fokus), Esc oder
  Klick neben das Fenster. Danach geht der Fokus zurück auf den Einstieg.
- Gehäuse und Module sind Knöpfe mit `aria-pressed` (gewählt ja/nein); die Details stehen in einem Bereich mit `aria-live="polite"`.
- Alter und Fehlerhinweis in einem Bereich mit `aria-live="polite"`, aber nur bei Wechsel des Zustands, nicht bei jedem Hochzählen.
- Texte in DE, EN, FR über die bestehende Übersetzung des Dashboards (`t()`).

### Wörterbuch der Felder

- Steht im Dashboard selbst, Texte über die bestehende Übersetzung (`t()`). Keine eigene Datei, damit nichts in Proxy, HA-App,
  Synology-Paket, EXE und Suite-Paket zusätzlich verpackt werden muss (Entscheidung 27.12.2026). Je Feld: Gruppe, Name, Einheit,
  Umrechnung (`faktor`, `kelvin10`), Texte für belegte Zustandswerte.
- Inhalt nur aus der Tabelle in `CLAUDE.md`. Angezeigt werden nur Felder mit Eintrag, nichts wird geraten. Ein neues Feld erscheint erst,
  wenn es ins Wörterbuch aufgenommen ist.
- **Auswahl (entschieden 27.12.2026):**

  | Gruppe | Felder |
  | --- | --- |
  | Gerät, Leistung | `outputHomePower`, `gridInputPower`, `solarInputPower`, `solarPower1…4` (je PV-Eingang, W), `packInputPower`, `outputPackPower`, `gridOffPower` (Offgrid, W: positiv Abgabe ans Haus, negativ Einspeisung ins Gerät) |
  | Gerät, Akku und Grenzen | `electricLevel`, `minSoc`, `socSet`, `BatVolt`, `inputLimit`, `outputLimit`, `chargeMaxLimit`, `inverseMaxPower` |
  | Gerät, Zustand | `acMode`, `packState`, `socLimit`, `socStatus`, `gridReverse`, `smartMode` (1 RAM, 0 Flash), `is_error`, `hyperTmp`, `heatState` (0 Heizung aus, 1 Heizung an), `gridOffMode` (0 EIN, 1 Öko, 2 AUS), `rssi`, `packNum` |
  | Pack | `sn` (letzte 4), `socLevel`, `state`, `power`, `maxVol`/`minVol` (+ Spreizung), `maxTemp`, `totalVol`, `packType` und `softVersion` (nur als Zahl), bei Bedarf `heatState` |

  Bedeutungen von `solarPower1…4` und `smartMode` vom Nutzer bestätigt, `gridOffPower`, `gridOffMode` und `heatState` wie in zendash
  (`API.md`). Felder einzeln nur, wenn das Gerät sie liefert (z. B. `solarPower3/4`, `gridOffPower` nur bei Pro-Geräten).
- **Bewusst weggelassen** (Entscheidung 27.12.2026): `remainOutTime`, `gridState`, `pass`, `reverseState`, `Fanmode`, `Fanspeed`,
  `lampSwitch`, `phaseSwitch`, `batCalTime`, `faultLevel`, `batcur` und die neuen Felder aus Report-`version` 4 (`acReverse`,
  `chargeAvailPower`, `dischargeAvailPower`, `derateFlag`, `reset`, `offGridSurplus`), dazu alle übrigen nicht genannten.

## Was nicht gemacht wird

- Nichts davon auf die Shellys.
- Kein Abfragen im Hintergrund, nur weil die Seite existiert.
- Kein Verlauf, keine Warnungen, keine Anbindung an Home Assistant.
- Keine Deutung unbekannter Felder (`faultLevel`, `batcur`, neue Felder aus `version` 4).
- Keine Schreibbefehle an die Speicher.

## Schritte

1. Design als Muster (statische HTML-Seite mit den Beispielreports aus `CLAUDE.md`), in hell und dunkel ansehen, abstimmen. Optik A gewählt.
2. Erledigt: Proxy `/report?dev=<id>` mit Zwischenspeicher (25 s) und Größenbegrenzung, IPs aus `config_api` (Muster HEMS). Gleich in
   `HA_zendure_proxy/` und Synology-Paket.
3. Erledigt: Wörterbuch der Felder (DE/EN/FR) aus der Tabelle in `CLAUDE.md`, im Dashboard (mit Schritt 5).
4. Erledigt: Dashboard, Karte: Symbol im Kopf (in `controlElements()` ausgenommen), Bereiche oben bündig (`margin-top:auto` weg), Subgrid mit
   eigenem Behälter für den übrigen Inhalt (inkl. Plan-Zeile), „Technische Details“ zeilenweise. Eigener Changelog-Eintrag.
5. Erledigt: Dashboard, Fenster: Optik A „Stapel“, Abfrage `/report` beim Öffnen und im 32-s-Abgleich, Texte DE/EN/FR.
6. Test gegen den Mock erledigt (9.1.0) (`testController`, Reports aus `report_sf800_referenz.json` und den Beispielen), mit und ohne Zeitplan, gesperrt
   und entsperrt, hell und dunkel, PC und Handy; danach am echten Gerät.

Prototyp (nur lokal im Scratchpad, nicht im Repo): heutiges Dashboard unverändert, Ergänzung per Script, Mock-Server mit drei
Beispielreports, `config_api`, `status_api`, `hems` und `schedule`.

## Offene Fragen

Keine. Die Auswahl der Werte ist entschieden (siehe Wörterbuch der Felder), Optik und Kartenaufbau sind im Prototyp abgenommen
(27.12.2026).
