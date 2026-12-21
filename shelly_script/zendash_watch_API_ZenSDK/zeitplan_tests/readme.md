# Tests des Zeitplans (`zeitplan.py`) und des Strompreises (`preise.py`)

Prüfen den Zeitplan des Proxys ohne echte Geräte. zendash und die Speicher sind in `test_tick2_mock.py` nachgebildet: KVS, Vorzustand beim manuellen Laden, Auto-Stop bei 100 %, `lastFull`. Es gibt keine Netzwerkzugriffe.

## Aufruf

```
python3 run_all.py              # alle Tests
python3 run_all.py test_calib   # einzelne Tests
run_tests.cmd                   # Windows, mit pause
```

Getestet wird `zeitplan.py` eine Ebene höher. Jeder Test bekommt einen leeren Daten-Ordner im Temp-Verzeichnis. Plan- und Zustandsdateien des echten Proxys bleiben unberührt. Laufzeit insgesamt etwa eine Minute.

Einzeln geht auch `python3 test_calib.py .. <Daten-Ordner>`: erstes Argument ist der Ordner mit `zeitplan.py`, zweites ein beschreibbarer leerer Ordner.

## Was geprüft wird

| Test | Inhalt |
|---|---|
| `test_tick.py` | Entladeplan, Wechsel, „von Hand“ |
| `test_tick2.py` | Ladefenster mit nachgebildetem zendash |
| `test_tick3.py` | Teilerfolg beim Schreiben |
| `test_charge.py` | Ladefenster: Start, Ziel-SoC, Fensterende, Abbruch, Auto-Stop |
| `test_chgpow.py` | Ladeleistung je Fenster (ab 6.5.0) |
| `test_daily.py`, `test_minsoc.py` | minSoc-Reserve: täglicher Abgleich, Monatswechsel |
| `test_outside.py` | Außerhalb der Fenster, Betriebsart „Gesperrt“ (ab 6.6.0) |
| `test_ausfall.py` | Netzausfall, `kvs: false`, dreifache Bestätigung, Akku voll und Dashboard sofort (ab 6.6.1) |
| `test_matrix.py` | Ladefenster in 320 Kombinationen bei normalem Netz (ab 6.6.1) |
| `test_calib.py` | Auto-Kalibrierung: Vorrang, Übergabe, Abbruch, Proxy-Neustart, gleichzeitig/nacheinander (ab 6.7.0) |
| `test_voltlock.py` | Spannungssperre des Watchdogs (`daBy` aus zendash 4.7.0) ist kein Eingriff von Hand (ab 6.8.0) |
| `test_sunwin.py` | Sonnenfenster: Nacht- und Tagesfenster, Tage ohne Fenster und Ausfalltage im Jahr, Versatz, nur ein Fenster, Sommer/Winter, Ersatzzeiten, Speichern ohne Standort, Ablauf (ab 8.0.0) |
| `test_luecken.py` | Lücken aus der Abdeckungsmessung: voller Akku während der Plansperre (freigeben und wieder sperren), Ablehnung durch zendash (HTTP 400) und andere Schreibfehler, Eingaben aus dem Dashboard (`feed_kvs`), Plandatei und minSoc-Zustand beim Start (ab 8.0.1) |
| `test_seite.py` | Seite `/zeitplan`: Texte in DE/EN/FR vollständig, alle verwendeten Elemente vorhanden, Klappblöcke (ab 8.1.0) |
| `test_preise.py` | Strompreis (`preise.py`, nur INFO): Einstellungen, Antwort von Energy-Charts, Viertelstunden bei Zeitumstellung, Abrufzeiten, Fehler und HTTP 429, Zonen- und Tageswechsel, Neustart, Seite `/preise` in DE/EN/FR (ab 8.2.0) |
| `test_preise_plan.py` | Strompreis: Entscheidung je Tag im Proxy (`plan_day`) Zahl für Zahl wie die frühere Browser-Rechnung (Referenz `preise_plan_faelle.json`), `POST /prices/plan` und Vorschau in `/prices` (ab 8.5.0) |
| `test_preise_probe.py` | Strompreis-Probelauf: Entscheidung der laufenden Viertelstunde wie die Vorschau, Rückfall auf normal, Vorrang Kalibrierung/Weckruf und Zeitplan-Fenster, Log nur bei Wechseln, Datei (14 Tage), `zeitplan.jetzt` (ab 8.6.0) |
| `test_preis_schalten.py` | Strompreis schaltet: drei Geräte, Aufteilung der Ladeleistung, Standby, Eingriff von Hand und Pause, Aufräumen, Neustart, Schreibfehler, Kalibrierung, `preise.steuerung` (ab 8.8.0) |
| `test_protokoll.py` | Protokolldatei des Proxys (`zendure_proxy.py`): Schreiben, Begrenzung auf 1000 Zeilen und 14 Tage, keine Schlüssel, kaputte oder nicht beschreibbare Datei, Beenden, echter Proxy zweimal gestartet (ab 8.9.0) |
| `test_cold.py` | Kälte-Weckruf: Bedingung, Start nach Sonnenaufgang, Ende, Sicherheitsgrenze, Vorrang vor dem Plan, Vorzustand nach Neustart von zendash oder Proxy, gestörtes Schreiben (ab 7.4.0) |

## Wann laufen lassen

Vor jedem Commit, der `zeitplan.py` ändert. Ändert sich das Verhalten gewollt, den betroffenen Test im selben Commit anpassen und im Changelog nennen.

Ausgabe je Prüfung: `OK …` bzw. `FAIL …`. Ein Test mit `FAIL` oder Abbruch gilt als fehlgeschlagen. `run_all.py` endet dann mit Fehlercode 1.
