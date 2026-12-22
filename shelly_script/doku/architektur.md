<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](architektur_EN.md) · [:fr: Français](architektur_FR.md)

# So arbeiten die Teile zusammen

Die Suite trennt sieben Bereiche – im Bild hat jeder seine eigene Farbe:

| Farbe | Bereich | Was gehört dazu |
|---|---|---|
| Bernstein | **Hardware, die gesteuert wird** | deine Zendure-Speicher |
| Blau | **Hardware für den Betrieb** | Shelly 1, Shelly 2, Smartmeter |
| Türkis | **Software für den Betrieb** | Controller-Script, zendash_watch-Script |
| Rosa | **Software für den Zeitplan** | Zeitplan im Proxy: Lade- und Entladefenster, minSoc-Reserve, Auto-Kalibrierung, Kälte-Weckruf; Strompreis mit Preisplan (Schalten ab Werk aus) |
| Lila | **Software zur Bedienung** | Dashboard, Dashboard-Proxy |
| Weiß, grau gerahmt | **Fremdsysteme** (optional, nicht Teil der Suite) | Home Assistant, Statistik (ThingSpeak, ThingsBoard), Meldungen (Signal, WhatsApp, Webhook) |
| Grau | **Software zur Installation** | Configurator mit Helfer, `auto_update.py` |
| Grün | **Software zur Analyse** | Script Poller, Log-Auswertung, Berichtsstatistik im Proxy, simplemon |

