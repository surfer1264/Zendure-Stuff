# Changelog – Zendure Dashboard Proxy (Home-Assistant-App)

Hier steht nur, was sich in der App ändert. Die Einzelheiten stehen im [Changelog Dashboard und Proxy](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md), das Shelly-Script hat einen [eigenen Changelog](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md).

## 9.5.1.0

- Behoben: Am iPhone lag das X im Fenster „Alle Werte“ unter der Statusleiste (siehe Changelog Dashboard und Proxy 9.5.1).

## 9.5.0.0

- Hintergrund im Energiefluss: mehr Wolken bei wenig PV, Wolkenschatten auf den Hügeln, das Solardach glänzt nach PV-Leistung. Am Handy hochkant ist das Haus im Bild.

## 9.4.1.0

- „Technische Details“ auf der Gerätekarte gekürzt: Rohwerte, die schon in „Alle Werte“ stehen, sind entfallen. Neu sind Anzahl der Akkupacks und kleinste Zellspannung, Abweichungen zwischen Soll und Gerät sind gelb (siehe Changelog Dashboard und Proxy 9.4.1).

## 9.4.0.0

- Neue Seite „Speicherkonsole“ im Menü „Ansicht“: Laufzeit, Firmware je Baugruppe, Energiezähler und Akkupacks der Speicher, nur lesend und nur auf Knopfdruck. Die Diagnose enthält den Fehlerzustand je Speicher (siehe Changelog Dashboard und Proxy 9.4.0).

## 9.3.0.0

- Berichtsstatistik: Nach 60 Tagen wird nur noch das Log gelöscht, die Tageswerte bleiben dauerhaft im Bericht und in den CSV-Dateien. Die Regelgüte richtet sich nach der Summe `maxOutput` der konfigurierten Geräte statt nach festen 1580 W. Der typische Tagesverlauf im Bericht folgt dem gewählten Zeitraum, über einen Jahreswechsel steht das Jahr beim Datum (siehe Changelog Dashboard und Proxy 9.3.0).

## 9.2.2.0

