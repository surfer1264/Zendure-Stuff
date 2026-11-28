<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](readme_EN.md) · [:fr: Français](readme_FR.md)

# Dashboard-Shelly - API + Watchdog

Shelly-Script für den **Dashboard-Shelly** mit zwei Funktionen, einzeln ein- und ausschaltbar:

| Funktion | Aufgabe |
| --- | --- |
| **API** | liefert dem [Dashboard](dashboard.md) Netzbezug, Ladestand und Leistung der Speicher, schreibt Einstellungen des Controllers, steuert manuelles Laden |
| **Watchdog** | meldet per Signal, WhatsApp oder Webhook: Akku voll, zu warm, Zelle unter Mindestspannung, Speicher nicht erreichbar. Morgens und abends eine Übersicht. Sperrt bei Unterspannung das Entladen |

Ein Script fragt die Speicher ab und teilt die Daten zwischen beiden Funktionen. Das spart Speicher auf dem Shelly und Abfragen an den Zendure-Geräten.

Versionen und Änderungen: [Changelog Shelly-Script](CHANGELOG.md) · [Changelog Dashboard und Proxy](CHANGELOG_dashboard.md)

---

## Inhalt

- [Voraussetzungen](#voraussetzungen) · [Abfragetakt](#abfragetakt) · [Installation](#installation) · [Konfiguration](#konfiguration)
- [Dashboard](#dashboard) · [Nachrichten](#nachrichten) · [Manuelles Laden und Auto-Stop](#manuelles-laden-und-auto-stop)
- [Entladesperre bei Unterspannung](#entladesperre-bei-unterspannung) · [Letzte Vollladung](#letzte-vollladung)
- [Umstieg von den alten Scripten](#umstieg-von-den-alten-scripten) · [Script auf einen anderen Shelly umziehen](#script-auf-einen-anderen-shelly-umziehen)
- [Speicherbedarf](#speicherbedarf) · [Fehlersuche](#fehlersuche) · [Download](#download)

---

## Voraussetzungen

- **Eigener Shelly** mit Script-Funktion (Generation 2 oder neuer: Plus, Pro, Gen3 …). Controller und dieses Script passen nicht gemeinsam auf einen Shelly.
- **Zendure-Speicher mit zenSDK**, erreichbar unter `http://<IP-Speicher>/properties/report`. Getestet mit SolarFlow 2400 Pro und SolarFlow 800.
- **[Controller](../Controller/readme.md)** auf dem Controller-Shelly – nur für das Dashboard nötig, nicht für den Watchdog allein.
- **Nachrichten** (optional): kostenloser API-Key von [CallMeBot](https://www.callmebot.com) für Signal/WhatsApp, oder ein Webhook (z. B. Home Assistant).

> **Hinweis:** Auf dem Controller-Shelly darf **kein Passwortschutz** aktiv sein, sonst kann das Script dessen Einstellungen nicht lesen und schreiben.

---

## Abfragetakt

| Situation | Abfrage |
| --- | --- |
| **Dashboard geöffnet** | Netzmessung und alle Speicher alle 8 s; der Watchdog prüft diese Werte mit |
| **Manuelles Laden läuft** | alle 8 s, auch bei geschlossenem Dashboard (für den Auto-Stop) |
| **Cloud-Upload ohne Dashboard** | ein Durchlauf pro Minute auf Anstoß des Proxys ([ThingSpeak/ThingsBoard](#verlauf-in-thingspeak-oder-thingsboard)) |
| **Sonst** | nur der Watchdog, alle 120 s, nur überwachte Speicher. Die Netzmessung ruht |

Abfragen, Schreibvorgänge und Nachrichten laufen nacheinander, nie gleichzeitig.

---

## Installation

### Empfohlen: mit dem Configurator

Der [Configurator](../Multiconfigurator/readme.md) übernimmt Geräteliste, Netzquelle und Benachrichtigungen aus der Controller-Konfiguration und lädt das Script über den Helfer auf den Dashboard-Shelly (Script-Name `zd`). Updates laufen ebenso.

### Von Hand über die Shelly-Weboberfläche

1. [`zendash_watch_mini.js`](zendash_watch_mini.js) herunterladen. Nur die minifizierte Fassung passt in den Shelly.
2. Block `let CONFIG = { ... };` anpassen ([Konfiguration](#konfiguration)).
3. Weboberfläche des Dashboard-Shellys → **Scripts**. Andere Scripte stoppen und löschen.
4. Neues Script anlegen („Create script“ bzw. „Add script“), Name z. B. `zd`, Code einfügen, **Save**, **Start**.
5. **„Run on startup“** einschalten.

### Für Fortgeschrittene: mit `deploy.cmd`

Im Ordner [Deploy](Deploy):

1. **`myconfig.js` selbst anlegen** (nicht im Repository, steht in `.gitignore`). Inhalt: nur der `let CONFIG = { ... };`-Block, z. B. über „💾 Nur CONFIG-Block speichern“ im [Configurator](../Multiconfigurator/readme.md#die-funktionen-im-ergebnis-schritt).
2. In `deploy.cmd` `SHELLY_IP` und `SKRIPTNAME` (Standard `zd`) eintragen.
3. `deploy.cmd` starten.

> **Wichtig:** `deploy.cmd` nimmt immer den CONFIG-Block aus `myconfig.js`; Änderungen in `zendash_watch_src.js` werden überschrieben. Ergebnis: `Deploy\upload_mini.js` (in `.gitignore`).

### Nach dem Start

Das Log zeigt eine Übersicht:

```text
--------------------------------
zenDash-API + Watchdog v4.6.0 (Dashboard/Proxy ab v5.0.0)
Module     : API AN | Watchdog AN
Geraete    : SF2400[W] SF800[W]
Watchdog   : alle 120 s, Offline-Alarm nach 10 min
Nachrichten: SIGNAL -> callmebot | Debug: AUS
--------------------------------
```

`[W]` = vom Watchdog überwacht. Bei eingeschalteten Nachrichten kommt zusätzlich **„✅ zenDash/Watchdog v… gestartet“** – damit ist der Nachrichtenweg geprüft.

---

## Konfiguration

Alle Einstellungen stehen im Block `let CONFIG = { ... }` oben im Script. Mit dem Configurator ist hier nichts von Hand zu ändern.

### Geräte (`devices`)

**Dieselben Speicher wie im Controller, in derselben Reihenfolge** – das erste Gerät ist im Controller „Gerät 0“.

```js
devices: [
  {
    ip: "<IP-Speicher>",
    label: "SF2400",
    minSoc: 15,
    maxSoc: 100,
    dischargeAllowed: true,
    reverse: true,
    maxInputPower: 1000,
    maxOutput: 800,
    inputLimit: 0,
    watch: true
  },
  // ... weitere Geraete
],
```

| Einstellung | Bedeutung |
| --- | --- |
| `ip` | IP-Adresse des Speichers |
| `label` | Name für Anzeige und Nachrichten; im Morgen-/Abend-Update die ersten 10 Zeichen |
| `minSoc`, `maxSoc`, `maxInputPower`, `maxOutput`, `dischargeAllowed`, `reverse` | wie im Controller; Startwerte und Grenzen im Dashboard |
| `inputLimit` | Ladeleistung aus dem Netz beim Start, normalerweise `0` (im Controller nur über die KVS) |
| `watch` | `true` (Standard): vom Watchdog überwacht. `false`: nur im Dashboard |

Ein aus dem Controller kopiertes `dryRun` wird ignoriert.

### API (`api`)

| Einstellung | Bedeutung | Standard |
| --- | --- | --- |
| `enabled` | Dashboard-Schnittstelle an/aus | `true` |
| `kvsHost` | **IP des Controller-Shellys** (dort liegen die Einstellungen) | – |
| `hysteresis` | nur Anzeige; **gleicher Wert** wie im Controller | `12` |
| `dischargeStartupPower` | kleinster Wert der Fix-Entladung (außer 0); **gleicher Wert** wie im Controller | `40` |
| `gridSource` | Netzmessung: `"remote"` (Shelly Pro 3EM im Netz, meist der Controller-Shelly), `"http_json"` (anderes Messgerät mit JSON), `"local"` (dieser Shelly ist ein Pro 3EM) | `"remote"` |
| `gridSourceIp`, `gridSourceEmId` | bei `"remote"`: IP und Kanal; `gridSourceEmId` auch bei `"local"` | –, `0` |
| `gridSourceUrl`, `gridSourceField`, `gridSourceInvert` | bei `"http_json"`: Adresse, Feld der Gesamtleistung (verschachtelt als Array, z. B. `["StatusSNS","SML","Watt_Summe"]`), Vorzeichen umdrehen | –, `"total_power"`, `false` |
| `pollIntervalSec` | Abfragetakt bei geöffnetem Dashboard in s; unter 4 wird 8 | `8` |

Zum **Einstellen** im Dashboard braucht der Controller `kvsEnabled: true` und `kvsForceReseed: false`. Die **Entlade-Sperre** (`zdmc_dischargeResetMargin`) steht nicht hier, sie wird im [Dashboard](dashboard.md#was-du-einstellen-kannst) eingestellt.

### Watchdog (`watchdog`)

| Einstellung | Bedeutung | Standard |
| --- | --- | --- |
| `enabled` | Watchdog an/aus | `true` |
| `intervalSec` | Prüftakt ohne geöffnetes Dashboard in s (mindestens 60) | `120` |
| `vollSchwelle` / `entladeReset` | Meldung „voll“ ab diesem Ladestand; erneut erst nach Absinken unter `entladeReset` | `99` / `90` |
| `minVoltWarn` / `minVoltReset` | Warnung und [Entladesperre](#entladesperre-bei-unterspannung), wenn eine Zelle darunter fällt (V); erneut erst nach Anstieg über `minVoltReset` | `2.9` / `3.1` |
| `tempWarn` / `tempReset` | Warnung bei Gerätetemperatur darüber (°C); erneut erst nach Absinken unter `tempReset` | `45` / `30` |
| `offlineAlarmMin` | Meldung nach so vielen Minuten ohne Erreichbarkeit (mindestens 1) | `10` |
| `sunriseOffset` / `sunsetOffset` | Verschiebung von Morgen-/Abend-Update gegenüber Sonnenauf-/-untergang in min | `0` / `0` |

Liegt ein Reset-Wert auf der falschen Seite, setzt das Script beim Start: `entladeReset` = `vollSchwelle − 5`, `minVoltReset` = `minVoltWarn + 0,1`, `tempReset` = `tempWarn − 5`.

> Für richtige Sonnenzeiten muss am Shelly der **Standort** eingestellt sein (Einstellungen → Standort bzw. Zeitzone).

### Nachrichten (`notify`)

| Einstellung | Bedeutung | Standard |
| --- | --- | --- |
| `enabled` | Nachrichten an/aus. Im Log erscheinen alle Meldungen immer | `false` |
| `typ` | `"SIGNAL"`, `"WHATSAPP"` oder `"WEBHOOK"` | `"WEBHOOK"` |
| `phone`, `apiKey` | Signal/WhatsApp: Nummer mit Ländervorwahl, CallMeBot-Key | – |
| `webhookUrl` | Webhook: vollständige Adresse | – |
| `maxMessageLength` | längere Nachrichten werden gekürzt; Werte bis 50 werden 900 | `900` |
| `apiEvents` | auch Meldungen zum Auto-Stop beim manuellen Laden | `true` |

Im Controller heißt der Block `signal`; `enabled`, `typ`, `phone`, `apiKey` und `webhookUrl` bedeuten dasselbe. Fehlt `notify`, nutzt das Script einen vorhandenen `signal`-Block.

**Webhook:** POST mit `{"message": "…"}`. In Home Assistant steht der Text in einer Automation mit Webhook-Auslöser unter `{{ trigger.json.message }}`.

### Allgemein

| Einstellung | Bedeutung | Standard |
| --- | --- | --- |
| `httpTimeout` | maximale Wartezeit auf eine Antwort in s (mindestens 3) | `5` |
| `debug` | ausführliches Log ([Fehlersuche](#fehlersuche)) | `false` |

---

## Dashboard

Das Dashboard ist eine Webseite, die ihre Daten von diesem Script holt. Sie läuft über einen Proxy auf PC, NAS, Home Assistant oder Raspberry Pi; für Windows und Mac gibt es ihn als fertiges Programm. Über den Proxy lässt sich zusätzlich ein [Zeitplan](dashboard.md#zeitplan) für das Entladen festlegen (braucht den Watchdog).

👉 **[Dashboard einrichten und bedienen](dashboard.md)** · Schnittstelle für eigene Anbindungen: [API-Beschreibung](API.md)

### Verlauf in ThingSpeak oder ThingsBoard

Der Proxy sendet die Messwerte optional jede Minute an ThingSpeak und/oder ThingsBoard (Zusatzdatei `ts_bridge.py`). Bei offenem Dashboard liest er dessen Abfragen mit. Ohne Dashboard stößt er einen Durchlauf pro Minute an (`status_api?bg=wake`) und holt das Ergebnis ab (`?bg=read`). Ist der Upload aus, fragt er das Script nicht ab.

👉 **[ThingSpeak einrichten](thingspeak.md)** · **[ThingsBoard einrichten](thingsboard.md)**

---

## Nachrichten

| Nachricht | Auslöser |
| --- | --- |
| ✅ zenDash/Watchdog v… gestartet (2/2 ueberwacht) | Start des Scripts |
| 🔋 SF2400 voll (99%) | Ladestand erreicht `vollSchwelle` |
| 🔥 SF800 Temp hoch: 46.2C | Gerätetemperatur über `tempWarn` |
| ♨️ SF800: Heizung an | Heizung eingeschaltet (`heatState` = 1); erneut erst nach 30 min durchgehend aus |
| ⚠️ SF800 Zelle BO1234… nur 2.85V | Zelle unter `minVoltWarn`, mit Seriennummer des Akkupacks |
| ⛔ SF800: Entladen gesperrt wegen Unterschreitung minVol (2.85V) | direkt danach: [Entladesperre](#entladesperre-bei-unterspannung) gesetzt; entfällt, wenn Entladen schon aus war |
| ❌ SF800: nicht erreichbar seit 10 min | Speicher antwortet nicht |
| ❌ SF800: Report unlesbar seit 10 min | Antwort unvollständig oder unbrauchbar |
| ✅ SF800: wieder erreichbar | nach einer der beiden vorigen Meldungen |
| ⚠️ SF800 seit 20 Tagen nicht voll | einmal täglich beim Morgen-Update geprüft ([Letzte Vollladung](#letzte-vollladung)) |
| 🌅 Morgen-Update / 🌇 Abend-Update | Sonnenauf-/-untergang; je überwachtem Gerät eine Zeile, z. B. `SF800: 55%, Hub 15.8C, Pack 12C, 3.21V` (Ladestand, Gerätetemperatur, kühlstes Akkupack, niedrigste Zellspannung). `n/a` = keine aktuellen Werte |
| ✅ SF2400: manuelles Laden beendet (voll) … | Auto-Stop erfolgreich (`apiEvents: true`) |
| ⚠️ SF2400: Auto-Stop fehlgeschlagen … | Einstellungen konnten nicht zurückgesetzt werden – im Dashboard prüfen |

- Jede Warnung kommt **einmal** und erst nach Normalisierung des Werts erneut.
- Versand nacheinander; höchstens 5 warten, sonst fällt die älteste weg (Log: „Nachrichten-Warteschlange voll“).
- Das Morgen-/Abend-Update dient auch als Lebenszeichen: Bleibt es aus, läuft das Script vermutlich nicht.

---

## Manuelles Laden und Auto-Stop

Im Dashboard lässt sich ein Speicher manuell aus dem Netz laden. Das Script schaltet dafür im Controller Entladen und Laden vom Netz für dieses Gerät ab und setzt eine feste Ladeleistung.

**Auto-Stop:** Meldet der Speicher „voll“, beendet das Script das Laden und stellt den vorherigen Zustand wieder her – auch bei geschlossenem Dashboard.

- Der vorherige Zustand liegt nur im Arbeitsspeicher. Nach einem Neustart des Shellys während des Ladens werden Entladen und Laden vom Netz beim Beenden **eingeschaltet**.
- Beenden von Hand im Dashboard ist jederzeit möglich.

---

## Entladesperre bei Unterspannung

Fällt bei einem überwachten Speicher (`watch: true`) die schwächste Zelle unter `minVoltWarn`, setzt der Watchdog im Controller `zdmc_dev{Nummer}_dischargeAllowed = 0` und meldet „⛔ … Entladen gesperrt“. Laden bleibt möglich.

- **Voraussetzungen:** Watchdog an, `api.kvsHost` = IP des Controller-Shellys, Controller mit `kvsEnabled: true`. `api.enabled` ist nicht nötig.
- **Freigabe nur von Hand** mit „Entladen erlaubt“ im [Dashboard](dashboard.md#bedienung), am besten nach dem Nachladen.
- War Entladen schon aus, schreibt der Watchdog nichts und meldet nur die Unterspannung.
- Läuft manuelles Laden, bleibt Entladen nach dessen Ende gesperrt.
- Das Dashboard zeigt bei überwachten Speichern die Sperrschwelle, z. B. „min 3,31 V (Sperre < 2,90 V)“.

---

## Letzte Vollladung

Lithium-Akkus sollten gelegentlich ganz voll werden, damit der Ladestand richtig geschätzt wird. Das Script merkt sich je Speicher das Datum der letzten **echten 100 %**:

- gespeichert höchstens einmal täglich im Controller-Shelly (`zdmc_dev{Nummer}_lastFull`), übersteht Neustarts
- **Dashboard:** „100 %: vor N Tagen“ – grün unter 7 Tagen, gelb bis 20, rot darüber; Antippen zeigt das Datum
- erfasst nur bei Abfrage: überwachte Speicher immer, `watch: false` nur bei geöffnetem Dashboard
- **Watchdog:** einmalige Meldung nach 20 Tagen ohne Vollladung; ohne gespeichertes Datum keine Meldung

---

## Umstieg von den alten Scripten

Von zenDash-API 2.x und AkkuVolt-Watchdog 1.x:

1. Umstieg mit dem Configurator: [Umstieg von den alten Einzelscripten](../Multiconfigurator/readme.md#umstieg-von-den-alten-einzelscripten).
2. Alte Scripte **stoppen und „Run on startup“ ausschalten** (oder löschen), sonst kommen Meldungen doppelt.
3. Dashboard: neue Script-Nummer im Proxy unter `/setup` eintragen.

---

## Script auf einen anderen Shelly umziehen

Der Watchdog legt auf seinem Shelly zwei Zeitpläne für das Morgen- und Abend-Update an. Sie gehören zum **Shelly** und bleiben nach Stoppen, Löschen oder Umzug des Scripts bestehen. Zeigt ein alter Zeitplan auf die Script-Nummer eines anderen Scripts (z. B. Controller), bricht dieses mit `ReferenceError: "sendAstroStatus" is not defined` ab.

Auf dem **alten** Shelly:

1. Script stoppen und „Run on startup“ ausschalten bzw. löschen.
2. `http://<IP-alter-Shelly>/rpc/Schedule.List` öffnen. Einträge mit `sendAstroStatus` im Feld `code` stammen vom Watchdog.
3. Diese löschen: Weboberfläche → **Zeitpläne** oder `http://<IP-alter-Shelly>/rpc/Schedule.Delete?id=<id>`.
4. Läuft dort der Controller, ihn neu starten.

Auf dem neuen Shelly legt das Script seine Zeitpläne selbst an.

---

## Speicherbedarf

Ein Shelly-Script hat etwa **25 kB** Arbeitsspeicher. Gemessen mit zwei Speichern (Version 3.1):

| | Ruhezustand | Spitze |
| --- | --- | --- |
| Dashboard geschlossen | ca. 13,5 kB | ca. 17,8 kB |
| Dashboard geöffnet | ca. 13,5 kB | ca. 17,7–18,0 kB |

Seit Version 3.4 liegt die Grundlast etwa 0,9 kB niedriger; in der Spitze bleiben gut **7 kB** frei. Nachmessen: „🔍 Speicher prüfen“ im [Configurator](../Multiconfigurator/readme.md#speicher-eines-shelly-prüfen).

---

## Fehlersuche

### Debug-Ausgabe

`debug: true` setzen und Script neu starten (oder im Configurator beim Update „Debug-Ausgaben“ anhaken). Zusätzlich im Log:

- Aufrufe der Dashboard-Schnittstelle mit Werten
- Schreibvorgänge in die Controller-Einstellungen mit Ergebnis
- Beginn und Ende des manuellen Ladens, Wechsel zwischen schnellem Takt und Ruhezustand
- Versand jeder Nachricht, Speicherbelegung
- je Watchdog-Runde eine Zeile je Speicher mit allen Akkupacks:

    ```text
    [DEBUG] SF800: SoC 91%, 26.0C | Packs: CO1234…:91%/3.31V, BO5678…:91%/3.31V
    ```

Danach wieder ausschalten. Mitschneiden: „Log aufzeichnen“ im [Configurator](../Multiconfigurator/readme.md#log-aufzeichnen).

### Häufige Probleme

| Problem | Ursache / Lösung |
| --- | --- |
| Im Log steht ein anderer Nachrichten-Typ als eingestellt | Änderungen gelten erst nach Neustart (Stop → Start). Bei `deploy.cmd`: Einstellung in `myconfig.js` ändern. `notify:` darf nur einmal vorkommen |
| Keine Nachrichten | Banner-Zeile „Nachrichten“ prüfen: `aus` = `notify.enabled` ist `false` oder `typ` unbekannt (dann WARNUNG darüber). Signal/WhatsApp: Nummer mit Ländervorwahl und API-Key prüfen. Webhook: Adresse vom Shelly aus erreichbar? `debug: true` zeigt jeden Versand |
| Jede Nachricht doppelt | alter Watchdog läuft noch – stoppen, „Run on startup“ aus |
| Dashboard zeigt Verbindungsfehler | Script läuft? IP **und** Script-Nummer im Proxy unter `/setup`? `api.enabled: true`? Siehe [Dashboard – Wenn es nicht klappt](dashboard.md#wenn-es-nicht-klappt) |
| Dashboard zeigt nur Standardwerte, Änderungen wirken nicht | Controller-Einstellungen nicht erreichbar: `api.kvsHost`, `kvsEnabled: true` im Controller, kein Passwortschutz am Controller-Shelly. Mit `debug: true` im Log `KVS NICHT lesbar` bzw. `KVS.Set … -> FEHLER` |
| „Report unlesbar“ | Antwort des Speichers unvollständig; verschwindet meist von selbst. Dauerhaft: evtl. neues Datenformat nach Firmware-Update – [Issue](https://github.com/surfer1264/Zendure-Stuff/issues) mit der Antwort von `http://<IP-Speicher>/properties/report` anlegen (Seriennummern entfernen) |
| Morgen-/Abend-Update zur falschen Zeit oder gar nicht | Standort und Zeitzone am Shelly prüfen |
| Controller oder anderes Script stoppt morgens/abends mit `ReferenceError: "sendAstroStatus" is not defined` | alte Zeitpläne eines früheren Watchdogs, siehe [Script auf einen anderen Shelly umziehen](#script-auf-einen-anderen-shelly-umziehen) |

---

## Download

**Ansehen** öffnet die Datei auf GitHub, **Download** liefert die Datei. Zeigt der Browser nur Text: Rechtsklick → „Link speichern unter …“.

| Datei | Wofür | Links |
| --- | --- | --- |
| `zendash_watch_mini.js` | zum Hochladen auf den Dashboard-Shelly | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) |
| `zendash_watch_src.js` | lesbare Quellfassung | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) |
| `zendure_proxy.py` | Proxy für das Dashboard | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py) |
| `zendure-dashboard-neu.html` | Dashboard-Seite | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendure-dashboard-neu.html) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure-dashboard-neu.html) |
| `ts_bridge.py` | Brücke zu ThingSpeak/ThingsBoard | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/ts_bridge.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/ts_bridge.py) |
| `zeitplan.py` | Entlade-Zeitplan (optional) | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zeitplan.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zeitplan.py) |
| `CHANGELOG.md` | Änderungen Shelly-Script | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md) |
| `CHANGELOG_dashboard.md` | Änderungen Dashboard und Proxy | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md) |

Proxy als Programm: [Windows](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-windows.exe) · [macOS (Apple Silicon)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-macos) · [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest)
