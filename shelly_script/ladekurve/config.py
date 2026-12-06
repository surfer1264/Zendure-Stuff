# ============================================================================
#  Ladekurve - Konfiguration (VORLAGE)
# ============================================================================
#  Diese Datei ist die Vorlage im Repo und enthaelt nur Platzhalter.
#  Eigene Werte NICHT hier eintragen, sondern:
#    1. diese Datei als config_local.py in denselben Ordner kopieren
#    2. dort die eigene Adresse eintragen
#  Gibt es config_local.py, liest das Programm nur diese. config_local.py
#  steht in .gitignore und landet so nie im Repo.
# ============================================================================

# ----------------------------- Geraet ------------------------------------
# Solarflow (zenSDK): nur Adresse, ohne /properties/...
SOLARFLOW = "http://<IP-Adresse>"

# ----------------------------- Ablauf ------------------------------------
ENTLADEN_W = 400        # Entladeleistung in W (ins Haus, Ueberschuss geht ins Netz)
LADEN_W = 400           # Ladeleistung aus dem Netz in W
DURCHLAEUFE = 2         # je Durchlauf: Entladen, Pause, Laden, Pause
START_MIT = "entladen"  # "entladen" oder "laden": womit jeder Durchlauf beginnt
TAKT_S = 30             # Abstand der Messpunkte in Sekunden
PAUSE_S = 120           # Pause nach jedem Entladen und Laden (es wird weiter gemessen)
MIN_SOC = 5             # Reserve (minSoc) in % waehrend der Messung, danach alter Wert

# ----------------------------- Abbruch -----------------------------------
# Entladen endet bei socLimit 2 (Geraet meldet leer) oder wenn die schwaechste
# Zelle eines Packs zweimal hintereinander unter ENDE_V liegt. Unter HART_V
# endet es sofort. Laden endet bei socLimit 1 (Geraet meldet voll).
ENDE_V = 2.9
HART_V = 2.8
# Antwortet der Solarflow so lange nicht, bricht die Messung ab
KEINE_ANTWORT_S = 120
# Sicherheitsgrenze: eine Entlade- oder Ladephase dauert hoechstens so lange
MAX_PHASE_H = 12

# ----------------------------- Ausgabe -----------------------------------
# Ergebnisordner "ergebnis-<Datum>-<Uhrzeit>" neben diesem Script
AUSGABE_ORDNER = "."
