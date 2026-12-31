# Konzept: zen_konsole in die Suite einbauen

Stand 31.12.2026. Entschieden, noch nicht umgesetzt. Lauffähiger Prototyp, geprüft nur gegen nachgebildete Speicher, noch nicht am echten Gerät. Arbeitspapier, nicht Teil der Nutzer-Doku (auf der Doku-Seite ausgeschlossen).

## Lösung

Die Konsole wird eine eigene Seite `/konsole` im Dashboard-Proxy, erreichbar über das Menü „Ansicht“. Der Proxy kennt Namen und IPs der Speicher schon, deshalb entfallen Kommandozeile und `config_local.py`. Die Seite liest nur. `zen_konsole.py` bleibt als Script nutzbar und liefert der Seite Abfrage und Maskierung.

## Entscheidungen

| Frage | Entscheidung |
| --- | --- |
| Aussehen und Aufbau der Seite | wie im Prototyp |
| Gemeinsame Warteschlange mit „Alle Werte“ und HEMS-Abfrage | nein. Konsole und Dashboard sind im selben Tab nie gleichzeitig offen (Begründung unten) |
| Sichtbarkeit | für alle, ohne Schalter |
| Einzelbefehle | bleiben auf der Seite |
| Energiezähler | werden gezeigt, mit Hinweis, dass der Beginn der Zählung unbekannt ist |
| Abfragen | nur durch Aktionen des Nutzers, nie fortlaufend |
| Messung am echten Gerät | nein, Freigabe ohne Messung |
| `MQTT.GetConfig` | entfällt ganz, auch im Script `zen_konsole.py` (dort gesperrt) |
| Diagnosepaket | nimmt `Device.GetError` je Speicher auf, nicht Laufzeit und Firmware |
| Neustart oder neue Firmware melden | nein |
| Version | Dashboard und Proxy 9.4.0 |
| Feld `pass` im Report | ist der Bypass-Zustand, kein Passwort. Es wird angezeigt; im Prototyp als zen_konsole 1.0.1 behoben |

## Offene Fragen

Keine. Alle Fragen sind am 31.12.2026 entschieden.

## Prototyp

![Seite „Speicherkonsole“ mit erfundenen Beispielwerten](konzept_zen_konsole/prototyp.png)

| Datei | Inhalt |
| --- | --- |
| [`vorschau.html`](konzept_zen_konsole/vorschau.html) | klickbare Vorschau mit erfundenen Werten; herunterladen und im Browser öffnen, kein Proxy nötig |
| [`prototyp.patch`](konzept_zen_konsole/prototyp.patch) | der ganze Code: `konsole.py`, Einbau in Proxy und Dashboard, `zen_konsole.py` 1.0.1 samt Readme, Test |

Ausprobieren mit echten Speichern, im Wurzelordner des Repos auf einem eigenen Branch:

```
git switch -c konsole
git apply shelly_script/doku/konzept_zen_konsole/prototyp.patch
python shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py
```

Danach im Browser `http://localhost:8000/konsole` öffnen. Ein schon laufender Proxy auf Port 8000 muss vorher beendet sein.

## Ausgangslage

- `zen_konsole` liegt im Suite-Paket, ist aber mit den anderen Teilen nicht verbunden. Namen und IPs trägt man von Hand ein. In EXE, Home-Assistant-App und Synology-Paket des Proxys fehlt sie.
- Der Proxy fragt die Speicher schon heute direkt ab: `/report` („Alle Werte“, ab 9.1.0) und `/hems` (`HEMS.GetLcnStatus`, ab 8.11.0).
- Neu gegenüber „Alle Werte“ sind Laufzeit seit dem letzten Start, Firmware je Baugruppe und Energiezähler.

## Geprüfte Wege

| Weg | Dafür | Dagegen | Urteil |
| --- | --- | --- | --- |
| **Seite im Dashboard-Proxy** | kennt die Speicher, läuft auf allen Plattformen, auch am Handy bedienbar | ein Modul mehr | **gewählt** |
| Configurator/Helfer | hat schon Speicherprüfung und Log-Mitschnitt | läuft nur bei Bedarf | nein |
| Shelly-Script `zendash_watch` | kein Proxy nötig | kostet knappen Speicher auf dem Shelly | nein |
| Script liest die Speicher aus der Proxy-Konfiguration | kleinste Änderung | bleibt Kommandozeile | nein |

## Aufbau

