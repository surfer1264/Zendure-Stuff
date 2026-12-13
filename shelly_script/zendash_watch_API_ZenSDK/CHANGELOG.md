# Changelog Shelly-Script zendash_watch (API + Watchdog)

Es gibt drei Changelogs:

- **Shelly-Script `zendash_watch` (mit API)** – diese Datei
- [Dashboard und Proxy](CHANGELOG_dashboard.md)
- [Home-Assistant-App Dashboard-Proxy](HA_zendure_proxy/CHANGELOG.md)

Ab Dashboard/Proxy 5.0.0 zählt das Script unabhängig von Dashboard und Proxy. Welche Script-Version das Dashboard mindestens braucht, steht in dessen Changelog. Bis 3.5.12 stand alles gemeinsam hier.

## Changelog 4.9.0

**Ziel:** Das Dashboard kann in den technischen Details jedes Akkupack einzeln zeigen.

- **Neues API-Feld `packs`:** je Akkupack `[maxTemp, minVol]` in der Reihenfolge von `packData`, z. B. `[[14,321],[13,321]]`. `maxTemp` in ganzen °C, `minVol` als Rohwert (0,01 V), `0` = Pack schläft, fehlender Wert `null`. Kompakt ohne Schlüssel und ohne Seriennummern. `null`, wenn der Report keine `packData` hat oder das Gerät offline ist.
- Die Werte liest `scanPacks()` ohnehin schon, es kommt keine weitere Auswertung des Reports dazu. `minVol` und `packTempLow` bleiben unverändert.
- `status_api` wird je Pack etwa 10 Byte länger, das mini-Script 89 Byte.
- Geprüft mit den echten Reports aus `CLAUDE.md` (SolarFlow 800 mit 2 Packs, 800 Pro mit 3 Packs, 2400 Pro mit 1 Pack, Report-Version 3 und 4) sowie schlafendem Pack und fehlendem `maxTemp`.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.8.0

**Ziel:** Das Dashboard kann anzeigen, wenn ein Akku gefroren ist.

- **Neues API-Feld `isError`:** Wert `is_error` aus dem Report des Geräts (nicht der Akkupacks), `1` = Fehlerzustand, `null` = Feld fehlt. Gelesen wird nur vor `packData`, wie bei `heatState`.
- Zusammen mit `packTempLow` bei 0 °C oder darunter zeigt das Dashboard (ab 7.3.0) eine Schneeflocke hinter dem Gerätenamen.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.7.2

**Ziel:** Im Morgen- und Abend-Update erscheinen längere Gerätenamen vollständig.

- **Gerätename bis 12 Zeichen:** Das Update kürzt den Namen (`label`) erst nach 12 statt nach 10 Zeichen. Alle anderen Meldungen zeigen ihn wie bisher in voller Länge.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.7.1

**Ziel:** Die Diagnose des Proxys kann die Version des Controllers lesen.

- **`config_api` liefert `kvsHost`:** die Adresse des Controller-Shellys aus `CONFIG.api.kvsHost`, `null` bei lokaler KVS. Der Proxy (ab 7.1.0) fragt dort nur beim Öffnen der Diagnose Version und Zustand des Controller-Scripts ab.
- Sonst keine Änderung, das Script wird nur um wenige Byte größer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.7.0

**Ziel:** Das Dashboard kann zeigen, warum das Entladen gesperrt ist.

- **Wer hat gesperrt?** Das Script merkt sich je Gerät, wer `dischargeAllowed` zuletzt auf 0 gestellt hat, und liefert es in `config_api` als `daBy`: `volt` (Spannungssperre des Watchdogs), `plan` (Zeitplan des Proxys), `dash` (Dashboard), `ext` (anderer Aufrufer, z. B. Home Assistant, oder direkt in die KVS geschrieben).
- **Neuer Parameter `by` für `kvs_set_api`:** Dashboard und Proxy (ab 6.8.0) geben sich damit zu erkennen. Ohne `by` gilt ein Aufruf als `ext`.
- Manuelles Laden ändert den Grund nicht: Endet es und wird der Vorzustand „gesperrt“ wiederhergestellt, gilt wieder der Grund von vorher. Das gilt auch beim Auto-Stop.
- Nur im Speicher, keine zusätzlichen KVS-Schreibzugriffe. Nach einem Neustart ist der Grund bis zum nächsten Schreiben unbekannt. Das Script wird etwa 0,5 kB größer, auf dem Gerät nicht gemessen.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.6.3

