# Konzept: Zeitfenster mit Sonnenaufgang und Sonnenuntergang

Stand: 14.12.2026 · Status: umgesetzt in Dashboard/Proxy 7.9.0, erweitert in 7.9.1 · betrifft `zeitplan.py`, Seite `/zeitplan`

Ein Zeitfenster soll statt einer festen Uhrzeit auch zu Sonnenaufgang oder Sonnenuntergang beginnen oder enden können, wahlweise mit Versatz.

## Ausgangslage

Heute lehnt `validate()` beim Speichern jedes Fensterpaar ab, das sich überschneidet (`_overlap()` über 7 × 1440 Minuten). Bei festen Zeiten reicht das, denn der Plan ändert sich nicht.

Sonnenzeiten wandern übers Jahr, in Mitteldeutschland etwa so:

- **Sonnenaufgang:** ca. 04:45 bis 08:20
- **Sonnenuntergang:** ca. 16:10 bis 21:40

Dazu kommt ein Sprung um eine Stunde bei der Zeitumstellung. Ein Plan, der heute passt, kann also Monate später überlappen. Eine Prüfung beim Speichern müsste das ganze Jahr durchrechnen und wäre nach einem Standortwechsel trotzdem falsch.

Mögliche Konflikte bei mehreren Fenstern mit Sonnenzeiten:

| Fall | Beispiel |
|---|---|
| Sonnenstart rutscht in ein Fenster davor | Fenster 1 „05:00–07:00“, Fenster 2 „Sonnenaufgang–10:00“; im Juni beginnt Fenster 2 um 04:50 |
| Sonnenfenster umschließt ein festes Fenster | „Sonnenuntergang–02:00“ umschließt im Winter „20:00–21:00“ |
| Start liegt nach dem eigenen Ende | „Sonnenaufgang–08:00“ im Dezember (Aufgang 08:15) wird zum Fenster über Mitternacht, fast 24 Stunden |
| Zwei Sonnenfenster am selben Tag | „Sonnenaufgang–18:00“ und „Sonnenuntergang–23:00“ überschneiden sich im Winter |
| Fenster grenzen plötzlich aneinander oder fallen auseinander | Wechselminute zwischen Laden und Entladen tritt mal auf, mal nicht; Lücken fallen auf `outside` zurück |

## Entscheidung: Entweder feste Fenster oder genau ein Sonnenfenster

- Ein Plan hat **entweder** feste Fenster (wie bisher, mehrere möglich) **oder genau ein** Sonnenfenster.
- Außerhalb des Sonnenfensters gilt `outside`, also gesperrt oder Nulleinspeisung.
- Damit entfallen alle Überschneidungen zwischen Fenstern. Übrig bleibt nur der Fall „Ende vor Start“. In 7.9.0 löste ihn die 12-Uhr-Regel, ab 7.9.1 die Regel „Tag ohne Fenster“ (siehe unten).
- Die Wechselminute zwischen Laden und Entladen bleibt wie heute: `mode_at()` liefert außerhalb des Fensters den Wert von `outside`, und `effective_mode()` setzt dort die gesperrte Minute.

### Seite `/zeitplan`

- Die Seite lässt keine Mischung zu, z. B. über einen Schalter „Feste Zeiten / Sonnenzeit“.
- Beim Umstellen erscheint vorher der Hinweis „Die bisherigen Zeitfenster werden gelöscht“, der bestätigt werden muss. Das gilt in beide Richtungen.
- Ohne bekannten Standort des Shellys ist Sonnenzeit nicht auswählbar, mit Hinweis.
- Angezeigt werden zusätzlich die Zeiten des heutigen Fensters, z. B. „heute 16:12–07:58“.

### Proxy

- `validate()` prüft dieselben Regeln noch einmal, falls der Plan nicht über die Seite kommt (z. B. über die API).

## Start und Ende

Start und Ende können jeweils Sonnenaufgang, Sonnenuntergang oder eine Uhrzeit sein.

**Versatz:** Jeder Sonnenzeitpunkt kann einen eigenen Versatz von −60 bis +60 Minuten haben.

### 12-Uhr-Regel (7.9.0, ab 7.9.1 ersetzt)

In 7.9.0 galt 12:00 als Trennlinie, damit das Ende nie vor dem Start liegt:

| Start | Ende | Art |
|---|---|---|
| Sonnenaufgang | Sonnenuntergang oder Uhrzeit 12:00–23:59 | Tagfenster |
| Uhrzeit 00:00–11:59 | Sonnenuntergang | Tagfenster |
| Sonnenuntergang | Sonnenaufgang oder Uhrzeit 00:00–12:00 | Nachtfenster, endet am Folgetag (00:00 = Mitternacht) |
| Uhrzeit 12:00–23:59 | Sonnenaufgang | Nachtfenster, endet am Folgetag |

Abgelehnt werden:

- Sonnenaufgang bis Sonnenaufgang und Sonnenuntergang bis Sonnenuntergang, wie heute schon „Start und Ende sind gleich“.
- Ein Fenster „gesperrt“, wenn `outside` ebenfalls gesperrt ist, weil es nichts bewirkt.

Warum die Regel hält, auch mit Versatz: Der späteste Aufgang plus 60 Minuten liegt bei etwa 09:20, der früheste Untergang minus 60 Minuten bei etwa 15:10. Beide bleiben klar auf ihrer Seite von 12:00. Das gilt auch für die Ersatzzeiten 06:00 und 18:00 (± 60).

**Wochentage:** wie bisher, ein Fenster gehört zu seinem Starttag. Ein Nachtfenster endet spätestens um 12:00 und das nächste beginnt frühestens nach 12:00. Es kann sich also nicht mit sich selbst am Folgetag überschneiden.

### Erweiterung 7.9.1: Fenster am selben Tag

Anlass: „Sonnenuntergang (+30 min) bis 22:00“ ist ein typischer Wunsch, die 12-Uhr-Regel lehnte ihn ab.

- **Nachtfenster** (Ende am Folgetag, unverändert): Start Sonnenuntergang oder Uhrzeit ab 12:00 **und** Ende Sonnenaufgang oder Uhrzeit bis 12:00.
- **Alles andere endet am selben Tag**, z. B. Sonnenuntergang bis 22:00, Sonnenaufgang bis 08:00, 05:00 bis Sonnenaufgang, 18:00 bis Sonnenuntergang. Ende 00:00 heißt „bis Mitternacht“.
- **Tag ohne Fenster:** Liegt der Start an einem Tag nicht vor dem Ende, gibt es an diesem Tag kein Fenster. Es wird nie zu einem Fenster über Mitternacht umgedeutet.
- Abgelehnt werden nur noch Sonnenaufgang bis -aufgang, Sonnenuntergang bis -untergang und „gesperrt“ bei `outside` gesperrt.
- **Anzeige:** Die Fensterliste zeigt „heute kein Fenster (…)“ und für das gespeicherte Fenster die Ausfalltage der nächsten 365 Tage samt Zeiträumen (Variante A: Rechnung im Proxy, nur für das gespeicherte Fenster, keine Vorschau im Editor). Gezählt werden nur die Wochentage des Fensters.

## Sonnenzeit nicht verfügbar

- **Beim Planen:** Ohne bekannten Standort ist Sonnenzeit nicht wählbar.
- **Im Betrieb:** Fehlt die Sonnenzeit später (Shelly offline, Standort weg, Berechnung liefert `None`), gelten Ersatzzeiten: **06:00** für Sonnenaufgang und **18:00** für Sonnenuntergang, jeweils plus Versatz. Das wird einmal am Tag geloggt und auf `/zeitplan` angezeigt.

## Ablauf im Betrieb

- Die Sonnenzeiten werden einmal am Tag ausgerechnet (`sun_minute()`, Standort wie bei der Kalibrierung) und je Datum gemerkt.
- `next_change()` fragt bis zu 8 × 1440 Minuten ab und darf deshalb nicht jedes Mal neu rechnen.
- Daraus entsteht für jeden Tag ein Fenster mit festen Uhrzeiten. Alles danach bleibt unverändert: `mode_at()` und `effective_mode()`, die Wechselminute, die Übernahme nach einem Neustart, die Ladefenster-Logik und die Flanken.
- `mode_at()` bleibt eine reine Funktion von Tag und Minute.
- Kalibrierung, Kälte-Weckruf, minSoc-Abgleich und SoC-Aufzeichnung sind nicht betroffen, sie haben schon eigene Vorrangregeln.

## Datenmodell (Vorschlag)

`from` und `to` bekommen zusätzlich zur Uhrzeit `HH:MM` die Werte `"sunrise"` und `"sunset"`. Der Versatz steht in `fromOffset` und `toOffset` (Minuten, −60 bis 60, Vorgabe 0).

```json
{"windows": [{"from": "sunset", "fromOffset": 30, "to": "sunrise", "toOffset": 0,
              "days": [1,2,3,4,5,6,7], "mode": "zero"}],
 "outside": "locked"}
```

Bestehende Pläne bleiben gültig: Ohne die neuen Werte ändert sich nichts.

## Bei der Umsetzung

- `zeitplan_tests/` ergänzen: 12-Uhr-Regel (ab 7.9.1: Fenster am selben Tag, Ausfalltage), Versatzgrenzen, Mischverbot, Ersatzzeiten, Nachtfenster über mehrere Wochentage, Zeitumstellung.
- Doku: `dashboard.md`, `dashboard_EN.md`, `dashboard_FR.md`, dazu `CHANGELOG_dashboard.md` und das HA-Add-on (`config.yaml`, `CHANGELOG.md`).
- Lokalen Proxy und HA-Add-on gleich halten.
