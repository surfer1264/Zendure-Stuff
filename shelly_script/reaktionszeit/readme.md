<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# Reaktionszeit-Messung

Misst, wie schnell ein Solarflow einen Stellbefehl umsetzt: vom Absenden des Befehls bis die Leistung am Ausgang anliegt. Der Befehl geht per zenSDK an den Solarflow, gemessen wird mit einem Shelly direkt am Ausgang.

## Was du brauchst

- Python 3 auf einem Rechner im selben Netz (keine weiteren Pakete nötig)
- einen Solarflow mit zenSDK (ab SolarFlow 800)
- einen Shelly mit Leistungsmessung direkt am Ausgang des Solarflows, mit Schaltausgang (z. B. Pro 1PM, Plus 1PM – der Ausgang muss an sein) oder ohne (PM Mini Gen3). Welcher es ist, erkennt das Programm selbst.

## Download

Alle Dateien in **einen** Ordner legen. **Ansehen** öffnet die Datei auf GitHub, **Download** liefert die reine Datei. Öffnet der Browser sie nur als Text: Rechtsklick → „Link speichern unter …“.

| Datei | Wofür | Links |
|---|---|---|
| `reaktionszeit.py` | das Programm | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/reaktionszeit/reaktionszeit.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/reaktionszeit/reaktionszeit.py) |
| `config.py` | Vorlage für die Einstellungen | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/reaktionszeit/config.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/reaktionszeit/config.py) |
| `reaktionszeit.cmd` | Start unter Windows (optional) | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/reaktionszeit/reaktionszeit.cmd) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/reaktionszeit/reaktionszeit.cmd) |

## Installieren und starten