**Ziel:** Morgen- und Abend-Update kommen wieder zuverlässig, und die Shelly-App kann den Zeitplan des Watchdog-Shellys wieder laden.

- **Zeitangabe der beiden Astro-Zeitpläne im Format der Shelly-App:** `@sunrise+0h05m * * SUN,MON,TUE,WED,THU,FRI,SAT` statt der Kurzform `@sunrise+5`. Neuere Firmwares legen die Kurzform nicht mehr an, dann fehlten Morgen- und Abend-Update. Die App konnte den Zeitplan mit der Kurzform nicht laden.
- Negative Offsets werden zu z. B. `@sunset-1h15m …`, ein fehlender Offset gilt als 0.
- Bestehende Zeitpläne stellen sich beim nächsten Scriptstart selbst um. Das Script löscht nur seine eigenen Einträge (erkennbar an `sendAstroStatus`) und legt sie neu an. Eigene Zeitpläne aus der App bleiben unberührt.
- Prüfen nach dem Update: `http://<IP-des-Watchdog-Shellys>/rpc/Schedule.List` zeigt zwei Einträge mit `sendAstroStatus`, im Script-Log steht keine Zeile `Fehler Schedule`.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.6.2

**Ziel:** Der Zeitplan im Proxy erkennt, wenn `config_api` nur die CONFIG-Vorgaben liefert, statt sie für den echten Stand zu halten.

- **Neues Feld `kvs` in `config_api`:** `true`, wenn die KVS gelesen wurde, `false`, wenn nicht. Bisher lieferte das Script dann still die CONFIG-Vorgaben („Entladen erlaubt, `inputLimit` 0“). Das passiert vor allem, wenn das Script die KVS über das Netz vom Regel-Shelly liest und das Netz kurz gestört ist.
- Anlass: Bei einem kurzen Netzausfall hielt der Zeitplan (Proxy 6.6.0) eine solche Antwort für „Laden von Hand beendet“ und gab ein Ladefenster ab – das Laden lief dann bis 100 % weiter. Proxy 6.6.1 lässt Antworten mit `kvs: false` aus.
- Sonst keine Änderung. Die Antwort wird 11 Byte länger; Speicherbedarf praktisch unverändert (nicht auf dem Gerät gemessen).

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.6.1

**Ziel:** Im Morgen- und Abend-Update stehen beide Temperaturen im selben Format.

- **Hub-Temperatur in ganzen Grad** wie die Pack-Temperatur: `SF800: 55%, Hub 16C, Pack 12C, 3.21V`. Bisher `Hub 15.8C` mit Nachkommastelle. Die Geräte melden die Temperatur ohnehin nur in ganzen Grad.
- Die Meldung „Temp hoch“ und die Grenzwerte `tempWarn`/`tempReset` bleiben unverändert.
- Kopfkommentar im Script ohne Versionshistorie, die steht nur noch hier.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.6.0

**Ziel:** Im Morgen- und Abend-Update steht auch die Temperatur des kühlsten Akkupacks.

