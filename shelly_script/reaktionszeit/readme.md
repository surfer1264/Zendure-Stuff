<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# Reaktionszeit-Messung

Misst, wie schnell ein Solarflow einen Stellbefehl umsetzt: vom Absenden des Befehls bis die Leistung am Ausgang anliegt. Der Befehl geht per zenSDK an den Solarflow, gemessen wird an einem Shelly direkt am Ausgang. Der Solarflow wird während der Messung nicht abgefragt, nur der Shelly.

## Was du brauchst

- Python 3 auf einem Rechner im selben Netz
- einen Solarflow mit zenSDK (ab SolarFlow 800)
- einen Shelly mit Leistungsmessung direkt am Ausgang des Solarflows, gelesen wird `apower`:
  - mit Schaltausgang (z. B. Shelly Pro 1PM Gen4, Plus 1PM) über `Switch.GetStatus`; der Ausgang muss an sein
  - ohne Schaltausgang (Shelly PM Mini Gen3) über `PM1.GetStatus` (ab 1.1.0)
  - Welche Abfrage passt, erkennt das Programm selbst (`SHELLY_KOMPONENTE = "auto"`). Fest einstellen mit `"Switch"` oder `"PM1"`

## Einrichten

1. `config.py` als `config_local.py` in denselben Ordner kopieren.
2. In `config_local.py` die Adressen eintragen: `SOLARFLOW` und `SHELLY`.
3. Optional den Messplan anpassen (`FAELLE`, `WIEDERHOLUNGEN`).

`config_local.py` steht in `.gitignore` und landet nicht im Repo. In `config.py` bleiben die Platzhalter.

## Vor dem Start

- **Controller anhalten** (Regel-Script auf dem Controller-Shelly stoppen). Sonst schreiben zwei gleichzeitig. Das Programm prüft das und bricht ab, wenn sich die Stellwerte ohne sein Zutun ändern.
- **SoC im mittleren Bereich:** mindestens 5 % über der Reserve (`minSoc`) und 5 % unter der Ladegrenze (`socSet`).
- Nach der Messung das Regel-Script wieder starten.

## Starten

`reaktionszeit.cmd` doppelklicken oder `python3 reaktionszeit.py`. Das Programm zeigt den Plan und die geschätzte Dauer und fragt vor dem Start nach. Mit `--ja` startet es ohne Rückfrage, mit `--config datei.py` nimmt es eine andere Konfiguration. Strg+C bricht ab; der Zustand von vorher wird trotzdem zurückgeschrieben.

Standardplan, jeder Fall fünfmal, die Fälle wechseln sich ab (1, 2, 3, 4, 1, 2, …), zusammen etwa 17 Minuten:

| Fall | von → nach | Vorlauf | Fenster | prüft |
| --- | --- | --- | --- | --- |
| Entladen hoch | 100 → 300 W | 10 s | 20 s | Regelschritt nach oben |
| Entladen runter | 300 → 100 W | 10 s | 20 s | Regelschritt nach unten |
| Anlauf aus Standby | 0 → 300 W | 30 s | 30 s | Start aus dem Standby |
| Richtungswechsel | 300 W Entladen → 300 W Laden | 10 s | 30 s | Wechsel über Standby |

Leistungen: positiv = Entladen, negativ = Laden aus dem Netz, 0 = Standby.

## Was genau passiert

### Beim Start

1. **Shelly lesen:** einmal `Switch.GetStatus`, bei „auto“ und ohne Antwort danach `PM1.GetStatus`. Die erste Abfrage mit `apower` gilt für die ganze Messung und steht in der Ausgabe („Shelly: PM1.GetStatus (ID 0)“). Abbruch, wenn keine Abfrage `apower` liefert oder – nur bei `Switch` – der Ausgang aus ist.
2. **Solarflow lesen:** einmal `/properties/report`. Abbruch, wenn ein Fall über `inverseMaxPower` (Entladen) oder `chargeMaxLimit` (Laden) liegt oder der SoC zu nah an Reserve oder Ladegrenze ist. Die Werte `acMode`, `outputLimit`, `inputLimit` und `smartMode` merkt sich das Programm für das Zurückschreiben.
3. **Rückfrage**, dann 10 s warten und den Report ein zweites Mal lesen. Haben sich `acMode`, `outputLimit` oder `inputLimit` geändert, schreibt noch jemand anderes: Abbruch.
4. **Shelly-Abfrage starten** (siehe unten) und 10 s lang den **Takt des Shellys** schätzen: Abstand zwischen zwei Änderungen von `apower`, Ergebnis in der Startzeile. Steht der Solarflow dabei still (z. B. 0 W), ändert sich nichts, und dort steht „?“. Für das Ergebnis wird der Takt am Ende genauer aus allen Messwerten des Laufs bestimmt (Median der Abstände zwischen zwei Änderungen, Abschnitte ohne Änderung über 5 s zählen nicht).

