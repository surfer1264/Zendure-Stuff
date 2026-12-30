<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](historie_EN.md) · [:fr: Français](historie_FR.md)

# Historie

[← zurück zur Startseite](../readme.md) · [Downloads](downloads.md)

Von einem Script für einen Speicher bis zur kompletten Suite, in der Reihenfolge der Entwicklung. Die Daten stammen aus der GitHub-Historie, Stand 30.12.2026.

## Auf einen Blick

| Schritt | Start | Was neu war |
|---|---|---|
| 1. Watchdog | 01.05.2026 | Speicher überwachen und Meldungen senden |
| 2. Controller, ein Speicher | 10.07.2026 | Nulleinspeisung auf dem Shelly, ohne Cloud |
| 3. Controller, mehrere Speicher (AC-Lader) | 19.07.2026 | mehrere Speicher wie ein großer Akku |
| 4. KVS | 23.07.2026 | Einstellungen im laufenden Betrieb ändern |
| 5. Dashboard | 25.07.2026 | alles sehen und bedienen im Browser |
| 6. Controller, mehrere Speicher mit PV | 03.08.2026 | Solarüberschuss und volle Speicher richtig behandeln |
| 7. Configurator und Helfer | 20.08.2026 | einrichten und hochladen ohne Programmieren |
| 8. Home-Assistant-App | 19.09.2026 | Dashboard und Configurator direkt in Home Assistant |
| 9. EXE und Mac-Programm | 20.09.2026 | starten ohne Python |
| 10. Die Suite | 23.09.2026 | erstes gemeinsames Release |
| 11. Betriebsstatistik | 07.10.2026 | Regelgüte messen und auswerten |
| 12. Berichte | 24.10.2026 | Auswertung als fertige Seite |
| 13. Zeitplan | 11.11.2026 | laden und entladen nach Uhrzeit |
| 14. Preisplan | 17.12.2026 | laden und entladen nach Strompreis |
| 15. Synology-App | 23.12.2026 | Dashboard und Configurator auf der DiskStation |
| 16. Alles in einem Release | 23.12.2026 | alle Komponenten gebündelt, samt Betriebsstatistik |

## 1. Watchdog

Der älteste Baustein der heutigen Suite.

- **01.05.2026:** Erste Fassung für einen Speicher. Sie meldet vollen Akku und zu niedrige Zellspannung, dazu den Stand bei Sonnenaufgang und Sonnenuntergang.
- **28.07.2026:** Multi-Watchdog für mehrere Speicher.
- **23.09.2026:** Watchdog und Dashboard-Schnittstelle werden ein gemeinsames Script (`zendash_watch`).
- **03.10.2026:** Spannungssperre: Fällt eine Zelle zu tief, sperrt der Watchdog das Entladen.
- **06.11.2026:** Meldung, wenn die Heizung eines Speichers einschaltet.

## 2. Controller: ein Speicher (Single Device)

- **10.07.2026:** Erste Nulleinspeisung als Shelly-Script (`zerooutput.js`), ganz lokal und ohne Cloud.
- **11.07.2026:** Dämpfung, damit die Leistung nicht springt.
- **15.07.2026:** Laden aus dem Netz wird möglich.
- **06.09.2026:** Das alte Einzel-Script wird gelöscht. Der Multi-Device-Controller regelt auch einen einzelnen Speicher.

## 3. Controller: mehrere Speicher, zuerst AC-Lader

- **19.07.2026:** `zerooutput_multi.js` behandelt alle Speicher wie einen großen Akku. Der vollere Speicher gibt mehr ab, der leerere lädt mehr.
- **22.07.2026:** Auch Stromzähler mit Tasmota-Lesekopf lassen sich nutzen.
- **26.07.2026:** Version 2.0 mit Schutz vor zu schnellem Wechsel zwischen Laden und Entladen.

In dieser Phase passte die Regelung vor allem zu Speichern, die über die Steckdose laden. Eigene Solarmodule am Speicher wurden noch nicht vollständig berücksichtigt.

## 4. KVS: Einstellungen im laufenden Betrieb

Der KVS ist der kleine Datenspeicher des Shellys. Über ihn sprechen Dashboard, Home Assistant und Zeitplan mit dem Controller.