- **Neue Zeile je Speicher:** `SF800: 55%, Hub 15.8C, Pack 12C, 3.21V` – Ladestand, Temperatur des Speichers (`hyperTmp`), Temperatur des kühlsten Packs (kleinster `maxTemp` aller Packs, ganze °C) und kleinste Zellspannung. Bisher: `SF800: 55%, 15.8C, 3.21V`.
- Die beiden Temperaturen sind mit **Hub** und **Pack** beschriftet, damit sie nicht verwechselt werden.
- Schlafen alle Packs (Werte 0), steht bei Pack und Zellspannung `n/a`. Ohne aktuelle Werte bleibt es bei `n/a` für die ganze Zeile.
- Der Wert wurde schon seit 4.3.0 für das Dashboard gelesen (`packTempLow`) – kein zusätzlicher Speicher, nur etwa 14 Zeichen mehr je Zeile.
- Wer die Meldung in Home Assistant o. Ä. per Text auswertet, muss das neue Format berücksichtigen.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.5.1

**Ziel:** Die Speichermessung aus 4.5.0 wieder entfernen – sie zeigt nichts, was die Firmware nicht schon liefert.

- **`status_api`:** Die Felder `mem_used_current` und `mem_max` entfallen wieder. Das Script entspricht damit 4.4.2 und ist wieder gut 0,2 kB kleiner.
- **Warum:** Unter Firmware 1.x und 2.1 zeigt `mem_peak` aus `Script.GetStatus` die echte Spitze; `mem_max` lag nur etwa 0,6 kB darunter. Unter Firmware 2.2 räumt die Firmware den Speicher eines Scripts erst auf, wenn sein Variablenpool voll ist – `mem_used`, `mem_peak` und auch `mem_max` laufen dadurch bis an die 25.200 Byte, danach fällt `mem_used` auf den tatsächlichen Bedarf zurück (gemessen 15,6 kB bei 2 Geräten). Das ist harmlos, das Script läuft weiter. Details in der [API-Referenz](API.md) unter „Betriebsverhalten“.
- Regelverhalten und Dashboard unverändert.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.5.0

- `status_api` lieferte zusätzlich `mem_used_current` und `mem_max` (höchstes `mem_used` seit dem Start). In 4.5.1 wieder entfernt, siehe dort.

## Changelog 4.4.2

**Ziel:** Startmeldung und Standardwert passen zu den getrennten Versionsnummern und zum Controller 5.4.0.

- **Startmeldung:** Im Log steht jetzt „zenDash-API + Watchdog v4.4.2 (Dashboard/Proxy ab v5.0.0)“. Bisher hieß es „Dashboard muss ebenfalls v… sein“ – das stimmt seit Dashboard 5.0.0 nicht mehr, Dashboard und Proxy haben eigene Versionsnummern.
- **Standardwert `api.dischargeStartupPower`:** 40 statt 35, wie `dischargeStartupPower` im Controller ab 5.4.0. Der Wert ist die Untergrenze für die Fix-Entladung im Dashboard (0 oder mindestens dieser Wert). Bestehende Konfigurationen behalten ihren Wert.
- Regelverhalten unverändert.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.4.1

**Ziel:** Das Script läuft wieder auf jeder Shelly-Firmware, auch auf älteren Ständen.

- **Absturz beim Start behoben:** Auf manchen Firmware-Ständen stoppte das Script direkt nach dem Einlesen der KVS-Werte mit `Expecting a function to call, got Number`. Ursache war nicht der Programmcode, sondern die Kurznamen in der minifizierten Datei (seit 02.11.): Der Minifier gab einem Schleifenzähler und dem Rückruf denselben Namen. Ältere Firmware wertet `let` für die ganze Funktion, dort überschrieb der Zähler den Rückruf.
- **Minifier angepasst:** `let`/`const` werden vor dem Kürzen zu `var`. So vergibt der Minifier keine doppelten Namen mehr, die Mini verhält sich auf jeder Firmware gleich. Die Prüfung meldet einen Fehler, falls doch noch `let` im gekürzten Teil steht.
- Programmcode und Verhalten unverändert. Die Mini ist 32 Bytes größer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.4.0

**Ziel:** Melden, wenn die Heizung eines überwachten Geräts einschaltet.