### Je Messschritt

| # | Schritt | Anfragen an den Solarflow |
| --- | --- | --- |
| 1 | Ausgangszustand („von“) schreiben | 1 × `/properties/write` |
| 2 | „Vorlauf“ s warten, dann prüfen, ob die Leistung ruhig ist (alle 0,5 s, höchstens `RUHE_TIMEOUT_S` = 90 s ab Schritt 1) | – |
| 3 | zufällig 0–1 s warten | – |
| 4 | Sprung („nach“) schreiben – **Zeitpunkt t0** | 1 × `/properties/write` |
| 5 | bis t0 + „Fenster“ warten, nur der Shelly wird gelesen | – |
| 6 | Report lesen und Schritt prüfen | 1 × `/properties/report` |
| 7 | `PAUSE_S` = 5 s Pause | – |

Geschrieben werden immer `acMode`, `outputLimit`, `inputLimit` und `smartMode` 1, wie im Controller: Entladen = `acMode` 2 mit `outputLimit`, Laden = `acMode` 1 mit `inputLimit`, Standby = `acMode` 1 mit beiden 0.

**Ruhig** heißt: In den letzten 3 s gibt es mindestens 3 Messwerte, alle liegen innerhalb ±5 % (mindestens ±10 W) um ihren Median, **und** der Median liegt beim befohlenen Ausgangswert: höchstens 20 % (mindestens 25 W) daneben, bei Standby unter 15 W. Verglichen wird der Betrag, weil die Richtung des Shellys vor dem ersten Entladen noch nicht bekannt ist. Wird es bis `RUHE_TIMEOUT_S` nicht ruhig – z. B. weil der Solarflow nach dem Laden noch im Standby steht –, misst das Programm trotzdem, der Schritt gilt aber als ungültig.

**Nachschieben (ab 1.2.0):** Steht der Solarflow `NACHSCHIEBEN_S` (Standard 30 s) nach dem Schreiben des Ausgangszustands noch im Standby (die letzten 3 s alle Werte unter `NULL_W`), schreibt das Programm einmal Standby, wartet 3 s und schreibt den Ausgangszustand erneut. Hintergrund: Beim SF 800 Pro kam es vor, dass er nach einem Wechsel auf Laden den Befehl annahm, aber über 2 Minuten nicht lud. Derselbe Befehl noch einmal geschrieben änderte nichts, weil sich für das Gerät kein Wert änderte. Ausgabe „nach 30 s noch Standby – schreibe Standby und dann … W erneut“, in `schritte.csv` Spalte `nachgeschoben`. Gilt nicht für Standby als Ausgangszustand. `NACHSCHIEBEN_S = 0` schaltet es ab.

**Zufällige Wartezeit:** Der Befehl geht zu einem zufälligen Zeitpunkt innerhalb einer Sekunde ab. So fällt er mal früh, mal spät in den Takt des Shellys, und der Median über die Wiederholungen streut weniger.

**Prüfung nach dem Schritt (Report):**

- `acMode`, `outputLimit` und `inputLimit` müssen dem Befehl entsprechen. Sonst schreibt jemand anderes: Schritt ungültig, Messung bricht ab.
- `socLimit` muss 0 sein (keine Sperre durch Reserve oder Ladegrenze), sonst ist der Schritt ungültig.
- Liegt der SoC nicht mehr mindestens 5 % von Reserve und Ladegrenze entfernt, bricht die Messung nach diesem Schritt ab.

### Am Ende

Ein `/properties/write` mit den gemerkten Werten von vorher (`acMode`, `outputLimit`, `inputLimit`, `smartMode`) – auch nach Strg+C, Abbruch oder Fehler. Klappt das nicht, steht eine Warnung mit den Werten in der Ausgabe.