- **23.07.2026:** Erste KVS-Fassung (1.2.0), der Sollwert lässt sich ohne neues Hochladen ändern.
- **24.07.2026:** Entladen und Laden je Speicher erlauben oder sperren.
- **29.07.2026:** Version 2.2.0: Der Controller bemerkt Änderungen im KVS sofort.
- **September 2026:** Ladeleistung und feste Entladeleistung kommen dazu.
- **02.11.2026:** Auch der Offgrid-Modus lässt sich über den KVS steuern.

## 5. Dashboard

- **25.07.2026:** Erstes Dashboard mit Proxy in Python.
- **05.09.2026:** Version 2 mit eigenem Script für die Schnittstelle.
- **31.10.2026:** Version 4.0: neues Design mit Energiefluss als Startseite.
- **18.11.2026:** Weitere Einspeisung, zum Beispiel ein Balkonkraftwerk, erscheint im Energiefluss.
- **05.12.2026:** Version 7.0 mit Diagnose-Seite für die Fehlersuche.
- **27.12.2026:** Fenster „Alle Werte“ mit allen Daten eines Speichers und seiner Akkupacks.
- **28.12.2026:** Alle Shellys auf einer Seite einrichten, mit Suche im Netz.

## 6. Controller: mehrere Speicher mit PV

Hat ein Speicher eigene Solarmodule, liefert er bei vollem Akku weiter Strom (Bypass). Das lässt sich nicht steuern und muss in die Rechnung eingehen.

- **03.08.2026:** Version 2.3.1: Ein Speicher lädt aus dem Netzüberschuss, während ein anderer mit PV weiter ins Haus liefert.
- **06.08.2026:** Version 2.3.2: mehrere Speicher mit eigener PV. Ein voller Speicher verhindert nicht mehr, dass die anderen laden.
- **09.08.2026:** Version 2.4.0: Der Controller steuert, ob bei vollem Akku eingespeist werden darf (`gridReverse`).
- **22.08.2026:** Version 4.0.0: Ein Minifier verkleinert das Script, damit mehr Platz auf dem Shelly bleibt.
- **26.08.2026:** Version 4.2.2: Bypass auch bei mehr als zwei Speichern richtig verteilt.
- **17.10.2026:** Version 5.2.0: ruhiger bei gleicher Last, schnell bei Lastsprüngen.
- **26.10.2026:** Version 5.3.0: weniger Speicherbedarf bei jeder Abfrage.
- **25.12.2026:** Version 5.4.2: auch Speicher hinter einer Bridge, zum Beispiel der Hyper.

Seit dem **18.08.2026** gibt es dazu einen Simulator, der die Regelung ohne echte Geräte testet.

## 7. Configurator und Helfer

- **20.08.2026:** Erster Konfigurator als Webseite.
- **13.09.2026:** Multi-Configurator, ab 19.09. mehrsprachig.
- **20.09.2026:** Lokaler Helfer: Script mit einem Klick auf den Shelly laden.
- **25.09.2026:** Version 2.0 aktualisiert auch vorhandene Installationen.
- **11.12.2026:** Die Suite lässt sich mit wenigen Klicks auf dem eigenen Rechner installieren.
- **22.12.2026:** Speicher müssen nicht mehr von Hand gesucht und abgetippt werden.

## 8. Home-Assistant-App

