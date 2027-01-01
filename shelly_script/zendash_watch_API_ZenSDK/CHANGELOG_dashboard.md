# Changelog Dashboard und Proxy

Es gibt drei Changelogs:

- [Shelly-Script `zendash_watch` (mit API)](CHANGELOG.md)
- **Dashboard und Proxy** – diese Datei (Dashboard, `zendure_proxy.py`, `zeitplan.py`, EXE und local_helper)
- [Home-Assistant-App Dashboard-Proxy](HA_zendure_proxy/CHANGELOG.md) – nur was die App selbst betrifft

Ab 5.0.0 zählen Dashboard und Proxy unabhängig vom Shelly-Script. Dashboard und Proxy tragen untereinander dieselbe Nummer. Welche Script-Version mindestens nötig ist, steht im jeweiligen Abschnitt. Bis 4.1.0 trugen alle drei dieselbe Nummer, Änderungen bis 3.5.12 stehen im [Changelog des Shelly-Scripts](CHANGELOG.md).

## Changelog 9.5.1

**Ziel:** Das Fenster „Alle Werte“ lässt sich am iPhone wieder schließen.

- **Behoben:** Als App vom Home-Bildschirm lag der Kopf des Fensters unter der Statusleiste des iPhones, das X war nicht erreichbar. Das Fenster hält jetzt oben und unten den Abstand ein, den das Gerät vorgibt. Auf Geräten ohne diese Ränder ändert sich nichts.
- Beim Antippen eines Akkupacks springt die Ansicht nicht mehr unter die Statusleiste.
- Am Proxy ändert sich nur die Versionsnummer.
- Home-Assistant-App 9.5.1.0.

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.5.0

**Ziel:** Der Hintergrund im Energiefluss zeigt, was die PV gerade liefert.

- **Mehr Wolken bei wenig PV:** Unter 70 % des besten Werts der letzten 14 Tage zur selben Uhrzeit kommen nacheinander bis zu vier Wolken dazu. Grundlage ist dieselbe Trübung wie bisher, also erst nach mindestens drei Vergleichstagen und nicht bei vollem Akku. Form und Unschärfe der Wolken sind unverändert.
- **Wolkenschatten** ziehen unter jeder Wolke über die Hügel. Nur bei Tag, bei trübem Himmel schwächer.
- **Solardach glänzt** nach der aktuellen PV-Leistung, bezogen auf den höchsten Wert der letzten 14 Tage (mindestens 300 W). Der Glanz wandert mit der Sonne.
- **Hochkant am Handy** ist das Haus jetzt im Bild, vorher waren nur Hügel zu sehen.
- **Behoben:** Auf schmalen Karten erschien die große Wolke bei jedem Durchlauf mitten im Bild. Wolken starten jetzt außerhalb.
- Wolken und Schatten bewegen sich nur in der Stufe „Bewegung“, bei „Bild“ stehen sie still. Bei „Bewegung reduzieren“ am Gerät ebenfalls.
- Gerechnet wird weiter im Browser, keine zusätzliche Abfrage. Am Proxy ändert sich nur die Versionsnummer.
- Home-Assistant-App 9.5.0.0.

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.4.1

**Ziel:** „Technische Details“ auf der Gerätekarte zeigen nur noch, was nicht schon im Fenster „Alle Werte“ steht.

- **Entfallen:** `acMode`, `socLimit`, `gridReverse`, `heatState` und die Zeilen „Akku 1“, „Akku 2“ … stehen in „Alle Werte“. „Entladen / Netzladen“ steht als Hinweis auf der Karte, `inputLimit` (Leistung des manuellen Ladens) im Reiter „Laden“.
- **Neu:** „Anzahl Packs“ (ab zendash_watch 4.9.0, sonst „–“) und „Kleinste minVol“, direkt über der Sperrschwelle.
- **Gelb bei Abweichung** zwischen Soll und Gerät: `minSoc` und Offgrid nach 75 s, `maxSoc` / `socSet` sofort. Dieselben Bedingungen wie bei den Hinweisen auf der Karte.
- **HEMS** kurz: ja, nein, nicht abfragbar oder „–“ (keine Daten). Bisher standen dort Rohwert, Name und ID.
- **KVS-Schlüssel und IP** in einer Zeile. Auf schmalen Karten bricht der Wert um.
- **Schwächste Zelle:** Die Klammer „(Sperre < … V)“ ist entfallen, der Wert steht in der Zeile „Sperrschwelle Zelle“. Der Hilfetext öffnet sich jetzt dort.
- **„Alle Werte“:** `socStatus` 0 („keine Kalibrierung“) und `acMode` 0 („Bereitschaft“) haben jetzt einen Text, bisher stand dort nur die Zahl.
- Keine zusätzliche Abfrage.
- Home-Assistant-App 9.4.1.0.

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.4.0

**Ziel:** Laufzeit, Firmware und Energiezähler der Speicher im Browser ansehen, ohne Kommandozeile.

- **Neue Seite „Speicherkonsole“** (`/konsole`, Menü „Ansicht“): je Speicher Laufzeit seit dem letzten Start, Firmware je Baugruppe, Energiezähler und Akkupacks, dazu einzelne Befehle mit Textfilter. Namen und Adressen kommen aus der vorhandenen Konfiguration. Nötig ist Netzwerk-Firmware 3.x.
- **Nur lesend, nur auf Aktion des Nutzers:** kein Takt und keine Abfrage im Hintergrund. Je Speicher nacheinander mit 2 s Abstand, dieselbe Abfrage höchstens einmal je Minute.
- **Immer maskiert:** Seriennummern, Schlüssel und IP-Adressen. Befehle, die Zugangsdaten liefern können, gibt es auf der Seite nicht.
- **Diagnose:** neuer Abschnitt mit dem Fehlerzustand je Speicher (`Device.GetError`), unverändert, wie der Speicher ihn meldet.
- `zen_konsole.py` 1.0.1: Der Bypass-Zustand `pass` wird angezeigt statt als `***`. `MQTT.GetConfig` ist gesperrt.
- Neue Dateien `konsole.py` und `zen_konsole.py` in EXE, Home-Assistant-App, Synology- und Suite-Paket. Fehlen sie, läuft der Proxy ohne die Seite weiter.
- Geprüft gegen nachgebildete Speicher. Am echten Gerät neben dem laufenden Controller noch nicht gemessen.
- Tests: neu `test_konsole.py`.
- Home-Assistant-App 9.4.0.0.

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.3.0

**Ziel:** Die Berichtsstatistik behält ihre Tageswerte dauerhaft und bewertet die Regelgüte passend zu den konfigurierten Geräten.

- **Tageswerte bleiben:** Nach 60 Tagen löscht der Proxy nur noch die Logdatei (`.log.gz`). Das Tagesergebnis (etwa 13 KB) zieht vorher nach `statistik/archiv/` um. `tage.csv`, `verlauf_15min.csv`, `tagesprofil.csv` und der Bericht enthalten diese Tage weiter. Bisher wären sie mit dem Log verschwunden. Den Ordner `archiv` nicht löschen, ohne Log lässt er sich nicht neu aufbauen.
- **Aufgeräumt wird erst nach einer erfolgreichen Auswertung.** Ein Log ohne Tagesergebnis bleibt liegen.
- **Regelgüte, Grenze „am Leistungslimit“:** Summe `maxOutput` aller konfigurierten Geräte minus 20 W statt fest 1580 W. Beispiele: 800 W → 780 W, 800 + 2000 W → 2780 W. Bisher zählten bei einem einzelnen 800-W-Gerät Takte am Limit als schlecht geregelt, bei mehr als 1600 W fielen gut geregelte Takte heraus. Bei zwei Geräten mit je 800 W ändert sich nichts.
- Der Proxy liest `maxOutput` vor jeder Auswertung aus der zendash-API und merkt sich Änderungen mit Datum (`statistik/geraete_konfig.json`). Nach einem Umbau behalten frühere Tage ihre Grenze. `analyse.py` von Hand nimmt den Startblock des Controllers im Log. Neue Spalte `regel_grenze_w` in `tage.csv`.
- **Die Regelgüte vergangener Tage kann sich ändern:** Beim ersten Lauf werden alle vorhandenen Logs neu gerechnet.
- **Typischer Tagesverlauf folgt dem gewählten Zeitraum:** „30 T“ zeigt den typischen Tag der letzten 30 Tage, „Monat“ den des Monats. Bisher waren es immer alle Tage, mit dauerhaften Daten hätten sich Sommer und Winter vermischt. Neue Datei `tagesstunden.csv`; `tagesprofil.csv` gilt weiter für alle vollen Tage.
- **Jahreszahl im Bericht,** sobald die Daten über einen Jahreswechsel reichen. Die Zeitachse beschriftet lange Zeiträume mit größeren Abständen.
- Auswertung `analyse.py`/`bericht.py` 2.2.0. Tests: neu `test_statistik_archiv.py`.
- Home-Assistant-App 9.3.0.0.

Wer `SATT_SCHWELLE_W` in `analyse_config_local.json` stehen hat (auch 1580 aus der kopierten Vorlage), stellt den Wert auf `null`, sonst gilt er weiter fest. Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.2.2