### Wie oft gefragt wird

| Gerät | Wie oft | Zeitlimit je Anfrage |
| --- | --- | --- |
| Shelly (`Switch.GetStatus` bzw. `PM1.GetStatus`) | alle `SHELLY_TAKT_S` = 0,25 s, ohne Pause vom Start der Abfrage bis zum Ende der Messung, in einem eigenen Ablauf | 1,5 s |
| Solarflow | 2 Reports beim Start, je Schritt 2 Schreibbefehle und 1 Report (beim Nachschieben 2 Schreibbefehle mehr), am Ende 1 Schreibbefehl | 5 s |

Beim Standardplan (20 Schritte) sind das 63 Anfragen an den Solarflow in etwa 17 Minuten, im Mittel eine alle 16 s. Während des Fensters wird der Solarflow nie gefragt.

`SHELLY_TAKT_S` lässt sich in der Config ändern. Schneller als der Takt des Shellys selbst (Startzeile) bringt nichts, langsamer macht alle Zeiten im Mittel um die Hälfte der Verlängerung später.

## Die Zeiten genau

### Zeitbasis

Alle Zeiten kommen von der Uhr des Rechners (monoton, unabhängig von Uhrzeitänderungen). Eine Synchronisation mit Shelly oder Solarflow ist nicht nötig.

- **t0** = unmittelbar bevor der Schreibbefehl für den Sprung abgeschickt wird. Alle Zeiten im Ergebnis sind Sekunden ab t0.
- **Zeitpunkt eines Messwerts** = Mitte zwischen Absenden der Anfrage an den Shelly und Eingang der Antwort.

### Ausgangs- und Endwert

- **Ausgangswert (`p0`)** = Median aller Messwerte der letzten 3 s vor t0.
- **Endwert (`p1`)** = Median aller Messwerte der letzten 5 s des Fensters.
- Liegt der Ausgangswert nicht beim befohlenen (gleiche Grenze wie bei „ruhig“), ist der Schritt ungültig („Ausgangswert 0 W statt 100 W“). Sonst würde z. B. ein Anlauf aus dem Standby als Regelschritt gezählt.
- **Endwert in Zielrichtung (ab 1.2.0):** Liegt der Endwert nicht in der Richtung des Befehls oder erreicht er nicht `ENDWERT_MIN_ANTEIL` (Standard 50 %) davon, ist der Schritt ungültig („Endwert 0 W statt -600 W (nicht umgesetzt)“). Vorher zählte z. B. ein Richtungswechsel 600 → −600 W, bei dem der Solarflow bei 0 W stehen blieb, als gültig, weil 600 → 0 W schon die Hälfte des befohlenen Sprungs ist. Gilt nicht für Sprünge auf Standby.
- **Sprung** = Endwert − Ausgangswert. Ist er kleiner als 20 W oder als 30 % des befohlenen Sprungs, ist der Schritt ungültig („kein Sprung“).

Gerechnet wird mit dem tatsächlich erreichten Endwert, nicht mit dem befohlenen. Wie weit beide auseinanderliegen, zeigt `p1` in `schritte.csv`.

### Messgrößen

| Größe | Genau definiert als |
| --- | --- |
| `ack` | Zeit von t0, bis die Antwort des Solarflows auf den Schreibbefehl da ist. Enthält Netzwerk und Verarbeitung im Solarflow, sagt aber nichts darüber, wann er die Leistung ändert |
| `totzeit` | erster Messwert nach t0, der um mehr als 10 % des Sprungs (mindestens 10 W) vom Ausgangswert abweicht |
| `t90` | erster Messwert nach t0, der 90 % des Sprungs erreicht hat |
| `stabil` | erster Messwert nach dem letzten, der außerhalb ±5 % des Sprungs (mindestens ±10 W) um den Endwert lag. Gilt nur, wenn danach noch mindestens 3 s Fenster folgen |
| `rampe` | 80 % des Sprungs geteilt durch die Zeit zwischen dem ersten Messwert über 10 % und dem ersten über 90 % des Sprungs, in W/s. Leer, wenn beide im selben Messwert liegen (Sprung schneller als ein Shelly-Takt) |
| `anlauf` | Zeit vom Schreiben des Ausgangszustands bis zum ersten Messwert, ab dem die Leistung bis zum Ende des Vorlaufs durchgehend beim Ausgangswert liegt (ab 1.2.0). Zeigt, wie lange der Solarflow vor dem Messschritt gebraucht hat, z. B. nach einem Richtungswechsel |
| `null` | nur beim Richtungswechsel: erster Messwert unter 15 W; liegt keiner darunter, der Nulldurchgang linear interpoliert zwischen dem letzten Wert der alten und dem ersten der neuen Richtung |