- **Neue Meldung:** „♨️ SF800: Heizung an“, sobald `heatState` auf 1 steht. Sie gilt für alle Geräte, die der Watchdog überwacht, und ist nicht abschaltbar, wie die übrigen Meldungen auch. Bei aktivierten Benachrichtigungen kommt sie also nach dem Update ohne weitere Einstellung.
- **Erneute Meldung:** erst, wenn die Heizung zwischendurch 30 Minuten durchgehend aus war. So löst ein Pendeln zwischen 0 und 1 keine Meldungsserie aus. Das Ausschalten wird nicht gemeldet.
- **Ausfall:** Ist das Gerät nicht erreichbar oder fehlt der Wert, beginnen die 30 Minuten danach neu.
- **Grenzen:** Ohne offenes Dashboard wird nur im Watchdog-Intervall geprüft (`intervalSec`), kurze Heizphasen können dazwischen unbemerkt bleiben. Nach einem Neustart des Scripts kann die Meldung erneut kommen.
- Gemessen mit zwei Geräten: Peak 19.600 Bytes, etwa 5,6 kB Reserve beim Peak (kurzer Messlauf).

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.3.0

**Ziel:** Eine Näherung für die Temperatur der Akkus bereitstellen, auch bei mehreren Packs.

- **status_api:** Je Hub gibt es das neue Feld `packTempLow`, das kühlste Pack in ganzen °C. Das ist der kleinste `maxTemp`-Wert aller Packs. Packs, die als Rohwert 0 melden (keine gültige Messung), zählen nicht; eine Temperatur von 0 °C wird normal gewertet. Fehlt ein Wert oder ist der Hub offline, steht dort `null`.
- **Näherung:** Die Packs melden nur ihren wärmsten Wert, die kälteste Zelle kann also darunter liegen. Als Kälteschutz ist der Wert nicht geeignet.
- Keine zusätzliche Abfrage: Der Wert kommt aus dem ohnehin geholten Report. Gemessen mit zwei Geräten: Peak 19.418 Bytes, etwa 5,8 kB Reserve beim Peak (kurzer Messlauf).

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.2.0

**Ziel:** Den Heizzustand des Geräts für das Dashboard und eigene Anbindungen lesbar machen.

- **status_api:** Je Hub gibt es das neue Feld `heatState` aus dem Report des Geräts (`1` = Heizung an, `0` = aus). Der gleichnamige Wert der Akkupacks wird nicht verwendet. Fehlt das Feld oder ist der Hub offline, steht dort `null`.
- Keine zusätzliche Abfrage: Der Wert kommt aus dem ohnehin geholten Report. Gemessen mit zwei Geräten und KVS-Schreibvorgängen: Peak 19.292 Bytes, in Ruhe 14.756 Bytes belegt, etwa 5,9 kB Reserve beim Peak (kurzer Messlauf, kein Vergleichswert zu 4.1.0).

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.1.0

**Ziel:** Den Offgrid-Modus (`gridOffMode`) für das Dashboard lesbar und schreibbar machen. Das Schreiben auf das Gerät übernimmt das Regel-Script ab 5.3.8.

- **status_api:** Je Hub gibt es das neue Feld `gridOffModeHw`, den am Gerät eingestellten Modus aus dem Report (`0` = EIN, `1` = Öko, `2` = AUS). Fehlt das Feld oder ist der Hub offline, steht dort `null`. Darüber wird auch eine Änderung in der App sichtbar, denn das Regel-Script gleicht sie nicht ab.
- **config_api:** Je Gerät gibt es das neue Feld `gridOffMode` mit dem Wert aus `zdmc_devN_gridOffMode`. Es gibt keinen CONFIG-Default. Fehlt der Key, steht dort `null`.
- **kvs_set_api:** `zdmc_devN_gridOffMode` wird nur mit `0`, `1` oder `2` angenommen. Bei anderen Werten antwortet die API mit `400` und schreibt keinen Key, denn das Regel-Script würde solche Werte stillschweigend verwerfen.
- **Log (mit `debug`):** Die config_api-Zeile zeigt je Gerät zusätzlich `gom=`.

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.0.1

**Ziel:** Kleineres Script auf dem Shelly, Funktion unverändert.