**Ziel:** Bei vollem Akku im Sperrfenster nur dann freigeben, wenn sonst Solarstrom verloren ginge (Diskussion #214).

- **Freigabe erst, wenn alle Geräte voll sind:** Bisher gab der Zeitplan ein gesperrtes Gerät frei, sobald es selbst voll war (`socLimit 1`). Danach entlud es mit, sobald das Haus mehr brauchte als die Solarleistung (Beispiel aus #214: 1400 W, bis die Firmware es bei 98 % nicht mehr als voll meldete).
- **Neu:** Ist nur ein Gerät voll, bleibt es gesperrt. Die Firmware leitet seinen Solarstrom trotzdem durch, der Regler sieht den Export am Netzzähler und lädt damit die anderen Geräte. Erst wenn **alle** Geräte des Reglers voll sind, verbietet der Regler das Einspeisen (`gridReverse 2`). Dann gibt der Zeitplan alle vollen Geräte frei, damit der Solarstrom ins Haus kommt.
- „Alle“ heißt alle Geräte des Reglers, auch solche außerhalb des Plans. Ist eines offline oder ohne Statuswert, gilt „nicht alle voll“, wie im Regler (`allDevicesAtChargeLimit`).
- **Wieder gesperrt** wird unverändert je Gerät: wenn es nicht mehr als voll gemeldet wird und sein eigener Akku mehr als 30 W abgibt (`packIn`).
- Gilt zur Planzeit und bei der Prüfung alle 2 Minuten. Bei der Preissteuerung wird wie bisher nie wegen vollem Akku freigegeben.
- Hilfetexte der Plan-Seite und Doku Zeitplan (DE/EN/FR) angepasst. Neuer Testabschnitt 6 in `test_luecken.py` (zwei Geräte, Tagesablauf aus #214); alle Testdateien ohne Fehler.
- Shelly-Script und Controller unverändert, keine Änderung an den Einstellungen nötig.

## Changelog 9.2.1

**Ziel:** Strompreis: keine Mini-Ladungen mehr, wenn der Akku schon fast bei „Laden bis“ steht.

- **Laden nur, wenn wirklich etwas fehlt:** Fehlen weniger als 0,5 % der Kapazität bis „Laden bis“, rechnet der Strompreis mit „nichts fehlt“ – dieselbe Schwelle, ab der er den Akku schon als voll anzeigt. Bisher plante er für z. B. 84,5 % statt 85 % noch eine Viertelstunde Laden (im Probelauf vom 28.12.2026 zweimal „laden“ bei „voll“).
- Gilt für Vorschau, Probelauf und Schalten gleich. Ab 1 % Abstand wird wie bisher geladen.
- Tests: `test_preise_probe.py` Abschnitt 18 (0,5 % unter dem Ziel kein Laden, 1 % unter dem Ziel weiter Laden); alle Testdateien ohne Fehler.
- Shelly-Script unverändert, keine Änderung an den Einstellungen nötig.

## Changelog 9.2.0

**Ziel:** Alle Shellys auf einer Seite einrichten, mit Suche im Netz und bis zu vier Shellys für die Einspeisung (Konzept `konzept_shelly_setup.md`).

- **Seite `/setup` neu („Shellys einrichten“):** drei Karten – Dashboard-Shelly (IP, Script-ID, wie bisher), Einspeisung im Energiefluss, Shellys im Netz suchen. Gestaltung wie Statistik, Strompreis und Zeitplan: hell und dunkel, DE/EN/FR, Knopfrollen nach den Design-Regeln. Ist noch kein Dashboard-Shelly eingetragen, geht die Seite wie bisher von selbst auf, IP und Script-ID lassen sich weiter von Hand eintragen.
- **Einspeisung bis zu vier Shellys:** Name, Schalter für die Anzeige und bis zu vier Adressen stehen jetzt auf `/setup`. Im Energiefluss bleibt ein gemeinsamer Knoten mit der Summe. Unter jeder Adresse zeigt die Seite Typ, aktuelle Leistung und das gelesene Feld (z. B. `switch:0`, `em:0 · Summe 3 Phasen`, bei Mehrkanal-Geräten `· Kanal 0`). ✕ leert eine Zeile. Keine Kanalwahl, gezählt wird wie bisher Kanal 0 bzw. beim 3EM die Summe.
- **Shellys im Netz suchen:** nur auf Knopfdruck. Der Proxy fragt alle 254 Adressen im /24-Netz des Dashboard-Shellys mit `GET /shelly` ab (vor dem ersten Einrichten im Netz des Proxys), 32 gleichzeitig, je 1 s Zeitlimit, Ergebnis 60 s zwischengespeichert. Nur private Netze (`10.x`, `172.16–31.x`, `192.168.x`), das Netz lässt sich im Feld ändern. Je Treffer Name, Typ, IP (Link auf die Shelly-Webseite), Leistungsfeld und Leistung. **Übernehmen** trägt in die nächste freie Zeile ein, gespeichert wird mit „Speichern & testen“. Läuft auf einem Gen2-Shelly das Script zendash_watch, übernimmt **Als Dashboard-Shelly** IP und Script-ID. Shellys ohne Leistungsmessung und mit Passwort sind ausgegraut.
- **Dashboard, Menü „Ansicht“:** neuer Eintrag **Shellys einrichten** (Link auf `/setup`). Bei **Einspeisung** bleibt nur der Schalter für die Anzeige (sichtbar, sobald eine Adresse eingetragen ist) und der Link „einrichten“; die Eingabefelder sind entfallen. Der Link „Dashboard-Shelly: IP / Script-ID ändern“ in der Fußzeile ist entfallen.
- **Schnittstellen:** neu `POST /setup/suche` (`{"netz": "192.168.178.0"}` optional), `GET /einspeisung?detail=1` liefert je Adresse Typ, Name, Feld und Leistung. `zendure_einspeisung_config.json` behält ihr Format, alte Einstellungen mit zwei Adressen gelten unverändert.
- Tests: neuer Test `zeitplan_tests/test_shelly_setup.py` mit nachgebildeten Shellys (Plug, Pro 3EM, Gen1, ohne Leistungsmessung, mit Passwort, Dashboard-Shelly, Plus 2PM), 45 Prüfungen; alle 24 Testdateien ohne Fehler.
- Doku DE/EN/FR (`dashboard*.md`, Synology-Installation), `doku/proxy_aufbau.md`, Home-Assistant-App 9.2.0.0, Synology-Paket `zendureproxy.spk` (9.2.0).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.1.2

**Ziel:** Die Strompreis-Seite sagt dazu, dass die Lademenge für morgen nur eine vorläufige Schätzung ist.

- **Strompreis, Menge für morgen vorläufig (Discussion #210):** Für morgen rechnet die Vorschau die Lademenge ab der Reserve (`minSoc`), weil der Ladestand von morgen früh noch nicht bekannt ist. Mit „Akku aufheben“ und kleiner Entladeleistung steht der Akku morgen früh aber oft noch fast voll. Am Abend des 27.12. zeigte die Vorschau in #210 deshalb 6,1 kWh, nachts wurden mit dem echten Ladestand 0,65 kWh um 06:00 geladen, bis „Laden bis“. Die Tageskarte von morgen sagt jetzt bei „Laden lohnt“ und „Teilweise laden lohnt“ dazu: „Vorläufig ab der Reserve gerechnet: Nach Mitternacht rechnet der Proxy mit dem echten Ladestand neu und lädt nur, was bis … fehlt.“ „Entscheidung erklären“ hat eine eigene Zeile dazu. Die Rechnung selbst ist unverändert.
- **Startmeldung:** Die Zeile `Strompreis: http://localhost:…/preise` beim Start des Proxys sagt nicht mehr „nur INFO, Probelauf schaltet nichts“. Seit 8.8.0 schaltet der Strompreis mit „Schalten“ über `zeitplan.py`.
- Doku: neue Seite `doku/proxy_aufbau.md` (Aufbau des Proxys innen: Dateien, Module, Takte, wer schalten darf), verlinkt aus „So arbeiten die Teile zusammen“.
- Home-Assistant-App 9.1.2.0, Synology-Paket `zendureproxy.spk` (9.1.2).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.1.1

**Ziel:** Die Preissteuerung bewertet eine Ladung nur noch mit den Preisen, zu denen der Akku wirklich entlädt, und die Diagnose zeigt, was für die Fehlersuche zählt.

- **Strompreis, Ladeberechnung mit fester Entladegrenze (Discussion #210):** Mit „Akku für teure Stunden aufheben“ und festem „Entladen ab“ entlädt der Akku nur ab dieser Grenze. Die Rechnung „Laden lohnt bis …“ nahm bisher trotzdem auch billigere Viertelstunden in den Schnitt, in denen nie entladen wird. Bei kleiner Entladeleistung, die viele Viertelstunden braucht, sank der Schnitt dadurch so weit, dass nur eine Teilladung „lohnte“. Die Ladung von heute wurde sogar nur mit den Nachtpreisen bis zum Laden morgen früh bewertet. Jetzt zählen nur Viertelstunden ab der Grenze. Reicht die Ladung länger, gilt für den Rest der Schnitt dieser Viertelstunden. Mit den echten Preisen aus #210 (27./28.12.2026, Entladen ab 22,8 ct, 100 W): bisher morgen 1 von 8 Viertelstunden (0,8 kWh), jetzt volle Ladung; heute weiter kein Laden, jetzt mit dem richtigen Grund („keine Viertelstunde zum Entladen“ bis morgen früh statt „lohnt nur bis 12,5 ct“). Die Erklärung nennt die Grenze in einer eigenen Zeile. Ohne feste Grenze oder ohne „Akku aufheben“ bleibt alles wie bisher. Hintergrund: `doku/konzept_preise_rechnung.md`.

- **Diagnose, Proxy-Protokoll ohne die laufenden Abrufe:** Ohne `-q` (EXE per Doppelklick, Python von Hand) stand bisher jede Anfrage des Dashboards im Protokoll der Diagnose, bei offenem Dashboard rund 17 Zeilen je Minute. Die 300 Zeilen reichten so nur etwa 18 Minuten zurück, Meldungen wie `[preise] Einstellung geaendert …` wurden verdrängt (Discussion #210: rund 250 von 300 Zeilen). Gemeint sind Zeilen wie `[proxy] "GET /status_api HTTP/1.1" 200 -`. Jetzt filtert die Diagnose sie heraus wie die Protokolldatei, ein Satz unter der Überschrift sagt das. Die Konsole zeigt weiter alles.
- **Protokoll, Meldungen des Proxys bleiben:** Die Protokolldatei (ab 8.9.0) verwarf bisher jede Zeile mit `[proxy] `, also auch `[proxy] Fehler bei …`, `[proxy] Standort nicht lesbar` und `[proxy] Neuere Version …`. Jetzt fallen nur die Abrufe weg, die geklappt haben (Status unter 400); Abrufe mit Fehler bleiben stehen, in Datei und Diagnose.
- **Diagnose, Strompreis:** neue Zeile „Einstellungen“ mit allen Werten der Rechnung: Kapazität, Aus dem Netz laden, Laden bis, Ladeleistung, Laden bei höchstens, Wirkungsgrad, Verschleiß, Akku aufheben, Entladen ab, Entladeleistung. Leere Felder mit ihrer Bedeutung, z. B. „Wirkungsgrad leer (81 %)“. Bisher standen sie nur im Entscheidungslog, das extra heruntergeladen werden musste; in #210 ließ sich die Entladeleistung nur aus der Zahl der Viertelstunden zurückrechnen.
- Tests: `test_protokoll.py` 2e–2h, `test_preise_probe.py` 5c2, `test_preise_plan.py` 1e–1h (feste Grenze, Fall #210 mit echten Preisen; die Referenzfälle mit fester Grenze prüfen nur noch die Werte, die nicht davon abhängen). Alle 23 Tests bestehen.
- Home-Assistant-App 9.1.1.0, Synology-Paket `zendureproxy.spk` (9.1.1).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.1.0

**Ziel:** Alle Werte eines Speichers und seiner Akkupacks im Dashboard ansehen, ohne die Shellys zu belasten und ohne den Speicher häufiger zu fragen als nötig.

- **Neues Fenster „Alle Werte“:** Symbol rechts im Kopf jeder Gerätekarte, neben dem Zustand. Das Fenster zeigt das Gerät als Gehäuse (Ladestand, ins Haus, PV, Temperatur) und darunter je Akkupack ein Modul mit Ladestand, Leistung (▲ entlädt, ▼ lädt), 10 Segmenten, Zellspannung min.–max., Spreizung und Temperatur. Antippen von Gerät oder Pack zeigt rechts alle Werte dazu, auf dem Handy darunter. Beim Gerät gruppiert nach Leistung (auch je PV-Eingang und Offgrid), Akku und Grenzen sowie Zustand.
- **Nur bekannte Werte:** Angezeigt wird nur, was eine belegte Bedeutung hat, umgerechnet und mit Einheit; der Rohwert steht im Tooltip. Seriennummern nur mit den letzten 4 Zeichen. Keine Warnfarben.
- **Abfrage nur bei offenem Fenster:** beim Öffnen sofort, danach alle 32 s im bestehenden `config_api`-Abgleich. Wechsel zwischen Gerät und Packs fragt nicht neu, Fenster zu oder Tab verborgen fragt gar nicht.
- **Proxy, neue Adresse `/report?dev=<id>`:** holt `GET /properties/report` vom Speicher, nur für Geräte aus `config_api` (keine freie Adresse). Zwischenspeicher 25 s je Gerät (mehrere Browser teilen ihn), höchstens eine Abfrage je Gerät gleichzeitig, Antwort höchstens 16 kB. Antwortet der Speicher nicht, kommt der letzte Stand mit Alter und Hinweis. Nichts wird gespeichert oder protokolliert.
- **Auch bei „Gesperrt“ nutzbar:** Das Symbol ist von der Sperre der Bedienelemente ausgenommen, denn Ansehen ändert nichts. Ohne Proxy (kein `/hems`) erscheint es nicht. `/hems` wird dafür einmal gleich nach dem Laden gefragt, nicht erst nach 32 s.
- **Gerätekarte, Aufbau:** Einstellungen und Technische Details stehen jetzt in allen Karten direkt unter dem übrigen Inhalt (bisher unten bündig). Gleiche Zeilen stehen in allen Karten einer Reihe nebeneinander, auch wenn nur ein Teil der Karten eine Zeitplan-Zeile hat (CSS-Subgrid; ältere Browser zeigen die Karten wie bisher). In Technische Details bleibt jeder Wert ganz, eine zu lange Bezeichnung wird mit „…“ gekürzt (ganz im Tooltip). Bisher brachen bei schmalen Karten die Bezeichnungen um, und die Blöcke der Nachbarkarten rutschten nach unten.
- Getestet gegen einen Mock mit drei Beispielreports (SolarFlow 800 Pro mit 3 Packs, SolarFlow 800 und SolarFlow 2400 Pro mit Report-Version 4): hell und dunkel, PC und Handy, gesperrt, mit und ohne Zeitplan, ohne Proxy, Speicher antwortet nicht. In 70 s ohne Fenster 0 Abfragen, mit offenem Fenster und Packwechsel 3. Proxy-Endpunkt mit Zwischenspeicher, gleichzeitigen Anfragen, defekter und zu großer Antwort geprüft.
- Home-Assistant-App 9.1.0.0, Synology-Paket `zendureproxy.spk` (9.1.0).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.0.4

**Ziel:** Dashboard, Strompreis- und Zeitplan-Seite bekommen dieselben Knopffarben wie die Berichtsstatistik (9.0.3), gut lesbar im hellen und im dunklen Modus; das Entscheidungslog nennt geänderte Einstellungen.

- **Dashboard:** Gewählte Ansicht (Übersicht/Speicher/Netz), Ladestufen, gewählter Offgrid-Modus, **Übernehmen** bei der Reserve und **Speichern** beim Feed in derselben Farbe wie auf den anderen Seiten. Im hellen Modus heben sie sich jetzt mit 6,0:1 statt 3,1:1 ab.
- **Dashboard, Reiter in den Einstellungen:** Der gewählte Reiter hat jetzt auch im dunklen Modus einen deutlichen Rand. Bisher unterschied er sich dort fast nur durch die Schrift (Fläche 1,1:1).
- **Strompreis:** **Speichern**, **Preisplan fortsetzen** und **Kopieren** sowie die gewählte Ansicht **Börse**/**Endpreis** hatten weiße Schrift auf festem Türkis (3,1:1). Jetzt Türkis-Textfarbe als Fläche: 6,0:1 (hell), 8,9:1 (dunkel). Börse/Endpreis sind für Screenreader Umschaltknöpfe (`aria-pressed`) statt Optionsfelder ohne Pfeiltasten.
- **Zeitplan:** **Plan speichern**, **OK** und **Bestätigen** sowie die gewählten Wochentage im Fenster-Formular in derselben Farbe wie die Wochentage oben auf der Seite. Ein gewählter Tag hob sich im hellen Modus nur mit 2,9:1 ab, jetzt 5,5:1.
- Unverändert: Schalter, Modus-Leiste im Zeitplan (Farbe je Modus wie in der Zeitleiste), **Löschen** (rot), **+ Fenster hinzufügen**.
- **Strompreis, Entscheidungslog:** Beim Speichern kommt jede geänderte Einstellung mit altem und neuem Wert ins Log, auf der Seite („Einstellung geändert: Laden bis 100 → 90“), in `zendure_preise_probelauf.json` und im Proxy-Log (`[preise] Einstellung geaendert: …`). Bisher nannte der heruntergeladene Log nur die Einstellungen beim Herunterladen; Einträge von vor einer Änderung (z. B. Aufschlag 17 → 15 ct) ließen sich damit nicht nachrechnen. Die Diagnose zählt diese Einträge nicht als Wechsel. Test 17a–17h.
- Home-Assistant-App 9.0.4.0, Synology-Paket `zendureproxy.spk` (9.0.4).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.0.3

**Ziel:** Auf der Seite Berichtsstatistik zeigt die Farbe, ob ein Knopf etwas auswählt oder etwas auslöst, gut lesbar im hellen und im dunklen Modus.

- **Feste Rollen:** gefüllt = Hauptaktion (höchstens eine je Karte: **Bericht öffnen**, **Log herunterladen**, **Auswertung jetzt starten**), umrandet = Nebenaktion (**Bericht herunterladen**, **WebSocket-Debug einschalten**), Schalter bleibt Schalter. „Bericht öffnen“ war bisher nur umrandet.
- **Kurzwahl als Auswahl:** **Heute**, **Gestern**, **Gestern + heute** stehen jetzt in einer Leiste wie auf der Preise-Seite. Die passende Wahl ist hervorgehoben, solange die Datumsfelder dazu passen. Nach einer Änderung von Hand ist keine mehr hervorgehoben. Für Screenreader als Umschaltknöpfe (`aria-pressed`).
- **Kontrast nach WCAG AA:** Weiße Schrift auf dem festen Türkis erreichte nur 3,1:1. Gefüllte Knöpfe und die gewählte Kurzwahl nutzen jetzt die Textfarbe Türkis als Fläche mit heller bzw. dunkler Schrift: 6,0:1 (hell) und 8,9:1 (dunkel), die gewählte Kurzwahl hebt sich mit 5,5:1 bzw. 8,0:1 von der Leiste ab.
- Home-Assistant-App 9.0.3.0, Synology-Paket `zendureproxy.spk` (9.0.3).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.0.2

**Ziel:** Das Controller-Log der Berichtsstatistik direkt von der Seite holen, z. B. für die Log-Analyse.

- **Neu: „Log herunterladen“** auf der Seite Berichtsstatistik: Tage **von** bis **bis**, voreingestellt gestern und heute, Kurzwahl **Heute**, **Gestern**, **Gestern + heute**. Die Seite nennt Anzahl der Tage, ungefähre Größe und Tage ohne Log. Höchstens 7 Tage auf einmal. Der Block erscheint, sobald es ein Log gibt, auch bei ausgeschalteter Statistik.
- **Eine saubere Datei:** `shelly_debug_<von>_<bis>.log.gz` (ein Tag: `shelly_debug_<Datum>.log.gz`). Der Proxy liest die Tagesdateien (viele kleine gzip-Stücke), lässt ein nach einem Stromausfall abgebrochenes Stück ab der letzten ganzen Zeile weg und packt alles neu. Zeilen, die noch im Speicher stehen (geschrieben wird alle 10 Minuten), kommen mit, ohne extra auf die Karte zu schreiben.
- Neue Adresse `GET /statistik/log?von=JJJJ-MM-TT&bis=JJJJ-MM-TT`, `/statistik_status` liefert unter `logs.liste` die Tage mit Größe. Download im selben Fenster, wie der Bericht seit 9.0.0, damit er in der Home-Assistant-App auf dem Handy funktioniert.
- Texte DE/EN/FR, neuer Test `test_statistik_log.py`. Home-Assistant-App 9.0.2.0, Synology-Paket `zendureproxy.spk` (9.0.2).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.0.1

**Ziel:** Den Akku nicht für einen Vorteil von Bruchteilen eines Cents sperren.

- **Aufheben erst ab 1 ct Vorteil:** Der Preis sperrte das Entladen, sobald eine spätere Viertelstunde auch nur minimal teurer war (Tester 24.12. 18:30: jetzt 34,5 ct, aufgehoben für 34,7 ct – Gewinn etwa 0,03 ct, dafür eine Sperre über Nacht). Jetzt wird nur gesperrt, wenn die günstigste der teuren Viertelstunden mindestens 1 ct (Endpreis) mehr kostet. Sonst wird jetzt entladen (Nulleinspeisung). Fester Wert ohne Eingabefeld: Unter 1 ct ist die Rechnung (Verbrauch, Restladung, Wirkungsgrad) nicht genau genug.
- Gilt nur für das Aufheben für teurere Viertelstunden. „Lohnt vor dem Laden nicht“ hat mit dem Verschleiß schon einen Puffer, eine feste Grenze „Entladen ab“ gilt wie eingestellt.
- Neuer Grund „Aufheben lohnt nicht“ in Log und Seite (DE/EN/FR). Die Vorschau zeigt diese Viertelstunden weiter als „warten“. Tests 16a–16f. Home-Assistant-App 9.0.1.0, Synology-Paket `zendureproxy.spk` (9.0.1).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 9.0.0

**Ziel:** Ein begonnenes Laden nach Preis läuft am Stück, und der Bericht der Log-Auswertung ist leichter erreichbar, auch in der Home-Assistant-App auf dem Handy.

### Bericht

- **„Bericht“ neben „Diagnose“:** Der Link zum Bericht steht jetzt in der ersten Zeile der Fußzeile, nicht mehr unter „Mehr“ als „Auswertung: Log-Bericht“. Er erscheint nur, wenn ein Bericht da ist. Taste **B** wie bisher.
- **„Bericht öffnen“ in der Home-Assistant-App:** Der Knopf auf der Seite Berichtsstatistik öffnete einen neuen Tab. In der App auf dem Handy hat der keine Anmeldung, Home Assistant antwortete mit 401. Der Bericht öffnet jetzt im selben Fenster, wie der Link im Dashboard. Dasselbe gilt für `config_api` und `status_api` in der Fußzeile.
- **Neu: „Herunterladen“** neben „Bericht öffnen“: speichert den Bericht als `bericht_<Datum>.html` (Datum der Auswertung, Adresse `bericht_zendure?download=1`). Die Datei bringt Schriften und Grafiken mit und lässt sich ohne Proxy öffnen und weitergeben.

### Strompreis

- **Ladefenster wird festgehalten:** Beginnt ein Ladefenster (z. B. 02:30–04:15), lädt der Proxy bis zu dessen Ende. Vorher rechnete er alle 30 s mit dem steigenden Ladestand neu: Die fehlende Menge schrumpfte, das Fenster wurde kürzer, und bei fast gleichen Nachtpreisen war dann oft ein späteres Fenster billiger. Mit „Schalten“ stoppte und startete das Laden dadurch mehrmals (Tester 24.12.: vier Starts in gut vier Stunden, jedes Mal ein Wechsel der Betriebsart).
- Vorzeitig Schluss ist nur, wenn „Laden bis“ bzw. die Ladegrenze erreicht ist, Einstellungen sich ändern oder Preis bzw. Aufschlag fehlen. Fehlen nur kurz Ladestand oder Gerätedaten, lädt es weiter. Das Fenster steht in `zendure_preise_probelauf.json` und übersteht einen Neustart.
- **„Ladeziel erreicht“ richtig erkannt:** Die Ausnahme von der Viertelstunden-Regel (8.7.2) galt bei jedem Wechsel weg von „laden“, jetzt nur, wenn der Akku wirklich am Ziel ist.
- In der Gerätekarte zeigt „bis ca.“ beim Laden das Ende des Fensters. Tests 12f2 und 15a–15j. Home-Assistant-App 9.0.0.0, Synology-Paket `zendureproxy.spk` (9.0.0).

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 8.11.1

**Ziel:** Zwei missverständliche Texte im Strompreis richtigstellen und den HEMS-Status für den Support sichtbar machen.

- **Akku an der Reserve:** Log und Seite beginnen jetzt mit „Nulleinspeisung“ statt mit „entladen“ bzw. „würde entladen“. Vorher stand dort z. B. „entladen – Akku an der Reserve …, nichts zu entladen“. Die Entscheidung bleibt wie seit 8.10.1: nicht sperren, die Nulleinspeisung läuft weiter und das Gerät stoppt an der Reserve selbst.
- **Kapazität:** Das Feld hieß „Nutzbare Kapazität“, gerechnet wird aber mit der ganzen Kapazität von 0 bis 100 %. Die Reserve (minSoc) zieht die Rechnung je Gerät selbst ab. Neue Beschriftung „Kapazität aller Akkus (gesamt, 0–100 %)“, der Hinweis nennt ein Beispiel. Wer nur den nutzbaren Teil eingetragen hat, bekam die Reserve doppelt abgezogen und zu kurze Lade- und Entladezeiten: Wert auf die ganze Kapazität ändern.
- **HEMS in der Diagnose:** Das Diagnosepaket für den Support fragt jeden Speicher beim Erstellen frisch ab und hat einen eigenen Abschnitt „HEMS“: sysState mit Namen, „Firmware ohne lokale Konsole“ (HTTP 404/405/501 oder kein `sysState`), „nicht erreichbar“ oder „nicht abgefragt“ bei Adressen ohne einfache IP (Bridge). Nicht im Selbstcheck.
- **HEMS unter Details immer sichtbar:** Die Zeile „HEMS (sysState)“ steht auf jeder Karte, auch ohne Daten (`–`). Kennt die Firmware die Konsole nicht, steht dort „nicht abfragbar (Firmware ohne lokale Konsole)“. `/hems` liefert dafür neu `unsupported`.
- Texte DE/EN/FR, ein Test mehr (Logtext an der Reserve). Home-Assistant-App 8.11.1.0, Synology-Paket `zendureproxy-8.11.1-1-noarch.spk`.

Keine Änderung am Shelly-Script und am CONFIG-Block nötig. Auf der Strompreis-Seite die Kapazität prüfen: gesamt, nicht nur nutzbar.

## Changelog 8.11.0

**Ziel:** Das Dashboard zeigt, wenn ein Speicher in der Zendure-App in HEMS eingebunden ist und Zendure damit zusätzlich zum Controller regelt.

- **Hinweis „In HEMS eingebunden – Zendure regelt mit“** in der Gerätekarte. Grundlage ist `sysState` aus der lokalen Konsole des Geräts (`POST /rpc`, Methode `HEMS.GetLcnStatus`, neuere Firmware): 0 = nicht in HEMS, jeder andere Wert = in HEMS. Unter **Details** steht der Rohwert mit Namen und HEMS-ID.
- **Abfrage im Proxy, nicht auf den Shellys:** nur wenn das Dashboard offen ist, je Speicher höchstens alle 5 Minuten, nacheinander, Antwort etwa 600 Bytes. Die IPs kommen aus der Geräteliste des Shellys. Neue Seite `/hems`.
- Ältere Firmware ohne Konsole oder ein Speicher ohne Antwort: kein Hinweis, keine Fehlermeldung. Bei einem Aussetzer bleibt der letzte Stand.
- Wechselt ein Speicher in HEMS oder heraus, schreibt der Proxy eine Zeile ins Protokoll. Keine Meldung über den Watchdog.
- Home-Assistant-App 8.11.0.0, Synology-Paket `zendureproxy-8.11.0-1-noarch.spk`.

Keine Änderung am Shelly-Script und am CONFIG-Block nötig.

## Changelog 8.10.2

**Ziel:** Die Seite der Berichtsstatistik sieht aus wie Strompreis und Zeitplan.

- **Gleiche Gestaltung:** Farben, Hintergrund, Karten, Schalter und Knöpfe wie auf den anderen Proxy-Seiten. Die Kopfzeile hat den runden Zurück-Knopf. Die Schriftgröße aus dem Dashboard gilt jetzt auch hier, und Hell/Dunkel wechselt mit dem System.
- **Taste S:** öffnet im Dashboard die Statistik, auf der Statistik-Seite führt sie zurück zum Dashboard. Die Kürzel-Hilfe (`?`) nennt sie.
- Bedienung und Texte der Seite bleiben gleich.
- **Neu: Synology-Paket** für DSM 7 (`zendureproxy-8.10.2-1-noarch.spk`, auf der Releases-Seite). Installation im Paket-Zentrum über „Manuelle Installation“, Start beim Hochfahren, Start und Stopp per Knopf, Daten bleiben bei Updates erhalten. Reines Python, läuft mit dem Python 3.8 von DSM auf ARM und Intel (z. B. DS218). Gebaut vom Workflow „Synology-Paket Dashboard-Proxy“ bei jedem Release, vorher Probelauf unter Linux mit Python 3.8. Anleitung: [Synology-Paket](Synology_zendure_proxy/INSTALLATION.md).
- **Synology-Paket Build 2** (`zendureproxy-8.10.2-2-noarch.spk`): Eintrag „Zendure Dashboard“ im DSM-Hauptmenü und Knopf „Öffnen“ im Paket-Zentrum, beide öffnen das Dashboard auf Port 8000. Build 1 war nur über die Suche oder die Adresse erreichbar. Update über „Manuelle Installation“, Daten bleiben erhalten.
- Geprüft mit Python 3.8: alle Module, Zeitplan- und Preistests, Statistik und Auswertung.
- Home-Assistant-App 8.10.2.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.10.1

**Ziel:** Drei Punkte aus der Strompreis-Diagnose eines Testers (22.12., „Schalten“ an).

- **Nachts kein „halb voll“ mehr:** Wird bis morgen 24:00 nicht geladen, galt der Akku ab 00:00 als halb voll (Solarstrom unbekannt). Die Vorschau plante deshalb z. B. „Entladen 00:00–00:30“, obwohl der Akku an der Reserve stand und nachts keine Sonne nachlädt. Jetzt zählt bis zum Sonnenaufgang morgen die Ladung von jetzt, erst danach „halb voll“. Den Sonnenaufgang liefert der Zeitplan aus dem Standort des Shellys, ohne Standort gilt 08:00. „Entscheidung erklären“ nennt die Uhrzeit.
- **Mit „Schalten“ kein Zeitplan im Text:** Mit „Nach Preis steuern“ und „Schalten“ ruht der Zeitplan ganz, es entscheidet nur der Preis. Seite, Diagnose und Log erwähnen den Zeitplan dann nicht mehr. Bisher stand dort z. B. „Zeitplan-Fenster ‚Nulleinspeisung‘ ruht … Das Fenster hätte anders entschieden“, was so klang, als liefe der Zeitplan mit. Ein Wechsel der Zeitplan-Fenster erzeugt mit „Schalten“ auch keinen Log-Eintrag mehr. Kalibrierung und Kälte-Weckruf werden weiter genannt. Im Probelauf ohne „Schalten“ bleibt der Vergleich.
- **Akku an der Reserve: nicht extra sperren.** Bisher hieß „leer bis zur Reserve“ warten, mit „Schalten“ also Entladen gesperrt. Das Gerät stoppt an der Reserve aber ohnehin. Jetzt bleibt es bei Nulleinspeisung: kein Schaltvorgang ohne Nutzen, kein Log-Eintrag, wenn vorher entladen wurde. Text: „Der Akku ist an der Reserve …, es gibt nichts zu entladen. Es bleibt bei Nulleinspeisung, gesperrt wird nicht.“
- Tests: 9 neue Prüfungen in `test_preise_probe.py`, darunter die Nacht vom 22.12.
- Home-Assistant-App 8.10.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.10.0

**Ziel:** Den Bericht der Log-Auswertung ohne Log-Grabber und ohne Handarbeit bekommen: ein Schalter im Proxy.

- **Neue Seite „Berichtsstatistik“** (`/statistik`, im Menü „Ansicht“ unter Zeitplan und Strompreis). Ab Werk aus. Aus heißt: keine Verbindung zum Controller, keine Dateien.
- **Mitschreiben:** Der Proxy liest das Log des Controller-Shellys per WebSocket (`/debug/log`) und schreibt es wie der Log-Grabber, eine Datei je Tag. Geschrieben wird gesammelt alle 10 Minuten und gleich gepackt: rund 150 kleine Schreibvorgänge und gut 300 KB am Tag statt 7,5 MB (SD-Karten schonen). Nach einem Stromausfall fehlen höchstens die letzten 10 Minuten, beim normalen Beenden nichts, unter Windows auch nicht beim Schließen des Fensters. Die Adresse des Controllers kommt von zendash (`kvsHost`, ab 4.7.1). Seriennummern und Schlüssel werden vor dem Schreiben ersetzt. Logs bleiben 60 Tage.
- **Auswertung jede Nacht um 00:20** als eigener Prozess mit niedriger Priorität, dazu der Knopf „Jetzt auswerten“. Der Bericht erscheint wie bisher unter „Log-Bericht“ (`/bericht_zendure`).
- **Hilfe bei Problemen:** Ist am Controller „WebSocket debug“ aus, sagt die Seite das und schaltet es auf Knopfdruck ein. Ein Controller mit Passwort wird noch nicht unterstützt.
- **Knopf „Bericht öffnen“** auf der Seite, auch bei ausgeschalteter Statistik, sobald ein Bericht da ist.
- Ablage im Datenordner unter `statistik/` (Home Assistant: `/data/statistik`). Braucht die Auswertung 2.1.0 (`stat/auswertung`), nur Standardbibliothek.
- **Überall dabei:** Die Auswertung kommt mit in die EXE (sie startet sich dafür selbst mit `--statistik-auswertung`), in die Home-Assistant-App (`/auswertung`) und in den Teil „Dashboard“ des Installers. Der Bericht der Statistik geht einem festen Bericht (`--bericht`, `ZENDURE_BERICHT`, in der App `/share/zendure/bericht.html`) vor, solange die Statistik an ist und einen Bericht hat.
- **Neue Tastenkürzel:** P Strompreis, B Bericht, H Hilfe (öffnet die Anleitung). „?“ zeigt weiter alle Kürzel. Auf der Strompreis-Seite führt P, im Bericht B zurück zum Dashboard.
- Getestet mit nachgebildetem Controller: Mitschreiben, Filter, Maskierung, Ein/Aus, Neustart, „WebSocket debug“ aus, Controller weg, ohne `kvsHost`. Auswertung über den Proxy und über die lokal gebaute EXE mit 48 echten Tageslogs: CSV-Dateien und Bericht gleich wie beim Aufruf von Hand.
- Keine Änderung an den Shelly-Scripten. Home-Assistant-App 8.10.0.0.

## Changelog 8.9.0

**Ziel:** Das Protokoll des Proxys übersteht Neustart und Update, damit es bei einer Fehlersuche nicht fehlt.

- **Protokolldatei:** Der Proxy schreibt sein Protokoll zusätzlich in `zendure_proxy.log` (Home Assistant: `/data`) und liest es beim Start wieder ein. Bisher stand es nur im Arbeitsspeicher.
- **Begrenzt:** letzte 1000 bis 1200 Zeilen, höchstens 14 Tage, rund 100 KB. Geschrieben wird alle 10 Minuten und beim Beenden.
- **Diagnose:** zeigt jetzt auch die Zeilen von vor dem Neustart (weiter die letzten 300). Neuer Knopf „Ganzes Protokoll (14 Tage)“ lädt alles herunter. Adressen, Seriennummern und Schlüssel werden ersetzt wie bisher.
- Schlüssel und Mailadressen kommen gar nicht erst in die Datei, einzelne Anfragen und Uploads auch nicht.
- Keine Änderung an den Shelly-Scripten. Home-Assistant-App 8.9.0.0.

## Changelog 8.8.0

**Ziel:** Der Proxy steuert die Speicher nach dem Strompreis, wenn du „Schalten“ einschaltest. Ab Werk ist es aus.

**Hinweis: Die Preissteuerung ist im Testmodus (experimentell).** Sie ist bisher nur mit simulierten Geräten geprüft. Bitte die Speicher anfangs beobachten.

- **„Schalten“ wirkt jetzt:** Der Proxy lädt aus dem Netz, gibt das Entladen frei (Nulleinspeisung) oder sperrt es (warten). Es gilt für alle Geräte, die der Watchdog überwacht, nacheinander und mit einer Minute Standby zwischen Laden und Entladen. Die Zeitplan-Fenster ruhen, die Liste „folgt Plan“ gilt hier nicht.
- **Ladeleistung aufgeteilt:** Der eingestellte Wert gilt für alle Geräte zusammen und wird im Verhältnis ihrer Höchstleistung verteilt. Leer = jedes mit seinem Maximum.
- **Eingriff von Hand pausiert den Preis für alle Geräte**, im Dashboard wie in Home Assistant. Das geänderte Gerät bleibt, wie es ist, bei den anderen endet das Laden und das Entladen ist frei. Beim nächsten Wechsel des Preisplans geht es von selbst weiter, früher mit dem Knopf „Preisplan fortsetzen“ auf der Strompreis-Seite. Die Pause steht auch auf der Zeitplan-Seite und in jeder Gerätekarte und übersteht einen Neustart.
- **Anzeige:** Gerätekarten und Zeitplan-Seite nennen, was der Preis gerade schaltet und bis wann etwa („Strompreis · lädt bis ca. 05:00“).
- **Text im Probelauf korrigiert:** Dort stand „Zeitplan ruht, der Preis hat Vorrang“, auch wenn „Schalten“ aus war und der Zeitplan normal geschaltet hat. Jetzt steht dort, dass der Zeitplan schaltet, auf der Seite, im Log und in der Diagnose.
- **Vorrang:** Kalibrierung und Kälte-Weckruf gehen auf ihrem Gerät vor. Voller Akku, Spannungssperre und offline zählen nicht als Eingriff.
- **Ausschalten räumt auf:** Laden beenden, Entladen freigeben, danach gilt wieder der Zeitplan. Nach einem Proxy-Neustart gilt die aktuelle Entscheidung sofort.
- **Verlorene Antwort:** Fehlt der Ladestand mitten in der Viertelstunde, gilt die letzte Entscheidung weiter. Erst zur nächsten wartet der Akku.
- Rechnung und Vorschau berücksichtigen nur noch Geräte, die der Watchdog überwacht.
- **Nach dem Update:** Ein bis 8.7.5 gesetztes „Schalten“ (damals ohne Funktion) wird ausgeschaltet. Bitte neu einschalten, wenn der Preis steuern soll. Nur für reine AC-Lader ohne Solarstrom geeignet.
- Keine Änderung an den Shelly-Scripten. Home-Assistant-App 8.8.0.0.

## Changelog 8.7.5

**Ziel:** Das Entscheidungslog der Preissteuerung lässt sich ohne Zugriff auf den Rechner oder die App auswerten.

- **Download auf der Strompreis-Seite:** Unter „Probelauf“ lädt „Entscheidungslog herunterladen (14 Tage)“ alle gespeicherten Wechsel als JSON-Datei, je Eintrag mit lesbarem Text, dazu die Einstellungen des Strompreises. Die Seite selbst zeigt weiter nur die letzten 24 h.
- Direkt abrufbar unter `/prices/probelauf`. Die Datei enthält keine Adressen und keine Schlüssel.
- Home-Assistant-App 8.7.5.0.

## Changelog 8.7.4

**Ziel:** Die Strompreis-Seite zeigt gleich den Preis, den man wirklich zahlt.

- **Endpreis vorausgewählt:** Der Umschalter „Börse | Endpreis“ steht beim ersten Aufruf auf Endpreis. Danach gilt die letzte Auswahl, je Browser gemerkt.
- **Ohne Aufschlag** zeigt die Seite wie bisher den Börsenpreis. Die gemerkte Auswahl bleibt erhalten.
- Home-Assistant-App 8.7.4.0.

## Changelog 8.7.3

**Ziel:** Probelauf der Preissteuerung mit echtem Ladestand. Der Proxy entscheidet live, schaltet aber noch nichts.

- **Probelauf:** Mit „Nach Preis steuern“ prüft der Proxy alle 30 s, was er jetzt tun würde (laden, entladen, warten; im Preismodus gibt es nur diese drei). Die Strompreis-Seite zeigt das mit Grund. Ins Log und in `zendure_preise_probelauf.json` (14 Tage) kommt nur ein Wechsel der Handlung, nicht schon ein anderer Grund. Die Entscheidung gilt für die ganze Viertelstunde.
- **Echter Ladestand:** Probelauf und Vorschau für heute rechnen ab der laufenden Viertelstunde mit dem SoC der Geräte. Beispiel: SoC 51 % bei 45 % Reserve reicht für 3 statt 11 Viertelstunden Entladen.
- **Über Mitternacht:** Liegen die Preise für morgen vor, laufen heute und morgen in einer Rechnung. Das Laden von heute darf bis in den nächsten Tag laufen („bis morgen 00:45“), höchstens bis zum Laden von morgen. Beginnt das Laden morgen um 00:00, rückt der Block in den heutigen Abend vor, solange die Viertelstunde davor billiger ist als seine letzte (gleiche Menge). Die Ladung gilt bis zum nächsten Laden, nachts wird nicht mit Solarstrom gerechnet.
- **Teilladung:** Lohnt das volle Laden nicht, wird die Menge mit dem größten Gewinn geladen statt gar nichts.
- **Vor dem Laden nur entladen, wenn es sich lohnt:** Was vorher abgegeben wird, muss teurer nachgeladen werden (Ladepreis ÷ Wirkungsgrad + Verschleiß). Darunter wartet der Akku, mit eigenem Grund im Probelauf.
- **Wirkungsgrad und Verschleiß** stehen jetzt unter „Einstellungen → Akku“, weil sie für Laden und Entladen gelten. Leerer Wirkungsgrad = 81 % (90 % Laden × 90 % Entladen), ein gespeicherter Wert bleibt.
- **Vorrang: Preis oder Zeitplan, nie beides.** Mit „Nach Preis steuern“ ruhen alle Zeitplan-Fenster, nur Kalibrierung und Kälte-Weckruf gehen vor. Hätte ein ruhendes Fenster anders entschieden, zeigt der Probelauf das.
- **Rückfall auf warten** ohne Aufschlag, Preis, Gerätedaten oder Ladestand: Ohne diese Daten ist keine wirtschaftliche Entscheidung möglich. Fehlende Daten holt der Proxy selbst beim Shelly (`config_api`, `status_api?bg=read`, ohne zusätzlichen Poll der Speicher).
- **Neuer Schalter „Schalten“**, ab Werk aus, noch ohne Funktion. Weiterhin nur INFO. Home-Assistant-App 8.7.3.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.5.0

**Ziel:** Zwischenstand auf dem Weg zur Preissteuerung: feste Preisgrenzen und Rechnung sind beide möglich.

- **Feste Preisgrenzen:** „Laden bei höchstens“ (`lade_max_ct`) und „Entladen ab“ (`entlade_min_ct`). Leer = die Rechnung entscheidet. Mit Wert = feste Grenze für jede Viertelstunde, dazwischen wartet der Akku. Bisher grenzten die Felder die Rechnung nur ein, vorhandene Werte ergeben jetzt eine andere Vorschau.
- **Erklärung umgedreht:** Die Seite nennt den höchsten sinnvollen Ladepreis (Entladepreis × Wirkungsgrad − Verschleiß), auch als Warnung, wenn die beiden Grenzen nicht zusammenpassen.
- **Rechnung im Proxy:** Die Entscheidung rechnet jetzt der Proxy (`plan_day` in `preise.py`, neu `POST /prices/plan`), die Seite zeigt nur noch an. Grundlage für das spätere Schalten. Ergebnisse unverändert: 20 400 Zufallsfälle Viertelstunde für Viertelstunde gleich, 39 davon als fester Test.
- Anzeige „-0,0 ct“ wird zu „0,0 ct“.
- Weiterhin nur INFO, es wird nichts geschaltet.
- Home-Assistant-App 8.5.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.4.0

**Ziel:** Nachlesen können, warum die Strompreis-Seite so entscheidet, und das weitergeben können.

- **Neuer Knopf „Entscheidung erklären“** unter den Preisbalken. Er zeigt für heute und morgen Schritt für Schritt, wie die Lade- und Entladefenster entstehen: Menge, Dauer, billigster Zeitraum, Rechnung mit Wirkungsgrad und Verschleiß, Preisgrenzen und Ergebnis.
- **Grund im Klartext**, wenn nicht geladen oder entladen wird, z. B. „Der Zeitraum ist teurer als deine Preisgrenze“.
- **Kopieren:** Der ganze Text samt Einstellungen geht in die Zwischenablage, z. B. für ein GitHub-Issue. Adressen und Gerätenamen stehen nicht darin, die Geräte heißen „Gerät 1“, „Gerät 2“.
- Der Text rechnet bei jeder Eingabe mit. Noch nicht gespeicherte Änderungen sind gekennzeichnet.
- An der Vorschau selbst ändert sich nichts. Weiterhin nur INFO, es wird nichts geschaltet.
- **Bitte prüfen:** Wer in 8.2.0 auf der Strompreis-Seite gespeichert hat, hat bei „Ladeleistung“ noch 1200 W stehen. In der Erklärung steht dann „(von dir begrenzt)“. Feld leeren und speichern, wenn jedes Gerät mit seiner Max-Leistung zählen soll.
- Home-Assistant-App 8.4.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.3.1

**Ziel:** Der Strompreis bleibt da, auch wenn Energy-Charts ausfällt.

- **Ausweichquelle SMARD:** Klappt der Abruf bei Energy-Charts nicht, holt der Proxy die Preise sofort bei SMARD (Bundesnetzagentur). Das gilt für Deutschland/Luxemburg und Österreich, einzustellen ist nichts.
- **Gleiche Werte:** Energy-Charts zeigt dieselben Daten an. Im Vergleich über zwei Tage stimmten alle 192 Viertelstunden exakt überein.
- **Energy-Charts bleibt die erste Quelle.** SMARD wird nur bei einem Fehler gefragt, mit denselben Abständen.
- **Anzeige:** Unten auf der Seite steht die benutzte Quelle, der Link „Abgerufene Preise (Rohdaten)“ führt zu ihr.
- Für die Adresse bei SMARD gibt es keine offizielle Beschreibung, sie kann sich ändern. Dann gilt wieder das Verhalten von 8.3.0.
- Home-Assistant-App 8.3.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.3.0

**Ziel:** Hell und Dunkel wechseln auf Wunsch automatisch, und die Strompreis-Seite ist klarer aufgebaut und rechnet mit den Werten der Geräte (weiterhin nur INFO).

- **Tag-/Nachtsicht mit drei Stufen:** Automatik, Hell, Dunkel im Menü „Ansicht“. Zeitplan, Strompreis und Diagnose wechseln bei Automatik mit.
- **Strompreis, Werte aus den Geräten:** Ladeleistung (`maxInputPower`), Reserve (`minSoc`) und Ladegrenze (`maxSoc`) kommen aus `config_api`, ohne zusätzliche Abfragen. „Ladeleistung“ leer = Summe der Geräte. Wer noch die alte Vorgabe 1200 W stehen hat und die Summe will, leert das Feld.
- **Strompreis, Aufbau:** Einstellungen wegklappbar, „Laden aus dem Netz“ und „Entladen“ als eigene Karten, Preislinien im Diagramm, Hilfe zur Rechnung zum Ausklappen.
- **Strompreis, Abruf:** Fehlen die Preise für morgen, fragt der Proxy nach 20:00 stündlich weiter.
- **Strompreis, „Einspeisung stoppen“ entfällt:** Der Controller regelt ohnehin auf etwa 0 W Netzbezug.
- Geschaltet wird weiterhin nichts.
- Home-Assistant-App 8.3.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.2.0

**Ziel:** Der Proxy zeigt den Börsenstrompreis für heute und morgen – nur INFO, es wird nichts geschaltet.

- **Neue Seite `/preise`** (optionale Datei `preise.py`): Börsen- und Endpreis je Viertelstunde für heute und morgen. Endpreis = (Börsenpreis + Aufschlag) × (1 + MwSt).
- **Ab Werk aus:** Solange es aus ist, geht keine Anfrage ins Internet.
- **Quelle:** Day-Ahead-Preise von Energy-Charts (Fraunhofer ISE), ohne Anmeldung, Daten Bundesnetzagentur | SMARD.de unter CC BY 4.0. Preise für morgen ab 13:30.
- **Entscheidungen als Vorschau:** Einstellungen für ein späteres Steuern nach Preis werden gespeichert, die Seite zeigt nur, wann sie laden, entladen oder warten würde.
- **Technische Details:** Unter `outputHomePower` steht die gerechnete Hausabgabe, so fällt ein hängender Wert auf ([#186](https://github.com/surfer1264/Zendure-Stuff/issues/186)).
- **Zeitplan:** Die Zeitleiste steht nur noch fest, solange der Block „Fenster“ offen ist. Überschriften in der gewählten Sprache ([#188](https://github.com/surfer1264/Zendure-Stuff/issues/188)).
- Home-Assistant-App 8.2.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.1.0

**Ziel:** Die Seite `/zeitplan` ist kürzer und übersichtlicher.

- **Eine Zeitleiste für alle Geräte**, Montag bis Sonntag wählbar. Änderungen erscheinen sofort, auch vor dem Speichern.
- **Klappblöcke:** Fenster, minSoc-Reserve, Auto-Kalibrierung, Kälte-Weckruf und Hilfe sind eingeklappt und zeigen einen Kurzstand.
- **Monatsbalken** für die minSoc-Reserve.
- **Kälte-Weckruf nicht mehr experimentell:** Er hat sich in der Praxis bewährt.
- Am Schalten nach Plan ändert sich nichts, bestehende Pläne laufen unverändert weiter.
- Home-Assistant-App 8.1.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.0.3

**Ziel:** Die Leistung eines Geräts stimmt im Dashboard auch dann, wenn das Gerät eine falsche Hausabgabe meldet (Issue 186).

- **Leistung aus der Energiebilanz:** Kachel und Energiefluss rechnen jetzt `solarInputPower` + `packInputPower` − `outputPackPower` − `gridOffPower`. Positiv heißt ins Haus, negativ vom Netz. Bisher galt `outputHomePower` − `gridInputPower`. In Issue 186 meldete ein Gerät 415 W Hausabgabe, obwohl die gesamte Solarleistung in den Akku ging; jetzt stehen dort 0 W. Auch der Wert „Haus“ im Energiefluss stimmt damit.
- **Fehlende Werte:** Ohne Solar- oder Offgrid-Anschluss zählt der Wert als 0. Liefert ein älteres Script keine Akkuwerte, gilt die bisherige Rechnung.
- **`outputHomePower` unter „Technische Details“:** Der gemeldete Wert steht dort je Gerät zum Vergleich.
- **Diagnose:** Die Gerätezeile zeigt die berechnete Leistung und dahinter die gemeldeten Werte, z. B. „Leistung 0 W (gemeldet: ins Haus 415, vom Netz 0, Solar 329, Akku laedt 329)“.
- API, ThingSpeak und ThingsBoard geben `outputHomePower` weiter so aus, wie das Gerät es meldet. Am Zeitplan und an der Regelung ändert sich nichts.
- Home-Assistant-App 8.0.3.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.0.2

**Ziel:** Die Diagnose zeigt je Gerät dieselbe Leistung wie die Kachel im Dashboard.

- **Leistung wie in der Kachel:** Die Gerätezeile der Diagnose rechnet jetzt Hausabgabe minus Netzbezug, unabhängig von `acMode`. Bisher zählte sie die Hausabgabe nur bei `acMode` 2. Ein Gerät, das bei `acMode` 1 eine Hausabgabe meldete, stand deshalb mit 0 W in der Diagnose, in der Kachel aber mit dem gemeldeten Wert.
- **Einzelwerte in der Gerätezeile:** Hausabgabe, Netzbezug, Solar, Akku (lädt/entlädt) und, falls nicht 0, Offgrid, z. B. „Leistung 387 W (ins Haus 387, vom Netz 0, Solar 851, Akku laedt 464)“. So fällt auf, wenn die Werte eines Geräts nicht zusammenpassen.
- Am Dashboard, am Zeitplan und an der Regelung ändert sich nichts.
- Home-Assistant-App 8.0.2.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.0.1

**Ziel:** Der Fenster-Editor mit Sonnenzeit lässt sich auch in der Home-Assistant-App und auf dem Handy sauber bedienen.

- **Versatz als Auswahl:** Der Versatz zu Sonnenaufgang/-untergang wird aus einer Liste von −60 bis +60 min in 5-min-Schritten gewählt. Das bisherige Zahlenfeld hatte in der HA-App und auf dem Handy keine Pfeile und nahm beim Tippen auch Werte außerhalb von ±60 an (abgelehnt wurden sie erst beim Übernehmen). Ein gespeicherter Versatz außerhalb des 5-min-Rasters bleibt in der Liste wählbar.
- **Felder bündig:** Von und Bis stehen auf gleicher Höhe, Auswahl, Versatz und Uhrzeitfeld sind gleich breit und gleich hoch. Das Uhrzeitfeld ragt in der HA-App nicht mehr über den rechten Rand.
- An der Logik ändert sich nichts.
- Tests: neues `test_luecken.py` (42 Prüfungen) für bisher ungetestete Teile – voller Akku während der Plansperre (freigeben und wieder sperren), Ablehnung durch zendash (HTTP 400) und andere Schreibfehler, Eingaben aus dem Dashboard, Plandatei und minSoc-Zustand beim Start. Abdeckung von `zeitplan.py` 86 % → 88 %.
- Home-Assistant-App 8.0.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 8.0.0

**Ziel:** Ein Zeitfenster kann zu Sonnenaufgang oder Sonnenuntergang beginnen oder enden, ohne dass sich Fenster übers Jahr überschneiden.

- **Neuer Umschalter „Feste Uhrzeiten / Sonnenzeit“** auf `/zeitplan`: Mit Sonnenzeit gibt es genau ein Fenster. Start und Ende sind jeweils Sonnenaufgang, Sonnenuntergang oder eine Uhrzeit, ein Sonnenzeitpunkt wahlweise mit Versatz bis ±60 min. Außerhalb gilt „Außerhalb der Fenster“. Umschalten löscht nach Rückfrage die bisherigen Fenster. DE/EN/FR.
- **Folgetag oder selber Tag:** Am Folgetag endet ein Sonnenfenster nur, wenn es ab Sonnenuntergang (oder ab 12:00) bis Sonnenaufgang (oder bis 12:00) läuft, z. B. Sonnenuntergang bis Sonnenaufgang. Alles andere endet am selben Tag, z. B. Sonnenuntergang bis 22:00, Sonnenaufgang bis 08:00, 05:00 bis Sonnenaufgang. Ende 00:00 heißt „bis Mitternacht“.
- **Tag ohne Fenster:** Liegt bei einem Fenster am selben Tag der Start nicht vor dem Ende (z. B. Sonnenuntergang +30 min im Hochsommer nach 22:00), gibt es an diesem Tag kein Fenster – nie ein Fenster über Mitternacht. Die Fensterliste zeigt „heute kein Fenster (…)“, das Proxy-Protokoll meldet es einmal am Tag. Ein Hinweis im Editor erklärt das.
- **Ausfalltage im Jahr:** Für das gespeicherte Fenster zeigt die Fensterliste, an wie vielen Tagen der nächsten 365 es entfällt und in welchen Zeiträumen, z. B. „entfällt an 37 Tagen im Jahr: 07.06.–13.07.“. Gerechnet wird im Proxy, gezählt werden nur die Wochentage des Fensters.
- **Standort:** Sonnenzeiten aus dem Standort des Shellys, je Tag einmal berechnet. Ohne Standort nicht wählbar und nicht speicherbar; ein bekannter Standort bleibt gemerkt; fehlt er ganz, gelten 06:00/18:00 (einmal am Tag im Log, Hinweis auf der Seite). Der Selbstcheck nennt „Zeitplan mit Sonnenzeit“ beim Hinweis „Kein Standort im Shelly“.
- Die Fensterliste zeigt die heutigen Uhrzeiten des Sonnenfensters, das Proxy-Protokoll nennt sie einmal am Tag. Wechselminute zwischen Laden und Entladen, Neustart und Ladefenster-Logik arbeiten unverändert.
- **Dashboard:** Die Planleiste in der Gerätekarte zeichnet Sonnenfenster mit den heutigen Zeiten vom Proxy; entfällt das Fenster heute, zeigt sie keinen Balken.
- **Plandatei:** `from`/`to` zusätzlich `sunrise`/`sunset`, Versatz in `fromOffset`/`toOffset`. Bestehende Pläne bleiben gültig. Ältere Proxys lehnen eine Plandatei mit Sonnenfenster ab (Zeitplan aus) – nach dem Speichern eines Sonnenfensters also nicht mehr auf eine Version vor 8.0.0 zurückgehen.
- Tests: neues `test_sunwin.py` (82 Prüfungen), alle bisherigen Tests unverändert grün.
- Home-Assistant-App 8.0.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.8.0

**Ziel:** Der Proxy sammelt den SoC zum Sonnenuntergang, damit sich später auswerten lässt, wann eine Kalibrierung mit wenig Netzstrom möglich ist.

- **SoC-Aufzeichnung:** einmal am Tag zum Sonnenuntergang + 10 min je Gerät SoC, Tage seit der letzten Vollladung und ein Merker. Alle Geräte, unabhängig von Zeitplan und Kalibrierung. Ohne Standort im Shelly gilt 18:10 (Merker „Ersatzzeit“). Lief gerade Kalibrierung, Kälte-Weckruf oder manuelles Laden, ist der Wert markiert.
- Immer die letzten 30 Tage: pro Tag höchstens ein Wert, ältere fallen weg. Lücken (Proxy aus, Gerät offline) bleiben Lücken; bis 30 min nach der Zeit wird nachgeholt.
- Gespeichert in `zendure_calib_state.json` (übersteht einen Neustart), keine eigene Logdatei, keine täglichen Zeilen im Proxy-Log. Keine zusätzliche Last auf dem Shelly (gemerkter `status_api`-Stand).
- **Diagnosepaket:** neuer Abschnitt „SoC zum Sonnenuntergang +10 min“ mit einer Zeile je Gerät und min/Median/max.
- Steuert nichts – die Kalibrierung arbeitet unverändert.
- Tests: neues `test_soclog.py`.
- Home-Assistant-App 7.8.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.7.1

**Ziel:** Die Diagnose zeigt, ob der Shelly einen Standort hat.

- **Selbstcheck:** neuer Hinweis „Kein Standort im Shelly – Sonnenauf- und -untergang nach Ersatzzeiten“, nur wenn eine Funktion ihn braucht (Reserve, Auto-Kalibrierung zum Sonnenuntergang, Kälte-Weckruf). Der Text nennt die betroffenen Funktionen und wo man den Standort im Shelly einträgt. DE/EN/FR.
- **Diagnosepaket:** Im Abschnitt „Zeitplan“ steht „Standort im Shelly: vorhanden / fehlt / unbekannt (Shelly nicht erreichbar)“ und die heutigen Sonnenzeiten mit Herkunft (aus dem Standort oder Ersatzzeiten). Die Koordinaten selbst stehen nicht drin.
- Die Diagnose fragt den Standort neu, wenn der Proxy sich „kein Standort“ gemerkt hat. Ein eben im Shelly eingetragener Standort gilt damit sofort, bisher erst nach bis zu 24 Stunden.
- Home-Assistant-App 7.7.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.7.0

**Ziel:** Die Auto-Kalibrierung kann zum Sonnenuntergang starten statt zu einer festen Uhrzeit.

- **Neues Häkchen „zum Sonnenuntergang“** unter „Start ab“ auf `/zeitplan`: Fällige Geräte starten ab dem Sonnenuntergang am Standort des Shellys (dieselbe Berechnung wie beim täglichen Abgleich der Reserve). DE/EN/FR.
- **Ohne Standort im Shelly** gilt die eingestellte Uhrzeit als Ersatz; das Feld heißt dann „Ohne Standort ab“. Die Seite zeigt, welche Zeit heute gilt („Heute ab 16:38 (Sonnenuntergang …)“ bzw. „Kein Standort im Shelly – Start ab 01:00.“), das Proxy-Log meldet den fehlenden Standort einmal am Tag.
- Der Hinweistext nennt Vor- und Nachteil: abends ist der Akku meist am vollsten, dafür entlädt das Gerät am Abend nicht, solange es kalibriert.
- Plan-Datei: neues Feld `calib.sun` (Vorgabe `false`). Bestehende Pläne laufen unverändert weiter.
- Tests: `test_calib.py` um Start mit und ohne Standort und die Prüfung von `sun` ergänzt.
- Home-Assistant-App 7.7.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.6.0

**Ziel:** In den technischen Details steht jedes Akkupack einzeln.

- **Neue Zeilen „Akku 1“, „Akku 2“ …** in „Technische Details“ (nur dort): wärmster Messwert und schwächste Zelle je Pack, z. B. „14 °C · 3,21 V“. Ein schlafendes Pack zeigt „schläft“. Hat ein Gerät weniger Packs als ein anderes, stehen bei ihm „–“, damit alle Karten gleich hoch bleiben. DE/EN/FR.
- Braucht zendash_watch 4.9.0 (API-Feld `packs`). Mit einem älteren Script erscheinen die Zeilen nicht, sonst ändert sich nichts.
- Proxy: nur die Versionsnummer.
- Home-Assistant-App 7.6.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.5.1

**Ziel:** Die Zeile je Gerät beim Kälte-Weckruf auf `/zeitplan` ist verständlicher.

- **Kältewarnung mit Temperatur:** Liegt der Kälteschutz an, steht jetzt das kühlste Akkupack dabei, z. B. „Kältewarnung (kühlstes Akkupack 0 °C) – heute kein Kickstart mehr (nach Sonnenuntergang)“. Bisher stand nur „Kältewarnung.“ und der Grund klein dahinter.
- **„Kickstart“ statt „Start“:** Der Beginn eines Weckrufs heißt auf `/zeitplan` und in der Anleitung jetzt „Kickstart“ – im Feld „Kickstart nach Sonnenaufgang“, in den Wartegründen und im Hinweistext. DE/EN/FR.
- An der Logik ändert sich nichts.
- Home-Assistant-App 7.5.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.5.0

**Ziel:** Der früheste Start des Kälte-Weckrufs lässt sich an den eigenen Standort anpassen.

- **Neu auf `/zeitplan` beim Kälte-Weckruf: „Start nach Sonnenaufgang“**, 0 bis 60 min, Vorgabe 60 min wie bisher. Ein kleinerer Wert ist sinnvoll, wenn die Module früh Sonne bekommen. Eine Änderung gilt sofort nach dem Speichern.
- Ohne Standort im Shelly zählt die Zeit ab 08:00, mit der Vorgabe bleibt es also bei 09:00.
- Gespeicherte Pläne bleiben gültig und bekommen 60 min.
- Der Kälte-Weckruf ist auf `/zeitplan` und in der Anleitung als **experimentell** gekennzeichnet: An einem echten Gerät bei Frost ist er noch nicht getestet.
- Die Eingabefelder des Kälte-Weckrufs ragen auf schmalen Bildschirmen nicht mehr über den Rand.
- Home-Assistant-App 7.5.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.4.0

**Ziel:** Geräte, die im Kälteschutz keinen Solarstrom annehmen (beobachtet am SolarFlow 2400 Pro), wieder zum Heizen bringen.

- **Neu: Kälte-Weckruf** auf `/zeitplan`. Ist ein Gerät im Kälteschutz (`is_error` = 1, kühlstes Akkupack unter 10 °C), lädt der Proxy es kurz mit kleiner Leistung aus dem Netz. Das weckt Heizung und Solar; `acMode` 1 mit 0 W reicht dafür nicht. **Standard: aus, kein Gerät gewählt.**
- **Start** frühestens 60 min nach Sonnenaufgang (ohne Standort im Shelly ab 09:00) und nur bis Sonnenuntergang. **Ende**, wenn `is_error` und `heatState` 2 min durchgehend 0 sind, spätestens nach der Höchstdauer. Höchstens 2 Weckrufe je Gerät und Tag, mindestens 30 min Abstand. Nach einem Ende von Hand startet an diesem Tag keiner mehr.
- **Einstellbar:** Ladeleistung (Vorgabe 50 W), Höchstdauer (Vorgabe 4 h) und je Gerät ein Schalter.
- **Nicht gestartet** wird bei vollem Akku (steht einmal am Tag im Protokoll), laufendem Laden oder laufender Kalibrierung.
- **Vorrang wie die Auto-Kalibrierung:** Solange er läuft, schaltet kein Plan das Gerät. Danach gilt sofort wieder der Plan, ein verdrängtes Ladefenster wird nachgeholt. Das gilt jetzt auch für die Kalibrierung sofort statt nach bis zu 2 min.
- **Neustart-fest:** Zustand in der neuen Datei `zendure_coldkick_state.json`. Darin steht auch, ob Entladen und Netzladen vorher erlaubt waren – startet der Dashboard-Shelly zwischendurch neu, bleibt eine Sperre trotzdem erhalten.
- **Protokoll:** je eine Zeile, wenn der Kälteschutz beginnt, die Heizung angeht, der Kälteschutz endet und bei jedem Start und Ende, immer mit dem kühlsten Akkupack bzw. dem Grund.
- **Schneeflocke und Diagnose** erscheinen jetzt, solange der Kälteschutz anliegt: `is_error` = 1 und kühlstes Akkupack unter 10 °C (bisher 0 °C oder darunter). Die Geräte melden den Fehler erst bei Frost, halten ihn aber, bis die Akkus wieder warm sind. Der Text heißt überall einfach „Kältewarnung“.
- Neuer Test `test_cold.py`, alle Zeitplan-Tests bestanden. An einem echten Gerät im Frost noch nicht getestet.
- Braucht zendash 4.8.0. Home-Assistant-App 7.4.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.3.0

**Ziel:** Dashboard und Diagnose zeigen, wenn ein Akku gefroren ist.

- **Schneeflocke hinter dem Gerätenamen**, wenn das Gerät einen Fehler meldet (`is_error` = 1) und das kühlste Akkupack (`packTempLow`) bei 0 °C oder darunter ist. Antippen zeigt „Ein Akku ist unter 0 °C.“ (DE/EN/FR). Heizt das Gerät zugleich, stehen Flamme und Schneeflocke nebeneinander. Gerät offline oder Daten veraltet: keine Schneeflocke.
- **Diagnose:** neuer Befund „Ein Akku ist bei 0 °C oder darunter“ in Rot. Er ersetzt in diesem Fall den Hinweis „kühlstes Akkupack … °C“.
- Braucht zendash 4.8.0 (Feld `isError`). Mit älterem zendash erscheinen weder Schneeflocke noch Befund.

## Changelog 7.2.0

**Ziel:** Das Diagnosepaket zeigt Speicher, Fehler und Laufzeit beider Scripte – zendash auf dem Dashboard-Shelly und Controller auf dem Controller-Shelly.

- **Speicher und Fehler der Scripte:** Die Diagnose liest `Script.GetStatus` beider Scripte (belegt, Spitze, frei, gemeldete Fehler wie `out_of_memory` oder `crashed`) und `Sys.GetStatus` (Laufzeit des Shellys). Nur lesend und nur, wenn die Seite `/diagnose` geöffnet wird. Gleich auf allen Shellys mit Scripten (Plus, Pro, Mini, Gen3, Gen4).
- Im Diagnosepaket je Script eine Zeile mit Zustand, Speicher, Fehlern und Laufzeit des Shellys. Der Selbstcheck bleibt unverändert, daraus entstehen keine Befunde.
- Für den Controller braucht es wie bisher zendash 4.7.1 (Adresse des Controller-Shellys).
- Home-Assistant-App 7.2.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 7.1.0

**Ziel:** Die Diagnose zeigt die Version des Controllers und erkennt Kälte und niedrige Zellspannung früher.

- **Controller-Version:** Die Diagnose liest auf dem Controller-Shelly Version und Zustand des Controller-Scripts (`Script.List`, Anfang des Scripts per `Script.GetCode`). Nur wenn die Seite `/diagnose` geöffnet wird, im Betrieb keine zusätzlichen Abfragen. Neue Befunde: Controller-Shelly nicht erreichbar, kein Controller-Script gefunden, Controller-Script läuft nicht (rot), neuere Controller-Version verfügbar. Braucht zendash 4.7.1, das die Adresse des Controller-Shellys liefert; mit älterem zendash steht „Version nicht abfragbar (zendash ab 4.7.1 nötig)“.
- **Kälte:** Hinweis bei einer Gerätetemperatur unter 5 °C, Warnung, wenn das kühlste Akkupack unter 5 °C liegt (das Gerät kann dann das Laden einschränken).
- **Zellspannung unter der Freigabeschwelle:** Hinweis, wenn die schwächste Zelle zwar über der Warnschwelle, aber unter `minVoltReset` liegt. Eine Spannungssperre würde dann noch nicht aufgehoben.
- Im Diagnosepaket steht der nächste Wechsel des Zeitplans als „heute 19:00“ bzw. „morgen 19:00“ statt „in 0 Tagen“.
- Getestet mit dem echten Proxy gegen einen nachgebildeten Dashboard- und Controller-Shelly: alle neuen Befunde, Controller laufend und gestoppt, Controller nicht erreichbar. Kein Klartext von Adressen, Namen oder Token im Paket. Alle Zeitplan-Tests bestanden.
- Home-Assistant-App 7.1.0.0.

Keine Änderung am CONFIG-Block nötig. Für die Controller-Version zendash 4.7.1 aufspielen, alles andere geht auch mit älteren Scripten.

## Changelog 7.0.0

**Ziel:** Bei einem Problem schnell sehen, was los ist, und dem Support alles Nötige geben können – ohne persönliche Daten.

- **Neue Seite `/diagnose`**, im Dashboard über „Diagnose“ in der Fußzeile neben „Hilfe“.
- **Selbstcheck:** prüft Versionen (auch ob alle Proxy-Dateien zusammenpassen und ob ein neueres zendash bereitsteht), Erreichbarkeit von Shelly und KVS, Geräte offline, Watchdog, Zeitplan (Fehler, letzter Durchlauf), gesperrtes Entladen samt Grund, Zellen unter der Warnschwelle, leere Geräte, Ladegrenze bei Auto-Kalibrierung und Fehler beim Zugriff heute. Rot, gelb oder blau, in DE/EN/FR.
- **Diagnose für den Support:** eine Textdatei mit Umgebung, Befunden, Gerätewerten, Zeitplan, `config_api`, `status_api` und den letzten 300 Zeilen des Proxy-Protokolls. Zum Kopieren oder Herunterladen, vorher vollständig sichtbar.
- **Datenschutz:** Adressen werden zu `<IP-1>`, `<IP-2>` …, Schlüssel, Tokens, Seriennummern und MAC-Adressen zu `<SCHLUESSEL>`, Mailadressen und Benutzernamen in Dateipfaden werden ersetzt, Gerätenamen wahlweise zu „Geraet 1“, „Geraet 2“ …. Cloud-Schlüssel und Proxy-Konfiguration sind nie enthalten.
- **Frage stellen:** öffnet eine neue Frage in den GitHub-Diskussionen (Kategorie Q&A) mit Vorlage; die Diagnosedatei dort anhängen.
- Das Protokoll wird dafür nur im Speicher mitgeschrieben, die Ausgabe auf der Konsole bzw. im Log der Home-Assistant-App bleibt unverändert. Neue Adresse `/diag_api` (JSON).
- Getestet mit dem echten Proxy gegen einen nachgebildeten Shelly: Befunde vollständig, kein Klartext von Adressen, Namen, Token oder Benutzernamen im Paket. Alle Zeitplan-Tests bestanden.
- Home-Assistant-App 7.0.0.0.

Keine Änderung am CONFIG-Block nötig. Kein Script-Update nötig.

## Changelog 6.8.0

**Ziel:** Das Dashboard zeigt, warum das Entladen gesperrt ist, und eine Spannungssperre des Watchdogs gilt im Zeitplan nicht mehr als Eingriff von Hand.

- **Grund der Sperre in den Hinweisen** (mit zendash 4.7.0): „Entladen gesperrt · Spannungssperre“ (rot), „· Zeitplan“, „· von Hand“ oder „· extern (z. B. Home Assistant)“. Mit älterem zendash wie bisher nur „Entladen gesperrt“.
- **Neuer Hinweis „Zelle unter Warnschwelle (2,85 V < 2,90 V)“** in Rot, sobald die schwächste Zelle eines überwachten Geräts unter `minVoltWarn` liegt – auch wenn Entladen erlaubt ist, z. B. nach einer Freigabe von Hand. Braucht kein neues Script.
- **Zeitplan: „Plan · Spannungssperre“ statt „von Hand“.** Meldet zendash, dass der Watchdog gesperrt hat, bleibt der Plan zuständig. Er gibt im laufenden Fenster nicht frei – wie beim Watchdog nur von Hand oder am nächsten Wechsel, dort wie immer erst über `minVoltReset`. Protokoll: `SF800: Spannungssperre des Watchdogs - kein Eingriff von Hand, …`.
- Dashboard und Zeitplan schicken beim Schreiben `by=dash` bzw. `by=plan` mit. Ältere Scripte ignorieren das.
- Tests: alle Zeitplan-Tests bestanden, neu `test_voltlock.py` mit 15 Prüfungen.
- Home-Assistant-App 6.8.0.0.

Keine Änderung am CONFIG-Block nötig. Für den Grund der Sperre und „Plan · Spannungssperre“ zendash 4.7.0 einspielen.

## Changelog 6.7.0

**Ziel:** Jedes Gerät regelmäßig auf 100 % laden lassen (Kalibrierung), unabhängig vom Zeitplan und mit Vorrang vor ihm.

- **Auto-Kalibrierung** auf `/zeitplan`: Schalter, Startzeit, „gleichzeitig“ oder „nacheinander“, je Gerät ein Schalter und der Abstand 5 bis 29 Tage.
- **Fällig** nach dem Abstand seit der letzten echten Vollladung (`lastFull` aus zendash, Solar zählt mit). Ohne erfasste Vollladung ab dem Einschalten gezählt.
- **Laden** ab der Startzeit mit voller Leistung (`maxInputPower`), bis zendash bei 100 % stoppt.
- **Vorrang:** Während der Kalibrierung ist das Gerät für alle Pläne „nicht vorhanden“ (wie ausgenommen). Ein laufendes Ladefenster wird ohne Unterbrechung übergeben (nur `inputLimit` auf Max). Danach schaltet der Plan das Gerät sofort wie an einer Planzeit.
- **Anzeige:** Banner auf der Gerätekarte „Kalibrierung läuft – lädt auf 100 % (seit …)“, auf `/zeitplan` „Kalibrierung läuft – Pläne pausiert“ und je Gerät „zuletzt voll / fällig am“.
- **Abbruch** im Dashboard („Manuelles Laden“ beenden), Sicherheitsabbruch nach 12 h, neuer Versuch am nächsten Tag. Nicht gestartet bei `socSet` unter 100 %, ohne Watchdog/`watch` oder bei vollem Akku; bei laufendem manuellem Laden wird gewartet.
- **Neustart-fest:** Zustand in der neuen Datei `zendure_calib_state.json` (zuerst gesichert, dann geschaltet). Nach einem Proxy-Neustart wird fortgesetzt bzw. neu gestartet.
- **Protokoll** `[zeitplan] … Kalibrierung faellig / fertig / abgebrochen / nach Neustart fortgesetzt …`.
- Neues Feld `calib` im Plan, optional; ältere Pläne gelten unverändert (Kalibrierung aus).
- Tests: alle bisherigen Zeitplan-Tests und die Matrix (320 Läufe) unverändert bestanden, dazu 35 neue Prüfungen für die Kalibrierung (Vorrang mit Ladefenster und Entladen fix, Übergabe, Abbruch, Proxy-Neustart, gleichzeitig/nacheinander, socSet, 12-h-Abbruch, fremdes manuelles Laden, Ausschalten, Zählung ohne `lastFull`).
- Home-Assistant-App 6.7.0.0.

Keine Änderung am CONFIG-Block nötig. Voraussetzung: Watchdog an und `watch: true` für die Geräte.

## Changelog 6.6.1

**Ziel:** Ein Ladefenster endet auch nach einer kurzen Netzstörung pünktlich am Ziel-SoC bzw. am Fensterende.

- **Fehler behoben:** Lieferte `config_api` einmal falsche Werte – etwa weil zendash die KVS bei einer Netzstörung nicht lesen konnte und still die CONFIG-Vorgaben meldete –, hielt der Zeitplan das für „Laden von Hand beendet“ und gab das Gerät ab. Das Laden lief dann bis 100 % weiter, Ziel-SoC und Fensterende wurden nicht mehr beachtet.
- **Antworten ohne KVS auslassen:** Meldet zendash ab 4.6.2 `kvs: false`, wartet der Zeitplan und schaltet nichts. Protokoll einmal `[zeitplan] zendash kann die KVS nicht lesen …`, danach `[zeitplan] KVS wieder lesbar nach … s`.
- **Eindeutige Signale gelten sofort:** Akku voll (`socLimit` 1, Gerät online) beendet das Laden für den Plan sofort, ebenso eine Eingabe im Dashboard (der Proxy sieht sie; gilt 3 Minuten für dieses Gerät) – beim Laden wie beim Entladen-Schalter.
- **Sonst erst nach 3 Prüfungen glauben:** Ohne eindeutiges Signal gelten „lädt nicht mehr“ im Ladefenster und „Entladen von Hand verstellt“ erst, wenn es dreimal hintereinander so aussieht (beim Laden je Prüfung eine Minute). Offline zählt nicht. Das fängt Fehlantworten auch mit älterem zendash ab, sofern sie kürzer als drei Minuten sind oder die Geräte dabei offline gemeldet werden. Nur eine Änderung am Dashboard vorbei (z. B. Home Assistant direkt in die KVS) merkt der Zeitplan so rund zwei Minuten später als bisher.
- **Neue Protokollzeilen** (Beispiel `SF800`):
  - `SF800: meldet kein manuelles Laden mehr (1/3) - Laden bleibt beim Plan, pruefe erneut`
  - `SF800: laedt wieder wie geplant - 2 Fehlmeldung(en) ignoriert`
  - `SF800: Akku voll - Laden beendet, Plan gibt das Geraet ab`
  - `SF800: Laden im Dashboard beendet - Plan gibt das Geraet ab`
  - `SF800: kein manuelles Laden mehr (3x hintereinander) - Laden gilt als beendet (von Hand, nicht ueber das Dashboard)`
  - `SF800: offline - Laden bleibt beim Plan`
  - `SF800: Entladen-Schalter weicht vom Plan ab (1/3) - pruefe erneut` bzw. `Entladen von Hand freigegeben/gesperrt (Dashboard)` oder `(3x hintereinander) - Plan haelt still bis zum naechsten Wechsel`
- Ein Gerät, das das Ladefenster noch als ladend führt, gilt auch für den Entladeplan als „manuelles Laden“ – keine widersprüchlichen Meldungen bei einer Fehlantwort.
- Alle Tests des Zeitplans bestanden, dazu 30 neue Prüfungen mit dem Netzausfall aus einem Nutzer-Log (4 Minuten, 3 Geräte, Ladefenster 200 W bis 50 %).
- Empfohlen: zendash 4.6.2. Mit 4.6.1 greift nur die dreifache Prüfung.
- Home-Assistant-App 6.6.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.6.0

**Ziel:** Im Zeitplan wählen können, was außerhalb der Fenster gilt – gesperrt wie bisher oder Nulleinspeisung.

- **Außerhalb der Fenster:** neue Einstellung unter der Fensterliste, **Gesperrt** (Standard, wie bisher) oder **Nulleinspeisung**. Mit Nulleinspeisung braucht es keine eigenen Fenster mehr für die Zeit zwischen Laden und Entladen fix.
- **Neue Betriebsart „Gesperrt“** für Fenster: kein Entladen. Damit lassen sich bei „außerhalb: Nulleinspeisung“ gezielt Sperrzeiten festlegen.
- Wechselminute wie bisher: Folgt Laden direkt auf Entladen oder umgekehrt – jetzt auch auf Nulleinspeisung außerhalb der Fenster –, bleibt die erste Minute gesperrt.
- **Anzeige:** Zeitleiste und Dashboard-Leiste zeigen bei „außerhalb: Nulleinspeisung“ die Lücken türkis; Fenster „Gesperrt“ mit grauem Abzeichen. Erklärtexte angepasst (DE/EN/FR).
- **Formular „Laden“:** Leistung und „bis %“ nebeneinander, die Erklärtexte darunter. Bei schmalem Bildschirm stehen die vier Betriebsarten in zwei Reihen.
- Neues Feld `outside` im Plan (`locked` oder `zero`); ältere Pläne gelten unverändert als „gesperrt“. Ein Plan ohne Fenster tut weiter nichts, auch mit Nulleinspeisung.
- Alle Tests des Zeitplans bestanden, dazu 23 neue Prüfungen für „außerhalb der Fenster“ und die Betriebsart „Gesperrt“.
- Home-Assistant-App 6.6.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.5.1

**Ziel:** Ein Zeitfenster bis 00:00 als „bis Tagesende“ anzeigen.

- Fenster mit Ende 00:00 (z. B. 23:00–00:00) erscheinen in der Fensterliste als „23:00 – 24:00“, ohne den Zusatz „über Mitternacht“. Auch der Hinweis im Formular entfällt.
- Gerätekarte und Planzeile im Dashboard zeigen dafür „bis 24:00“ statt „bis morgen 00:00“.
- Nur Anzeige: Speicherung (weiter `"to": "00:00"`), Regelverhalten und Prüfung auf Überschneidung unverändert. Ein Fenster bis 00:00 ließ sich schon vorher anlegen und endete um Mitternacht.
- Home-Assistant-App 6.5.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.5.0

**Ziel:** Ladefenster im Zeitplan mit wählbarer Ladeleistung statt immer voller Leistung.

- **Ladeleistung je Ladefenster:** neues Feld „Leistung“ neben „bis %“, je Gerät, 50 W bis Max. Leer = wie bisher `maxInputPower` je Gerät. Ein Gerät mit kleinerem `maxInputPower` lädt mit seinem Maximum. Beim Speichern abgelehnt: über dem größten `maxInputPower` der Geräte.
- **Leistung im laufenden Fenster ändern:** Nach dem Speichern schreibt der Proxy je Gerät nur das neue `zdmc_devN_inputLimit` (ein Aufruf je Gerät, mit Pause). Das Laden läuft weiter, der gemerkte Vorzustand bleibt. Geht die Antwort verloren, wird nachgeholt, was noch fehlt. Protokoll `[zeitplan] SF800: Ladeleistung 400 W`.
- **Anzeige:** Liste, Gerätekarte, Zeitleiste und Planzeile im Dashboard nennen die Leistung („Laden mit 400 W bis 80 %“, „Plan · lädt mit 400 W bis 06:00“).
- Neues optionales Feld `chargePower` im Plan; ältere Pläne gelten unverändert (volle Leistung).
- Ladefenster, Wechselminute, Entladeplan und minSoc-Reserve unverändert (alle Tests des Zeitplans bestanden, dazu 27 neue Prüfungen für die Ladeleistung).
- Home-Assistant-App 6.5.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.4.1

**Ziel:** Die Home-Assistant-App übernimmt die Umbenennung und den täglichen Abgleich aus 6.4.0 (sie baut nur bei neuer Versionsnummer neu).

- **Name:** „minSoc-Reserve“ statt „Monats-Reserve“ auf `/zeitplan`, im Protokoll und in der Doku; Satz „Unabhängig vom Zeitplan oben“ entfällt.
- **Täglicher Abgleich zum Sonnenuntergang** (Beschreibung unter 6.4.0). Wer 6.4.0 aus dem ersten Stand installiert hat, bekommt ihn erst mit 6.4.1.
- Home-Assistant-App 6.4.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.4.0

**Ziel:** Die Reserve (`minSoc`) folgt auf Wunsch einem Wert je Kalendermonat, z. B. im Winter höher als im Sommer. Keine Änderung an den Shelly-Scripten und am Regler.

- **minSoc-Reserve auf `/zeitplan`:** eigener Abschnitt mit Schalter und zwölf Werten (Jan–Dez). Ein Wert gilt für alle Geräte. Standard aus.
- **Geschrieben** wird der bestehende Key `zdmc_devN_minSoc` – wie eine Reserve-Änderung im Dashboard. Zum Monatswechsel, beim Einschalten, nach dem Speichern geänderter Werte und nach einem Proxy-Start, wenn ein Monatswechsel verpasst wurde.
- **Täglicher Abgleich zum Sonnenuntergang:** Reserve aller Geräte mit dem Monatswert vergleichen, nur bei Abweichung schreiben. Eine Reserve von Hand gilt bis zum nächsten Sonnenuntergang. Uhrzeit aus dem Standort des Shellys (gleiche Rechnung wie die Anzeige im Dashboard), ohne Standort 18:00. Ohne Abweichung keine Zeile im Protokoll, nur eine `config_api`-Abfrage am Tag.
- **Nie gleichzeitig:** höchstens ein Gerät je Minute und nie in einer Minute, in der der Zeitplan schreibt (Laden starten/beenden, Entladen sperren/freigeben). Beginnt um 00:00 am Monatsersten ein Ladefenster, folgt die Reserve eine Minute später.
- **Grenzen wie im Regler:** 10 % bis `maxSoc` − 5 des Geräts mit dem kleinsten `maxSoc`; größere Werte lehnt die Seite beim Speichern ab. Ein Gerät, das den Wert nicht annimmt (Grenze, Ablehnung, 5 Fehlversuche), wird bis zum nächsten Wechsel ausgelassen und auf der Seite gemeldet.
- **Protokoll:** jeder Schritt als `[zeitplan] minSoc-Reserve …`, auch im Protokoll der Home-Assistant-App.
- Neue Datei `zendure_minsoc_state.json` neben dem Plan (zuletzt angewendeter Monat). Ältere Plandateien ohne minSoc-Reserve gelten weiter (minSoc-Reserve aus).
- Ladefenster, Wechselminute und Entladeplan aus 6.2.x unverändert (Tests des Zeitplans unverändert bestanden, dazu Tests für Monatswechsel mit gleichzeitigem Ladefenster und für den täglichen Abgleich mit und ohne Standort).
- Home-Assistant-App 6.4.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.3.0

**Ziel:** Bedienung im Dashboard steht im Protokoll, auch in der Home-Assistant-App. Keine Änderung an den Shelly-Scripten und am Regler.

- **Bedienungsprotokoll `[dashboard]`:** Jede Änderung, die über den Proxy läuft (`kvs_set_api`), erscheint als lesbare Zeile – auch mit `-q`, also im Protokoll der Home-Assistant-App. Beispiele: `[dashboard] SF800: Manuelles Laden gestartet (800 W)`, `[dashboard] SF800: Manuelles Laden beendet`, `[dashboard] Sollwert -10 W`, `[dashboard] SF2400: Reserve 25 %`, `[dashboard] SF2400: Entladen erlaubt aus`, `[dashboard] Fix-Entladung 300 W`, `[dashboard] Entlade-Sperre 5 %`, Offgrid EIN/Oeko/AUS.
- Nicht angekommene Änderungen mit Zusatz „nicht übernommen (HTTP …)“ bzw. „nicht vollständig übernommen“.
- Außerdem: Einrichtung gespeichert (nur Script-Nummer), ThingSpeak-/ThingsBoard-Einstellungen gespeichert, Einspeisung im Energiefluss gespeichert (an/aus). Zeitplan-Änderungen stehen wie bisher als `[zeitplan] Plan gespeichert …` drin.
- Ohne Adressen, Tokens und Schlüssel. Gerätenamen aus den `config_api`-Antworten, die ohnehin durch den Proxy laufen; vorher „Geraet N“.
- Was der Zeitplan selbst schreibt, steht weiter nur als `[zeitplan]` drin (keine doppelten Zeilen).
- Home-Assistant-App 6.3.0.0, Doku der App (Abschnitt Protokoll) ergänzt.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.2.2

**Ziel:** Ladefenster stabiler: Beenden und Beginnen nie im selben Durchlauf, kein zweites Ende nach einem bestätigten. Dazu die Versionsprüfung der Proxy-Dateien. Keine Änderung an den Shelly-Scripten und am Regler.

- **Fehler behoben – manuelles Laden nach dem Ladefenster wurde beendet:** Am Fensterende wartete der Plan bis zu einer Minute auf die Bestätigung in `config_api`. Startete man in dieser Zeit im Dashboard das manuelle Laden, schickte der Plan das Ende noch einmal und brach es ab. Jetzt schickt er nach einem erfolgreich geschriebenen Ende keins mehr nach; ein Laden danach läuft bis zum Beenden von Hand oder bis `socLimit` 1.
- **Wechselminute zwischen Laden und Entladen:** Folgen Lade- und Entladefenster direkt aufeinander (in beide Richtungen), gilt die erste Minute als gesperrt. An der Planzeit schließt der Proxy das alte Fenster ab (Laden beenden mit „Entladen aus“ bzw. Entladen sperren, Fix-Leistung 0), eine Minute später beginnt er das neue. Beenden und Beginnen landen so nie im selben Durchlauf in der KVS, und das Gerät wechselt die Richtung über Standby – auch beim Wechsel Entladen → Laden, bei dem der Richtungswechsel-Schutz des Controllers nicht greift. Wechsel ohne Richtungsumkehr (Nulleinspeisung ↔ fix, Laden ↔ Laden, gesperrt ↔ …) bleiben ohne Pause. Die Anzeige „bis …“ berücksichtigt die Minute.
- **Versionsnummer in `zeitplan.py` und `ts_bridge.py`:** Beide tragen jetzt `VERSION`, immer gleich der Proxy-Version. Der Proxy schreibt sie beim Start ins Protokoll und warnt, wenn eine Datei nicht passt, z. B. „WARNUNG: zeitplan.py ist aelter als 6.2.2, Proxy 6.2.2 – bitte alle Proxy-Dateien aus demselben Release verwenden“. Betrifft vor allem das Python-Script und Synology, wo die Dateien einzeln getauscht werden.
- **Hinweis Home Assistant:** Die drei Punkte lagen zeitweise schon unter 6.2.1.0 auf GitHub. Home Assistant baut eine App aber nur bei neuer Versionsnummer neu – wer 6.2.1.0 installiert hat, bekommt sie erst mit 6.2.2.0.
- Home-Assistant-App 6.2.2.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.2.1

**Ziel:** Der Zeitplan startet und beendet das Laden so vorsichtig wie das Dashboard und verliert kein Laden aus dem Blick. Keine Änderung an den Shelly-Scripten und am Regler.

- **Fehler behoben – Laden lief bis voll:** Kam der Start auf dem Shelly an, aber die Antwort nicht beim Proxy (z. B. Zeitüberschreitung), hielt der Plan das Laden für ein manuelles und ließ es in Ruhe. Ziel „bis %“ und Fensterende griffen dann nicht. Jetzt gilt ein Gerät, das nach einem Startversuch des Plans lädt, als vom Plan gestartet.
- **Ein Aufruf je Gerät:** Laden starten und beenden schickt der Proxy je Gerät in einem eigenen `kvs_set_api`-Aufruf, nacheinander mit 1,5 s Pause – wie das Dashboard, das immer nur ein Gerät schreibt. Sperre und Fix-Leistung des Entladeplans gehen vorher in einem eigenen Aufruf raus. Bisher steckte alles in einem Aufruf; bei zwei Geräten bis zu 8 Keys, was mit eigenem Controller-Shelly (`kvsHost`) an die 25 s Zeitlimit kommen konnte.
- **Abgebrochener Start wird zurückgesetzt:** Kommt ein Start nur teilweise an (z. B. „Laden vom Netz“ schon aus, Ladeleistung noch nicht gesetzt) und wird er nicht mehr nachgeholt – Ziel erreicht, Fensterende oder Plan aus –, stellt der Proxy „Laden vom Netz“ und die Ladeleistung wieder auf den Stand vor dem Versuch. „Entladen erlaubt“ schaltet wie bisher der Entladeplan, bei ausgeschaltetem Plan kommt auch dieser Schalter zurück. Log: „Ladestart kam nur teilweise an – Schalter zurückgesetzt“.
- Home-Assistant-App 6.2.1.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.2.0

**Ziel:** Der Zeitplan kann zu festen Zeiten aus dem Netz laden – mit demselben Ablauf wie „Manuelles Laden“ im Dashboard. Keine Änderung an den Shelly-Scripten und am Regler.

- **Neue Betriebsart „Laden“** für Fenster auf `/zeitplan`, mit optionalem Ziel **bis %** (1–99). Lade- und Entladefenster dürfen sich nicht überschneiden, aber direkt aneinander anschließen. Außerhalb der Entladefenster bleibt Entladen gesperrt, also auch im Ladefenster.
- **Start am Fensterbeginn** für jedes Gerät, das dem Plan folgt: ein `kvs_set_api`-Aufruf mit `dischargeAllowed` 0, `reverse` 0 und `inputLimit` = `maxInputPower` (wie „Max“ im Dashboard). `zendash_watch` merkt sich dabei wie beim Dashboard den Zustand vor dem Laden.
- **Nicht gestartet** wird, wenn das Gerät schon das Ziel erreicht hat, voll ist (`socLimit` 1) oder schon manuell lädt. Ist es offline, startet das Laden, sobald es im Fenster wieder erreichbar ist.
- **Ende** beim Ziel-SoC, bei `socLimit` 1 (Auto-Stop von `zendash_watch`) oder am Fensterende. Der Proxy schreibt nur `inputLimit` 0; `zendash_watch` stellt den Zustand vor dem Laden her. Folgt keine Entladefreigabe, geht `dischargeAllowed` 0 gleich mit. Danach schaltet der Entladeplan das Gerät wie an einer Planzeit.
- **Von Hand:** „Manuelles Laden beenden“ im Dashboard bricht ab; im selben Fenster startet der Plan nicht neu. Plan ausschalten oder Schalter **folgt** aus beendet ein laufendes Laden des Plans ebenfalls.
- **Neustart des Proxys** mitten im Fenster: Ein laufendes Laden wird übernommen und wie geplant beendet; ein neues startet erst im nächsten Ladefenster.
- Während eines Ladefensters prüft der Proxy jede Minute statt alle zwei Minuten, mit den Werten, die ohnehin abgefragt werden (`status_api?bg=read`).
- **Anzeige:** Ladefenster in Blau in der Zeitleiste und als Badge; Zustand „Plan · lädt bis 06:00“ bzw. „Plan · lädt bis 80 %, längstens bis 06:00“ auf `/zeitplan` und in der Gerätekarte des Dashboards. Die Gerätekarte zeigt außerdem wie beim Laden von Hand „manuelles Laden aktiv“.
- `GET /schedule` liefert zusätzlich `soc` (Ziel im aktuellen Ladefenster) und den Gerätezustand `charge`. Plandatei: Fenster mit `"mode": "charge"` und optional `"soc"`. Ältere Proxys lehnen einen solchen Plan beim Laden ab (Zeitplan aus).
- **Taste Z** auf `/zeitplan` führt zurück zum Dashboard (wie **Z** im Dashboard zum Zeitplan). Nicht beim Tippen in Eingabefeldern; bei ungespeicherten Änderungen fragt der Browser nach.
- Home-Assistant-App 6.2.0.0.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.1.0

**Ziel:** Der konfigurierte Sollwert des Controllers kommt auf Wunsch nach ThingsBoard, als Attribut beim Gerät „Netz“. Keine Änderung an den Shelly-Scripten und am Regler.

- **Neues Häkchen auf `/thingsboard`:** „Sollwert des Controllers (W) als Attribut `setpoint`“, Standard **aus**. Bestehende Einstellungen bleiben unverändert, ohne Häkchen fragt der Proxy nichts zusätzlich ab.
- **Nur bei Änderung:** gesendet wird beim ersten bekannten Wert nach einem Neustart oder Speichern und danach nur, wenn sich der Sollwert ändert. 0 W (Nulleinspeisung) wird wie jeder andere Wert gesendet. Attribute kosten in ThingsBoard keinen Datenpunkt.
- **Quelle `config_api`:** Der Proxy nimmt den Wert aus den `config_api`-Antworten, die Dashboard und Zeitplan ohnehin abrufen. Ohne beide fragt er `config_api` höchstens alle 15 Minuten selbst ab, nach dem Minutenversand und nie gleichzeitig mit den `status_api`-Abfragen.
- Braucht das Token für „Netz“. Die Telemetrie `gridPower` bleibt unverändert.
- Neuer Schlüssel `setpointAttr` in `zendure_thingsboard_config.json` (fehlt = aus).
- Home-Assistant-App 6.1.0.0. Das Dashboard ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.0.2

**Ziel:** Die helle Variante erfüllt die Kontrastregeln für Bedienelemente (WCAG 2.2 AA). Keine Änderung an den Shelly-Scripten und am Regler.

- **Barrierefreiheit (heller Modus, WCAG 1.4.11):** Schalter „aus“ mit sichtbarem Rahmen (vorher 1,2 : 1, jetzt 5,7 : 1), Schalter „an“ in Grün etwas dunkler (`#168577`, 4,2 : 1 statt 2,9 : 1), Schiene des Sollwert-Reglers mit Rahmen (vorher 1,2 : 1, jetzt 6,1 : 1), gewählter Reiter in den Einstellungen mit deutlichem Rahmen (vorher 1,9 : 1, jetzt 5,7 : 1). Der dunkle Modus bleibt unverändert.
- **Hilfe-Tipp (WCAG 4.1.2):** Ist kein Tipp offen, ist das Tipp-Element ausgeblendet. Bisher lasen Screenreader ein leeres Element mit der Rolle „Tooltip“ ohne Namen. Beim Antippen erscheint der Tipp wie bisher.
- Geprüft mit axe-core 4.10 (WCAG 2.2 A/AA) und eigener Kontrastrechnung in Edge: PC und Handy, Geräte, Energiefluss, technische Details, entsperrt mit Einstellungen, Menü offen – keine Verstöße. Tastaturbedienung und Screenreader nicht von Hand geprüft.
- Home-Assistant-App 6.0.2.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.0.1

**Ziel:** Der Energiefluss bleibt im hellen Modus auch nachts gut lesbar. Keine Änderung an den Shelly-Scripten und am Regler.

- **Heller Modus mit Hintergrund (Bild/Bewegung) bei dunklem Himmel:** Ab der Dämmerung (Sonne mehr als 4° unter dem Horizont) zeigt der Energiefluss die Farben des dunklen Modus – dunkle Kacheln, helle Linien, Fließpunkte und Schrift. Bisher waren die Linien auf dem Nachthimmel praktisch unsichtbar und die weißen Kacheln wirkten grell.
- Nur der Energiefluss wechselt, die übrige Seite bleibt hell. Am Tag, ohne Hintergrund und im dunklen Modus bleibt alles wie bisher. Umgeschaltet wird mit der minütlichen Neuberechnung des Himmels.
- Home-Assistant-App 6.0.1.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 6.0.0

**Ziel:** Den Energiefluss auf dem Handy quer im Vollbild zeigen, ohne die übrige Seite. Keine Änderung an den Shelly-Scripten und am Regler.

- **Neuer Knopf im Energiefluss** rechts neben dem Hintergrund-Knopf (Symbol: vier Ecken). Nur auf Handy und Tablet (Touch ohne Maus) im Querformat; am PC und im Hochformat ausgeblendet. Ohne Standort am Shelly fehlt nur der Hintergrund-Knopf, der Vollbild-Knopf bleibt.
- **Vollbild nur für den Energiefluss:** Das Flowchart wird so groß, dass es ohne seitliches Wischen auf das Display passt; Geräteauswahl, Hintergrund (Bild/Bewegung) und Linien laufen mit. Mit Fullscreen-API (Android, iPad) echtes Vollbild, sonst (Safari auf dem iPhone) legt sich der Energiefluss über die Seite – dort bleiben die Safari-Leisten sichtbar, als Home-Bildschirm-App nicht.
- **Beenden:** gleicher Knopf, Zurück-Geste/Esc, Drehen ins Hochformat oder Wechsel zur Geräteansicht. Ein Seiten-Vollbild aus dem Menü bleibt danach bestehen.
- **iPad/iPhone:** Die Knopfzeile hält oben gut 3 rem Abstand, weil Safari im Vollbild dort eigene, halb durchsichtige Bedienelemente einblendet.
- **Display bleibt an,** solange das Vollbild läuft, wo der Browser es erlaubt (Wake Lock, nur über https, z. B. Home Assistant).
- Geprüft mit Edge (Handy-Emulation 844 × 390 quer und 390 × 844 hoch, PC 1280 × 720). Echtes Vollbild auf dem Gerät noch nicht geprüft.
- Home-Assistant-App 6.0.0.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.8.2

**Ziel:** Die Knöpfe passen auf dem Handy wieder in eine Zeile – auch bei Ansichtsgröße A2 und A3. Keine Änderung an den Shelly-Scripten und am Regler.

- **Kopfzeile:** Der Status-Punkt sitzt in der Uhr-Pille (eine Pille weniger). Auf schmalen Bildschirmen zeigt das Menü nur ⚙, Uhr links, Schloss und ⚙ rechts. „Verbinde…“/„Verbindungsproblem“ ist dort nur noch am roten Punkt zu sehen, Antippen zeigt die Erklärung, Screenreader lesen den Text weiter vor.
- **Details:** eigener runder Knopf (Symbol `</>`) neben **Geräte | Energiefluss** statt dritter Teil des Umschalters. Auf schmalen Bildschirmen füllt der Umschalter die ganze Breite, die Überschrift „Geräte“/„Energiefluss“ entfällt dort (für Screenreader bleibt sie). Tastenkürzel **T** wie bisher.
- **Energiefluss:** Hintergrund über einen runden Knopf, der Aus → Bild → Bewegung durchschaltet, statt drei Knöpfen. Die Geräteauswahl bricht nicht mehr um, sondern lässt sich waagerecht wischen.
- **Grenze für „schmal“ wächst mit der Ansichtsgröße:** Abgefragt wird die Breite von Kopfzeile bzw. Leiste (Container Query, 37 em) statt fester 640 px Fensterbreite. Bei A1 ab 600 px, bei A2 ab 690 px, bei A3 ab 780 px Inhaltsbreite. iPad quer und PC bleiben unverändert, iPad hochkant wird bei großer Schrift kompakt.
- **Ansichtsgröße A4 (150 %) entfällt.** Eine gemerkte A4 wird beim nächsten Laden zu A3, auch für die Zeitplan-Seite.
- Geprüft mit Edge bei 360, 402, 820 und 1280 px in DE und FR. Im Extremfall (Französisch, A3, 360 px) wird „Flux d’énergie“ gekürzt, nichts ragt mehr aus dem Bild. Safari ab iOS 16 und Chrome ab 105 unterstützen Container Queries.
- Home-Assistant-App 5.8.2.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.8.1

**Ziel:** Technische Details direkt auf dem Dashboard schalten statt über das Menü „Ansicht“. Keine Änderung an den Shelly-Scripten und am Regler.

- **Taste „Details“** (technische Details) sitzt jetzt im Umschalter: **Geräte | Energiefluss | Details**, durch einen dünnen Strich abgesetzt, weil sie unabhängig ein/aus schaltet. Sichtbar in beiden Ansichten, eingeschaltet farbig hinterlegt wie die gewählte Ansicht. Der Zustand wird weiter pro Browser gemerkt, Tastenkürzel **T** und „Ansicht zurücksetzen“ wirken wie bisher.
- **Menü „Ansicht“:** die Zeile „Technische Details“ entfällt.
- Home-Assistant-App 5.8.1.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.8.0

**Ziel:** Zeitplan, Technische Details und Übersicht lassen sich per Tastenkürzel aufrufen. Keine Änderung an den Shelly-Scripten und am Regler.

- **Tastenkürzel auf der Startseite:** **Z** öffnet den Zeitplan, **T** schaltet Technische Details ein/aus, **O** klappt die Übersicht auf/zu, **?** zeigt die Kürzel 6 s lang unten an. Ohne Zeitplan im Proxy meldet **Z** „Zeitplan nicht verfügbar“.
- **Keine Konflikte:** Die Kürzel greifen nicht beim Tippen in Eingabefeldern und nicht mit Strg, Alt oder Cmd. Groß- und Kleinschreibung ist egal.
- **Menü „Ansicht“:** neue Zeile „Tastenkürzel“ mit der Liste. Die Schalter tragen `aria-keyshortcuts` für Screenreader.
- Home-Assistant-App 5.8.0.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.7.2

**Ziel:** Fehlerkorrektur zu 5.7.1 – ohne Offgrid-Steckdose verschwindet jetzt auch die Flusslinie.

- **Offgrid-Linie:** Bei Geräten ohne Offgrid-Steckdose (z. B. SolarFlow 800) war in 5.7.1 nur der Knoten ausgeblendet, Linie und Spur blieben stehen. Jetzt verschwinden beide mit dem Knoten.
- Home-Assistant-App 5.7.2.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.7.1

**Ziel:** Der Energiefluss zeigt Offgrid nur noch, wenn ein Solarflow eine Offgrid-Steckdose hat. Keine Änderung an den Shelly-Scripten und am Regler.

- **Offgrid nur mit Steckdose:** Knoten, Linie und Punkte erscheinen nur, wenn im gewählten Ausschnitt mindestens ein Gerät eine Offgrid-Steckdose hat (bei „Gesamt“ irgendein Gerät, sonst genau das gewählte). Erkannt wird das wie beim Reiter „Offgrid“ an `offGrid` (Report `gridOffPower`). Bisher stand der Knoten immer da, ohne Steckdose mit „nicht belegt“.
- **Gemischte Anlagen:** Bei „Gesamt“ zählt die Summe der Geräte mit Steckdose. Ein einzeln gewähltes Gerät ohne Steckdose zeigt keinen Offgrid-Knoten.
- **Kein Flackern:** Der Browser merkt sich je Gerät „hat Steckdose“ (`localStorage`). Ist ein solches Gerät offline, bleibt der Knoten stehen und zeigt „keine Daten“. Meldet ein Gerät online keinen Offgrid-Wert mehr (z. B. nach einem Tausch), oder ist es nicht mehr konfiguriert, fällt es aus der Merkliste.
- **Steckdose aus:** Ist die Offgrid-Steckdose am Gerät ausgeschaltet (`gridOffModeHw` = 2) und fließt nichts, steht unter dem Knoten „Steckdose aus“.
- Home-Assistant-App 5.7.1.0. Der Proxy ändert sich nur in der Versionsnummer.

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.7.0

**Ziel:** Eine zusätzliche Einspeisung im Haushalt (Balkonkraftwerk, weiterer Wechselrichter), die ein Shelly misst, erscheint im Energiefluss, und der Hausverbrauch stimmt wieder. Keine Änderung an den Shelly-Scripten und am Regler.

- **Einstellung:** Menü **Ansicht → Einspeisung**: Schalter, frei wählbarer Name (bis 24 Zeichen) und bis zu zwei IP-Adressen. Gespeichert beim Proxy in `zendure_einspeisung_config.json` (HA-App: Datenordner), gilt für alle Browser. Neue Adresse `/einspeisung` (GET, mit `?mess=1` samt Messung; POST zum Speichern, nur JSON).
- **Messung im Proxy:** Der Proxy fragt die Shellys direkt ab, beide parallel, nur solange ein Browser den Energiefluss zeigt (Zwischenspeicher 2 s für mehrere Browser). Typ wird selbst erkannt: `Shelly.GetStatus` mit `switch:0`/`pm1:0` (`apower`), `em1:0` (`act_power`), `em:0` (`total_act_power`); ohne RPC Gen1 `/status` mit `meters[0]` bzw. `emeters` (3EM: Summe der drei Phasen). Kein Passwortschutz.
- **Testabfrage beim Speichern:** Bei eingeschalteter Funktion fragt der Proxy jede Adresse einmal ab und speichert nur, wenn alle einen Leistungswert liefern. Sonst „Nicht gespeichert: Shelly unter … nicht erreichbar“ bzw. „… liefert keine Leistung“, Schalter und Eingaben bleiben zum Korrigieren stehen. Ungültige IP-Adressen werden abgelehnt. Bei Erfolg zeigt die Bestätigung die aktuelle Leistung je Shelly. Ausschalten speichert ohne Test.
- **Wert:** je Shelly der Betrag (Vorzeichen je nach Generation verschieden), unter 5 W = 0 (Ruheverbrauch nachts), Summe der erreichbaren Shellys.
- **Hausverbrauch im Energiefluss:** Haus = Netzsaldo + Summe der Ausgänge + Einspeisung. Bisher fehlte die Einspeisung, der Hausverbrauch war um genau diese Leistung zu niedrig.
- **Anzeige:** eigener Knoten über dem Haus (Rahmen wie PV, Punkte laufen ins Haus), nur im Energiefluss, nur bei „Gesamt“ und nur, wenn eingeschaltet und eine Adresse eingetragen ist. Ein Shelly nicht erreichbar: „1 von 2 offline“, es zählt der erreichbare. Keiner erreichbar: Knoten grau mit „offline“, die Einspeisung fehlt in der Hausrechnung. DE/EN/FR.
- Home-Assistant-App 5.7.0.0

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.6.0

**Ziel:** Jedes Entladefenster im Zeitplan bekommt eine Betriebsart – Nulleinspeisung oder Entladen mit fester Leistung. Braucht das Shelly-Script ab 4.1.0, keine Änderung an den Shelly-Scripts und am Regler.

- **Betriebsart je Fenster:** Beim Bearbeiten eines Fensters wählst du **Nulleinspeisung** (Regelung nach Zähler) oder **Entladen fix** mit Leistung in Watt. Der Proxy schreibt dazu neben `zdmc_devN_dischargeAllowed` auch `zdmc_dischargeFixed` (im Fenster „fix“ die Leistung, sonst 0). Außerhalb der Fenster ist Entladen weiterhin immer gesperrt. Bestehende Pläne laufen unverändert weiter: Fenster ohne Betriebsart gelten als Nulleinspeisung.
- **Planwechsel:** Jeder Wechsel der Betriebsart zählt als Planzeit, auch fix 800 W → Nulleinspeisung oder 800 W → 200 W.
- **Fix-Leistung von Hand:** Verstellst du die Fix-Leistung im Dashboard, gilt das bis zum nächsten Wechsel; die Plan-Seite zeigt es an. Stellst du sie wieder auf den Planwert, übernimmt der Plan wieder.
- **Prüfung:** Die Plan-Seite und der Proxy lassen nur Leistungen ab `dischargeStartupPower` bis zur Summe `maxOutput` zu und keine sich überschneidenden Fenster. Lehnt das Shelly-Script einen Wert trotzdem ab, zeigt die Plan-Seite den Fehler und der Proxy versucht es erst beim nächsten Wechsel wieder.
- **Schreiben:** Alle Änderungen gehen in einem `kvs_set_api`-Aufruf raus, in der Reihenfolge sperren → Fix-Leistung → freigeben, damit kein Zwischenstand mehr entlädt als geplant. Nach jedem Schreibversuch liest der Proxy frisch nach; kam nur ein Teil an, schreibt er beim nächsten Durchlauf nur den Rest.
- **Anzeige:** Plan-Seite mit Etikett je Fenster, farbiger Zeitleiste (türkis Nulleinspeisung, orange fix, grau gesperrt), Legende und Hinweis zur Fix-Leistung. Die Gerätekarte im Dashboard zeigt z. B. „Plan · fix 800 W bis 15:00“ und die Leiste in denselben Farben. DE/EN/FR.
- **Zeitplan nach manuellem Laden:** Bisher blieb „Plan · pausiert … (manuelles Laden)“ bis zum nächsten Planwechsel stehen, auch wenn das Laden längst beendet war. Jetzt übernimmt der Plan bei seiner nächsten Prüfung (spätestens nach zwei Minuten) wieder, wenn „Entladen erlaubt“ zum Plan passt. Weicht der Schalter ab, zeigt die Karte „von Hand · bis …“; ist der Akku voll, gilt die Regel für vollen Akku. Gerätekarte und Plan-Seite zeigen das Ende des manuellen Ladens sofort an.
- Home-Assistant-App 5.6.0.0

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.5.1

**Ziel:** Zeitplan hält die Sperre auch nach vollem Akku ein, und der Energiefluss zeigt PV-Durchleitung richtig an. Braucht das Shelly-Script ab 4.1.0.

- **Zeitplan, voller Akku:** Bei vollem Akku (`socLimit 1`) gibt der Plan weiterhin frei, damit Solarstrom durchkommt. Neu: Ist der Akku danach nicht mehr voll und gibt er selbst mehr als 30 W ab (`packInputPower`), sperrt der Plan wieder – bisher blieb das Gerät bis zum nächsten Planwechsel frei und entlud außerhalb der Fenster. Wird der Akku wieder voll, gibt der Plan erneut frei. Hilfetexte der Plan-Seite (DE/EN/FR) angepasst.
- **Energiefluss und Gerätekarten:** Die AC-Leistung wird jetzt aus `outputHomePower − gridInputPower` berechnet, unabhängig von `acMode`. Ein volles Gerät in `acMode 1`, das PV ans Haus durchreicht, zeigte bisher 0 W und im Energiefluss „Akku lädt“; auch der Hausverbrauch war zu niedrig.
- **Akku im Energiefluss:** direkt gemessen (`outputPackPower − packInputPower`), die bisherige Rechnung PV − AC − Offgrid bleibt als Rückfall.
- Home-Assistant-App 5.5.1.0

Keine Änderung am CONFIG-Block nötig.

## Changelog 5.5.0

**Ziel:** Entladen nach Zeitplan und nur noch ein Dashboard. Braucht das Shelly-Script ab 4.1.0, keine Änderung an den Shelly-Scripts.

- **Zeitplan (neu):** Auf der Seite `/zeitplan` legst du Entladefenster für alle Geräte fest (Von/Bis, Wochentage, auch über Mitternacht). In den Fenstern darf entladen werden, außerhalb ist Entladen gesperrt. Der Proxy schaltet dazu `zdmc_devN_dischargeAllowed` über `kvs_set_api`. Je Gerät lässt sich wählen, ob es dem Plan folgt.
- **Regeln:** Geschaltet wird nur zu den Planzeiten; was du dazwischen von Hand umstellst, bleibt bis zum nächsten Wechsel. Sperren klappt immer. Freigegeben wird nur, wenn die schwächste Zelle über `minVoltReset` des Watchdogs liegt, sonst neuer Versuch alle zwei Minuten. Manuelles Laden und voller Akku unterbrechen den Plan für das Gerät bis zum nächsten Wechsel, bei vollem Akku wird vorher freigegeben.
- **Watchdog nötig:** Der Plan braucht den Watchdog im zendash-Script und schaltet nur Geräte mit `watch: true`. Er liest nur dessen Werte mit (`status_api?bg=read`), fragt die Speicher also nicht zusätzlich ab. An den Planzeiten schaltet er sofort, dazwischen prüft er alle zwei Minuten.
- **Gerät offline:** Gesperrt wird trotzdem, freigegeben erst, wenn das Gerät wieder erreichbar ist. Plan-Seite und Gerätekarte zeigen dann „Plan · Gerät offline“.
- **Dashboard:** Menü „Ansicht“ hat den Eintrag „Zeitplan“. Jede Gerätekarte zeigt bei aktivem Plan eine Zeile mit Zustand und nächstem Wechsel und eine dünne Leiste für heute; Antippen öffnet den Zeitplan.
- **Proxy:** neue Datei `zeitplan.py` (optional wie `ts_bridge.py`), neue Adressen `/zeitplan`, `/schedule` (GET/POST) und `/fonts.css`. Der Plan liegt in `zendure_schedule_config.json` und richtet sich nach der Uhrzeit des Proxy-Rechners. Antworten von `config_api` und `status_api`, die das Dashboard holt, nutzt der Plan mit.
- **„von Hand“ sofort:** Schaltest du „Entladen erlaubt“ abweichend vom Plan um, zeigen Gerätekarte und Plan-Seite sofort „von Hand · bis …“, nicht erst nach der nächsten Prüfung im Proxy. Stellst du ihn wieder auf den Planstand, verschwindet „von Hand“ sofort und der Plan übernimmt das Gerät wieder. Der Proxy zieht Schaltvorgänge aus dem Dashboard dafür gleich nach.
- **Gerätekarten:** Bei gesperrter Bedienung stehen die technischen Details in allen Karten wieder auf gleicher Höhe, auch wenn nur eine Karte die Zeitplan-Zeile zeigt.
- **Klassisches Dashboard entfernt:** `zendure-dashboard.html` gibt es nicht mehr, `/klassisch` führt auf die Startseite. Die Kennung für das Versions-Manifest trägt jetzt `zendure-dashboard-neu.html`.
- Home-Assistant-App 5.5.0.0

## Changelog 5.4.4

**Ziel:** Verbindungsstatus als Punkt und neue Werte für ThingsBoard. Braucht das Shelly-Script ab 4.1.0.

- **Verbindungsstatus (neues Design):** Statt „Live · Poll alle 4s“ steht oben rechts nur noch der grüne Punkt. Der Tooltip erklärt ihn: Das Dashboard fragt alle 4 s den Status beim Shelly-Script ab, grün heißt, die letzte Abfrage hat geklappt. Bei einem Verbindungsproblem bleiben roter Punkt und Text wie bisher, mit eigenem Tooltip. Das klassische Dashboard ist unverändert.
- **ThingsBoard-Upload:** neue wählbare Werte `temp` (Gerätetemperatur), `packTempLow` (kühlstes Akkupack) und `heatState` (Heizung, 0 aus / 1 an), auf `/thingsboard` standardmäßig aus. `heatState` geht wie `minSoc` nur bei Änderung raus, dazu einmal am Tag und nach einem Neustart. Die Werte brauchen das Shelly-Script ab 3.5.9 (`temp`), 4.2.0 (`heatState`) bzw. 4.3.0 (`packTempLow`), sonst fehlen sie.
- Home-Assistant-App 5.4.4.0

## Changelog 5.4.3

**Ziel:** Optische Kleinigkeiten im Kopf des Dashboards. Braucht das Shelly-Script ab 4.1.0.

- Das Dashboard bekommt kleine optische Änderungen in beiden Designs.
- Der Proxy hat nur die neue Versionsnummer bekommen.
- Home-Assistant-App 5.4.3.0

## Changelog 5.4.2

**Ziel:** iOS übernimmt das Zeichen „ZS“ beim Hinzufügen zum Home-Bildschirm. Braucht das Shelly-Script ab 4.1.0.

- **Icon-Links relativ:** Das Dashboard verweist auf `favicon.svg` und `apple-touch-icon.png` ohne führenden Schrägstrich. Damit kommen die Icons auch über die Seitenleiste von Home Assistant (Ingress) vom Proxy und nicht von Home Assistant.
- **Neu laden erzwingen:** Die Links tragen `?v=5.4.2`, damit iOS und Browser ein zwischengespeichertes altes Symbol nicht weiterverwenden.
- **HEAD-Anfragen:** Der Proxy beantwortet Anfragen nach den Icons jetzt auch per HEAD, vorher kam „nicht gefunden“.
- Home-Assistant-App 5.4.2.0

## Changelog 5.4.1

**Ziel:** Das Zeichen „ZS“ auch als Symbol im Browser-Tab und auf dem Home-Bildschirm. Braucht das Shelly-Script ab 4.1.0.

- **Favicon:** Der Proxy liefert statt des Blitzes die Ligatur „ZS“ aus dem Designsystem (Teal nach Amber auf dunklem Grund), für `favicon.svg` und `favicon.ico`.
- **Home-Bildschirm (iOS):** Dasselbe Motiv als PNG 180 × 180 für alle `apple-touch-icon`-Pfade. Ein schon angelegtes Symbol auf dem Home-Bildschirm bleibt, bis es neu hinzugefügt wird.
- Das Dashboard hat nur die neue Versionsnummer bekommen.
- Home-Assistant-App 5.4.1.0

## Changelog 5.4.0

**Ziel:** Aufgeräumte Fußzeile im neuen Design und eigenes Zeichen im Kopf des Dashboards. Braucht das Shelly-Script ab 4.1.0.

- **Fußzeile:** Sichtbar bleiben Version, Update-Hinweis, Abfragefehler und der Link „Hilfe“.
- **„Mehr ▾“:** Klappt die Einrichtung auf (IP / Script-ID, ThingSpeak, ThingsBoard, Log-Bericht), dazu Verlauf und letzte Aktualisierung. Die Wahl wird nicht gespeichert.
- **API-Links:** `config_api`, `status_api` und `kvs_set_api` erscheinen nur noch bei eingeschalteten technischen Details.
- **Update-Hinweis:** in Fettschrift, damit er auffällt. Der Satz „Eigenständige Seite …“ entfällt.
- **Ligatur „ZS“ (beide Designs):** Links neben „ZENDURE // GRID“ steht jetzt das Zeichen „ZS“ für Zendure und Shelly.
- **Größe und Farben:** Das Zeichen reicht von der Oberkante von „ZENDURE“ bis zur Grundlinie der Unterzeile und passt sich an Ansichtsgröße, Sprache und Fensterbreite an. Tag- und Nachtansicht haben eigene Farben.
- Der Proxy hat nur die neue Versionsnummer bekommen.
- Home-Assistant-App 5.4.0.0 und 5.4.0.1

## Changelog 5.3.0

**Ziel:** Der Solarflow-Knoten im Energiefluss zeigt, was das Gerät insgesamt macht. Braucht das Shelly-Script ab 4.1.0.

- **Solarflow-Knoten (neues Design):** Der Untertext lautet jetzt „gibt ab“ (AC über 5 W oder Offgrid ab 5 W), „nimmt auf“ (sonst AC unter −5 W, Offgrid ab −5 W oder PV ab 5 W) oder „Bereitschaft“ (sonst). Bisher stand dort auch dann „Bereitschaft“, wenn nur die PV den Akku lud oder nur die Offgrid-Dose lieferte. Der Wert darüber bleibt die AC-Leistung.
- **Deutsche Texte (neues Design):** „Standby“ heißt in der Gerätekarte und in den technischen Details jetzt „Bereitschaft“.
- Das klassische Dashboard und der Proxy haben nur die neue Versionsnummer bekommen.
- Home-Assistant-App 5.3.0.0

## Changelog 5.2.0

**Ziel:** Kühlstes Pack in den technischen Details anzeigen. Läuft weiter ab Shelly-Script 4.1.0, die neue Zeile erscheint ab Script 4.3.0.

- **Technische Details (neues Design):** neue Zeile „Kühlstes Pack“, z. B. „17 °C“. Das ist der kleinste `maxTemp`-Wert aller Packs, also eine Näherung: Die kälteste Zelle kann darunter liegen. Liefert ein Gerät den Wert nicht, steht dort „–“. Liefert ihn keines, entfällt die Zeile.
- **Offgrid-Reiter:** Der KVS-Schlüssel `zdmc_devN_gridOffMode` erscheint bei eingeblendeten technischen Details in derselben kleinen Schrift wie die anderen Schlüssel. Bisher war er viel zu groß.
- Das klassische Dashboard und der Proxy haben nur die neue Versionsnummer bekommen.
- Home-Assistant-App 5.2.0.0

## Changelog 5.1.0

**Ziel:** Heizzustand des Geräts in der Karte und in den technischen Details anzeigen. Läuft weiter ab Shelly-Script 4.1.0, die neuen Anzeigen erscheinen ab Script 4.2.0.

- **Flamme hinter dem Gerätenamen (neues Design):** Sie erscheint, solange die Heizung an ist (`heatState` = 1). Antippen oder mit der Maus darauf zeigen erklärt sie. Bei 0, ohne Wert, offline und bei veralteten Daten ist sie ausgeblendet.
- **Technische Details (neues Design):** neue Zeile `heatState`, z. B. „0 · Heizung aus“. Wie bei den anderen Zeilen gilt: Liefert ein Gerät den Wert nicht, steht dort „–“. Liefert ihn keines, entfällt die Zeile.
- **Offgrid im Energiefluss:** Der Untertext unterscheidet jetzt „keine Last“ (Gerät meldet Offgrid, unter 5 W), „nicht belegt“ (kein Gerät meldet Offgrid) und „keine Daten“ (kein Gerät online).
- **Hintergrund im Energiefluss:** Das Wort „Hintergrund“ in der Auswahl entfällt, weil es wie ein Button aussah. Die Erklärung steht jetzt im Tooltip der drei Buttons.
- Das klassische Dashboard und der Proxy haben nur die neue Versionsnummer bekommen.
- Home-Assistant-App 5.1.0.0

## Changelog 5.0.0

**Ziel:** Eigene Versionsnummer für Dashboard und Proxy und Hinweis auf neuere Versionen. Braucht das Shelly-Script ab 4.1.0.

- **Eigene Versionsnummer:** Dashboard und Proxy zählen ab jetzt unabhängig vom Shelly-Script. Die Fußzeile zeigt beide Nummern, z. B. „v5.0.0 · Script v4.1.0“. Gelb wird sie nur noch, wenn das Script älter ist als die Mindestversion.
- **Update-Hinweis:** Gibt es auf GitHub eine neuere Version von Dashboard, Proxy oder Shelly-Script, steht in der Fußzeile „⬆ Update … verfügbar“ mit Link auf den Changelog. Ohne Internet bleibt der Hinweis weg.
- **Proxy:** neue Adresse `/versions` (eigene Version und zuletzt geholter Stand von GitHub). Der Proxy fragt beim Start und dann alle 12 Stunden nach und meldet eine neuere Version auch in der Konsole. Mit `--no-update-check` fragt er nie.
- Home-Assistant-App 5.0.0.0

## Changelog 4.1.0

**Ziel:** Der Reiter „Offgrid“ in der Gerätekarte (neues Design) funktioniert jetzt. Dafür braucht es das Shelly-Script 4.1.0 und das Regel-Script ab 5.3.8.

- **Modus wählen:** Ein Klick auf „Aus“, „Ein“ oder „Öko“ schreibt sofort `zdmc_devN_gridOffMode` (`2`, `0` bzw. `1`) über `kvs_set_api`. Wie die anderen Bedienelemente geht das nur bei freigegebener Bedienung. Während des Schreibens sind die drei Buttons kurz gesperrt. Schlägt das Schreiben fehl, springt die Auswahl zurück.
- **Anzeige:** Markiert ist der Wert aus der KVS. Gibt es noch keinen KVS-Key, ist der Modus am Gerät markiert. Darunter steht „Am Gerät: …“, orange mit „abweichend, KVS …“, solange das Gerät einen anderen Modus hat. Ohne KVS-Key steht dort, dass das Regel-Script am Gerät nichts ändert.
- **Hinweis bei Abweichung:** Weicht der Modus am Gerät länger als 75 s von der KVS ab (z. B. nach einer Änderung in der App), erscheint in der Karte der Hinweis „Offgrid am Gerät … · abweichend, KVS …“, mit Hilfetext. Das Prinzip ist dasselbe wie bei der Reserve.
- **Technische Details:** neue Zeile „Offgrid KVS / Gerät“ mit den Rohwerten.
- Der Reiter erscheint weiterhin nur bei Geräten mit Offgrid-Ausgang. Das klassische Dashboard hat nur die neue Versionsnummer bekommen.
- Home-Assistant-App 4.1.0.0

## Changelog 4.0.1

- Nur die Versionsnummer, passend zum Shelly-Script 4.0.1 (kleiner minifiziert). Dashboard und Proxy unverändert
- Home-Assistant-App 4.0.1.0

## Changelog 4.0.0

Ziel: Das neue Design wird die Startseite des Dashboards; dazu robustere Verbindung zum Shelly und Fehlerzähler im Proxy.

- **Neues Design ist die Startseite** `/`, das klassische Dashboard liegt unter `/klassisch`. Alte Lesezeichen auf `/neu` leiten auf die Startseite weiter. Umschalten weiter im Menü „Ansicht“ → „Design“. Gerätekarten mit Ladebalken (Reserve und Ladegrenze schraffiert), Hinweise nur bei Abweichungen, Einstellungen nur bei freigegebener Bedienung, Ansicht „Energiefluss“ mit animierten Linien
- **Energiefluss:** In der Gesamtansicht steht in der Mitte „Solarflows“ statt der Liste aller Gerätenamen; Ansicht und Geräteauswahl merkt sich der Browser
- **Offgrid mit Richtung:** positiv = Abgabe ans Haus („Ausgang“), negativ = Einspeisung ins Gerät („Eingang“, wie PV). Der Energiefluss zeigt nur Beträge, die Animation läuft in Flussrichtung; vorher stand bei Einspeisung „nicht belegt“ und die Linie stand still
- **Sonnenaufgang und -untergang** neben der Uhr (nur neues Design). Der Proxy liest den Standort einmal am Tag aus `Sys.GetConfig` des Dashboard-Shellys (neue Adresse `/standort`), gerechnet wird im Browser
- **Verbindungsprobleme (beide Designs):** Ein einzelner Abfrage-Aussetzer bleibt unsichtbar; erst nach zwei Fehlern in Folge erscheinen Hinweis (mit Grund, z. B. „Zeitüberschreitung“) und „Verbindungsproblem“, die Gerätekarten werden blass, im neuen Design „veraltet“, Animationen halten an. Läuft eine Abfrage noch, fällt der nächste Takt aus (vorher konnten sich Anfragen am Shelly stapeln)
- **Proxy zählt Abfragefehler** je Tag nach Art (Zeitüberschreitung, nicht erreichbar, Fehler vom Shelly) mit letztem Zeitpunkt und Grund: neue Adresse `/proxy_fehler`, im Fuß des Dashboards „Abfragefehler heute: …“, jeder Fehler auch im Protokoll (auch mit `-q` und in der Home-Assistant-App). Die 502-Antwort enthält jetzt `art`
- **Proxy:** `config_api` darf 10 s statt 5 s dauern (das Script wartet dort bis zu 2 s auf seine Geräteabfrage und liest die KVS vom Regler-Shelly); die Zeitüberschreitungen traten nur dort auf. Messwerte (`status_api`) bleiben bei 5 s
- Neues Design: Gerätekarten schlanker – der Hinweisbereich reserviert keinen Platz mehr, die Einstellungen beginnen weiter in allen Karten auf gleicher Höhe
- Home-Assistant-App 4.0.0.0 (die Punkte oben kamen teils schon mit 3.5.12.4 bis 3.5.12.6)
- Nachtrag (Home-Assistant-App 4.0.0.1, Dashboard ohne neue Versionsnummer): **Hintergrund nach Tageszeit** im Energiefluss, Schalter in der Karte **Aus · Bild · Bewegung** (Standard Aus, pro Browser gemerkt). Sonne, Himmel, Mond, Sterne und Landschaft folgen Sonnenauf- und -untergang, gerechnet einmal pro Minute im Browser; ohne Standort am Shelly ausgeblendet. Shelly-Script und Proxy unverändert
- Nachtrag (Home-Assistant-App 4.0.0.1): **Kontraste nach WCAG 2.2** geprüft und angehoben – alle Texte mindestens 4,5:1 in hell und dunkel, auch auf dem Hintergrundbild (Kacheln dort deckender). Aktive Schalter mit dunkler Schrift auf Türkis, Rot (dunkel) und Grün, Grau, Türkis, Orange (hell) etwas kräftiger, „Keine Hinweise“ besser lesbar. Kacheln im Energiefluss mit 2-px-Rahmen, Haus, Offgrid, Netz und Mitte jetzt farbig umrandet. Farbwerte gelten auch für das klassische Dashboard
- Nachtrag (Home-Assistant-App 4.0.0.2): Hintergrund mit **Jahreszeiten** – Sonnenhöhe und Landschaftsfarben über das Jahr, echte **Mondphase**, als festes Bild Schnee (Dezember bis Februar), Blüte (April/Mai), Getreidefeld (Spätsommer) und Herbstlaub; Südhalbkugel um ein halbes Jahr versetzt. „Bewegung“ zeigt nur ziehende Wolken, funkelnde Sterne und im Hochsommer nachts gelegentlich eine Sternschnuppe – keine fallenden Teilchen
- Nachtrag (Home-Assistant-App 4.0.0.3): Energiefluss-Kacheln mit leichtem **3D-Effekt** – Lichtkante oben, sanfter Verlauf von oben und kurzer, weicher Schatten; Kontraste bleiben WCAG-konform
- Nachtrag (Home-Assistant-App 4.0.0.4): Hintergrund mit **Trübung nach PV** – liefern alle Geräte zusammen deutlich weniger PV als der beste Wert der letzten 14 Tage in derselben Viertelstunde, wird die Sonne etwas blasser und der Wolkenschleier etwas dichter. Die Vergleichswerte merkt sich der Browser; bei vollem Akku (PV wird abgeregelt) und in den ersten Tagen bleibt der Himmel klar
- Nachtrag (Home-Assistant-App 4.0.0.5): **Geräte-Einstellungen neu** mit Reitern **Regelung · Offgrid · Laden** (nach dem Laden und nach jedem Entsperren immer „Regelung“, nicht übernommene Änderungen werden verworfen, nichts wird gespeichert), Einklappen entfällt. Reserve (`minSoc`) mit −/+ in 1-%-Schritten (gedrückt halten läuft schnell weiter); geschrieben wird erst mit „Übernehmen“ – ein KVS-Aufruf statt einem pro Klick; das eigene Reserve-Schloss am Touchgerät entfällt damit im neuen Design (im klassischen Dashboard bleibt es). Manuelles Laden mit festen Stufen aus `maxInputPower` (z. B. Aus · 200 · 400 · 600 · Max bei 800 W) statt Schieberegler. Reiter Offgrid (Aus · Ein · Öko) nur bei Geräten mit Offgrid-Ausgang, noch ohne Funktion