1. Die Dateien aus [Download](#download) in einen Ordner laden.
2. `config.py` als `config_local.py` kopieren und dort die Adressen von `SOLARFLOW` und `SHELLY` eintragen. `config_local.py` bleibt lokal (steht in `.gitignore`).
3. **Regel-Script auf dem Controller-Shelly anhalten**, sonst schreiben zwei gleichzeitig. Das Programm erkennt das und bricht ab.
4. **Ladestand prüfen:** mindestens 5 % über der Reserve (`minSoc`) und 5 % unter der Ladegrenze (`socSet`).
5. `reaktionszeit.cmd` doppelklicken oder `python3 reaktionszeit.py`. Das Programm zeigt Plan und geschätzte Dauer und fragt vor dem Start nach (`--ja` ohne Rückfrage, `--config datei.py` andere Konfiguration).
6. Danach das Regel-Script wieder starten.

Strg+C bricht ab. Die Einstellungen von vorher schreibt das Programm in jedem Fall zurück.

## Messplan

Standard aus `config.py`: jeder Fall fünfmal, die Fälle wechseln sich ab (1, 2, 3 … 6, 1, 2 …), zusammen rund 25 Minuten.

| Fall | von → nach | Vorlauf | Fenster |
| --- | --- | --- | --- |
| Entladen hoch | 100 → 600 W | 10 s | 20 s |
| Entladen runter | 600 → 100 W | 10 s | 20 s |
| Anlauf aus Standby | 0 → 600 W | 30 s | 30 s |
| Richtungswechsel 1 | 600 → −600 W | 10 s | 30 s |
| Richtungswechsel 2 | −600 → 600 W | 10 s | 30 s |
| Laden nach Standby | 0 → −600 W | 15 s | 30 s |

Positiv = Entladen, negativ = Laden aus dem Netz, 0 = Standby. **Vorlauf** = so lange mindestens im Ausgangszustand warten, **Fenster** = so lange nach dem Sprung aufzeichnen.

**Anpassen** in `config_local.py`: Fälle in `FAELLE` ändern, löschen oder ergänzen, Anzahl mit `WIEDERHOLUNGEN`. Der erste Fall sollte mit Entladen beginnen, daran erkennt das Programm die Richtung des Shellys. Die Leistungen dürfen `inverseMaxPower` (Entladen) und `chargeMaxLimit` (Laden) des Geräts nicht überschreiten, sonst bricht das Programm vor dem Start ab. Die übrigen Werte in `config.py` sind kommentiert und müssen normalerweise nicht geändert werden.

## So läuft ein Messschritt

1. Ausgangszustand schreiben (z. B. 100 W Entladen).
2. Warten, bis die Leistung ruhig beim Ausgangswert liegt – mindestens den Vorlauf, höchstens 90 s.
3. Zufällig 0–1 s warten. So fällt der Befehl mal früh, mal spät in den Messtakt des Shellys, und der Median wird genauer.
4. **Sprung schreiben (z. B. 600 W). Ab hier läuft die Zeit (t0).**
5. Das Fenster lang nur den Shelly lesen, viermal pro Sekunde. Der Solarflow wird dabei nicht gefragt.
6. Den Report des Solarflows lesen: Stimmen die Stellwerte noch, und ist keine Sperre durch Reserve oder Ladegrenze aktiv? Sonst ist der Schritt ungültig. Hat jemand anderes geschrieben oder ist der Ladestand zu nah an den Grenzen, endet die Messung.
7. 5 s Pause, dann der nächste Schritt.

Bleibt der Solarflow nach dem Ausgangszustand 30 s im Standby hängen (kam beim SF 800 Pro vor), schreibt das Programm einmal Standby und danach den Ausgangszustand erneut („nachgeschoben“).

## Was gemessen wird

Alle Zeiten in Sekunden ab t0. **Sprung** = Endwert minus Ausgangswert, wobei der tatsächlich erreichte Endwert zählt, nicht der befohlene.

| Größe | Bedeutung |
| --- | --- |
| `ack` | bis der Solarflow den Schreibbefehl beantwortet hat. Sagt nichts darüber, wann er die Leistung ändert |
| `totzeit` | bis sich die Leistung erkennbar ändert (mehr als 10 % des Sprungs) |
| `t90` | bis 90 % des Sprungs erreicht sind |
| `stabil` | ab wann die Leistung dauerhaft nahe am Endwert bleibt (±5 %) |
| `rampe` | wie schnell sich die Leistung ändert, in W/s (zwischen 10 % und 90 % des Sprungs) |
| `null` | nur beim Richtungswechsel: wann die Leistung durch null geht |

Ein Schritt ist **gültig**, wenn Ausgangswert und Endwert zum Befehl passen und alle Zeiten erreicht wurden. Die Zusammenfassung zählt nur gültige Schritte.

### Genauigkeit

Der Shelly rechnet seine Leistung nur etwa einmal pro Sekunde neu (die Startzeile zeigt seinen Takt). Eine einzelne Messung ist daher nur auf etwa 1 s genau. Der Median über die Wiederholungen ist genauer, liegt aber im Mittel um einen halben Shelly-Takt plus 0,125 s zu spät, bei 1 s Takt also etwa 0,65 s. Das Programm rechnet das nicht heraus. Die Rampe ist eine Untergrenze: Bei schnellen Sprüngen liegen nur ein oder zwei Messwerte darin.

## Ergebnisdateien

Ordner `ergebnis-<Datum>-<Uhrzeit>` neben dem Programm:

| Datei | Inhalt |
| --- | --- |
| `grafik.html` | je Fall alle Wiederholungen als Kurve, im Browser öffnen |
| `zusammenfassung.csv` | je Fall Median, kleinster und größter Wert jeder Größe |
| `schritte.csv` | eine Zeile je Schritt mit allen Größen, gültig ja/nein und Grund |
| `rohdaten.csv` | alle Messwerte des Shellys |

CSV mit Semikolon und Dezimalkomma (für Excel). Leistungen immer mit Entladen positiv, auch wenn der Shelly anders herum misst.

Die Test-Umgebung des Controllers nutzt gemessene Werte als Gerätemodell (`WRITE_LAG_S`, `DEVICE_RATE_WPS`, `START_DELAY_S`, Herleitung in `Controller/Damping_Kompromiss.md`, Abschnitt Gerätemodell).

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