- **Minifiziert mit `--mangle`:** Lokale Namen werden verkürzt, der Code ohne CONFIG-Block ist rund 4 kB kleiner (37,6 → 33,5 kB)
- Der Programmcode belegt auf dem Shelly RAM, die Grundlast sollte deshalb etwas sinken – noch nicht gemessen

Keine Änderung am CONFIG-Block nötig.

## Changelog 4.0.0

- Nur die Versionsnummer, inhaltlich wie 3.5.12. Einmal neu hochladen, damit Configurator und Dashboard 4.0.0 zeigen

Was sich mit 4.0.0 an Dashboard und Proxy geändert hat, steht im [Changelog Dashboard und Proxy](CHANGELOG_dashboard.md).

Keine Änderung am CONFIG-Block nötig.

## Changelog 3.5.12

- **Neu: Entlade-Sperre** (`zdmc_dischargeResetMargin`, ab Regel-Script 5.2.4): Eingabefeld im Dashboard neben dem Sollwert, erlaubt 3 bis (Ladegrenze − Reserve) − 11. Ist dieser Abstand zu klein, ist das Feld gesperrt und es gilt 3. Eine höhere Reserve, die nicht mehr zur Sperre passt, wird mit Meldung abgelehnt. Mit älterem Regel-Script wird der Wert gespeichert, aber nicht ausgewertet
- **Manuelles Laden:** Eine Leiste oben zeigt Start, Ergebnis und Restzeit. Während der Regler die Änderung übernimmt (10 s), ist die Bedienung gesperrt; danach prüft das Dashboard den echten Stand. Behoben: „Manuelles Laden … konnte nicht beendet werden“, obwohl die Werte richtig geschrieben waren
- **Log-Bericht:** Liegt ein Bericht der Log-Auswertung (`bericht.html`) vor, zeigt der Proxy ihn unter `/bericht_zendure`, und im Fuß des Dashboards erscheint der Link „Auswertung: Log-Bericht“. Home Assistant: Datei nach `/share/zendure/bericht.html` legen. Details in der [Dashboard-Doku](dashboard.md)
- Übersicht: die 5 Kacheln stehen ab 1000 px Breite nebeneinander. Hilfetexte überarbeitet, Ladegrenze und Reserve mit Konfigurationsschlüssel (`maxSoc`, `minSoc`). Die Sperrschwelle der Zellspannung steht nur noch bei „Technische Details“
- Das alte Layout `zendure-dashboard-b.html` entfällt, `/b` leitet auf das Dashboard weiter
- Home-Assistant-App bis Version 3.5.12.3

## Changelog 3.5.11

- **Weniger Last bei Cloud-Upload** (ThingSpeak/ThingsBoard) ohne offenes Dashboard: ein Abruf pro Minute statt drei bis vier. Wirkt mit Script und Proxy ab 3.5.11; ältere Kombinationen laufen wie bisher weiter
- Dashboard: Link „Dashboard-Shelly: IP / Script-ID ändern“ im Fuß der Seite, auch in Home Assistant
- Home-Assistant-Companion-App: Links zu ThingSpeak und ThingsBoard öffnen im selben Fenster, vorher kam „401: Unauthorized“
- Home-Assistant-App bis Version 3.5.11.2

## Changelog 3.5.10

- minSoc/maxSoc: Mindestabstand 5 Prozentpunkte wie im Regel-Script ab 5.2.1. Beim Start gilt `minSoc` 10–95 % und `maxSoc` mindestens `minSoc + 5` (vorher `minSoc + 1`)
- config_api: Die Reserve aus der KVS (`zdmc_devN_minSoc`) wird auf 10 … `maxSoc − 5` begrenzt, bevor sie ans Dashboard geht
- Dashboard (beide Layouts): Der Regler für die Reserve endet 5 Prozentpunkte unter der Ladegrenze (kleinerer Wert aus `maxSoc` und `socSet`), vorher 1 Punkt; Versionsnummer 3.5.10
- Passt zum Regel-Script ab 5.2.1; mit älterem Regel-Script funktioniert alles weiter, der Abstand wird dann nur im Dashboard eingehalten
- Home-Assistant-App-Version 3.5.10.0

