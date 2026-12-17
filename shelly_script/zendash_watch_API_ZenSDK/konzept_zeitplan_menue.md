# Konzept: Zeitplan-Seite mit Klappblöcken

Stand: 16.12.2026 · Status: umgesetzt in 8.1.0 (Variante A), geändert in 8.2.0 (#188) · betrifft `zeitplan.py`, Seite `/zeitplan` (`_PAGE`)

Die Seite `/zeitplan` soll übersichtlicher werden: Oben steht eine Zeitleiste, alle anderen Bereiche sind eingeklappt. Die Schaltlogik bleibt, wie sie ist.

## Ausgangslage

- Alle Bereiche stehen gleich auffällig untereinander, die Seite ist rund 4.000 px lang.
- Etwa ein Drittel davon ist Erklärtext, der immer offen steht.
- Jedes Gerät zeigt dieselbe Zeitleiste noch einmal, obwohl der Plan für alle Geräte gleich ist.

## Entscheidung

### Aufbau

Von oben nach unten:

1. **Zeitplan aktiv:** Hauptschalter und die Hinweise der Seite (Shelly nicht erreichbar, Watchdog aus, Uhrzeit, Fix-Leistung). Der lange Erklärtext dazu wandert in den Block „So arbeitet der Plan“.
2. **Zeitleiste**, bleibt beim Blättern oben stehen, solange der Block „Fenster“ offen ist (ab 8.2.0). Nur dort ändert sich an ihr etwas; sonst nimmt sie auf dem Handy Platz weg:
   - was der Plan gerade vorgibt, z. B. „Heute, Dienstag: Nulleinspeisung bis 22:00“
   - Knöpfe **Mo bis So**; heute ist unterstrichen und beim Öffnen gewählt
   - **eine** Zeitleiste für alle Geräte; den Jetzt-Strich gibt es nur bei heute
3. **Darunter in derselben Karte**, blättert mit:
   - die Zeiten des gewählten Tages als Text mit Farbfeld, dazu „übrige Zeit gesperrt“. Das ersetzt die Legende
   - je Gerät eine Zeile mit seinem aktuellen Zustand und dem Schalter **„folgt Plan“**
4. **Klappblöcke**, je Bereich eine eigene Karte mit Abstand und Kurzstand:

| Bereich | Kurzstand, Beispiel |
|---|---|
| Fenster | „3 Fenster mit festen Uhrzeiten, außerhalb gesperrt“ oder „1 Fenster nach Sonnenzeit, …“ |
| minSoc-Reserve | „Dezember 30 %“ oder „Aus“ |
| Auto-Kalibrierung | „SF800 alle 14 Tage, SF2400 Pro alle 21 Tage“ oder „Aus“ |
| Kälte-Weckruf | „An für SF2400 Pro“ oder „Aus“ |
| So arbeitet der Plan | ohne Kurzstand |

Ist eine Funktion an, aber kein Gerät gewählt, steht dort „An, aber kein Gerät gewählt“.

### Klappblöcke

- Ein Tipp auf den Kopf klappt den Block auf der Seite auf oder zu. Höchstens einer ist offen, damit die Seite kurz bleibt.
- Der offene Block hat einen farbigen Rand und einen abgesetzten Kopf und rückt nach oben, der Block „Fenster“ direkt unter die Zeitleiste.
- Änderungen an den Fenstern sind in der Zeitleiste sofort zu sehen, auch vor dem Speichern.
- Die Zurück-Taste von Browser und Handy führt wie bisher ins Dashboard.

### Eingaben und Hilfe in den Blöcken

- In Auto-Kalibrierung und Kälte-Weckruf steht die Beschriftung immer links und die Eingabe rechts am Rand, bündig mit den Schaltern. Alle Eingabefelder sind gleich breit, die Einheit (W, h, min) steht im Feld.
- Auf schmalen Bildschirmen steht die Auswahl „alle … Tage“ unter dem Gerätenamen.
- Fenster, minSoc-Reserve, Auto-Kalibrierung und Kälte-Weckruf haben unten eine eigene, zugeklappte Zeile **„Hilfe“**. Darin stehen die bisherigen Erklärtexte des Bereichs unverändert.
- Meldungen zum aktuellen Zustand bleiben immer sichtbar, z. B. heutige Sonnenzeiten, fehlender Standort, Zustand je Gerät und Eingabefehler.

### Feste Uhrzeiten oder Sonnenzeit

- Der Umschalter steht oben im Block „Fenster“ und heißt „Wonach richten sich die Fenster?“.
- Vor dem Umstellen fragt die Seite in einem eigenen Dialog nach (statt `window.confirm`) und nennt, wie viele Fenster gelöscht werden. Ohne Fenster entfällt die Frage.

### Monatsbalken der minSoc-Reserve

- Zwölf schlanke Balken über den Eingabefeldern, der Wert steht über dem Balken. Der aktuelle Monat ist kräftig, die anderen sind blass.
- Die Balken folgen der Eingabe sofort. Ein Tipp auf einen Balken springt in das Feld des Monats.
- Skala 0–50 %, sobald ein Wert über 50 % liegt 0–100 %. Fehlt ein Wert oder ist er nicht erlaubt, steht dort „–“ ohne Balken.
- Auf schmalen Bildschirmen nur der Anfangsbuchstabe des Monats.

### Speichern

- Der Knopf „Plan speichern“ erscheint wie heute, sobald etwas geändert ist. Auf- und Zuklappen verwirft nichts.
- Ist beim Speichern eine Eingabe falsch, klappt der passende Block auf und das Feld bekommt den Fokus.

## Was bleibt

- Schaltlogik, `validate()`, `GET`/`POST /schedule` und das Format des gespeicherten Plans
- Inhalt und Bedienung der einzelnen Bereiche, auch die Prüfungen im Browser
- **Die Hauptschalter von Auto-Kalibrierung und Kälte-Weckruf.** Der Plan merkt sich die Geräteschalter auch bei ausgeschaltetem Hauptschalter. Ohne Hauptschalter könnte beim Einschalten eines Geräts ein anderes unbemerkt mitlaufen und aus dem Netz laden.
- Was je Gerät gilt und was gemeinsam: je Gerät an/aus und bei der Kalibrierung der Abstand in Tagen; gemeinsam Startzeit und Reihenfolge sowie Leistung, Höchstdauer und Kickstart-Zeit. Die Reserve gilt für alle Geräte.

## Verworfen

- **Komplett neu gestaltete Seite** mit zwei Spalten: größerer Umbau, auch bei der Bedienung. Ein Versuch wurde zurückgesetzt.
- **Menü mit „‹ Übersicht“** (Stand 15.12.2026): Jeder Bereich öffnet sich allein. Die Klappblöcke sind einfacher, weil man nichts verlässt und die Zurück-Taste bleibt, wie sie ist.
- **Seitenleiste links, Inhalt rechts:** am Rechner angenehm, auf dem Handy kein Platz. Sie bräuchte dort eine zweite Anordnung.

## Umsetzung

- Nur der Seitenteil `_PAGE` in `zeitplan.py` ändert sich: Klappblöcke, Kurzstand, gemeinsame Zeitleiste mit Wochentagen, Dialog und Monatsbalken. Die vorhandenen Element-IDs und Ereignisse bleiben.
- Alle neuen Texte in DE, EN und FR.
- Kopie in `HA_zendure_proxy/` gleich halten, Version von Dashboard, Proxy und App erhöhen, Changelogs ergänzen.
- `dashboard.md`, `dashboard_EN.md` und `dashboard_FR.md` anpassen, das Bild `img/zeitplan_de.png` neu aufnehmen.

### Prüfen

- `python3 zeitplan_tests/run_all.py` (prüft die Logik, nicht die Seite)
- Laden und Speichern ohne Änderung ergibt genau denselben Plan.
- Jeden Schalter und jedes Feld einmal bedienen, in allen drei Sprachen, hell und dunkel, am Handy und am Rechner.
- Zustände: Plan aus, kein Fenster, Sonnenzeit, Watchdog aus, Gerät offline, laufende Kalibrierung, laufender Kälte-Weckruf.
- Feststehende Zeitleiste und Dialog auch in der Home-Assistant-App (dort läuft die Seite eingebettet).
- Wochentage: Fenster über Mitternacht, Fenster nur an einzelnen Tagen, Sonnenzeit.
- Monatsbalken: Werte über 50 %, leeres Feld, Reserve aus.
- Eine aufgeklappte Hilfe bleibt beim Abgleich alle 30 s offen.
- Ein offener Block, der gewählte Wochentag und ein offener Fenster-Editor bleiben beim Abgleich alle 30 s erhalten.
