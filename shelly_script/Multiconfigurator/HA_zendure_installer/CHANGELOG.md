# Changelog – Zendure Multi-Configurator (Home-Assistant-App)

Ausführliche Historie inklusive EXE:
https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md

## 3.6.1.0

- Multi-Configurator 3.6.1: Shelly-Scripte kommen immer aus dem letzten Release, nicht mehr vom Entwicklungsstand (siehe Changelog Multi-Configurator 3.6.1)

## 3.6.0.0

- Multi-Configurator 3.6.0: neue Wahl „Geräte entfernt oder umsortiert?“ im Startdialog. Die App stoppt beide Scripte, löscht die gespeicherten Einstellungen (`zdmc_*`) und startet beide wieder (siehe Changelog Multi-Configurator 3.6.0)

## 3.5.2.0

- Multi-Configurator 3.5.2: neues Synology-Paket, der Helfer kann zusätzlich eigene Gerätenamen zulassen. Für die App ändert sich nichts (siehe Changelog Multi-Configurator 3.5.2)

## 3.5.1.0

- Multi-Configurator 3.5.1: keine Prüfung und keine Hinweise zu pandas mehr, die Statistik-Auswertung braucht es ab 2.0.0 nicht mehr

## 3.5.0.0

- Multi-Configurator 3.5.0: Knopf „Speicher suchen und Werte holen“ im Schritt „Geräte“. Die App sucht die Speicher im Heimnetz und liest ihre Werte (siehe Changelog Multi-Configurator 3.5.0)

## 3.4.7.0

- Multi-Configurator 3.4.7: Speicher-Adresse auch mit Port und Name für die Bridge eines anderen Anbieters (z. B. `192.168.178.20:8090/hyper`)

## 3.4.6.0

- Multi-Configurator 3.4.6: neue Vorlage „Shelly Pro 3EM (einphasig)“ für die Netzquelle

## 3.4.5.0

- Multi-Configurator 3.4.5: Ein zweiter Helfer auf demselben Port bricht mit klarer Meldung ab. In der App ohne Wirkung, sonst unverändert

## 3.4.4.0

- Multi-Configurator 3.4.4: Die Installation merkt sich den zuletzt installierten Ordner. In der App ausgeschaltet, sonst unverändert

## 3.4.3.0

- Multi-Configurator 3.4.3: Die Installation legt zusätzlich die Start-Datei `start_auto_update` an. In der App ausgeschaltet, sonst unverändert

## 3.4.2.0

- Multi-Configurator 3.4.2: Die Installation entpackt die beiden Shelly-Scripte immer mit und prüft pandas für die Statistik-Auswertung. In der App ausgeschaltet, sonst unverändert

## 3.4.1.0

- Multi-Configurator 3.4.1: Statistik-Auswertung als weiterer Teil der Installation. In der App ausgeschaltet, sonst unverändert

## 3.4.0.0

- Multi-Configurator 3.4.0: neue Installation der Suite auf dem eigenen Rechner. In der App ausgeschaltet. „Speicher prüfen“ steht direkt unter „Deine Shellys“, der Ko-fi-Hinweis ganz unten

## 3.3.2.0

- Multi-Configurator 3.3.2: „Updaten“ wird nicht mehr ausgegraut, wenn der Helfer einmal langsam antwortet. Die Seite erkennt den Helfer nach einem Aussetzer von selbst wieder

## 3.3.0.1

- Basis der App auf Alpine 3.22 angehoben (bisher 3.19, ohne Updates seit 11/2025). Python 3.12 statt 3.11. Configurator und Helfer unverändert

## 3.3.0.0

- Multi-Configurator 3.3.0: Ein/Aus-Schalter je Shelly auf der Startseite (mit Sicherheitsabfrage, wirkt dauerhaft über den Autostart)

## 3.2.0.0

- Multi-Configurator 3.2.0: Ergebnisseite neu gegliedert (Übersicht, Vor dem Hochladen, Hochladen mit „Beide hochladen“, Dashboard-Proxy, Sichern, Anleitung) und Kontraste nach WCAG in hell und dunkel

## 3.1.1.0

- Multi-Configurator 3.1.1: neue Konfigurationen mit den Standardwerten von Controller 5.4.0

## 3.1.0.0

- Multi-Configurator 3.1.0: alten Stand vor dem Hochladen als Datei sichern (Häkchen, standardmäßig an), Log aufzeichnen bis 15 Minuten, CONFIG-Block im Ergebnis eingeklappt, „Speicher prüfen“ nur noch auf der Startseite

## 3.0.0.0

- Multi-Configurator 3.0.0: Abschluss der 2.x-Reihe; fasst alle Änderungen seit 2.0 zusammen und finalisiert die Entwicklung auf diesem Stand
- Neu in 3.0.0: Hinweis zum Dashboard-Proxy passt zur eigenen Versionsnummer von Dashboard/Proxy

## 2.9.4.0

- Multi-Configurator 2.9.4: Regel-Intervall im Ergebnis immer sichtbar und änderbar, mit Empfehlung; Kaffee-Link im Startdialog

## 2.9.3.0

- Multi-Configurator 2.9.3: Eine neue Version wird gleich beim Öffnen oben auf der Seite angezeigt, mit dem Weg zum Update in Home Assistant statt eines Download-Links für die EXE
- Neue Auswahl „Downloads“ im Startdialog (Dashboard-Proxy und Helfer, Apps für Home Assistant). Nach einem Update des Scripts „zenDash-API + Watchdog“ weist der Configurator darauf hin, auch den Dashboard-Proxy zu aktualisieren

## 2.9.2.1

- Helfer: Upload robuster. Schlägt ein Block fehl, beginnt die ganze Übertragung neu, statt nur den Block zu wiederholen; ein wiederholter Block konnte sonst doppelt im Script landen. Auch ein Verbindungsabbruch wird jetzt wiederholt und als „Upload unvollständig“ gemeldet, falls er dreimal auftritt
- Configurator: Fortschrittsanzeige beim Direkt-Upload. Balken und Text zeigen die Phase (prüfen, stoppen/entfernen/anlegen, „Übertrage Block 23 von 46 …“, starten), auch einen Neustart der Übertragung nach einem Verbindungsabbruch

## 2.9.2.0

- Multi-Configurator 2.9.2: Regel-Intervall nach Geräteanzahl (3000 ms + 500 ms je Gerät) als Standard bei neuer Einrichtung; beim Update Hinweis mit Auswahl, wenn der bisherige Wert abweicht

## 2.9.1.0

- Multi-Configurator 2.9.1: Aussehen wie das Dashboard (Farben, Schrift, Kopfzeile „ZENDURE // SHELLY MULTI DEVICE SUITE“) mit Tag-/Nachtsicht und Sprachwahl im Menü „Ansicht“

## 2.9.0.0

- Erste Version der App: Multi-Configurator 2.9.0 mit Upload-Helfer in Home Assistant
- Aufruf über „Web-UI öffnen“ (Ingress) bzw. optional in der Seitenleiste; Port 8787 standardmäßig aus
- Gemerkte Shelly-IPs liegen in `/data` und überstehen Updates der App
