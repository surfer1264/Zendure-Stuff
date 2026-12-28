# Konzept: Shellys einrichten auf einer Seite (`/setup`)

Stand 28.12.2026. Gebaut in Dashboard und Proxy 9.2.0, Test `zeitplan_tests/test_shelly_setup.py`. Am 28.12.2026 im Heimnetz getestet, funktioniert. Offen: Dauer und Last der Suche auf der DiskStation messen. Arbeitspapier, nicht Teil der Nutzer-Doku (auf der Doku-Seite ausgeschlossen über `konzept_*.md`).

## Warum

Die Shellys werden heute an zwei Stellen eingerichtet:

- **`/setup`**: nur der Dashboard-Shelly (IP, Script-ID). Die Seite gibt es nur auf Deutsch und nur dunkel, sie hat eigenes CSS und nicht das Design der anderen Proxy-Seiten.
- **Dashboard → Menü „Ansicht“ → Einspeisung**: ein Schalter, ein Name, bis zu zwei IP-Adressen. Die Leistungen werden zusammengezählt und im Energiefluss als ein Knoten gezeigt.

Die IP-Adressen muss der Nutzer selbst heraussuchen. Eine Gerätesuche gibt es in der Suite nicht.

Ziel: Alle Shellys an einer Stelle einrichten, mit Suche und Übernahme per Klick, bis zu vier Einspeise-Shellys.

## Entscheidungen (28.12.2026)

| Nr. | Frage | Entscheidung |
|---|---|---|
| 1 | Ein Knoten oder je Shelly einer im Energiefluss | **Ein gemeinsamer Knoten** mit der Summe wie heute, nur mit bis zu 4 Shellys |
| 2 | Wie suchen | **HTTP-Abfrage aller Adressen im /24-Netz des Dashboard-Shellys**, kein mDNS |
| 3 | Trefferliste | Name, Typ, IP, Leistungsfeld, aktuelle Leistung, Knopf „Übernehmen“. Shellys ohne Leistungsmessung **ausgegraut**. **Keine Kanalwahl** |
| 4 | Dashboard-Shelly mit suchen | **Ja**, Treffer mit laufendem zendash-Script erkennen, IP und Script-ID per Klick übernehmen |
| 5 | Menü „Ansicht“ | Eingabefelder entfallen, stattdessen Link auf `/setup`. **Schalter für die Anzeige bleibt**. Der Link „IP / Script-ID ändern“ in der Fußzeile entfällt |
| 6 | Design `/setup` | An das Standard-Design der Proxy-Seiten anpassen (hell/dunkel, DE/EN/FR, Knopfrollen aus CLAUDE.md) |
| 7 | Vorgehen | Erst dieses Konzept, dann Einbau in einem Schritt |
| 8 | Weg zu `/setup` | **Neuer Menüeintrag „Shellys einrichten“** im Dashboard |
| 9 | Ohne Dashboard-Shelly | Seite geht **wie bisher von selbst auf**, IP und Script-ID **von Hand eintragbar** |
| 10 | Auslösen der Suche | **Nur von Hand** über den Knopf „Suchen“, nie automatisch |

## Seite `/setup`

Eine Seite, zwei Karten, darunter die Suche:

```
┌ Dashboard-Shelly ───────────────────────────────┐
│ IP-Adresse  [192.168.x.x    ]  Script-ID [ 1 ]  │
│ [Speichern & testen]                            │
└─────────────────────────────────────────────────┘
┌ Einspeisung im Energiefluss ────────────────────┐
│ Anzeige im Energiefluss          (●  ) an/aus   │
│ Name im Energiefluss  [Balkonkraftwerk     ]    │
│ Shelly 1  [192.168.x.x ]  Plus Plug S · 312 W  ✕│
│ Shelly 2  [            ]                        │
│ Shelly 3  [            ]                        │
│ Shelly 4  [            ]                        │
│ [Speichern & testen]                            │
└─────────────────────────────────────────────────┘
┌ Shellys im Netz suchen ─────────────────────────┐
│ Netz 192.168.x.0/24      [Suchen]               │
│ Name        Typ          IP     Feld      W     │
│ Balkon      Plus Plug S  …  switch:0  312  [Übernehmen]
│ Zähler      Pro 3EM      …  em:0      –    [Übernehmen]
│ Flurlicht   Plus 1       …  –         –    (ausgegraut)
│ Dashboard   Plus 1PM     …  Script 1       [Als Dashboard-Shelly]
└─────────────────────────────────────────────────┘
```

