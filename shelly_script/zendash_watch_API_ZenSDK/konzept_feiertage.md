# Konzept: Feiertage wie Sonntag

Stand 20.12.2026. Vorgemerkt, nicht gebaut. Anlass: Issue #193 (HT/NT-Tarif, an Feiertagen ganztags Nachtstrom). Arbeitspapier, nicht Teil der Nutzer-Doku (auf der Doku-Seite ausgeschlossen über `konzept_*.md`).

## Warum

Der Zeitplan kennt nur die Wochentage Mo–So. Manche Tarife mit Tag- und Nachtstrom (HT/NT) zählen einen Feiertag wie einen Sonntag: 0–24 Uhr Nachtstrom. Fällt ein Feiertag auf einen Werktag, gelten heute trotzdem die Fenster dieses Werktags.

Beispiel aus #193: Nachtstrom Mo–Fr 22:00–06:00, Sa ab 12:00 bis So 24:00, an Feiertagen ganztags.

## Entscheidung

- Nur die **neun bundeseinheitlichen Feiertage** in Deutschland, keine Bundesländer, kein Standort.
- Ein Haken auf der Zeitplan-Seite: „Bundesweite Feiertage (Deutschland) wie Sonntag behandeln“. Ab Werk aus.
- Am Feiertag gelten die **Sonntag-Fenster**, auch wenn der Feiertag auf einen Samstag fällt (entschieden 20.12.).
- **Bauen erst, wenn weitere Nutzer danach fragen.** Nutzen überschaubar (9 Tage im Jahr, ein Teil davon am Wochenende), bisher eine Anfrage. Bis dahin: am Vortag den Wochentag im Fenster anpassen.

## Feiertage

| Feiertag | Datum |
|---|---|
| Neujahr | 1.1. |
| Karfreitag | Ostersonntag − 2 |
| Ostermontag | Ostersonntag + 1 |
| Tag der Arbeit | 1.5. |
| Christi Himmelfahrt | Ostersonntag + 39 |
| Pfingstmontag | Ostersonntag + 50 |
| Tag der Deutschen Einheit | 3.10. |
| 1. Weihnachtstag | 25.12. |
| 2. Weihnachtstag | 26.12. |

Ostersonntag rechnet der Proxy selbst (Gauß-Formel), ohne Internet und ohne Tabelle, für jedes Jahr.

## Wirkung

- Am Feiertag gilt für den Zeitplan der Wochentag 7 (Sonntag). Sonst ändert sich nichts.
- Fenster über Mitternacht gehören weiter zu ihrem Starttag:
  - Mi 22:00–06:00 vor einem Feiertag am Donnerstag läuft am Donnerstagmorgen normal zu Ende.
  - Das Sonntag-Fenster des Feiertags (z. B. So 22:00–06:00) läuft am Freitagmorgen zu Ende.
  - Dafür wird auch „gestern“ über das Datum bestimmt, nicht über „Wochentag − 1“.
- Sonnenfenster folgen derselben Regel, auch in der Jahresübersicht „Tage ohne Fenster“ (`skip_days`).
- Was außerhalb der Fenster gilt (gesperrt oder Nulleinspeisung), bleibt wie eingestellt.
- Nicht betroffen: Kalibrierung, Kälte-Weckruf, Monats-Reserve, Preissteuerung (mit „Nach Preis steuern“ ruhen die Fenster ohnehin), Shelly-Scripte.

## Anzeige

- Unter dem Haken: „Nächster Feiertag: Neujahr, Do 01.01.“.
- Wochenleiste: der Tag markiert, z. B. „Do · Feiertag → Sonntag“.
- Diagnose und Log: „Feiertag (Neujahr): Sonntag-Fenster“.
- Die Seite übernimmt den Wochentag vom Proxy (`weekday` im Status) und rechnet ihn nicht selbst, damit Anzeige und Wirkung nicht auseinanderlaufen.

## Einbau

Nur der Proxy (`zeitplan.py`), am Speicher des Shelly ändert sich nichts.

- Neue Einstellung im Plan `"feiertag_sonntag": false`. Alte Pläne bleiben gültig.
- Eine Funktion `wochentag(datum, plan)` liefert 1–7. Ist der Haken aus, gilt `isoweekday()` wie bisher.
- Diese Funktion an allen Stellen verwenden, die heute den Wochentag bestimmen:

| Stelle | Wozu |
|---|---|
| `_now()` | Wochentag jetzt, welches Fenster gilt |
| `_in_window` / `_prev_day` | Fenster über Mitternacht (Vortag über das Datum) |
| `next_change` | nächste Änderung der Betriebsart (Anzeige) |
| `skip_days` | Tage ohne Fenster im Jahr (Sonnenfenster) |
| Seite (JavaScript, Wochenleiste) | Wochentag vom Proxy übernehmen |

- Version als Minor-Schritt von Dashboard und Proxy, HA-App mitziehen, Doku in DE/EN/FR, Changelog.

## Tests (`zeitplan_tests`)

- Ostertermine mehrerer Jahre (Stichproben gegen bekannte Daten, auch frühes und spätes Ostern).
- Haken aus: alle vorhandenen Tests unverändert grün (beweist: ohne Haken keine Änderung).
- Feiertag an einem Werktag: Sonntag-Fenster gilt.
- Feiertag an einem Samstag: Sonntag-Fenster gilt, nicht das vom Samstag.
- Fenster über Mitternacht vor und nach dem Feiertag.
- `next_change` und `skip_days` über einen Feiertag hinweg.

## Risiko

- Ohne Haken praktisch null: derselbe Code wie bisher, nachgewiesen durch die vorhandenen Tests.
- Mit Haken, bei einem Fehler: an einem Feiertag gilt für einen Tag das falsche Fenster (gesperrt statt entladen oder umgekehrt). Ärgerlich, nicht gefährlich: Reserve, Ladegrenze, Kalibrierung und Kälte-Weckruf schützen den Akku unabhängig vom Wochentag.

## Grenzen

- Nur Deutschland, nur bundesweit. Es fehlen Feiertage einzelner Länder (Fronleichnam, Allerheiligen, Reformationstag, Hl. Drei Könige u. a.) sowie Heiligabend und Silvester, die manche Tarife als Nachtstrom zählen.
- Welche Tage als Nachtstrom zählen, legt der Netzbetreiber fest. Der Haken passt nur, wenn der Tarif mindestens diese neun Tage wie Sonntag behandelt.

## Später

- Eigene Liste „Tage wie Sonntag“ (Datum von Hand): deckt Bundesländer, Österreich, Schweiz, Heiligabend, Silvester und Urlaub ab.
- Feiertage je Bundesland, selbst gerechnet. Das Bundesland nur als Vorschlag aus dem Standort des Shelly und vom Nutzer bestätigt: Der Standort stammt oft aus der IP-Adresse und kann im falschen Land liegen. Keine Abfrage bei Online-Diensten (Standort ginge nach außen).
