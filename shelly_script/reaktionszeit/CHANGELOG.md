# Changelog Reaktionszeit-Messung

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