## Proxy 3.5.9.4 (ohne Änderung am Script)

- ThingsBoard-Upload: neue Werte je Speicher `socLimit` (0 frei, 1 voll, 2 leer), `socSet` (obere Ladegrenze in %) und `minSoc` (untere Entladegrenze in %, aus `minSocHw`), standardmäßig aus. Sie werden nur bei Änderung gesendet, dazu einmal täglich und nach jedem Neustart oder Speichern der Einstellungen
- Home-Assistant-App-Version 3.5.9.4

## Proxy 3.5.9.3 (ohne Änderung am Script)

- ThingsBoard-Upload: Seite `/thingsboard` zeigt die heute gesendeten Datenpunkte und Nachrichten (Zähler im Speicher, beginnt um Mitternacht und bei jedem Proxy-Start neu); die Sendezeilen im Log enthalten den Tagesstand
- Home-Assistant-App-Version 3.5.9.3

## Proxy 3.5.9.2 (ohne Änderung am Script)

- ThingsBoard-Upload: Werte je Speicher auf `/thingsboard` per Häkchen auswählbar, für alle Speicher gemeinsam; gespeichert als `fields` in `zendure_thingsboard_config.json`. Ohne `fields` (ältere Konfiguration) bleiben die bisherigen sieben Werte
- ThingsBoard-Upload: neue Werte `batteryPower` (berechnet `packIn` − `packOut`, + = Akku entlädt, − = Akku lädt) und `offGridPower` (Leistung am Offgrid-Ausgang), standardmäßig aus
- ThingSpeak-Upload unverändert
- Fehlerbehebung Cloud-Upload: Wurde der Upload aus- und gleich wieder eingeschaltet, während gerade gesendet oder abgefragt wurde, lief danach kein Upload mehr bis zum Neustart des Proxys. Jeder Takt-Thread hat jetzt ein eigenes Stopp-Signal
- Home-Assistant-App-Version 3.5.9.2

## Changelog 3.5.9

- Neues Standard-Layout in `zendure-dashboard.html` (im Proxy unter `/`) – gleiche Funktionen, anderer Aufbau: Sperrknopf als deutlich markiertes Schloss, Menü „Ansicht“, Übersicht getrennt in „Jetzt“ und „Regelung“, technische Details (KVS-Schlüssel, IP, Rohcodes) nur auf Wunsch, Status in Klartext, größere Tippflächen, Beschriftungen für Screenreader. Ansichtsgröße, Tag/Nacht und Detailansicht werden gemerkt, „Ansicht zurücksetzen“ im Menü. Der Sperrknopf ändert beim Entsperren seine Breite nicht mehr (vorher verrutschte „Ansicht“ und Klicks gingen daneben). Die Zelle-min-Zeile mit Sperrschwelle steht immer auf einer eigenen Zeile
- Bisheriges Layout als `zendure-dashboard-b.html` weiterhin im Proxy unter `/b`; die exe und die Home-Assistant-App enthalten beide Dateien (HA-App-Version 3.5.9.1)
- Hilfe-Link zeigt auf die Doku-Seite (GitHub Pages) statt auf die Markdown-Datei auf GitHub
- Fußzeile: config_api und status_api sind anklickbar (Rohdaten als JSON im neuen Tab)
- Fußzeile: Links „Cloud-Upload einrichten: ThingSpeak · ThingsBoard“ auf die Einrichtungsseiten des Proxys
- status_api liefert je Hub zusaetzlich `temp` (Geraetetemperatur in ganzen °C aus `hyperTmp`: (hyperTmp - 2731) / 10, gerundet) und `offGrid` (Leistung am Offgrid-Ausgang in W aus `gridOffPower`, `null` = kein Offgrid-Ausgang)
- Dashboard: Zusatzzeile der Geraetekarte zeigt Offgrid-Leistung und Temperatur, z. B. "PV 420 W · Offgrid 0 W · 19 °C · min 3,28 V"
- Dashboard: Versionsnummer 3.5.9
- **Proxy:** Einrichtungsseite, ThingSpeak- und ThingsBoard-Seite verwenden relative Pfade (Link „← Dashboard“, Abrufe) – funktioniert damit auch hinter einem Pfad-Präfix (z. B. Home-Assistant-Ingress)
- https://github.com/surfer1264/Zendure-Stuff/issues/138

