# Konzept: Zeitplan-Seite als Menü

Stand: 15.12.2026 · Status: abgestimmt am Prototyp, noch nicht umgesetzt · betrifft `zeitplan.py`, Seite `/zeitplan` (`_PAGE`)

Die Seite `/zeitplan` soll übersichtlicher werden: „Heute“ ist immer zu sehen, alle anderen Bereiche öffnen sich über ein Menü. Bedienung und Schaltlogik bleiben, wie sie sind.

## Ausgangslage

- Alle Bereiche stehen gleich auffällig untereinander, die Seite ist rund 4.000 px lang.
- Etwa ein Drittel davon ist Erklärtext, der immer offen steht.
- Jedes Gerät zeigt dieselbe Zeitleiste noch einmal, obwohl der Plan für alle Geräte gleich ist.

## Entscheidung: Übersicht mit Menü

### Übersicht

Von oben nach unten:

1. **Zeitplan aktiv:** Hauptschalter und die Hinweise der Seite (Shelly nicht erreichbar, Watchdog aus, Uhrzeit, Fix-Leistung). Der lange Erklärtext dazu wandert in die Hilfe.
2. **Heute**, immer sichtbar:
   - was der Plan gerade vorgibt, z. B. „Nulleinspeisung bis 22:00“
   - **eine** Zeitleiste für alle Geräte mit Jetzt-Strich und Legende
   - je Gerät eine Zeile mit seinem aktuellen Zustand und dem Schalter **„folgt Plan“**
3. **Menü**, je Bereich eine Zeile mit Kurzstand:

| Bereich | Kurzstand, Beispiel |
|---|---|
| Fenster | „3 Fenster, außerhalb gesperrt“ |
| minSoc-Reserve | „Dezember 30 %“ oder „Aus“ |
| Auto-Kalibrierung | „SF800 alle 14 Tage, SF2400 Pro alle 21 Tage“ oder „Aus“ |
| Kälte-Weckruf (experimentell) | „An für SF2400 Pro“ oder „Aus“ |
| Hilfe | ohne Kurzstand |

Ist eine Funktion an, aber kein Gerät gewählt, steht dort „An, aber kein Gerät gewählt“.

### Geöffneter Bereich

- Zu sehen ist nur dieser Bereich, zurück geht es über „‹ Übersicht“.
- Die Zurück-Taste von Browser und Handy führt aus einem Bereich ebenfalls in die Übersicht, erst von dort ins Dashboard. Ungespeicherte Änderungen bleiben beim Wechsel in die Übersicht erhalten.
- „Heute“ bleibt oben stehen, verkürzt auf Text und Zeitleiste. Änderungen an den Fenstern sind dort sofort zu sehen, auch vor dem Speichern.
- Die Geräteschalter „folgt Plan“ und „Zeitplan aktiv“ stehen nur in der Übersicht.

### Speichern

- Der Knopf „Plan speichern“ erscheint wie heute, sobald etwas geändert ist, in der Übersicht und in jedem Bereich. Ein Wechsel zwischen den Bereichen verwirft nichts.
- Ist beim Speichern eine Eingabe falsch, öffnet sich der passende Bereich und das Feld bekommt den Fokus.

## Was bleibt

- Schaltlogik, `validate()`, `GET`/`POST /schedule` und das Format des gespeicherten Plans
- Inhalt und Bedienung der einzelnen Bereiche, auch die Prüfungen im Browser
- **Die Hauptschalter von Auto-Kalibrierung und Kälte-Weckruf.** Der Plan merkt sich die Geräteschalter auch bei ausgeschaltetem Hauptschalter. Ohne Hauptschalter könnte beim Einschalten eines Geräts ein anderes unbemerkt mitlaufen und aus dem Netz laden.
- Was je Gerät gilt und was gemeinsam: je Gerät an/aus und bei der Kalibrierung der Abstand in Tagen; gemeinsam Startzeit und Reihenfolge sowie Leistung, Höchstdauer und Kickstart-Zeit. Die Reserve gilt für alle Geräte.

## Verworfen

- **Komplett neu gestaltete Seite** (Tagesleiste mit Wochentagen, zwei Spalten, Reserve als Balken): größerer Umbau, auch bei der Bedienung. Ein Versuch wurde zurückgesetzt.
- **Bereiche auf der Seite aufklappen:** Die Seite wird wieder lang, sobald mehrere Bereiche offen sind.

## Umsetzung

- Nur der Seitenteil `_PAGE` in `zeitplan.py` ändert sich: Kopfzeilen der Bereiche werden Menüzeilen, dazu Anzeigen und Verbergen, Kurzstand und die gemeinsame Zeitleiste. Die vorhandenen Element-IDs und Ereignisse bleiben.
- Kurztexte, „folgt Plan“ und „Übersicht“ in DE, EN und FR; die Überschrift „So arbeitet der Plan“ wird zu „Hilfe“.
- Kopie in `HA_zendure_proxy/` gleich halten, Version von Dashboard, Proxy und App erhöhen, Changelogs ergänzen.
- `dashboard.md`, `dashboard_EN.md` und `dashboard_FR.md` anpassen, das Bild `img/zeitplan_de.png` neu aufnehmen.

### Prüfen

- `python3 zeitplan_tests/run_all.py` (prüft die Logik, nicht die Seite)
- Laden und Speichern ohne Änderung ergibt genau denselben Plan.
- Jeden Schalter und jedes Feld einmal bedienen, in allen drei Sprachen, hell und dunkel, am Handy und am Rechner.
- Zustände: Plan aus, kein Fenster, Sonnenzeit, Watchdog aus, Gerät offline, laufende Kalibrierung, laufender Kälte-Weckruf.
- Zurück-Taste: Bereich → Übersicht → Dashboard, auch in der Home-Assistant-App (dort läuft die Seite eingebettet).
- Ein offener Bereich und ein offener Fenster-Editor bleiben beim Abgleich alle 30 s erhalten.
