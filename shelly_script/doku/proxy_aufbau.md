<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# Dashboard-Proxy: Aufbau innen

[← zurück zu „So arbeiten die Teile zusammen“](architektur.md)

Der Dashboard-Proxy besteht aus sechs Python-Dateien, die zusammen **ein Programm** bilden. Diese Seite zeigt, wer wen lädt, wer zur Laufzeit mit wem spricht und wer schalten darf. Sie richtet sich an alle, die am Proxy mitentwickeln oder einen Fehler suchen. Stand: 9.4.1.

## Die Dateien

| Datei | Aufgabe | Seite | Für Nutzer erklärt |
|---|---|---|---|
| `zendure_proxy.py` | Hauptprogramm: Webserver, reicht Anfragen an zendash_watch weiter, Diagnose, Protokoll | `/` | [Live-Dashboard](../zendash_watch_API_ZenSDK/dashboard.md) |
| `zeitplan.py` | schaltet Laden und Entladen, minSoc-Reserve, Auto-Kalibrierung, Kälte-Weckruf | `/zeitplan` | [Zeitplan](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md) |
| `preise.py` | holt Börsenpreise und entscheidet je Viertelstunde | `/preise` | [Strompreis](../zendash_watch_API_ZenSDK/dashboard_strompreis.md) |
| `ts_bridge.py` | sendet Messwerte in die Cloud | `/thingspeak`, `/thingsboard` | [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md) · [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md) |
| `statistik.py` | schreibt das Controller-Log mit und startet die Auswertung | `/statistik` | [Berichtsstatistik](../zendash_watch_API_ZenSDK/dashboard.md#berichtsstatistik) |
| `konsole.py` | fragt die lokale Konsole der Speicher auf Knopfdruck ab, nur lesend | `/konsole` | [Speicherkonsole](../zendash_watch_API_ZenSDK/dashboard.md#speicherkonsole) |

Jedes Modul erzeugt seine Seite selbst. Alle sechs Dateien tragen dieselbe Versionsnummer. Passt eine nicht dazu, steht beim Start eine Warnung im Protokoll.

## Statisch: wer lädt wen

![Dashboard-Proxy statisch](../img/proxy_statisch.svg)

- **Nur der Proxy importiert die Module.** Sie importieren weder den Proxy noch sich gegenseitig. So entstehen keine Import-Kreise, und jedes Modul lässt sich einzeln testen.
- **Alle fünf Module sind optional.** Fehlt eine Datei, läuft der Proxy ohne diese Funktion weiter, ihre Seite meldet dann 404.
- **Die Auswertung läuft als eigener Prozess** mit niedriger Priorität. `statistik.py` startet dafür `analyse.py`, das am Ende `bericht.py` aufruft. In der EXE startet sich der Proxy dafür selbst mit `--statistik-auswertung`.
- **Abfrage und Maskierung der Konsole** stehen nur in `zen_konsole.py`, das es auch als eigenes Script gibt. `konsole.py` lädt es, sucht es neben dem Proxy oder in `zen_konsole/` und lässt nur eine feste Befehlsliste zu.
- **Kopien für Home Assistant:** Die sechs Dateien und `zen_konsole.py` liegen zusätzlich in `HA_zendure_proxy/` und müssen dort gleich bleiben.

## Dynamisch: wer spricht mit wem

![Dashboard-Proxy zur Laufzeit](../img/proxy_dynamisch.svg)

Beim Start übergibt der Proxy jedem Modul die Funktionen, die es braucht. Danach arbeitet jedes Modul in eigenen Threads.

**Mitlesen spart Abfragen.** Fragt ein offenes Dashboard `status_api` oder `config_api` ab, gibt der Proxy die Antwort gleich an `ts_bridge.py`, `zeitplan.py` und `preise.py` weiter (`feed…`). Eigene Abfragen stellt ein Modul nur, wenn seine Werte zu alt sind.

**Eigene Abfragen laufen über den Proxy.** `zeitplan.py`, `preise.py` und `statistik.py` nutzen `shelly_get`, `ts_bridge.py` zwei eigene Funktionen des Proxys. Die Adresse von Shelly 2 kennt deshalb nur der Proxy.

**Zeitplan und Strompreis rufen sich gegenseitig auf**, über Funktionen, die der Proxy beim Start verbindet:

| Aufruf | Zweck |
|---|---|
| `zeitplan` → `preise.steuerung()` | Was verlangt der Preis gerade: laden, Nulleinspeisung oder sperren? |
| `preise` → `zeitplan.jetzt()` | Was macht der Zeitplan, läuft eine Kalibrierung oder ein Weckruf? |
| `preise` → `zeitplan.preis_stand()` | Wird wirklich nach Preis geschaltet, oder ist er pausiert? |
| `preise` → `zeitplan.wecken()` | Einstellungen geändert: gleich prüfen, nicht erst zur nächsten Minute |

**Direkte Verbindungen** am Weg über Shelly 2 vorbei: `statistik.py` liest das Log vom Controller-Shelly per WebSocket. `zendure_proxy.py` fragt für „Alle Werte“ und die HEMS-Anzeige die Speicher selbst ab, dazu bis zu vier Shellys, die eine zusätzliche Einspeisung messen. `konsole.py` fragt die Speicher nur auf Aktion des Nutzers, nacheinander mit 2 s Abstand. Auf der Seite `/setup` sucht er auf Knopfdruck im /24-Netz des Dashboard-Shellys nach Shellys (`GET /shelly` an jede Adresse, ab 9.2.0).

### Die Module kurz

**`preise.py`** prüft alle 30 s Gerätedaten, Ladestand und Preise und ermittelt daraus laden, entladen oder warten. Die Entscheidung gilt in der Regel für die ganze Viertelstunde. Fehlen Preis, Gerätedaten oder Ladestand, wartet es. Die Rechnung steht unter [Strompreis](../zendash_watch_API_ZenSDK/dashboard_strompreis.md).

**`ts_bridge.py`** sendet zu jeder vollen Minute die letzte frische Antwort, keinen Mittelwert. Ist kein Dashboard offen, holt es sie selbst: 14 s vorher `status_api?bg=wake` (ein Poll der Speicher), 2 s vorher `?bg=read`. Scheitert das Senden zweimal, verfällt der Wert und wird nicht nachgereicht. ThingSpeak und ThingsBoard senden parallel und bremsen sich nicht.

## Takte

| Was | Wann |
|---|---|
| `preise.py`: Durchlauf | alle 30 s |
| `preise.py`: Preise für morgen | ab 13:30 alle 15 min, ab 20:00 stündlich, bis sie da sind |
| `zeitplan.py`: Durchlauf | jede Minute, 3 s nach der vollen Minute |
| `zeitplan.py`: Prüfung zwischen den Planzeiten | alle 2 min; während eines Ladefensters jede Minute |
| `ts_bridge.py`: Versand | jede volle Minute |
| `statistik.py`: Log auf Platte schreiben | alle 10 min |
| `statistik.py`: Bericht | täglich 00:20 |
| `zendure_proxy.py`: Protokolldatei schreiben | alle 10 min |
| `zendure_proxy.py`: Prüfung auf neue Versionen | beim Start, danach höchstens alle 12 h (nach einem Fehler 30 min) |

## Wer darf schalten?

Geschaltet wird nur über `kvs_set_api` von zendash_watch, nie direkt am Speicher. Das tun genau zwei:

- **das Dashboard**, wenn jemand etwas bedient (der Proxy reicht die Anfrage durch), und
- **`zeitplan.py`**, für alle Automatik.

`preise.py` entscheidet nur, das Umsetzen übernimmt `zeitplan.py`. Dafür müssen drei Schalter an sein, ab Werk sind alle aus:

| Strompreis | Nach Preis steuern | Schalten | Wirkung |
|---|---|---|---|
| an | aus | – | Preise anzeigen |
| an | an | aus | Probelauf: entscheiden und protokollieren |
| an | an | an | `zeitplan.py` setzt die Entscheidung um |

**Vorrang**, von oben nach unten:

1. Auto-Kalibrierung und Kälte-Weckruf (Schutz der Akkus)
2. Strompreis, wenn „Schalten“ an ist. Die Zeitplan-Fenster ruhen dann.
3. Zeitplan-Fenster

Eine Ausnahme außerhalb der KVS: Auf Knopfdruck schaltet `statistik.py` am Controller-Shelly „WebSocket debug“ ein.

## Welche Datei gehört wem?

Alle Dateien liegen neben dem Proxy, in der Home-Assistant-App unter `/data` (`ZENDURE_DATA_DIR`).

| Modul | Datei | Inhalt |
|---|---|---|
| `zendure_proxy.py` | `zendure_proxy_config.json` | Adresse und Script-ID von Shelly 2 |
| | `zendure_einspeisung_config.json` | Shellys für zusätzliche Einspeisung |
| | `zendure_versions_cache.json` | letzter Stand der Versionsprüfung |
| | `zendure_proxy.log` | Protokoll |
| `zeitplan.py` | `zendure_schedule_config.json` | Fenster und Einstellungen |
| | `zendure_minsoc_state.json` | zuletzt angewendeter Monat der Reserve |
| | `zendure_calib_state.json` | laufende Kalibrierung, tägliche SoC-Werte (30 Tage) |
| | `zendure_coldkick_state.json` | Kälte-Weckruf |
| | `zendure_preis_schalten.json` | Schalten nach Preis: Pause, Aufräumen |
| `preise.py` | `zendure_preise_config.json` | Einstellungen |
| | `zendure_prices.json` | Preise für gestern, heute und morgen |
| | `zendure_preise_probelauf.json` | Entscheidungen der letzten 14 Tage |
| `ts_bridge.py` | `zendure_thingspeak_config.json` | 🔑 Write API Keys |
| | `zendure_thingsboard_config.json` | 🔑 Access Tokens, Auswahl der Werte |
| `statistik.py` | `zendure_statistik_config.json` | Schalter, letzte Auswertung |
| | `statistik/` | Logs (60 Tage), Tagesergebnisse (dauerhaft in `archiv/`) und Bericht |

> 🔑 Diese beiden Dateien enthalten Schlüssel **im Klartext**. Nicht weitergeben und nicht ins Repo legen.

## Was passiert, wenn etwas fehlt?

| Fall | Verhalten |
|---|---|
| Moduldatei fehlt | Der Proxy läuft ohne diese Funktion weiter. |
| `zeitplan.py` fehlt | `preise.py` rechnet weiter, aber niemand schaltet. |
| Fehler in einem Durchlauf von `preise.py` oder `zeitplan.py` | Er steht im Protokoll, der Thread läuft weiter. |
| Shelly 2 nicht erreichbar | Der Zeitplan versucht es im nächsten Takt wieder. Der Strompreis entscheidet auf Warten, sobald der Ladestand älter als 10 min ist; ein begonnenes berechnetes Ladefenster läuft bis zu seinem Ende. Die Bridge hat keine Werte. |
| zendash_watch kann die KVS nicht lesen | Der Zeitplan schaltet nichts, bis sie wieder lesbar ist. |
| Energy-Charts gestört | Für DE-LU und AT springt SMARD ein. Schon geladene Preise gelten weiter. |
| Internet weg | Lücken in der Cloud, keine neuen Preise. Der Zeitplan läuft weiter. |

Was ein Ausfall für die ganze Anlage bedeutet: [So arbeiten die Teile zusammen](architektur.md#was-passiert-wenn-etwas-ausfällt).