- **19.09.2026:** Das Dashboard mit Proxy läuft als App in Home Assistant.
- **20.10.2026:** Auch der Configurator läuft als App, mit eingebautem Helfer.
- **23.10.2026:** Eigenes, schlankes App-Repository [ha-zendure-apps](https://github.com/surfer1264/ha-zendure-apps). Es wird automatisch aus dem Haupt-Repository befüllt.
- **20.12.2026:** Home Assistant meldet Updates nur noch, wenn es ein veröffentlichtes Release gibt.
- **22.12.2026:** Die Betriebsstatistik ist in der App enthalten.

## 9. EXE und Mac-Programm

- **20.09.2026:** Der Helfer des Configurators als fertiges Programm für Windows und Mac, ohne Python zu installieren.
- **23.09.2026:** Dazu eine 32-Bit-Fassung für ältere Windows-Rechner und Prüfsummen zu jeder Datei.
- **24.09.2026:** Auch das Dashboard mit Proxy gibt es als Programm.
- **12.12.2026:** Neue, klarere Namen: `Installer_smdc` für den Configurator, `Dashboard_smdc` für das Dashboard.
- **22.12.2026:** Die Betriebsstatistik läuft auch in der EXE, ohne Zusatzprogramm.

## 10. Aus Einzelteilen wird die Suite

- **23.09.2026:** Release 7.0, das erste unter dem Namen „Zendure Multi-Device Suite“.
- **28./29.09.2026:** Anbindung an ThingSpeak und ThingsBoard.
- **16.10.2026:** Eigene Doku-Seite auf GitHub Pages.
- **30.12.2026:** Eigene Lizenzseite, Lizenzhinweis in den Quelldateien.

## 11. Betriebsstatistik

- **07.10.2026:** Regelgüte in ThingsBoard, laufend und als Tageswert.
- **24.10.2026:** Eigene Auswertung der Controller-Logs auf dem Rechner (`analyse.py`).
- **22.12.2026:** Betriebsstatistik im Proxy, im Dashboard heißt die Seite „Berichtsstatistik“. Der Proxy schreibt das Log selbst mit und wertet es jede Nacht aus. Ein Schalter genügt.
- **29.12.2026:** Version 9.3.0: Tageswerte bleiben dauerhaft erhalten. Die Regelgüte richtet sich nach den konfigurierten Speichern.

## 12. Berichte

- **24.10.2026:** Erster Bericht als einzelne HTML-Seite (`bericht.py`).
- **22.12.2026:** Der Bericht entsteht automatisch und öffnet sich direkt aus dem Dashboard.
- **24.12.2026:** Bericht zum Herunterladen und Weitergeben, auch auf dem Handy in der Home-Assistant-App.
- **29.12.2026:** Der Tagesverlauf passt sich dem gewählten Zeitraum an.

## 13. Zeitplan

- **11.11.2026:** Entladen nur in festgelegten Zeitfenstern (Dashboard 5.5, Release 11.0).
- **15.11.2026:** Je Fenster Nulleinspeisung oder feste Leistung.
- **29.11.2026:** Laden aus dem Netz zu festen Zeiten, dazu eine Reserve je Monat.
- **02.12.2026:** Automatische Kalibrierung: regelmäßig auf 100 % laden.
- **10.12.2026:** Kälte-Weckruf für Speicher im Kälteschutz.
- **14.12.2026:** Version 8.0: Fenster nach Sonnenaufgang und Sonnenuntergang.

## 14. Preisplan (Strompreis)

- **17.12.2026:** Börsen- und Endpreise für heute und morgen, zunächst nur zur Information.
- **20.12.2026:** Probelauf: Der Proxy entscheidet live, schaltet aber noch nichts.
- **21.12.2026:** Version 8.8.0: Laden und Entladen nach Preis, als Testfunktion und ab Werk aus.
- **24.12.2026:** Version 9.0: Ein begonnenes Laden läuft am Stück durch.

## 15. Synology-App

- **23.12.2026:** Paket für das Dashboard (DSM 7), mit Eintrag im Hauptmenü der DiskStation (Release 11.36).
- **23.12.2026:** Noch am selben Tag folgt das Paket für den Configurator (Release 11.37).

Beide Pakete werden im Paket-Zentrum über „Manuelle Installation“ eingerichtet und bei jedem Release neu gebaut.

## 16. Alles in einem Release

Der letzte große Schritt: Alle Komponenten kommen gebündelt aus einem Release, samt Betriebsstatistik.

- **11.12.2026:** Das Paket `zendure_suite.zip` gehört zum Release. Daraus installiert der Helfer die gewählten Teile auf dem eigenen Rechner.
- **22.12.2026:** Die Betriebsstatistik ist fester Teil des Dashboards und damit überall dabei (Release 11.35).
- **23.12.2026:** Release 11.38 enthält erstmals alles zusammen:

| Komponente | So kommt sie zum Nutzer |
|---|---|
| Controller und Watchdog | über den Configurator auf den Shelly |
| Dashboard mit Zeitplan, Preisplan, Betriebsstatistik und Berichten | EXE, Mac-Programm, Home-Assistant-App oder Synology-App |
| Configurator mit Helfer | EXE, Mac-Programm, Home-Assistant-App oder Synology-App |
| Installation auf dem eigenen Rechner | `zendure_suite.zip`, eingerichtet über den Helfer |

## Mehr Details

- [Alle Releases](https://github.com/surfer1264/Zendure-Stuff/releases)
- [Changelog Controller](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/CHANGELOG.md)
- [Changelog zendash_watch](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md)
- [Changelog Dashboard und Proxy](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md)
- [Changelog Configurator und Helfer](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md)

*Die Daten stammen aus Commits, Releases und Changelogs. Eine Funktion kann einige Tage vor dem zugehörigen Release im Repository stehen.*
