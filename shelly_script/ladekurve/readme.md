<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# Ladekurve messen

Zeichnet auf, wie sich die Zellspannung der Akkupacks eines Solarflows beim vollständigen Entladen und Laden verhält. Das Programm steuert den Solarflow dafür selbst per zenSDK und schreibt alle 30 Sekunden einen Messpunkt mit.

## Was du brauchst

- Python 3 auf einem Rechner im selben Netz, der die ganze Zeit läuft (keine weiteren Pakete nötig)
- einen Solarflow mit zenSDK (ab SolarFlow 800)
- Zeit: Ein Durchlauf ist einmal ganz leer und einmal ganz voll. Mit 2 Akkupacks und 400 W sind das je Richtung etwa 9 Stunden, zwei Durchläufe dauern also gut anderthalb Tage. Mit mehr Leistung geht es schneller.

## Download

Alle Dateien in **einen** Ordner legen. **Ansehen** öffnet die Datei auf GitHub, **Download** liefert die reine Datei. Öffnet der Browser sie nur als Text: Rechtsklick → „Link speichern unter …“.

| Datei | Wofür | Links |
|---|---|---|
| `ladekurve.py` | das Programm | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/ladekurve/ladekurve.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/ladekurve/ladekurve.py) |
| `config.py` | Vorlage für die Einstellungen | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/ladekurve/config.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/ladekurve/config.py) |
| `ladekurve.cmd` | Start unter Windows (optional) | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/ladekurve/ladekurve.cmd) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/ladekurve/ladekurve.cmd) |

## Installieren und starten

1. Die Dateien aus [Download](#download) in einen Ordner laden.
2. `config.py` als `config_local.py` kopieren und dort die Adresse bei `SOLARFLOW` eintragen. Bei Bedarf `ENTLADEN_W`, `LADEN_W` und `DURCHLAEUFE` anpassen. `config_local.py` bleibt lokal (steht in `.gitignore`).
3. **Regel-Script auf dem Controller-Shelly anhalten**, sonst schreiben zwei gleichzeitig. Das Programm erkennt das und bricht ab.
4. `ladekurve.cmd` doppelklicken oder `python3 ladekurve.py`. Das Programm zeigt den Plan und fragt vor dem Start nach (`--ja` ohne Rückfrage, `--config datei.py` andere Konfiguration).
5. Danach das Regel-Script wieder starten.

Strg+C bricht ab. Die Einstellungen von vorher (Stellwerte und Reserve) schreibt das Programm in jedem Fall zurück.

## So läuft die Messung

1. **Vorbereiten:** Das Programm liest den Solarflow und schreibt Gerät, Ladestand, Temperaturen und je Akkupack Zellspannungen und Firmware in `start.txt`. Dann setzt es die Reserve (`minSoc`) auf 5 % und liest sie zurück. Nimmt der Solarflow den Wert nicht an, steht das in `start.txt`, und die Messung läuft mit dem Wert des Geräts.
2. **Entladen** mit `ENTLADEN_W`, bis der Solarflow leer meldet (`socLimit` 2) oder die schwächste Zelle zweimal hintereinander unter 2,9 V liegt. Unter 2,8 V stoppt es sofort.
3. **2 Minuten Pause**, es wird weiter gemessen. So sieht man, wie sich die Spannung ohne Last erholt.
4. **Laden** aus dem Netz mit `LADEN_W`, bis der Solarflow voll meldet (`socLimit` 1). Das ist bei der Ladegrenze (`socSet`), normalerweise 100 %.
5. **2 Minuten Pause.**
6. Schritte 2 bis 5 so oft, wie `DURCHLAEUFE` sagt (Standard 2).

Mit `START_MIT = "laden"` beginnt jeder Durchlauf mit Laden (Schritte 4 und 5), danach folgt Entladen. Das passt, wenn der Akku zu Beginn eher leer ist.

Die Messung endet immer mit Laden, der Akku ist danach voll. Bei `START_MIT = "laden"` hängt das Programm dafür nach dem letzten Durchlauf noch einmal Laden und Pause an. In `phasen.csv` und in der Grafik zählt das als eigener Durchlauf.

Gemessen wird alle 30 Sekunden, auch in den Pausen. Mit jedem Messpunkt schickt das Programm den Befehl erneut, damit der Solarflow nicht von selbst in den Standby geht.

**Abbruch:**
- Antwortet der Solarflow 2 Minuten lang nicht, bricht die Messung ab.
- Dauert eine Entlade- oder Ladephase länger als 12 Stunden, ebenso.

Die Temperatur wird nur mitgeschrieben, nicht überwacht.

**Gut zu wissen:**
- Scheint die Sonne, fließt PV-Leistung mit hinein. Sie wird mitgeschrieben (`solarInputPower_W`), damit die echte Lade- und Entladeleistung am Akku bekannt ist (`outputPackPower_W` bzw. `packInputPower_W`). Die Kurven sind am saubersten bei Nacht.
- Verbraucht das Haus beim Entladen weniger als `ENTLADEN_W`, geht der Rest ins Netz.

## Ergebnis

Je Messung ein Ordner `ergebnis-<Datum>-<Uhrzeit>` neben dem Programm:

| Datei | Inhalt |
|---|---|
| `grafik.html` | je Akkupack zwei Diagramme: a) `minVol` und `maxVol` über der Zeit, Entladen und Laden farbig hinterlegt; b) `minVol` und `maxVol` über dem SoC des Packs, Entladen durchgezogen, Laden gestrichelt |
| `messwerte.csv` | je Messpunkt und Akkupack eine Zeile, wird laufend geschrieben (bleibt auch bei einem Absturz erhalten) |
| `phasen.csv` | je Entlade- und Ladephase: Dauer, SoC am Anfang und Ende, schwächste Zelle am Ende, Energie am Akku in Wh, Grund für das Ende |
| `start.txt` | Ausgangszustand und Plan |