- Zeitplan: ein voller Akku wird im Sperrfenster erst freigegeben, wenn alle Geräte voll sind (Diskussion #214, siehe Changelog Dashboard und Proxy 9.2.2).

## 9.2.1.0

- Strompreis: keine Mini-Ladung mehr, wenn bis „Laden bis“ weniger als 0,5 % fehlen (siehe Changelog Dashboard und Proxy 9.2.1).

## 9.2.0.0

- Neue Seite „Shellys einrichten“ (`/setup`): Dashboard-Shelly, Einspeisung mit bis zu vier Shellys, Suche nach Shellys im Netz des Dashboard-Shellys auf Knopfdruck; im Menü „Ansicht“ neuer Eintrag „Shellys einrichten“ (siehe Changelog Dashboard und Proxy 9.2.0). Die App liegt in einem Docker-Netz: Ist noch kein Dashboard-Shelly eingetragen, das Heimnetz im Feld „Netz“ eintragen.

## 9.1.2.0

- Strompreis: Die Lademenge für morgen ist als vorläufig gekennzeichnet; nachts rechnet der Proxy mit dem echten Ladestand (siehe Changelog Dashboard und Proxy 9.1.2)

## 9.1.1.0

- Strompreis: Mit „Akku aufheben“ und festem „Entladen ab“ bewertet die Ladeberechnung nur noch Viertelstunden ab der Grenze, keine Teilladung mehr ohne Grund (Discussion #210, siehe Changelog Dashboard und Proxy 9.1.1)
- Diagnose: Proxy-Protokoll ohne die laufenden Abrufe des Dashboards, mit allen Einstellungen der Preissteuerung; Meldungen des Proxys bleiben im Protokoll (siehe Changelog Dashboard und Proxy 9.1.1)

## 9.1.0.0

- Dashboard: neues Fenster „Alle Werte“ je Speicher mit allen Akkupacks, Abfrage nur bei offenem Fenster; Einstellungen und Technische Details in allen Karten oben bündig, gleiche Zeilen nebeneinander (siehe Changelog Dashboard und Proxy 9.1.0)

## 9.0.4.0

- Dashboard, Strompreis und Zeitplan: Knopffarben wie in der Berichtsstatistik, Kontrast nach WCAG AA im hellen und dunklen Modus (siehe Changelog Dashboard und Proxy 9.0.4)
- Strompreis: geänderte Einstellungen stehen beim Speichern mit altem und neuem Wert im Entscheidungslog

## 9.0.3.0

- Berichtsstatistik: Knöpfe einheitlich (gefüllt = Aktion, Leiste = Auswahl), Kontrast nach WCAG AA im hellen und dunklen Modus (siehe Changelog Dashboard und Proxy 9.0.3)

## 9.0.2.0

- Berichtsstatistik: „Log herunterladen“ für einen oder mehrere Tage, voreingestellt gestern und heute (siehe Changelog Dashboard und Proxy 9.0.2)

## 9.0.1.0

- Strompreis: der Akku wird für später nur aufgehoben, wenn es mindestens 1 ct bringt (siehe Changelog Dashboard und Proxy 9.0.1)

## 9.0.0.0

- „Bericht öffnen“ auf der Seite Berichtsstatistik funktioniert jetzt auch in der App auf dem Handy (vorher 401, weil ein neuer Tab ohne Anmeldung aufging)
- Link „Bericht“ neben „Diagnose“, neuer Knopf „Herunterladen“ für den Bericht
- Strompreis: ein begonnenes Ladefenster läuft bis zu seinem Ende, statt mehrmals zu stoppen und neu zu starten
- Einzelheiten: Changelog Dashboard und Proxy 9.0.0

## 8.11.1.0

- Strompreis: an der Reserve steht „Nulleinspeisung“ statt „entladen“, das Feld Kapazität heißt „Kapazität aller Akkus (gesamt, 0–100 %)“; HEMS-Status in der Diagnose und immer unter Details (siehe Changelog Dashboard und Proxy 8.11.1)

## 8.11.0.0

- Hinweis im Dashboard, wenn ein Speicher in HEMS eingebunden ist (siehe Changelog Dashboard und Proxy 8.11.0)

## 8.10.2.0

- Seite der Berichtsstatistik in der Gestaltung von Strompreis und Zeitplan, Taste S (siehe Changelog Dashboard und Proxy 8.10.2)

## 8.10.1.0

- Strompreis: nachts kein angenommenes „halb voll“, mit „Schalten“ kein Zeitplan im Text, an der Reserve nicht extra sperren (siehe Changelog Dashboard und Proxy 8.10.1)

## 8.10.0.0

- Neue **Berichtsstatistik** (Menü „Ansicht“): Die App schreibt das Log des Controllers mit und erstellt jede Nacht um 00:20 den Bericht selbst, ohne Log-Grabber und ohne Rechner. Ablage in `/data/statistik`, Logs 60 Tage. Ein Bericht in `/share/zendure/bericht.html` wird weiter gezeigt, solange die Statistik aus ist (siehe Changelog Dashboard und Proxy 8.10.0)
- Neue Tastenkürzel im Dashboard: P Strompreis, B Bericht, H Hilfe

## 8.9.0.0

- Das Protokoll des Proxys übersteht jetzt Neustart und App-Update (`/data/zendure_proxy.log`, letzte 14 Tage, rund 100 KB). Herunterladen auf der Seite „Diagnose“ (siehe Changelog Dashboard und Proxy 8.9.0)

## 8.8.0.0

- **Hinweis: Die Preissteuerung ist im Testmodus (experimentell)**, bitte die Speicher anfangs beobachten
- Strompreis: „Schalten“ setzt die Entscheidungen jetzt um (laden, entladen, warten), ab Werk aus. Ein Eingriff von Hand pausiert den Preis für alle Geräte bis zum nächsten Wechsel des Preisplans oder bis zum Knopf „Preisplan fortsetzen“. Ein früher gesetztes „Schalten“ wird beim Update ausgeschaltet (siehe Changelog Dashboard und Proxy 8.8.0)

## 8.7.5.0

- Strompreis: Entscheidungslog des Probelaufs (14 Tage) als Datei herunterladen, bisher lag es nur in `/data` (siehe Changelog Dashboard und Proxy 8.7.5)

## 8.7.4.0

- Strompreis: Endpreis ist vorausgewählt, die letzte Auswahl „Börse | Endpreis“ wird je Browser gemerkt (siehe Changelog Dashboard und Proxy 8.7.4)

## 8.7.3.0

- Strompreis: Probelauf zeigt und protokolliert, was der Proxy nach Preis jetzt tun würde, mit echtem Ladestand, über Mitternacht (Laden darf in den nächsten Tag laufen, billiger Abend wird mitgenutzt) und mit Teilladung; vor dem Laden nur entladen, wenn es sich lohnt; Preis oder Zeitplan (Fenster ruhen, Kalibrierung und Kälte-Weckruf gehen vor); fehlen Daten, wartet der Akku; Wirkungsgrad leer = 81 %; neuer Schalter „Schalten“, noch ohne Funktion. Es wird weiterhin nichts geschaltet (siehe Changelog Dashboard und Proxy 8.7.3)

## 8.5.0.0

- Strompreis: feste Preisgrenzen fürs Laden und Entladen, leere Felder = Rechnung; „Laden lohnt“ nennt den höchsten sinnvollen Ladepreis; die Rechnung läuft jetzt im Proxy (siehe Changelog Dashboard und Proxy 8.5.0)

## 8.4.0.0

- Strompreis: Knopf „Entscheidung erklären“ mit Text zum Kopieren (siehe Changelog Dashboard und Proxy 8.4.0)

## 8.3.1.0

- Strompreis: Fällt Energy-Charts aus, kommen die Preise für DE-LU und AT von SMARD. Dafür braucht die App Internetzugang zu www.smard.de (siehe Changelog Dashboard und Proxy 8.3.1)

## 8.3.0.0

- Tag-/Nachtsicht mit drei Stufen: Automatik, Hell, Dunkel; Zeitplan, Strompreis und Diagnose wechseln bei Automatik mit (siehe Changelog Dashboard und Proxy 8.3.0)
- Strompreis: Preislinien im Diagramm, Hilfe zur Laderechnung, Ladeleistung und Reserve aus den Geräten, neuer Aufbau (siehe Changelog Dashboard und Proxy 8.3.0)

## 8.2.0.0

- Neue Seite Strompreis (`/preise`, Datei `preise.py`): Börsenpreis heute und morgen, Endpreis mit Aufschlag, Entscheidungen als Vorschau – nur INFO, schaltet nichts. Ab Werk aus, braucht eingeschaltet Internetzugang zu api.energy-charts.info (siehe Changelog Dashboard und Proxy 8.2.0)
- Zeitplan-Seite: Die Zeitleiste bleibt nur noch stehen, solange der Block „Fenster“ offen ist. Überschriften von Zeitplan, Strompreis und Diagnose in der gewählten Sprache

## 8.1.0.0

- Zeitplan-Seite neu geordnet: eine Zeitleiste für alle Geräte, die beim Blättern stehen bleibt, mit Wochentagen zum Durchsehen; Bereiche und Hilfetexte eingeklappt; Monatsbalken für die Reserve (siehe Changelog Dashboard und Proxy 8.1.0)
- Kälte-Weckruf: in der Praxis bewährt, nicht mehr als experimentell gekennzeichnet

## 8.0.3.0

- Dashboard: Leistung je Gerät aus Solar, Akku und Offgrid berechnet statt aus der gemeldeten Hausabgabe; `outputHomePower` steht unter „Technische Details“ (siehe Changelog Dashboard und Proxy 8.0.3)

## 8.0.2.0

- Diagnose: Leistung je Gerät wie in der Kachel des Dashboards, dazu Hausabgabe, Netzbezug, Solar und Akku (siehe Changelog Dashboard und Proxy 8.0.2)

## 8.0.1.0

- Zeitplan: Versatz bei Sonnenzeit als Auswahl, Felder im Fenster-Editor bündig, Uhrzeitfeld ragt nicht mehr über den Rand (siehe Changelog Dashboard und Proxy 8.0.1)

## 8.0.0.0

- Zeitplan: ein Fenster wahlweise zu Sonnenaufgang oder Sonnenuntergang mit Versatz bis ±60 min, auch am selben Tag (z. B. Sonnenuntergang bis 22:00); Tage ohne Fenster und Ausfalltage im Jahr werden angezeigt (siehe Changelog Dashboard und Proxy 8.0.0)

## 7.8.0.0

- Zeitplan: täglich SoC zum Sonnenuntergang + 10 min je Gerät aufzeichnen (30 Tage), im Diagnosepaket (siehe Changelog Dashboard und Proxy 7.8.0)

## 7.7.1.0

- Diagnose: Hinweis bei fehlendem Standort im Shelly, Diagnosepaket mit Standort vorhanden/fehlt und Sonnenzeiten (siehe Changelog Dashboard und Proxy 7.7.1)

## 7.7.0.0

- Zeitplan: Auto-Kalibrierung wahlweise ab Sonnenuntergang, ohne Standort zur eingestellten Uhrzeit (siehe Changelog Dashboard und Proxy 7.7.0)

## 7.6.0.0

- Dashboard: in „Technische Details“ je Akkupack Temperatur und schwächste Zelle (siehe Changelog Dashboard und Proxy 7.6.0, braucht zendash 4.9.0)

## 7.5.1.0

- Zeitplan: Kälte-Weckruf zeigt bei der Kältewarnung die Temperatur des kühlsten Akkupacks, der Beginn heißt jetzt „Kickstart“ (siehe Changelog Dashboard und Proxy 7.5.1)

## 7.5.0.0

- Zeitplan: Beim Kälte-Weckruf ist der früheste Start nach Sonnenaufgang einstellbar, Vorgabe 60 min wie bisher (siehe Changelog Dashboard und Proxy 7.5.0)

## 7.4.0.0

- Zeitplan: Kälte-Weckruf – weckt Heizung und Solar, wenn ein Gerät im Kälteschutz keinen Solarstrom annimmt; Standard aus, neue Datei `zendure_coldkick_state.json` in `/data`. Schneeflocke und Diagnose-Befund bleiben stehen, solange der Kälteschutz anliegt (siehe Changelog Dashboard und Proxy 7.4.0, braucht zendash 4.8.0)

## 7.3.0.0

- Schneeflocke im Dashboard und Befund in der Diagnose, wenn ein Akku bei 0 °C oder darunter ist und das Gerät einen Fehler meldet (siehe Changelog Dashboard und Proxy 7.3.0)

## 7.2.0.1

- Basis der App auf Alpine 3.22 angehoben (bisher 3.19, ohne Updates seit 11/2025). Python 3.12 statt 3.11. Proxy unverändert

## 7.2.0.0

- Diagnosepaket zeigt Speicher, Fehler und Laufzeit von zendash- und Controller-Script (siehe Changelog Dashboard und Proxy 7.2.0)

## 7.1.0.0

- Diagnose zeigt die Version des Controllers (braucht zendash 4.7.1) und meldet Kälte sowie Zellen unter der Freigabeschwelle (siehe Changelog Dashboard und Proxy 7.1.0)

## 7.0.0.0

- Neue Seite „Diagnose“: Selbstcheck, anonymisiertes Diagnosepaket für den Support und Link zu den GitHub-Diskussionen (siehe Changelog Dashboard und Proxy 7.0.0)

## 6.8.0.0

- Dashboard zeigt den Grund für „Entladen gesperrt“ und warnt bei einer Zelle unter der Warnschwelle; Zeitplan: Spannungssperre statt „von Hand“ (siehe Changelog Dashboard und Proxy 6.8.0, braucht zendash 4.7.0)

## 6.7.0.0

- Zeitplan: Auto-Kalibrierung – lädt ein Gerät nach 5 bis 29 Tagen ohne Vollladung ab einer Startzeit auf 100 %, mit Vorrang vor allen Plänen; neue Datei `zendure_calib_state.json` in `/data` (siehe Changelog Dashboard und Proxy 6.7.0)

## 6.6.1.0

- Zeitplan: Ladefenster endet auch nach einer kurzen Netzstörung am Ziel-SoC bzw. Fensterende; neue Protokollzeilen dazu (siehe Changelog Dashboard und Proxy 6.6.1). Empfohlen mit zendash 4.6.2

## 6.6.0.0

- Zeitplan: wählbar, was außerhalb der Fenster gilt (gesperrt oder Nulleinspeisung), neue Betriebsart „Gesperrt“; Formular „Laden“ mit Leistung und „bis %“ nebeneinander (siehe Changelog Dashboard und Proxy 6.6.0)

## 6.5.1.0

- Zeitplan: Fenster bis 00:00 werden als „bis 24:00“ angezeigt, ohne „über Mitternacht“ (siehe Changelog Dashboard und Proxy 6.5.1)

## 6.5.0.0

- Zeitplan: Ladefenster mit wählbarer Ladeleistung je Gerät (50 W bis Max, leer = Max), im laufenden Fenster änderbar (siehe Changelog Dashboard und Proxy 6.5.0)

## 6.4.1.0

- Zeitplan: „minSoc-Reserve“ statt „Monats-Reserve“, täglicher Abgleich zum Sonnenuntergang – der erste Stand von 6.4.0.0 enthielt beides noch nicht (siehe Changelog Dashboard und Proxy 6.4.1)

## 6.4.0.0

- Zeitplan: minSoc-Reserve – Reserve (`minSoc`) je Kalendermonat für alle Geräte, geschrieben zum Monatswechsel und bei Abweichung täglich zum Sonnenuntergang, ein Gerät pro Minute; neue Datei `zendure_minsoc_state.json` in `/data` (siehe Changelog Dashboard und Proxy 6.4.0)

## 6.3.0.0

- Protokoll: Bedienung im Dashboard (manuelles Laden, Sollwert, Reserve, Schalter, Fix-Entladung, Offgrid, Einstellungen) als `[dashboard]`-Zeilen (siehe Changelog Dashboard und Proxy 6.3.0)

## 6.2.2.0

- Zeitplan: zwischen direkt aufeinanderfolgenden Lade- und Entladefenstern eine gesperrte Minute; manuelles Laden direkt nach einem Ladefenster wird nicht mehr abgebrochen; Startprotokoll mit den Versionen von `zeitplan.py` und `ts_bridge.py` (siehe Changelog Dashboard und Proxy 6.2.2)

## 6.2.1.0

- Zeitplan: Ladefenster starten und beenden je Gerät einzeln wie das Dashboard; Laden läuft nach verlorener Antwort nicht mehr bis voll; abgebrochener Start wird zurückgesetzt (siehe Changelog Dashboard und Proxy 6.2.1)

## 6.2.0.0

- Zeitplan: Ladefenster – zu festen Zeiten mit voller Leistung aus dem Netz laden, optional bis zu einem Ziel-SoC (siehe Changelog Dashboard und Proxy 6.2.0)

## 6.1.0.0

- ThingsBoard: Sollwert des Controllers optional als Attribut `setpoint` beim Gerät „Netz“, nur bei Änderung, Standard aus (siehe Changelog Dashboard und Proxy 6.1.0)

## 6.0.2.0

- Dashboard: Schalter, Regler und Reiter im hellen Modus kontrastreicher, Hilfe-Tipp für Screenreader korrigiert (WCAG) (siehe Changelog Dashboard und Proxy 6.0.2)

## 6.0.1.0

- Dashboard: Energiefluss im hellen Modus nachts mit dunklen Kacheln und hellen Linien (siehe Changelog Dashboard und Proxy 6.0.1)

## 6.0.0.0

- Dashboard: Vollbild nur für den Energiefluss auf Handy und Tablet im Querformat (siehe Changelog Dashboard und Proxy 6.0.0)

## 5.8.2.0

- Dashboard: Knöpfe auf dem Handy in einer Zeile (Status in der Uhr, ⚙ ohne Text, Details als runder Knopf, Hintergrund als ein Knopf), Ansichtsgröße A4 entfällt (siehe Changelog Dashboard und Proxy 5.8.2)

## 5.8.1.0

- Dashboard: Taste „Details“ im Umschalter Geräte | Energiefluss | Details statt im Menü „Ansicht“ (siehe Changelog Dashboard und Proxy 5.8.1)

## 5.8.0.0

- Dashboard: Tastenkürzel Z (Zeitplan), T (Technische Details), O (Übersicht), ? (Hilfe) (siehe Changelog Dashboard und Proxy 5.8.0)

## 5.7.2.0

- Energiefluss: ohne Offgrid-Steckdose verschwindet auch die Offgrid-Linie (Korrektur zu 5.7.1)

## 5.7.1.0

- Energiefluss: Offgrid nur bei Geräten mit Offgrid-Steckdose (siehe Changelog Dashboard und Proxy 5.7.1)

## 5.7.0.0

- Einspeisung im Haushalt: bis zu zwei Shellys im Energiefluss, Hausverbrauch rechnet sie mit (siehe Changelog Dashboard und Proxy 5.7.0). Die Einstellung liegt im Datenordner der App. Beim Speichern prüft der Proxy jede Adresse mit einer Testabfrage.

## 5.6.0.0

- Zeitplan: Betriebsart je Entladefenster – Nulleinspeisung oder Entladen mit fester Leistung (siehe Changelog Dashboard und Proxy 5.6.0)
- Zeitplan übernimmt das Gerät nach dem manuellen Laden gleich wieder

## 5.5.1.0

- Zeitplan sperrt nach vollem Akku wieder, sobald der Akku selbst entlädt
- Energiefluss: PV-Durchleitung eines vollen Geräts wird nicht mehr als „Akku lädt“ angezeigt

## 5.5.0.1

- Korrektur: Der Proxy übernimmt jetzt die Zeitzone von Home Assistant. Bisher lief er in UTC, der Zeitplan schaltete dadurch eine Stunde zu spät (im Sommer zwei). `run.sh` startet dafür über `with-contenv`.

## 5.5.0.0

- Neu: Zeitplan für das Entladen (Seite `/zeitplan`, Eintrag „Zeitplan“ im Menü „Ansicht“), richtet sich nach der Zeitzone von Home Assistant
- Das klassische Dashboard ist entfernt, `/klassisch` führt auf die Startseite
- Neue Datei `zeitplan.py` in der App, dazu das Paket `tzdata`

## 5.4.4.0

- Verbindungsstatus im neuen Design nur noch als grüner Punkt mit Tooltip
- ThingsBoard: neue wählbare Werte `temp`, `packTempLow` und `heatState` (standardmäßig aus)

## 5.4.3.0

- Kleine optische Änderungen im Kopf des Dashboards

## 5.4.2.0

- Home-Bildschirm-Symbol „ZS“ auf iOS, auch beim Öffnen über die Seitenleiste

## 5.4.1.0

- Zeichen „ZS“ als Symbol im Browser-Tab und auf dem Home-Bildschirm

## 5.4.0.1

- Neues Zeichen „ZS“ im Kopf des Dashboards (beide Designs)

## 5.4.0.0

- Aufgeräumte Fußzeile im neuen Design: Einrichtung hinter „Mehr“, API-Links nur mit technischen Details

## 5.3.0.0

- Solarflow-Knoten im Energiefluss zeigt „gibt ab“, „nimmt auf“ oder „Bereitschaft“; auf Deutsch heißt „Standby“ überall „Bereitschaft“ (neues Design)

## 5.2.0.0

- Neue Zeile „Kühlstes Pack“ in den technischen Details (neues Design). Sie erscheint ab Shelly-Script 4.3.0

## 5.1.0.0

- Flamme hinter dem Gerätenamen, solange die Heizung an ist, und neue Zeile `heatState` in den technischen Details (neues Design). Beides erscheint ab Shelly-Script 4.2.0

## 5.0.0.0

- Dashboard und Proxy haben jetzt eine eigene Versionsnummer, unabhängig vom Shelly-Script (braucht Script ab 4.1.0). Die Fußzeile zeigt beide Nummern und weist auf neuere Versionen auf GitHub hin

## 4.1.0.0

- Offgrid-Reiter in der Gerätekarte funktioniert: Aus · Ein · Öko schreibt `zdmc_devN_gridOffMode`, die Karte zeigt den Modus am Gerät und meldet eine Abweichung. Dafür braucht es das Shelly-Script 4.1.0 und das Regel-Script ab 5.3.8

## 4.0.1.0

- Versionsnummer passend zum Shelly-Script 4.0.1; die App selbst ist unverändert

## 4.0.0.5

- Geräte-Einstellungen neu: Reiter Regelung · Offgrid · Laden, Reserve mit −/+ und „Übernehmen“ (ohne eigenes Reserve-Schloss), Ladestufen statt Schieberegler, kein Einklappen mehr; Offgrid (Aus · Ein · Öko) noch ohne Funktion

## 4.0.0.4

- Hintergrund: Kommt deutlich weniger PV als an den besten Tagen der letzten zwei Wochen zur selben Uhrzeit, wird die Sonne etwas blasser und der Wolkenschleier etwas dichter

## 4.0.0.3

- Energiefluss: Kacheln mit leichtem 3D-Effekt (Lichtkante oben, sanfter Verlauf, weicher Schatten), damit sie sich abheben

## 4.0.0.2

- Hintergrund mit Jahreszeiten, echter Mondphase und Monatselementen (Schnee, Blüte, Getreidefeld, Herbstlaub)

## 4.0.0.1

- Energiefluss: zuschaltbarer Hintergrund nach Tageszeit (Aus · Bild · Bewegung), Schalter oben rechts in der Karte
- Kontraste nach WCAG 2.2 angehoben (alle Texte mindestens 4,5:1), kräftigere Rahmen der Kacheln im Energiefluss

## 4.0.0.0

- Das neue Design ist jetzt die Startseite der App („Web-UI öffnen“), das klassische Dashboard liegt unter `klassisch` (Menü „Ansicht“ → „Design“). Alte Lesezeichen auf `neu` leiten auf die Startseite weiter
- Gesamtpaket Version 4.0.0 (Dashboard, Proxy und Shelly-Script `zendash_watch`); Details im ausführlichen CHANGELOG

## 3.5.12.6

- Neues Design: Sonnenaufgang und -untergang neben der Uhr (Standort des Dashboard-Shellys, über den Proxy)
- Energiefluss, Gesamtansicht: „Solarflows“ statt aller Gerätenamen
- Neues Design: Gerätekarten schlanker (kein reservierter Platz für Hinweise mehr)
- Einstellungen (`config_api`) dürfen 10 s statt 5 s brauchen; nur dort gab es Zeitüberschreitungen

## 3.5.12.5

- Verbindungsprobleme: Hinweis erst nach zwei gescheiterten Abfragen in Folge, mit Grund; Gerätekarten dann blass bzw. „veraltet“; keine überlappenden Abfragen mehr
- Proxy zählt Abfragefehler je Tag (Zeitüberschreitung, nicht erreichbar, Fehler vom Shelly): Anzeige im Fuß des Dashboards, Adresse `proxy_fehler`, jeder Fehler steht im Protokoll der App
- Neues Design: Offgrid mit Richtung – positiv = Abgabe ans Haus („Ausgang“), negativ = Einspeisung ins Gerät („Eingang“, wie PV). Der Energiefluss zeigt nur Beträge, die Animation läuft in Flussrichtung; vorher stand bei Einspeisung „nicht belegt“ und die Linie stand still

## 3.5.12.4

- Neues, alternatives Dashboard-Design unter der Adresse `neu` (in Home Assistant: „Web-UI öffnen“, dann im Menü „Ansicht“ → „Design“). Das klassische Dashboard bleibt unverändert die Startseite; beide Seiten verlinken sich gegenseitig im Menü „Ansicht“
- Gerätekarten im neuen Design: Status in Worten, Ladebalken mit schraffierter Reserve und Ladegrenze, PV · Akku · Offgrid, Hinweise nur bei Abweichung, Einstellungen nur bei freigegebener Bedienung, Technische Details als eigener Block
- Ansicht „Energiefluss“ als Alternative zu den Gerätekarten: PV, Akku, Haus, Netz und Offgrid mit animierten Flusslinien, für alle Geräte zusammen oder einzeln. Ansicht und Geräteauswahl merkt sich der Browser
- Link „Auswertung: Log-Bericht“ fehlte in der App, obwohl `/share/zendure/bericht.html` vorhanden war: Die Abfrage per HEAD kam durch Ingress nicht an. Jetzt fragt das Dashboard per GET unter `bericht_vorhanden` nach
- Neues Design: Hinweis „Laden aus dem Netz gesperrt“, wenn das Netzladen eines Geräts ausgeschaltet ist (fehlte bisher)

## 3.5.12.3

- Proxy: neue Seite `/bericht_zendure` zeigt den Bericht der Log-Auswertung (`bericht.html` aus `stat/auswertung/analyse.py`). In der App wird er unter `/share/zendure/bericht.html` gesucht; die App liest dafür den Ordner `share` (nur lesen)
- Dashboard: Link „Auswertung: Log-Bericht“ im Fuß der Seite, nur wenn ein Bericht vorhanden ist

## 3.5.12.2

- Dashboard: Schon beim Klick auf Start oder Ende des manuellen Ladens erscheint oben eine Leiste („… wird gestartet/beendet …“, „warte auf Bestätigung“), und die Bedienung ist gesperrt. Nach der Antwort zeigt die Leiste das Ergebnis und die Restzeit. 10 s lang ist die ganze Bedienung gesperrt, auch das Schloss. So ist klar, ob der Vorgang geklappt hat, und kein zweiter Klick trifft auf den Regler, während er die Änderung noch übernimmt. Danach lädt das Dashboard den echten Stand neu
- Dashboard: Bleibt die Bestätigung aus, erscheint nicht mehr sofort „konnte nicht beendet werden“. Stattdessen steht in der Leiste „keine Bestätigung erhalten – der Stand wird nach Ablauf geprüft“. Nach den 10 s vergleicht das Dashboard den echten Stand: Hat es geklappt, kommt die normale Erfolgsmeldung, sonst der Hinweis
- Proxy: `kvs_set_api` darf bis 25 s dauern (bisher 5 s wie alle Endpunkte). Das Shelly-Script schreibt beim Start und Ende des manuellen Ladens drei Keys nacheinander, mit Pausen und vorherigem Warten auf den eigenen Poll. Das dauerte oft länger als 5 s, der Proxy brach ab und das Dashboard meldete einen Fehler, obwohl alle Werte geschrieben waren

## 3.5.12.1

- Dashboard: Hilfetexte überarbeitet. Das Feld „Entlade-Hysterese“ heißt jetzt „Entlade-Sperre“, der Regler „Reserve (minSoc)“; Ladegrenze und Reserve tragen in den Hilfetexten den Konfigurationsschlüssel (`maxSoc`, `minSoc`)

## 3.5.12.0

- Dashboard: neues Eingabefeld „Entlade-Hysterese“ (`zdmc_dischargeResetMargin`) neben dem Sollwert, die 5 Kacheln der Übersicht stehen nebeneinander; braucht Shelly-Script 3.5.12 und Regel-Script 5.2.4. Eine Erhöhung der Reserve, mit der die Hysterese nicht mehr passt, wird mit einer Meldung abgelehnt
- Bisheriges Layout unter `/b` entfernt, die Adresse leitet auf das Dashboard weiter

## 3.5.11.2

- Dashboard: Die Links zu ThingSpeak und ThingsBoard öffnen die Einrichtungsseite im selben Fenster statt in einem neuen Tab. In der Home-Assistant-Companion-App (iPad/iPhone) kam sonst „401: Unauthorized“, weil der neue Tab die Anmeldung von Home Assistant nicht kennt

## 3.5.11.1

- Dashboard: Link „Dashboard-Shelly: IP / Script-ID ändern“ im Fuß der Seite. Damit ist die Einrichtungsseite auch über „Web-UI öffnen“ erreichbar, z. B. nach einem Wechsel des Shelly

## 3.5.11.0

- Weniger Last auf dem Shelly bei aktivem ThingSpeak-/ThingsBoard-Upload ohne offenes Dashboard: ein Poll-Durchlauf pro Minute statt drei bis vier
- Passt zum Shelly-Script zendash_watch 3.5.11 (mit älterem Script funktioniert alles wie bisher)

## 3.5.10.0

- Dashboard 3.5.10: Der Regler für die Reserve (minSoc) hält jetzt 5 Prozentpunkte Abstand zur Ladegrenze (vorher 1 Punkt)
- Passt zum Shelly-Script zendash_watch 3.5.10 und zum Regel-Script ab 5.2.1

## 3.5.9.6

- „Web-UI öffnen“ zeigt das Dashboard jetzt innerhalb von Home Assistant (Ingress) – funktioniert auch, wenn Home Assistant über `homeassistant.local` oder von unterwegs geöffnet ist
- Dashboard optional in der Seitenleiste („In Seitenleiste anzeigen“)
- Direkter Zugang über `http://<ha-ip>:8000/` bleibt unverändert

## 3.5.9.5

- Knopf „Web-UI öffnen“ auf der Seite der App und Link zum Projekt
- Beschreibung des Ports 8000 im Reiter Konfiguration (Deutsch und Englisch)
- Neu: Kurzbeschreibung im App Store und Bedienungsanleitung im Reiter Dokumentation

## 3.5.9.4

- ThingsBoard-Upload: neue Werte je Speicher `socLimit` (0 frei, 1 voll, 2 leer), `socSet` (obere Ladegrenze in %) und `minSoc` (untere Entladegrenze in %), standardmäßig aus
- Diese drei Werte werden nur bei Änderung gesendet, dazu einmal täglich und nach jedem Neustart oder Speichern der Einstellungen – spart Datenpunkte

## 3.5.9.3

- ThingsBoard-Seite zeigt die heute gesendeten Datenpunkte und Nachrichten (Zähler beginnt um Mitternacht und bei jedem Neustart neu)

## 3.5.9.2

- ThingsBoard-Upload: Werte je Speicher per Häkchen auswählbar (gilt für alle Speicher gemeinsam); ohne Auswahl bleiben die bisherigen sieben Werte
- Neue wählbare Werte `batteryPower` (+ = Akku entlädt, − = lädt) und `offGridPower`, standardmäßig aus
- Fehlerbehebung: Upload kurz aus- und wieder eingeschaltet → lief erst nach Neustart wieder

## 3.5.9.1

- Bisheriges Dashboard-Layout zusätzlich unter `/b`

## 3.5.9

- Neues Dashboard-Layout unter `/`
- Einrichtungs-, ThingSpeak- und ThingsBoard-Seite funktionieren auch hinter einem Pfad-Präfix (Ingress)