- **Schalter und Name** gelten für den gemeinsamen Knoten (Entscheidung 1). Der Schalter auf `/setup` und der Schalter in „Ansicht“ sind derselbe Wert (`aktiv`).
- **Hinter jeder belegten Zeile** steht nach dem Speichern oder nach einer Übernahme, was der Proxy erkannt hat: Typ und aktuelle Leistung. Antwortet ein Shelly nicht, steht dort der Fehler (wie heute „nicht erreichbar“, „liefert keine Leistung“).
- **✕** leert die Zeile. Die übrigen Zeilen rücken nicht nach, damit sich die Nummern nicht verschieben.
- **Gespeichert wird je Karte.** Die Karte Dashboard-Shelly speichert wie heute über `POST /setup`, die Karte Einspeisung über `POST /einspeisung`. Ein Fehler in der einen Karte blockiert die andere nicht.
- **Erstes Einrichten (Entscheidung 9):** Ist noch kein Dashboard-Shelly eingetragen, geht die Seite wie bisher von selbst auf (Aufruf von `/` liefert `/setup`). IP und Script-ID lassen sich wie heute von Hand eintragen und mit „Speichern & testen“ speichern; die Suche ist nur ein zusätzliches Angebot darunter. Die Karte Einspeisung erscheint erst, wenn der Dashboard-Shelly eingerichtet ist.
- **Links:** „← zurück zum Dashboard“ oben (nur wenn eingerichtet), alle Pfade relativ (HA-Ingress).

## Gerätesuche

### Welches Netz

- Das /24-Netz der eingetragenen IP des Dashboard-Shellys (Entscheidung 2), z. B. `192.168.178.0/24`.
- **Noch kein Dashboard-Shelly eingetragen:** das /24-Netz des Proxys selbst (Ziel-Adresse der eigenen Route ins LAN, ermittelt über einen UDP-Socket ohne Senden). Liegt der Proxy in einem Docker-Netz (`172.16.0.0/12` ohne Treffer, z. B. HA-Add-on ohne Host-Netz), kann der Nutzer das Netz im Feld „Netz“ selbst eintragen.
- **Nur private Netze** (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), immer genau /24. Andere Eingaben lehnt der Proxy ab. So bleibt die Suche im Heimnetz und kann nicht für fremde Netze missbraucht werden.

### Ablauf im Proxy

1. Für jede der 254 Adressen `GET http://<ip>/shelly`, Zeitlimit 1,0 s, höchstens 32 gleichzeitig (Threads, nur Standardbibliothek). Dauer etwa 8–10 s im schlechtesten Fall.
2. Antwortet die Adresse mit gültigem JSON, ist es ein Shelly:
   - **Gen2 und neuer** (`gen` ≥ 2): Name `name`, Typ `app` bzw. `model`, `auth_en` gesetzt = passwortgeschützt.
   - **Gen1** (kein `gen`, aber `type`): Typ aus `type`, Name aus `/settings` → `name` (eine Anfrage mehr), `auth` gesetzt = passwortgeschützt.
3. Für jeden Treffer ohne Passwort die Leistung mit der vorhandenen Funktion `_einsp_abfrage()` lesen. Sie liefert auch, welches Feld gegriffen hat (neu zurückgeben: `switch:0.apower`, `pm1:0.apower`, `em1:0.act_power`, `em:0.total_act_power`, `cover:0.apower`, Gen1 `meters[0]` / `emeters`).
4. **Dashboard-Shelly erkennen** (nur Gen2+): `Script.List` lesen, für jedes laufende Script `GET /script/<id>/config_api` mit derselben Prüfung wie `test_shelly()`. Passt es, erscheint der Treffer mit Knopf „Als Dashboard-Shelly“ und der Script-ID.
5. Ergebnis als Liste zurückgeben, sortiert nach IP.

Die Suche läuft **nur auf Knopfdruck** (Entscheidung 10): nie im Hintergrund, nicht beim Öffnen der Seite, auch nicht beim ersten Einrichten. Ein zweiter Klick während einer laufenden Suche startet keine zweite Suche, sondern wartet auf dieselbe (ein Lock, Ergebnis 60 s zwischengespeichert).