## Changelog 3.5.8

- Speicheroptimierung

## Changelog 3.5.7

- Speicheroptimierung

## Changelog 3.5.6

- Speicheroptimierung

## Changelog 3.5.5

- Fix 131; StackOverflow
- https://github.com/surfer1264/Zendure-Stuff/issues/131

## Changelog 3.5.4

- Schloss-Icons
- Zusatzsperre minSoc-Slider um versehentliche Fehlbedinung zu vermeiden
- Dashboard: Hinweis an der Geraetekarte, wenn `minSoc` am Geraet von Konfiguration des Dashboard (KVS-Wert) abweicht (durch Änderung von "außen", oder wenn KVS Wert nicht auf das Gerät geschrieben wurde - Fehlerfall)

## Changelog 3.5.3

- config_api liefert zusaetzlich `watchdog: {enabled, minVoltWarn, minVoltReset}` und je Geraet `watch` - nur zur Anzeige im Dashboard
- Dashboard: bei ueberwachten Geraeten steht hinter der schwaechsten Zelle die Sperrschwelle, z. B. "min 3,31 V (Sperre < 2,90 V)"; Farben nach den Watchdog-Schwellen (gelb unter minVoltReset, rot unter minVoltWarn). Antippen der Schwelle erklaert, was beim Unterschreiten passiert. Bei watch: false, abgeschaltetem Watchdog oder aelterem Script bleibt die Anzeige wie bisher
- Dashboard: Versionsnummer 3.5.3

## Changelog 3.5.2

- Watchdog: faellt eine Zelle unter `minVoltWarn`, wird zusaetzlich zur bisherigen Meldung `zdmc_dev{i}_dischargeAllowed = 0` in die KVS geschrieben und gemeldet "Entladen gesperrt wegen Unterschreitung minVol". Freigabe nur von Hand ueber den Dashboard-Schalter, API und Watch müssen. aktiviert sein
- Dashboard: Obergrenze des Reserve-Reglers (minSoc) = kleinere von maxSoc (Konfiguration) und socSet (am Geraet) minus 1 - die Reserve bleibt immer mindestens 1 % unter der tatsaechlichen Ladegrenze
- Dashboard: Versionsnummer 3.5.2

## Changelog 3.5.1

- status_api liefert je Hub zusaetzlich `socSet`: die am Geraet tatsaechlich eingestellte obere Ladegrenze in % (Report `socSet` / 10), `null` = Feld fehlt bzw. Hub offline - ein `jsonNum`-Aufruf auf dem ohnehin geholten Report, keine zusaetzliche Abfrage
- Dashboard: Hinweis an der Geraetekarte, wenn `socSet` am Geraet von `maxSoc` aus der Konfiguration abweicht (z. B. von aussen per App oder Home Assistant geaendert). Das Regel-Script gleicht den Wert nur beim Start ab. Kein Watchdog-Hinweis
- Dashboard: Versionsnummer 3.5.1

## Changelog 3.5.0

