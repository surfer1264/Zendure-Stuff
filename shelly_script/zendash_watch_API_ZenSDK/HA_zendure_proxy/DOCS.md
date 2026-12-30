<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/img/kofi2.png" /></a>

# Zendure Dashboard Proxy – Bedienung

Die App stellt das Zendure-Dashboard im Heimnetz bereit und holt die Daten vom
Dashboard-Shelly (zenDash-API + Watchdog). Optional sendet sie die Messwerte jede
Minute an ThingSpeak und/oder ThingsBoard.

## Erste Einrichtung

1. App starten, dann **„Web-UI öffnen“** (oder `http://<ha-ip>:8000/`).
2. Auf der Einrichtungsseite eintragen:
   - **Shelly-IP** des Dashboard-Shelly (nicht des Controller-Shelly)
   - **Script-ID** des API-Scripts (in der Shelly-Weboberfläche unter *Scripts*, Name `zd`)
3. **„Speichern & testen“** – bei Erfolg geht es direkt zum Dashboard.

Empfohlen auf der Seite *Info* der App: **„Beim Booten starten“** und **„Watchdog“** einschalten.

## Seiten der App

| Adresse | Inhalt |
|---|---|
| `http://<ha-ip>:8000/` | Dashboard (neues Design mit Gerätekarten und Energiefluss, ab 4.0.0) |
| `http://<ha-ip>:8000/zeitplan` | Zeitplan: Lade- und Entladefenster für alle Geräte festlegen (ab 5.5.0, Laden ab 6.2.0), Reserve je Monat (ab 6.4.0) |
| `http://<ha-ip>:8000/setup` | Shellys einrichten: Dashboard-Shelly (IP, Script-ID), Einspeisung, Shellys im Netz suchen (ab 9.2.0) |
| `http://<ha-ip>:8000/thingspeak` | ThingSpeak-Upload einrichten |
| `http://<ha-ip>:8000/thingsboard` | ThingsBoard-Upload einrichten, Werte auswählen, Speicherverbrauch abschätzen |
| `http://<ha-ip>:8000/statistik` | Berichtsstatistik: Log des Controllers mitschreiben und jede Nacht auswerten (ab 8.10.0), siehe unten |
| `http://<ha-ip>:8000/bericht_zendure` | Bericht der Log-Auswertung (`bericht.html` aus `analyse.py`), siehe unten |

Änderungen auf diesen Seiten wirken sofort – kein Neustart nötig.
Das klassische Dashboard ist seit 5.5.0 entfernt; `/klassisch` führt auf die Startseite.