### Trefferliste

| Spalte | Inhalt |
|---|---|
| Name | Name aus der Shelly-App, sonst leer |
| Typ | z. B. „Plus Plug S“, „Pro 3EM“, „Plug S (Gen1)“ |
| IP | Adresse, als Link auf die Shelly-Webseite (neuer Tab) |
| Feld | Leistungsfeld, z. B. `switch:0`; beim Dashboard-Shelly „Script 1“ |
| Leistung | aktuelle Leistung in W (Betrag, wie im Energiefluss) |
| Aktion | „Übernehmen“ (trägt in die erste freie Zeile Shelly 1–4 ein), beim Dashboard-Shelly „Als Dashboard-Shelly“ |

- **Ausgegraut, ohne Knopf:** Shelly ohne Leistungsmessung (Hinweis „keine Leistungsmessung“) und Shelly mit Passwort (Hinweis „Passwortgeschützt, wird nicht unterstützt“).
- **Schon eingetragen:** Knopf ersetzt durch „eingetragen als Shelly 2“.
- **Alle vier Zeilen belegt:** „Übernehmen“ ist gesperrt mit Hinweis „Alle 4 Plätze belegt“.
- „Übernehmen“ trägt nur ein, **gespeichert wird erst mit „Speichern & testen“** der Karte. So kann der Nutzer mehrere übernehmen und einmal speichern.
- Keine Kanalwahl (Entscheidung 3). Mehrkanal-Geräte zählen wie heute: Kanal 0, beim 3EM die Summe der Phasen. In der Trefferliste steht bei solchen Geräten „Kanal 0“ bzw. „Summe 3 Phasen“, damit klar ist, was gezählt wird.

## Daten und Schnittstellen

### `zendure_einspeisung_config.json`

Format bleibt gleich, nur bis zu vier Adressen:

```json
{"aktiv": true, "name": "Balkonkraftwerk", "ips": ["<IP-1>", "<IP-2>", "<IP-3>"]}
```

- `EINSP_MAX_QUELLEN` von 2 auf 4. Mehr ändert sich am Format nicht, alte Dateien gelten unverändert weiter. **Keine Umstellung nötig.**
- Damit die Zeilennummern bei ✕ stehen bleiben, schickt die Seite leere Einträge mit. Gespeichert werden weiter nur die belegten Adressen in Reihenfolge, beim Laden füllt die Seite von oben auf. (Lücken überleben das Speichern also nicht, das ist gewollt einfach.)

### Neue und geänderte Endpunkte

| Endpunkt | Neu/geändert | Inhalt |
|---|---|---|
| `GET /setup` | geändert | neue Seite, eingebettet als String wie heute (EXE-Bau braucht keine zusätzliche Datei) |
| `POST /setup` | unverändert | Dashboard-Shelly speichern |
| `GET /einspeisung` | erweitert | zusätzlich je Adresse Typ, Feld und Leistung (`quellen: [{ip, typ, feld, w}]`), damit `/setup` die Zeilen beschriften kann |
| `POST /einspeisung` | unverändert | bis zu 4 Adressen statt 2 |
| `POST /setup/suche` | neu | Body `{"netz": "192.168.x.0"}` (optional), Antwort `{netz, dauer_s, treffer: [...]}` |

`POST` statt `GET` für die Suche, damit sie nicht schon beim Vorabladen eines Links durch den Browser startet.

## Dashboard (`zendure-dashboard-neu.html`)

- **Menü „Ansicht“:** Formular `feedForm` (Name, IP 1, IP 2, Speichern) entfällt. Unter dem Schalter steht ein Link „Einspeisung einrichten“ auf `setup#einspeisung`. Der Schalter `feedToggle` bleibt und speichert wie heute.
- Die Zeile mit dem Schalter erscheint wie heute nur, wenn mindestens eine Adresse eingetragen ist. Ist keine eingetragen, steht dort nur der Link.
- **Fußzeile:** „Dashboard-Shelly: IP / Script-ID ändern“ entfällt (Entscheidung 5). Ein Weg zu `/setup` bleibt über den Link in „Ansicht“. Neuer Menüeintrag „Shellys einrichten“ auf `setup` (Entscheidung 8), damit auch ohne Einspeisung ein Weg zum Dashboard-Shelly da ist.
- **Energiefluss:** unverändert ein Knoten. Der Untertitel „{n} von {m} offline“ gilt nun für bis zu 4.
- Nicht mehr gebrauchte Texte (`feedIp1`, `feedIp2`, `feedSave`, `feedSaved…`, `feedTesting`, `feedErr…`, `shellySetup`, `shellySetupLink`) aus DE/EN/FR entfernen, sobald sie nirgends mehr verwendet werden.

