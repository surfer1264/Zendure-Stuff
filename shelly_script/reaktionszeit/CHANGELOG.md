# Changelog Reaktionszeit-Messung

## 1.2.0

**Ziel:** Hänger des Solarflows beim Richtungswechsel erkennen statt mitzuzählen, und den nächsten Schritt davon nicht ausbremsen lassen.

- **Strengere Prüfung des Endwerts:** Ein Schritt gilt nur, wenn der Endwert in der Richtung des Befehls liegt und mindestens `ENDWERT_MIN_ANTEIL` (Standard 0,5) davon erreicht. Bisher zählte ein Richtungswechsel 600 → −600 W als gültig, wenn der Solarflow bei 0 W stehen blieb (600 W Sprung ≥ 30 % von 1200 W); Totzeit und t90 wurden dann bis 0 W gerechnet. Neuer Hinweis: „Endwert 0 W statt -600 W (nicht umgesetzt)“.
- **Nachschieben:** Steht der Solarflow `NACHSCHIEBEN_S` (Standard 30 s) nach dem Schreiben des Ausgangszustands noch im Standby, schreibt das Programm einmal Standby und nach 3 s den Ausgangszustand erneut. Anlass: SF 800 Pro hat nach einem Wechsel auf Laden den Befehl angenommen, aber über 2 Minuten nicht geladen; der nächste Schritt schrieb dieselben Werte noch einmal, was nichts auslöste. `0` = aus.
- **Neue Spalten** in `schritte.csv`: `anlauf` (Sekunden, bis der Ausgangszustand anlag) und `nachgeschoben` (ja/nein); in `zusammenfassung.csv` und der Ausgabe die Anzahl nachgeschobener Schritte je Fall.
- Geprüft gegen einen nachgebildeten Solarflow, der jeden zweiten Wechsel auf Laden bis zu einem geänderten Schreibbefehl verschluckt: Hänger als ungültig erkannt, folgender Schritt nach dem Nachschieben gültig.

Fehlen die Einträge in einer bestehenden `config_local.py`, gelten die Standardwerte (30 s, 0,5) – nichts anzupassen.

## 1.1.0

**Ziel:** Auch mit einem Shelly ohne Schaltausgang messen, z. B. Shelly PM Mini Gen3 am Ausgang des Solarflows.

- **Neue Einstellung `SHELLY_KOMPONENTE`:** `"Switch"` (Pro 1PM, Plus 1PM u. a.), `"PM1"` (PM Mini Gen3) oder `"auto"` (Standard: erst `Switch.GetStatus`, dann `PM1.GetStatus`). Die gefundene Abfrage steht zu Beginn in der Ausgabe.
- Die Prüfung „Ausgang des Shellys ist an“ gibt es nur bei `Switch`; der PM Mini hat keinen Ausgang.
- Messung und Auswertung unverändert. Geprüft mit einem nachgebildeten PM Mini und einem nachgebildeten Pro 1PM: beide automatisch erkannt, alle Schritte gültig.

Fehlt der Eintrag in einer bestehenden `config_local.py`, gilt `"auto"` – nichts anzupassen.

## 1.0.0

**Ziel:** Messen, wie schnell ein Solarflow einen Stellbefehl umsetzt – vom Absenden bis die Leistung am Ausgang anliegt –, ohne den Solarflow mit Anfragen zu belasten.

- **Messaufbau:** Befehl per zenSDK an den Solarflow, Wirkung an einem Shelly direkt am Ausgang (Pro 1PM, `Switch.GetStatus` → `apower`). Alle Zeiten von derselben Uhr.
- **Schonend:** je Schritt zwei Schreibbefehle und ein Report am Solarflow, sonst nur der Shelly (4-mal pro Sekunde). `smartMode` 1 während der Messung.
- **Messgrößen je Schritt:** Antwortzeit (`ack`), Totzeit, 90 %-Zeit, Einschwingzeit, Rampe in W/s, beim Richtungswechsel der Nulldurchgang.
- **Messplan in der Config:** vier Fälle (Entladen hoch/runter, Anlauf aus Standby, Richtungswechsel), fünf Wiederholungen, abwechselnd. Sendezeitpunkt zufällig innerhalb einer Sekunde, damit sich der Takt des Shellys ausmittelt.
- **Schutz:** Vorprüfung (Shelly-Ausgang an, Gerätegrenzen, SoC weit genug von Reserve und Ladegrenze, kein anderer Schreiber), Schritt ungültig, wenn der Ausgangszustand nicht ruhig wird oder nicht beim befohlenen Wert liegt (z. B. Solarflow nach dem Laden noch im Standby), Abbruch bei fremden Stellwerten oder SoC-Grenze, Zustand von vorher wird am Ende immer zurückgeschrieben (auch bei Strg+C).
- **Takt des Shellys** am Ende aus allen Messwerten des Laufs (Median der Abstände zwischen Änderungen), auch wenn der Solarflow beim Start stillsteht.
- **Richtung des Shellys** wird erkannt; liefert er beim Laden kein Minus, ergänzt das Programm die Richtung aus dem Befehl.
- **Ergebnis:** `schritte.csv`, `rohdaten.csv`, `zusammenfassung.csv` (Semikolon, Dezimalkomma) und `grafik.html` mit allen Wiederholungen je Fall.
