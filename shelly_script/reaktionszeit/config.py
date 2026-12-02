# ============================================================================
#  Reaktionszeit-Messung - Konfiguration (VORLAGE)
# ============================================================================
#  Diese Datei ist die Vorlage im Repo und enthaelt nur Platzhalter.
#  Eigene Werte NICHT hier eintragen, sondern:
#    1. diese Datei als config_local.py in denselben Ordner kopieren
#    2. dort die eigenen Adressen eintragen
#  Gibt es config_local.py, liest das Programm nur diese. config_local.py
#  steht in .gitignore und landet so nie im Repo.
# ============================================================================

# ----------------------------- Geraete -----------------------------------
# Solarflow (zenSDK): nur Adresse, ohne /properties/...
SOLARFLOW = "http://<IP-Adresse>"
# Shelly direkt am Ausgang des Solarflows
SHELLY = "http://<IP-Adresse>"
SHELLY_ID = 0                 # Kanal, beim Pro 1PM und PM Mini immer 0
# Woher die Leistung kommt: "Switch" (Pro 1PM, Plus 1PM u. a. mit Schaltausgang),
# "PM1" (PM Mini Gen3, nur Messung) oder "auto" (erst Switch, dann PM1)
SHELLY_KOMPONENTE = "auto"

# ----------------------------- Messplan ----------------------------------
# Leistung in W: positiv = Entladen (ins Haus), negativ = Laden aus dem Netz,
# 0 = Standby. Jeder Fall: erst "von" einstellen und abwarten, bis die Leistung
# ruhig ist (mindestens "vorlauf" s), dann der Sprung auf "nach" und "fenster" s
# aufzeichnen. Der erste Fall sollte mit Entladen beginnen (Richtung des Shellys
# wird daran erkannt).
FAELLE = [
    {"name": "Entladen hoch",      "von": 100, "nach": 600,  "vorlauf": 10, "fenster": 20},
    {"name": "Entladen runter",    "von": 600, "nach": 100,  "vorlauf": 10, "fenster": 20},
    {"name": "Anlauf aus Standby", "von": 0,   "nach": 600,  "vorlauf": 30, "fenster": 30},
    {"name": "Richtungswechsel1",   "von": 600, "nach": -600, "vorlauf": 10, "fenster": 30},
    {"name": "Richtungswechsel2",   "von": -600, "nach": 600, "vorlauf": 10, "fenster": 30},
]
WIEDERHOLUNGEN = 5            # je Fall; die Faelle wechseln sich ab (1,2,3,4,1,2,...)
PAUSE_S = 5                   # Pause nach jedem Schritt

# ----------------------------- Messung -----------------------------------
SHELLY_TAKT_S = 0.25          # so oft wird der Shelly gelesen (nicht der Solarflow)
RUHE_TIMEOUT_S = 90           # so lange hoechstens auf eine ruhige Leistung warten
NULL_W = 15                   # darunter gilt die Leistung als 0 W

# ----------------------------- Ausgabe -----------------------------------
# Ergebnisordner "ergebnis-<Datum>-<Uhrzeit>" neben diesem Script
AUSGABE_ORDNER = "."
