"""Alle Tests des Zeitplans (zeitplan.py) nacheinander ausfuehren.

Aufruf aus beliebigem Ordner:  python3 run_all.py [Name ...]
Ohne Namen laufen alle Tests. Getestet wird die zeitplan.py eine Ebene hoeher
(zendash_watch_API_ZenSDK/). Jeder Test bekommt einen leeren Daten-Ordner im
Temp-Verzeichnis - Plan- und Zustandsdateien des echten Proxys bleiben
unberuehrt. Keine Netzwerkzugriffe: der Shelly ist nachgebildet.
"""
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)

TESTS = [
    "test_tick.py",       # Entladeplan, Wechsel, Hand-Erkennung
    "test_tick2.py",      # Ladefenster mit nachgebildetem zendash
    "test_tick3.py",      # Teilerfolg beim Schreiben
    "test_charge.py",     # Ladefenster: Start, Ziel, Ende, Abbruch
    "test_chgpow.py",     # Ladeleistung je Fenster (ab 6.5.0)
    "test_daily.py",      # minSoc-Reserve: taeglicher Abgleich
    "test_minsoc.py",     # minSoc-Reserve: Monatswechsel
    "test_outside.py",    # ausserhalb der Fenster, Betriebsart gesperrt (ab 6.6.0)
    "test_ausfall.py",    # Netzausfall, kvs:false, Bestaetigung (ab 6.6.1)
    "test_matrix.py",     # Ladefenster in 320 Kombinationen (ab 6.6.1)
    "test_calib.py",      # Auto-Kalibrierung (ab 6.7.0)
    "test_voltlock.py",   # Spannungssperre des Watchdogs (ab 6.8.0)
    "test_cold.py",       # Kaelte-Weckruf (ab 7.4.0)
    "test_soclog.py",     # SoC-Aufzeichnung zum Sonnenuntergang (ab 7.8.0)
    "test_sunwin.py",     # Sonnenfenster: Sonnenaufgang/-untergang (ab 8.0.0)
    "test_luecken.py",    # Abdeckungsluecken: voller Akku, Ablehnung, feed_kvs, Dateien (ab 8.0.1)
    "test_seite.py",      # Seite /zeitplan: Texte DE/EN/FR, Elemente, Klappbloecke (ab 8.1.0)
    "test_preise.py",     # Strompreis: Abruf, Pruefung, Anzeige, Entscheidungen nur INFO (preise.py, ab 8.2.0)
    "test_preise_plan.py",  # Strompreis: Entscheidung im Proxy exakt wie bisher im Browser (ab 8.5.0)
    "test_preise_probe.py",  # Strompreis: Probelauf, Vorrang Zeitplan, Log bei Wechseln (ab 8.6.0)
    "test_preis_schalten.py",  # Strompreis schaltet: drei Geraete, Pause von Hand, Aufraeumen (ab 8.8.0)
    "test_protokoll.py",  # Proxy-Protokoll in einer Datei, uebersteht den Neustart (ab 8.9.0)
    "test_statistik_log.py",  # Berichtsstatistik: Controller-Log herunterladen (ab 9.0.2)
    "test_statistik_archiv.py",  # Berichtsstatistik: Archiv ohne Logs, Grenze der Regelguete (ab 9.3.0)
    "test_shelly_setup.py",  # Seite /setup: vier Einspeise-Shellys, Leistungsfeld, Suche (ab 9.2.0)
    "test_konsole.py",    # Speicherkonsole: Befehlsliste, Maske, Abstand, nur auf Aktion (ab 9.4.0)
]


def main(names):
    todo = [t for t in TESTS if not names or t in names or t[:-3] in names]
    bad = 0
    t0 = time.time()
    for t in todo:
        with tempfile.TemporaryDirectory(prefix="zeitplan_test_") as dd:
            r = subprocess.run([sys.executable, os.path.join(HERE, t), MOD, dd],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout.splitlines()
        ok = sum(1 for l in out if l.startswith("OK"))
        fail = [l for l in out if l.startswith("FAIL")]
        good = r.returncode == 0 and not fail
        print("{:<16} {}  ok={:<4} fail={}".format(t, "OK  " if good else "FEHL", ok, len(fail)))
        if not good:
            bad += 1
            for l in fail[:20]:
                print("    " + l)
            if r.returncode and not fail:
                print("    " + "\n    ".join((r.stderr or r.stdout).strip().splitlines()[-8:]))
    print("\n{} von {} Tests ohne Fehler ({:.0f} s)".format(len(todo) - bad, len(todo), time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