- status_api liefert je Hub zusaetzlich `home`, `gridIn`, `packIn`, `packOut` (Rohwerte `outputHomePower`, `gridInputPower`, `packInputPower`, `outputPackPower` in W, `null` = Feld fehlt bzw. Hub offline) - vier `jsonNum`-Aufrufe auf dem ohnehin geholten Report, keine zusaetzliche Abfrage
- Watchdog: Geraetename im Abend-/Morgen-Update auf 10 Zeichen gekuerzt (vorher 6)
- Changelog-Kommentare aus dem Script-Quelltext entfernt, die Historie steht nur noch hier
- Dashboard: pausiert alle Abfragen, solange der Tab verdeckt oder das Fenster minimiert ist, und fragt beim Zurueckkehren sofort `status_api` und `config_api` ab. Ein vergessener Hintergrund-Tab haelt die Hintergrundabfrage des Scripts damit nicht mehr dauerhaft wach
- Dashboard: Versionsnummer 3.5.0
- Proxy: optionaler ThingSpeak-Upload / ThingsBoard-Upload ueber `ts_bridge.py` mit Einrichtungsseite `/thingspeak` oder `thingsboard`, siehe [ThingSpeak-Upload](thingspeak.md) / [ThingsBoard-Upload](thingsboard.md). Fehlt `ts_bridge.py`, laeuft der Proxy unveraendert ohne ThingSpeak / Thingsboard
- Proxy: vom Browser abgebrochene Verbindungen (Tab geschlossen, Reload) erzeugen keinen Traceback mehr im Log

## Changelog 3.4.1

- config_api-Cache im Script wieder entfernt: kostete ~770 B Heap bei offenem Dashboard und traf bei einem Dashboard (Abfrage alle 32 s) nie - jede config_api-Abfrage liest die KVS frisch
- Dashboard: nur Versionsnummer angehoben (Script und Dashboard muessen gleich sein)

## Changelog 3.4.0

- Speicheroptimierung: Einmal-Code der Startphase nach dem Start freigegeben; je nach CONFIG ungenutzte Helfer freigegeben (`ENCODE_MAP`/`simpleEncode` bei WEBHOOK, `kvsItemsToMap` bei entfernter KVS, `readFieldPath` ohne http_json) - Grundlast ca. 900 B niedriger
- Dashboard fragt config_api nur noch alle 32 s ab (vorher 12 s) und beim Laden der Seite nur einmal (vorher doppelt)
- Heap-Ausgabe (memLog) an den wichtigsten Stellen, nur bei debug
- config_api-Antwort bis zu 30 s gecacht (in 3.4.1 wieder entfernt)

## Changelog 3.3.1

- Letzte Vollladung jetzt ereignisgesteuert: Im Poll wird bei SoC 100 % nur ein Merker gesetzt; Datum lesen und `zdmc_dev{i}_lastFull` schreiben passiert einmal nach dem Poll, danach ruht die Funktion je Geraet bis Mitternacht
- Keine Systemstatus-Abfrage (`sys`) mehr in jedem Poll - vorher bis zu drei je 8-s-Takt, erhoehte den Speicher-Peak bei offenem Dashboard
- Meldung "seit N Tagen nicht voll" wird einmal taeglich beim Morgen-Update geprueft statt in jedem Poll
- Schreibfehler: neuer Versuch fruehestens nach 10 min, hoechstens 3 Versuche je Tag

## Changelog 3.3

- Letzte Vollladung: echte 100 % SoC werden je Geraet als Datum (JJJJMMTT) in `zdmc_dev{i}_lastFull` gespeichert, hoechstens ein KVS-Schreibvorgang pro Geraet und Tag
- Schutz: harte Obergrenze von 3 Schreibversuchen je Geraet und 24 h Laufzeit; Datum in der Zukunft gilt als ungueltig und wird ueberschrieben; KVS-Wert wird immer uebernommen (auch aeltere, von Hand gesetzte Werte)
- config_api liefert je Geraet `lastFull` (0 = noch nie erfasst)
- Dashboard: Zeile "100 %: vor N Tagen" je Geraet, gruen < 7 Tage, gelb 7-20 Tage, rot darueber; Antippen zeigt das Datum
- Watchdog: einmalige Meldung "Geraet seit N Tagen nicht voll" ab 20 Tagen
- Watchdog-only-Betrieb liest beim Start ebenfalls die KVS

## Changelog 3.2

- FullScreenMode

## Changelog 3.1

- Zusammenlegung von Watchdog und zenDash API