Für die Regelung braucht es nur Bernstein, Blau und Türkis. Lila ist Komfort und darf ausfallen. Rosa schaltet ohne dein Zutun nach Uhrzeit und Preis – dafür muss der Proxy **rund um die Uhr** laufen, siehe [Was rund um die Uhr laufen muss](#was-rund-um-die-uhr-laufen-muss). Grau wird nur beim Einrichten und bei Updates gebraucht, Grün nur bei der Fehlersuche. Alles läuft in deinem Heimnetz – eine Cloud brauchst du nicht.

Der gepunktete Rahmen zeigt: Dashboard-Seite, Proxy, Zeitplan und Berichtsstatistik sind **ein Programm**. Es gehört mit dem Webserver zur Bedienung, mit dem Zeitplan zur Automatik und mit der Berichtsstatistik zur Analyse. Das Schild „auch als Programm und HA-App“ markiert die beiden Programme, die es außer in Python auch als fertiges Programm (Windows, Mac) und als Home-Assistant-App gibt – mehr dazu unter [Home Assistant](#home-assistant).

![Architektur der Shelly Suite](../img/architektur.svg)

## Was rund um die Uhr laufen muss

Zeitplan, Preisplan und Statistik laufen im **Dashboard-Proxy**, nicht auf den Shellys. Sie arbeiten nur, solange der Proxy läuft. Wer eines davon nutzt, braucht dafür **Hardware, die 24/7 läuft**: Home Assistant (App), NAS, Raspberry Pi oder ein [altes Android-Handy](../zendash_watch_API_ZenSDK/termux.md). Ein PC oder Laptop, der nachts aus ist oder schläft, reicht dafür nicht.

| Modul | läuft auf | wenn das Gerät aus ist |
|---|---|---|
| **Zeitplan** (Fenster, minSoc-Reserve, Auto-Kalibrierung, Kälte-Weckruf) | Proxy | schaltet nicht mehr, der zuletzt geschriebene Zustand bleibt stehen, z. B. „Entladen gesperrt“ |
| **Strompreis mit Preisplan** | Proxy | keine neuen Preise, keine Entscheidungen, Lücken im Probelauf. Mit „Schalten“ an: wie beim Zeitplan |
| **Cloud-Statistik** (ThingSpeak, ThingsBoard) | Proxy | keine Messwerte, Lücken in den Verläufen |
| **Berichtsstatistik** | Proxy | Lücken im Log, Tage ohne volle Daten fehlen im Bericht |
| Regelung, Watchdog, Meldungen | Shellys | laufen weiter, brauchen keinen Proxy |

Nur das Dashboard ansehen und bedienen geht auch mit einem Proxy, der nur ab und zu läuft, z. B. als EXE auf dem PC.

## Hardware, die gesteuert wird: die Speicher

Deine Zendure-Speicher haben eine eingebaute lokale Schnittstelle, das **zenSDK**. Die Scripte sprechen sie direkt über die IP-Adresse an:

- `/properties/report` liefert Ladestand, Leistungen, Zellspannung, Temperatur und Grenzen wie `minSoc`.
- `/properties/write` nimmt Vorgaben an, z. B. Laden oder Entladen und mit wie viel Watt. Der Controller setzt dabei `smartMode: 1`, damit die häufigen Vorgaben nicht in den Flash-Speicher des Geräts geschrieben werden.

Für den laufenden Betrieb brauchen die Speicher kein Internet. Du kannst ihnen den Zugang im Router sperren.

## Hardware für den Betrieb: Shellys und Smartmeter

**Smartmeter** – Der Controller muss wissen, wie viel gerade aus dem Netz kommt oder hineingeht. Am einfachsten ist ein **Shelly Pro 3EM** – dann sind Smartmeter und Shelly 1 dasselbe Gerät. Alternativ wird ein anderes Smartmeter über das Netzwerk gelesen (`http_json`), siehe [Controller](../Controller/readme.md).

**Shelly 1 (Controller-Shelly)** – trägt das Controller-Script und dessen Einstellungen (KVS).

**Shelly 2 (Dashboard-Shelly)** – trägt das zendash_watch-Script.

Auf jedem Shelly läuft **genau ein Script**. Shellys haben wenig Script-Speicher; zwei Scripte auf einem Gerät können sich gegenseitig zum Absturz bringen. Deshalb sind es immer zwei Shellys.

Tipp: Gib Speichern und Shellys im Router feste IP-Adressen.

### Zwei Varianten

**Mit Shelly Pro 3EM** – Der Pro 3EM ist Smartmeter und Shelly 1 zugleich. Dazu kommt Shelly 2.

<img width="350" alt="IMG_1246" src="https://github.com/user-attachments/assets/c8821089-7e87-437f-ad29-6715f1554cfb" />

**Mit einem anderen Smartmeter** – Shelly 1 ist ein beliebiger Shelly und liest das Smartmeter über das Netzwerk. Dazu kommt Shelly 2 – auch hier also zwei Shellys.

<img width="600" alt="IMG_1247" src="https://github.com/user-attachments/assets/4758a842-f361-47d7-8260-c23fc1ae1bde" />

## Software für den Betrieb: zwei Scripte

**Controller-Script** (auf Shelly 1) regelt. Es liest alle paar Sekunden die Netzleistung vom Smartmeter und verteilt Laden und Entladen auf deine Speicher, sodass möglichst nichts eingespeist und nichts bezogen wird. Es arbeitet völlig selbstständig.

**KVS** – Die Einstellungen, die du im laufenden Betrieb änderst (Sollwert, Reserve, Entladen erlaubt …), liegen in der KVS von Shelly 1. Das Controller-Script liest sie in jedem Regelzyklus – Änderungen wirken also nach wenigen Sekunden, ohne Neustart. Die KVS ist die einzige Stelle, an der Bedienung und Zeitplan in die Regelung eingreifen.

**zendash_watch-Script** (auf Shelly 2) zeigt an und passt auf. Es liest die Reports der Speicher, liefert die Daten fürs Dashboard und schreibt Änderungen aus dem Dashboard in die KVS des Controllers (`KVS.Set`). Als Watchdog überwacht es deine Speicher und meldet Akku voll, Übertemperatur, Unterspannung oder Ausfall. Fällt die Zellspannung unter die Schwelle, sperrt es zusätzlich das Entladen.

## Software für den Zeitplan

Der **[Zeitplan](../zendash_watch_API_ZenSDK/dashboard.md#zeitplan)** ist ein Teil des Dashboard-Proxys (`zeitplan.py`). Er schaltet nach Uhrzeit, ohne dass jemand das Dashboard offen hat:

- **Lade- und Entladefenster** – je Fenster Nulleinspeisung, Entladen mit fester Leistung, Laden aus dem Netz oder gesperrt; außerhalb der Fenster gesperrt oder Nulleinspeisung.
- **minSoc-Reserve je Monat** – z. B. im Winter mehr Reserve als im Sommer.
- **Auto-Kalibrierung** – lädt ein Gerät auf 100 %, wenn es zu lange nicht voll war.
- **Kälte-Weckruf** – lädt ein Gerät im Kälteschutz kurz aus dem Netz, damit es wieder heizt.
- **[Strompreis mit Preisplan](../zendash_watch_API_ZenSDK/dashboard.md#strompreis)** (`preise.py`) – holt die Börsenpreise und ermittelt, wann sich Laden, Entladen oder Warten lohnt. Mit „Schalten“ (ab Werk aus) setzt der Zeitplan das um, seine Fenster ruhen dann.

Der Zeitplan schreibt nie direkt auf Shellys oder Speicher. Er setzt über das zendash_watch-Script (`kvs_set_api`) dieselben KVS-Werte, die du auch im Dashboard umstellst. Er braucht den Watchdog und schaltet nur überwachte Geräte (`watch: true`).

**Wichtig:** Zeitplan und Preisplan laufen im Proxy, nicht auf den Shellys. Ist der Proxy aus, bleibt der zuletzt geschriebene Zustand stehen – z. B. „Entladen gesperrt“ oder ein Laden aus dem Netz, das dann erst bei 100 % endet. Wer Zeitplan oder Preisplan nutzt, betreibt den Proxy rund um die Uhr auf Hardware, die 24/7 läuft (Home-Assistant-App, NAS, Raspberry Pi oder [altes Android-Handy](../zendash_watch_API_ZenSDK/termux.md)).

## Software zur Bedienung

**Dashboard-Proxy** – ein kleines Programm auf PC, Mac, Raspberry Pi, NAS, Android-Handy oder als Home-Assistant-App. Es stellt das [Dashboard](../zendash_watch_API_ZenSDK/dashboard.md) bereit und leitet dessen Anfragen an das zendash_watch-Script weiter. Der Browser spricht also nie direkt mit den Shellys. Im selben Programm laufen der Zeitplan, der Statistik-Upload und die Anzeige des Log-Berichts.

**Dashboard (SMDC)** – die Webseite im Browser oder als App auf dem Handy-Startbildschirm: Live-Werte, Sollwert, Reserve, manuelles Laden.

## Fremdsysteme (optional)

Diese Dienste stellt die Suite nicht bereit. Du bringst sie selbst mit, sie sind nicht nötig.

**Meldungen** – Das zendash_watch-Script schickt Warnungen per Signal, WhatsApp oder Webhook.

**Cloud-Statistik (optional)** – Der Proxy schickt auf Wunsch jede Minute die Messwerte an [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md) und/oder [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md) – auch selbst betrieben im Heimnetz. Übertragen werden nur Messwerte, keine Namen, Adressen oder Seriennummern. Ist kein Upload eingeschaltet, fragt der Proxy nichts ab. Für lückenlose Verläufe muss er rund um die Uhr laufen (Home Assistant, NAS, Raspberry Pi).

**Home Assistant · REST (optional)** – Home Assistant selbst liest und schreibt die KVS des Controllers direkt per REST (`KVS.GetMany`, `KVS.Set`). So kannst du Sollwert, Reserve & Co. aus eigenen Automationen steuern. Das hat mit den beiden HA-Apps nichts zu tun, siehe [Home Assistant](#home-assistant).

## Software zur Installation

Der **[Configurator](../Multiconfigurator/readme.md)** mit Helfer läuft auf deinem Rechner (EXE, Python oder Home-Assistant-App). Er prüft den freien Speicher der Shellys, erzeugt die Einstellungen, lädt die Scripte von GitHub und spielt sie auf beide Shellys. Für Updates vergleicht er die Versionen auf den Shellys mit den aktuellen auf GitHub. Im Alltag wird er nicht gebraucht.

- **Auf diesem Rechner installieren** – holt Configurator, Dashboard-Proxy, Script Poller und Log-Auswertung in einen Ordner, mit Start-Dateien.
- **[`auto_update.py`](../Multiconfigurator/readme.md#9-auto-update-auto_updatepy)** – macht dasselbe wie „Updaten“, aber ohne Browser, z. B. jede Woche über Aufgabenplanung oder cron. Mit `--suite` wird auch die Installation auf dem Rechner aktualisiert.

## Software zur Analyse

Diese Werkzeuge braucht die Regelung nicht. Sie helfen bei Fehlersuche und Feinabstimmung.

- **[Script Poller](../Script_poller/readme.md)** – misst Speicher und CPU der Shelly-Scripte und zeichnet ihr Log über Stunden auf. Kurze Mitschnitte bis 15 Minuten macht auch der Configurator.
- **[Log-Auswertung](../stat/auswertung/readme.md)** – wertet die Logs des Controllers statistisch aus (Regelgüte). Den Bericht zeigt der Proxy unter `/bericht_zendure`.
- **[Berichtsstatistik](../zendash_watch_API_ZenSDK/dashboard.md#berichtsstatistik)** – Teil des Dashboard-Proxys (`statistik.py`), also auch in EXE und HA-App. Schreibt das Log des Controllers per WebSocket mit und erstellt jede Nacht mit der Log-Auswertung den Bericht. Ein Schalter, keine Einrichtung.
- **[simplemon](../simplemon/readme.md)** – eigenständiger Logger: liest die Speicher direkt per zenSDK und schreibt in Datenbank, CSV oder ThingsBoard. Braucht keinen Shelly und steuert nichts.

## Home Assistant

Home Assistant spielt in der Suite zwei getrennte Rollen.

![Home Assistant in der Shelly Suite](../img/architektur_ha.svg)

**Als Plattform für zwei Apps** – Schwerpunkt. Jede App bündelt, was sonst einzeln auf dem PC läuft:

| App | enthält | läuft |
|---|---|---|
| **[Zendure Dashboard Proxy](../zendash_watch_API_ZenSDK/dashboard.md#als-app-in-home-assistant)** | Dashboard-Seite und Proxy in einem, dazu Zeitplan, Statistik-Upload und Berichtsstatistik | dauerhaft (Start automatisch) – damit ist der Zeitplan versorgt |
| **[Zendure Multi-Configurator](../Multiconfigurator/readme.md#6-home-assistant-app)** | Configurator-Seite und Helfer in einem | nur bei Bedarf; danach stoppen, die Scripte laufen weiter |

Beide öffnest du über **„Web-UI öffnen“** in Home Assistant (Ingress) – im Browser oder in der HA-Companion-App, mit der Anmeldung von Home Assistant. Die Ports 8000 bzw. 8787 brauchst du dafür nicht. Port 8787 des Configurators ist absichtlich aus: Ohne HA-Anmeldung könnte sonst jeder im Heimnetz Scripte auf die Shellys schreiben.

**Über REST auf die KVS** – davon unabhängig. Home Assistant selbst liest und schreibt mit REST-Befehlen die KVS des Controllers, etwa in eigenen Automationen. Dafür braucht es keine der beiden Apps.

## Was passiert, wenn etwas ausfällt?

| Fällt aus … | Bereich | Folge |
|---|---|---|
| Proxy oder PC | Bedienung, Zeitplan | Kein Dashboard, keine Statistik, kein Preisplan. Der Zeitplan schaltet nicht mehr, der letzte Zustand bleibt stehen. **Die Regelung läuft weiter.** |
| Internet | – | Keine Statistik, keine Meldungen per Signal/WhatsApp. Regelung und Dashboard laufen weiter. |
| Shelly 2 (zendash_watch) | Betrieb | Kein Dashboard, keine Meldungen, kein Zeitplan. **Die Regelung läuft weiter.** |
| Ein Speicher | gesteuert | Der Controller regelt mit den übrigen weiter, der Watchdog meldet den Ausfall. |
| Shelly 1 (Controller) | Betrieb | Keine Regelung mehr. Dashboard und Zeitplan können keine Einstellungen mehr ändern. |

## Weiterlesen

- [Was die Suite kann](szscs.md)
- [Controller](../Controller/readme.md) · [Controller im Alltag](../Controller/benutzerdoku.md)
- [zenDash-API + Watchdog](../zendash_watch_API_ZenSDK/readme.md) · [API-Referenz](../zendash_watch_API_ZenSDK/API.md)
- [Dashboard und Zeitplan](../zendash_watch_API_ZenSDK/dashboard.md) · [Configurator](../Multiconfigurator/readme.md)
- [Kompatible Geräte](kompatible_geraete.md) · [Speicherbedarf](zendash_speichermodell.md)