Ein Schritt ist **gültig**, wenn der Ausgangswert stimmt, `totzeit`, `t90` und `stabil` erreicht wurden, beide Schreibbefehle angekommen sind, der Ausgangszustand ruhig war und die Prüfung des Reports bestanden ist. Die Zusammenfassung zählt nur gültige Schritte.

### Was in jeder Zeit steckt

Jede Zeit außer `ack` ist der Zeitpunkt, an dem der **Shelly** die Änderung zum ersten Mal **gezeigt** hat. Darin stecken nacheinander:

1. Netzwerk bis zum Solarflow und Verarbeitung dort
2. die eigentliche Reaktion des Solarflows (Verzögerung und Rampe des Wechselrichters) – das, was gemessen werden soll
3. **Takt des Shellys:** Der Shelly berechnet `apower` nur in seinem eigenen Takt neu. Eine Änderung wird erst bei der nächsten Neuberechnung sichtbar, also 0 bis 1 Takt später, im Mittel ein halber Takt
4. **Abfragetakt:** 0 bis `SHELLY_TAKT_S` (0,25 s), bis das Programm den neuen Wert abholt, im Mittel die Hälfte
5. halbe Laufzeit der Anfrage an den Shelly (im Heimnetz wenige Millisekunden)

Punkt 1 lässt sich über `ack` abschätzen. Punkt 3 und 4 rechnet das Programm nicht heraus.

### Genauigkeit

- **Eine einzelne Messung** ist so genau wie der Takt des Shellys aus der Startzeile (bei vielen Shellys etwa 1 s), plus bis zu 0,25 s Abfragetakt.
- **Der Median** über die Wiederholungen streut weniger, weil der Befehl zufällig im Shelly-Takt liegt. Er liegt aber im Mittel um etwa einen halben Shelly-Takt plus 0,125 s zu spät (Punkt 3 und 4).
- **Die Rampe ist eine Untergrenze.** Liegt der Sprung innerhalb von ein bis zwei Shelly-Takten, liegen zwischen 10 % und 90 % nur ein oder zwei Messwerte, und die Zeit dazwischen wird überschätzt. Größere Sprünge geben genauere Rampen.

**Beispiel aus dem Test** gegen einen nachgebauten Solarflow (Shelly-Takt dort auf 1 s eingestellt, also nicht am echten Gerät gemessen): Eingestellt waren 1,4 s bis zur Reaktion und eine Rampe von 350 W/s. Gemessen wurden als Median 2,0–2,1 s Totzeit und 241 W/s Rampe.

## Ergebnis

Ordner `ergebnis-<Datum>-<Uhrzeit>` neben dem Programm (in `.gitignore`):

| Datei | Inhalt |
| --- | --- |
| `grafik.html` | je Fall alle Wiederholungen als Kurve über der Zeit ab t0, im Browser öffnen |
| `zusammenfassung.csv` | je Fall Median, kleinster und größter Wert jeder Messgröße (nur gültige Schritte) und wie oft nachgeschoben wurde |
| `schritte.csv` | eine Zeile je Messschritt mit allen Messgrößen, `p0`, `p1`, `anlauf`, `nachgeschoben`, gültig ja/nein und Grund |
| `rohdaten.csv` | alle Messwerte des Shellys je Schritt: Zeit ab t0 und Leistung |

CSV mit Semikolon und Dezimalkomma (für Excel). Leistungen immer mit Entladen positiv: Misst der Shelly Entladen als negativ, erkennt das Programm das am ersten Entladen und dreht die Werte um (Ausgabe „Shelly misst Entladen als negativ“). Spalte `vorzeichen`: „ja“ = Vorzeichen vom Shelly, „ergaenzt“ = der Shelly liefert beim Laden kein Minus, die Richtung kommt aus dem Befehl (bis zum Tiefpunkt nach t0 die alte, danach die neue).