CSV im Format für Excel mit deutschen Einstellungen: Semikolon als Trenner, Komma als Dezimalzeichen. Spannungen in V, Temperaturen in °C, Leistungen in W, SoC in %. Seriennummern werden nicht gespeichert.

**Spalten in `messwerte.csv`:**
- **Je Akkupack:** `soc_pack`, `minVol_V`, `maxVol_V`, `totalVol_V`, `pack_power_W`, `pack_state`, `pack_temp_C`
- **Je Solarflow:**
  - SoC und Zustand: `soc_geraet`, `socLimit`, `acMode`
  - Stellwerte: `outputLimit_W`, `inputLimit_W`
  - Leistung am Akku: `packInputPower_W` (Entladen), `outputPackPower_W` (Laden)
  - Leistung an den Anschlüssen: `outputHomePower_W`, `gridInputPower_W`, `solarInputPower_W`
  - `BatVolt_V`, `geraet_temp_C`
- **Zeit und Ablauf:** `zeit`, `t_min` (Minuten ab Start), `durchlauf`, `phase` (`entladen`, `pause`, `laden`)

Nach einem Abbruch lässt sich die Grafik aus den bisherigen Messwerten neu erzeugen: `python3 ladekurve.py --grafik ergebnis-<Datum>-<Uhrzeit>`.

## Einstellungen

| Schlüssel | Bedeutung | Standard |
|---|---|---|
| `SOLARFLOW` | Adresse des Solarflows, z. B. `http://192.168.x.x` | – |
| `ENTLADEN_W` | Entladeleistung in W | 400 |
| `LADEN_W` | Ladeleistung aus dem Netz in W | 400 |
| `DURCHLAEUFE` | Anzahl Durchläufe (Entladen, Pause, Laden, Pause) | 2 |
| `START_MIT` | `"entladen"` oder `"laden"`: womit jeder Durchlauf beginnt | `"entladen"` |
| `TAKT_S` | Abstand der Messpunkte in Sekunden | 30 |
| `PAUSE_S` | Pause nach Entladen und Laden in Sekunden | 120 |
| `MIN_SOC` | Reserve (`minSoc`) in % während der Messung | 5 |
| `ENDE_V` | Entladen endet, wenn die schwächste Zelle zweimal hintereinander darunter liegt | 2,9 |
| `HART_V` | Entladen endet sofort darunter | 2,8 |
| `KEINE_ANTWORT_S` | Abbruch, wenn der Solarflow so lange nicht antwortet | 120 |
| `MAX_PHASE_H` | höchste Dauer einer Entlade- oder Ladephase in Stunden | 12 |
| `AUSGABE_ORDNER` | wo die Ergebnisordner angelegt werden, `.` = neben dem Programm | `.` |

Version und Änderungen stehen am Anfang von `ladekurve.py` (`VERSION`).