## Design `/setup`

Nach den Regeln „Design der Proxy-Seiten“ in `CLAUDE.md`, Vorbild `statistik.py`:

- Farben über die CSS-Variablen (`--bg`, `--surface`, `--surface-2`, `--text`, `--text-muted`, `--teal-text`, `--alert-text`), `data-theme` aus `localStorage` (`zendash_b_theme`) bzw. Systemeinstellung, Sprache aus `zendash_lang` bzw. Browser. Gleiche Schrift wie die anderen Seiten.
- Knöpfe: „Speichern & testen“ je Karte = Hauptaktion (`.btn`), „Suchen“ = Hauptaktion der Suchkarte, „Übernehmen“/„Als Dashboard-Shelly“ = Nebenaktion (`.btn.sec`), ✕ = Löschen (`.btn.del`), Anzeige an/aus = Schalter (`.sw-btn`, `role="switch"`).
- Trefferliste als Tabelle, auf schmalen Bildschirmen als Karten untereinander.
- Kontraste in hell und dunkel nachrechnen (4,5:1 Schrift, 3:1 Bedienelemente), Bildschirmfotos beider Modi mit Edge headless.
- Texte DE/EN/FR im Script der Seite, wie bei `statistik.py`.

## Rund herum

- **Version:** Dashboard und Proxy 9.2.0 (neue Funktion). Eintrag in `CHANGELOG_dashboard.md`, HA-App `config.yaml` + `HA_zendure_proxy/CHANGELOG.md`.
- **Kopien gleich halten:** `HA_zendure_proxy/zendure_proxy.py`, `HA_zendure_proxy/` Dashboard-HTML, Synology-Paket (baut aus den Quellen, prüfen, ob `build_spk.py` etwas Neues braucht – voraussichtlich nicht, da alles eingebettet ist).
- **Doku DE/EN/FR:** `dashboard*.md` (Einspeisung, Einrichtung), `Synology_zendure_proxy/INSTALLATION*.md` (verweisen auf `/setup`), `doku/proxy_aufbau.md` (neuer Endpunkt, Suche). Bildschirmfotos der Einrichtung, falls vorhanden, erneuern.
- **Shelly-Scripte** (Controller, zendash): nicht betroffen. Kein neuer KVS-Key, kein Speicherbedarf auf dem Shelly.

## Tests

- **Einheit (Python, ohne Netz):** `einspeisung_pruefen()` mit 0–5 Adressen und Lücken, Netzprüfung der Suche (privat ja, öffentlich/anderes Präfix nein), Auswertung von `/shelly`-Antworten Gen1/Gen2 inkl. Passwort, Feldname aus `_einsp_abfrage()`.
- **Mock-Shellys:** kleiner lokaler HTTP-Server mit mehreren Antworten (Plug Gen2, 3EM, Gen1 Plug S, Plus 1 ohne PM, passwortgeschützt, Dashboard-Shelly mit `config_api`), Suche gegen `127.0.0.x` in einem Testmodus. Nur Mock-Adressen, keine echten Geräte.
- **Alte Konfiguration:** bestehende Datei mit 2 Adressen laden, Anzeige im Energiefluss unverändert.
- **Seite:** hell/dunkel, DE/EN/FR, schmal/breit, HA-Ingress-Pfad.
- **Danach im Heimnetz** (durch den Nutzer): Suche im echten Netz, Dauer und Treffer prüfen.

## Offen vor dem Einbau

- Soll die Suche auch Shellys mit Passwort unterstützen (Eingabe des Passworts je Shelly)? Vorschlag: nein, wie bisher; ausgegraut mit Hinweis.
- Reichen 32 gleichzeitige Anfragen auf schwacher Hardware (Synology DS218, Raspberry Pi)? Vor dem Release einmal auf der DiskStation messen, sonst auf 16 senken.