```
Browser ── /konsole ──► zendure_proxy.py ──► konsole.py ──► zen_konsole.py ── POST /rpc ──► Speicher
                        IPs, Namen           Befehlsliste,  Abfrage, Maske
                                             Takt, Seite
```

| Adresse | Inhalt |
| --- | --- |
| `/konsole` | die Seite (DE/EN/FR, hell/dunkel) |
| `/konsole_geraete` | Speicher als ID und Name, ohne IP; erlaubte Befehle |
| `/konsole_api?dev=0&cmd=Device.GetVer` | eine maskierte Antwort |

`konsole.py` ist optional wie die anderen Module: Fehlt es oder `zen_konsole.py`, gibt es weder Seite noch Menüeintrag.

## Regeln

1. **Nur lesen, feste Liste.** Der Browser nennt Geräte-ID und Befehl, sonst nichts. Freie Befehle, Parameter und Adressen gibt es nur im Script.
2. **Immer maskiert, auch IPs.** Ein Schalter wie `--ohne-maske` fehlt bewusst, denn der Proxy ist im ganzen Heimnetz erreichbar.
3. **Weggelassen:** `Wifi.GetConfig`, `MQTT.GetConfig`, `HA.Mqtt.GetConfig` (Zugangsdaten), `HEMS.GetConfig`, `HEMS.GetLcnTopology`, `HEMS.GetPriceTimeList` (für den Einstieg nicht nötig), `Device.GetStatus` (entspricht „Alle Werte“), `Energy.ExportJson` (gesperrt).
4. **Der Controller hat Vorrang.** Je Speicher laufen Abfragen nacheinander mit 2 s Abstand. Eine Antwort gilt 60 s für alle Browser.
5. **Nur auf Aktion des Nutzers.** Seite öffnen oder Speicher antippen holt die vier Übersichten einmal, „Abfragen“ einen Befehl. Danach ruht die Seite, auch wenn sie offen bleibt. Es gibt keinen Takt und keine Abfrage im Hintergrund.
6. **Nichts speichern, nichts protokollieren.**

## Verbindungen am Speicher

**Dashboard und Konsole stören sich nicht** (im Code geprüft). Beim Öffnen der Konsole wird das Dashboard verlassen und fragt nichts mehr, in einem verdeckten Tab pausiert es. Überschneiden können sich beide nur, wenn zwei Geräte gleichzeitig zuschauen, oder kurz nach dem Wechsel, solange der Proxy eine begonnene Abfrage beendet.

**Der Controller fragt weiter alle 4 s**, auch bei offener Konsole. Das Projekt [zendure-local-pilot](https://github.com/zarzak12/zendure-local-pilot) nennt für die SolarFlow 4000 MIX Pro höchstens zwei gleichzeitige Verbindungen, die nach jeder Abfrage 5 s offen bleiben. Für SolarFlow 800 und 2400 Pro ist das nicht geprüft.

**Bekanntes Restrisiko:** Freigegeben wird ohne Messung am echten Gerät (entschieden). Häufen sich bei offener Konsole die `httpGetError` im Controller-Log, ist der Abstand `PAUSE_S` in `konsole.py` die Stellschraube.

## Stufen

| Stufe | Inhalt | Stand |
| --- | --- | --- |
| 1 | Seite, Menüeintrag, Befehlsliste, Takt, Test | Prototyp fertig |
| 2 | `Device.GetError` ins Diagnosepaket, Pakete, Doku, Version 9.4.0, Changelog | offen |

Nicht vorgesehen: Meldungen bei Neustart oder neuer Firmware, Schalten über die Konsole, Verlauf, Werte an Home Assistant oder in die Cloud.

## Was für 9.4.0 noch fehlt

- **Diagnosepaket:** `Device.GetError` je Speicher, maskiert wie auf der Seite.
- **Pakete:** `konsole.py` und `zen_konsole.py` in `build_spk.py`, HA-`Dockerfile` samt Kopien in `HA_zendure_proxy/` und HA-Spiegelung. In `build_suite.py` fehlt nur `konsole.py`.
- **EXE:** `zen_konsole.py` liegt in einem anderen Ordner, daher bei PyInstaller `--paths` auf `shelly_script/zen_konsole` und `--hidden-import zen_konsole`.
- **Doku:** `dashboard.md` (DE/EN/FR), `proxy_aufbau.md`, Readme der zen_konsole.
- **Version und Changelog** von Dashboard und Proxy.