Der **Zeitplan** läuft in der App und richtet sich nach der Zeitzone von Home Assistant.
Er schaltet nur, solange die App läuft. Anleitung:
[Zeitplan](https://surfer1264.github.io/Zendure-Stuff/zendash_watch_API_ZenSDK/dashboard/#zeitplan)

Über **„Web-UI öffnen“** erreichst du dieselben Seiten über die Links im Fuß des
Dashboards (**„Cloud-Upload einrichten: ThingSpeak · ThingsBoard“**) und über
das Menü **Ansicht → Shellys einrichten** (ab 9.2.0). Die Suche nach Shellys
durchsucht das Netz des Dashboard-Shellys; ist noch keiner eingetragen, kann im
Feld **Netz** das Heimnetz eingetragen werden (die App selbst liegt in einem
Docker-Netz).

## Cloud-Upload

- **ThingSpeak:** ein Channel pro Speicher, Write-API-Key je Channel.
  Anleitung: [ThingSpeak-Upload](https://surfer1264.github.io/Zendure-Stuff/zendash_watch_API_ZenSDK/thingspeak/)
- **ThingsBoard:** ein Gerät pro Speicher plus ein Gerät „Netz“, Access Token je Gerät.
  Die Werte je Speicher sind auf `/thingsboard` per Häkchen wählbar.
  Anleitung: [ThingsBoard-Upload](https://surfer1264.github.io/Zendure-Stuff/zendash_watch_API_ZenSDK/thingsboard/)

Die App braucht dafür Internetzugang zum jeweiligen Dienst, der Shelly nicht.

## Berichtsstatistik und Bericht der Log-Auswertung

Ab 8.10.0 erstellt die App den Bericht selbst. Im Dashboard unter **Ansicht → Berichtsstatistik**
den Schalter einschalten. Dann:

- schreibt die App das Log des Controller-Shellys mit (am Controller muss „WebSocket debug“ an sein,
  die Seite schaltet es auf Knopfdruck ein),
- wertet sie jede Nacht um 00:20 aus, dazu gibt es den Knopf „Jetzt auswerten“,
- legt alles in `/data/statistik` ab und löscht Logs nach 60 Tagen; die Tageswerte bleiben dauerhaft im Bericht (`archiv`, ab 9.3.0).

Der Bericht erscheint unter `/bericht_zendure` und im Fuß des Dashboards als „Bericht“ neben „Diagnose“.

Wer die Auswertung lieber auf einem Rechner laufen lässt, lässt den Schalter aus und legt die fertige
`bericht.html` wie bisher nach `/share/zendure/bericht.html` (z. B. über die Samba-Freigabe „share“).
Ist die Statistik an und hat schon einen Bericht, zeigt die App diesen.

### Einstellungen der Auswertung ändern

Meist nicht nötig: Ohne eigene Datei gelten die Standardwerte, das Leistungslimit für die Regelgüte kommt aus
`maxOutput` deiner Speicher. Eigene Werte stehen in `/data/statistik/analyse_config_local.json`. Die App legt diese
Datei nicht selbst an. Es reichen die Werte, die abweichen sollen, z. B. `{ "BAND_W": 30 }`. Alle Einstellungen:
[Easy Statistik](https://surfer1264.github.io/Zendure-Stuff/stat/auswertung/#einstellungen).

`/data` ist der interne Ordner der App, über Samba oder den File Editor nicht erreichbar. Es geht über ein Terminal
mit Zugriff auf Docker, z. B. die App „Advanced SSH & Web Terminal“ mit ausgeschaltetem „Protection mode“:

```
docker ps --format '{{.Names}}' | grep zendure_proxy
docker exec -it <Name aus der ersten Zeile> vi /data/statistik/analyse_config_local.json
```

Danach „Protection mode“ wieder einschalten und auf der Seite Berichtsstatistik **Jetzt auswerten** drücken.
`geraete_konfig.json` und den Ordner `archiv` dort nicht ändern oder löschen.

## Wo die Einstellungen liegen

Alles liegt im dauerhaften Speicher der App (`/data`): Shelly-IP, Script-ID,
ThingSpeak-Keys und ThingsBoard-Tokens. Das übersteht Neustarts und **Updates**.

**Nicht deinstallieren**, um zu aktualisieren – das löscht `/data`, danach muss alles
neu eingetragen werden.

## Protokoll

Der Reiter *Protokoll* zeigt (Start mit `-q`, ohne einzelne Anfragen):

- **Startmeldung** mit den Versionen von Proxy, `zeitplan.py` und `ts_bridge.py`
- **Fehler** beim Zugriff auf den Shelly
- **Zeitplan** `[zeitplan]`: Plan, Wechsel, jedes Schalten (Entladen, Fix-Leistung, Laden), ab 6.4.0 auch die minSoc-Reserve
- **Bedienung** `[dashboard]` (ab 6.3.0): jede Änderung über das Dashboard, z. B.
  `SF800: Manuelles Laden gestartet (800 W)`, `Sollwert -10 W`, `SF2400: Reserve 25 %`,
  dazu Einrichtung, Cloud-Einstellungen und Einspeisung gespeichert. Ohne Adressen und Schlüssel.

Uploads zu ThingSpeak und ThingsBoard stehen nur bei Fehlern drin.
Ob Werte ankommen, siehst du direkt in ThingSpeak bzw. ThingsBoard – oder oben auf
der Seite `/thingsboard` („Heute gesendet …“).

## Häufige Probleme

| Problem | Lösung |
|---|---|
| Statt des Dashboards erscheint die Einrichtungsseite | App wurde neu installiert – Shelly-IP und Script-ID erneut eintragen |
| „Shelly nicht erreichbar“ | IP prüfen; Test im Browser: `http://<shelly-ip>/script/<id>/status_api` |
| Antwort falsch / Status 404 | Falsche Script-ID |
| Shelly aus der App nicht erreichbar, obwohl IP stimmt | Getrennte Netzsegmente: in der Netzwerk-Einstellung der App auf Host-Netzwerk umstellen |
| Nach einem Update fehlt eine neue Funktion | Update wurde nicht neu gebaut – im App-Store über ⋮ „Nach Updates suchen“ und **Aktualisieren** |

## Sicherheit

Dashboard und Einrichtungsseiten haben **keinen Passwortschutz**. Jeder im Heimnetz
kann Einstellungen ändern. Port 8000 **nie** per Portweiterleitung ins Internet freigeben.

## Links

- [Projekt auf GitHub](https://github.com/surfer1264/Zendure-Stuff)
- [Dokumentation](https://surfer1264.github.io/Zendure-Stuff/)
- [Live-Dashboard](https://surfer1264.github.io/Zendure-Stuff/zendash_watch_API_ZenSDK/dashboard/)
- [Installation dieser App (für Fortgeschrittene)](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md)
- [Fehler melden / Fragen](https://github.com/surfer1264/Zendure-Stuff/issues)