Die Werte lassen sich mit den Annahmen der Test-Umgebung vergleichen (`WRITE_LAG_S`, `DEVICE_RATE_WPS`, `START_DELAY_S` in `testController/14hlauf0600_rauschen.cmd`). Die Test-Umgebung nutzt seit 30.11.2026 die mit diesem Programm gemessenen Werte: 1,25 s Totzeit, 700 W/s Rampe, 4,75 s zusätzlich beim Anlauf aus Standby (Herleitung in `Controller/Damping_Kompromiss.md`, Abschnitt Gerätemodell).

## Messungen

Gemessen am 30.11.2026, je Gerät und Fall 5 Wiederholungen, alle Schritte gültig. Angegeben ist der Median, in Klammern kleinster und größter Wert. Zeiten in Sekunden ab dem Befehl. Die Zeiten enthalten den Takt des Shellys und den Abfragetakt, im Mittel etwa 0,65 s (siehe [Genauigkeit](#genauigkeit)).

**Im Vergleich:** Im laufenden Betrieb reagieren beide nach rund 2 s und sind nach rund 3–3,5 s am Ziel. Aus dem Standby beginnt die Reaktion 4–5 s später als im Betrieb (Totzeit 6–7 s). Den großen Unterschied macht der Richtungswechsel: Der SolarFlow 2400 Pro ist nach 3,5 s am Ziel, der SolarFlow 800 erst nach 10 s.

### SolarFlow 800

Der Shelly am Ausgang aktualisierte etwa alle 1,02 s. Kurven aller Wiederholungen: [Grafik der Messung](messungen/sf800-20261130.html).

| Fall | Sprung | Totzeit | t90 | stabil | Rampe |
| --- | --- | --- | --- | --- | --- |
| Entladen hoch | 100 → 600 W | 2,17 (1,57–2,62) | 3,59 (2,49–3,86) | 3,59 (3,18–3,86) | 290 W/s (179–417) |
| Entladen runter | 600 → 100 W | 2,07 (1,86–2,30) | 3,29 (3,06–4,11) | 3,29 (3,06–4,11) | 376 W/s (179–400) |
| Anlauf aus Standby | 0 → 400 W | 6,08 (5,09–7,28) | 7,10 (6,14–8,23) | 7,10 (6,14–9,25) | 294 W/s (174–345) |
| Richtungswechsel | 400 → −600 W | 1,72 (1,35–2,51) | 10,01 (9,85–10,95) | 11,79 (11,08–12,31) | 99 W/s (86–111) |

- **Antwort auf den Schreibbefehl (`ack`):** 0,08–0,13 s in allen Fällen.
- **Richtungswechsel:** Die Leistung beginnt nach 1,7 s zu fallen und geht nach 2,68 s (2,41–3,01) durch null. Danach baut sich das Laden nur mit rund 100 W/s auf.

### SolarFlow 2400 Pro

Der Shelly am Ausgang aktualisierte etwa alle 1,06 s. Kurven aller Wiederholungen: [Grafik der Messung](messungen/sf2400pro-20261130.html).

| Fall | Sprung | Totzeit | t90 | stabil | Rampe |
| --- | --- | --- | --- | --- | --- |
| Entladen hoch | 100 → 600 W | 1,84 (1,22–2,71) | 2,86 (2,23–3,60) | 2,89 (2,42–3,60) | 397 W/s (374–451) |
| Entladen runter | 600 → 100 W | 2,39 (1,88–2,58) | 3,41 (2,05–3,59) | 3,41 (2,93–3,59) | 392 W/s (335–402) |
| Anlauf aus Standby | 0 → 400 W | 7,14 (6,37–7,42) | 8,10 (7,38–8,43) | 8,10 (7,38–8,97) | 304 W/s (264–326) |
| Richtungswechsel | 400 → −600 W | 2,36 (1,24–3,08) | 3,54 (2,76–3,60) | 3,54 (2,76–3,60) | 700 W/s (347–835) |

- **Antwort auf den Schreibbefehl (`ack`):** 0,08–0,16 s in allen Fällen.
- **Richtungswechsel:** Nulldurchgang nach 2,34 s (1,72–2,91).
