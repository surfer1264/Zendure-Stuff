# Konzept: MQTT-Adapter für Legacy-Speicher (Hyper 2000 u. a.) – Anforderungen nach Risiko

Stand: 28.12.2026 – Entwurf, in alpha.18 zum großen Teil umgesetzt, erste Ergebnisse aus einem Feldtest mit Hyper 2000.

Grundlage: Quelltext von `3IUN/zendure-shelly-suite-addon-mqtt` 0.2.0-alpha.5 (`main`, Commit `0cb5844`, 26.12.2026), nachgeprüft an
0.2.0-alpha.18 (Tag `v0.2.0-alpha.18`, Commit `8718d87`, 28.12.2026), Controller 5.4.2,
zendash 4.9.0, dazu als Vorbild Zendure-HA 1.4.0 (A5: 1.4.6) und 2.0.0-pre7 (17.12.2026, Vorabversion). **Nur Quelltext gelesen, nichts am Gerät getestet.**
Mit „nachgestellt“ markierte Punkte wurden mit künstlichen Nachrichten gegen den Code des Adapters geprüft (bis alpha.7).
Was Vermutung ist, steht als solche dabei. 0.3.0-alpha.1 (28.12.2026) bringt laut Commit nur eine Fehlermelde-Seite und ist nicht geprüft.

Offizielle Zendure-Doku: Das zenSDK führt den Hyper nicht als unterstütztes Gerät und erklärt `autoModel` nicht. Die ältere
MQTT-Doku (`developer-device-data-report`) beschreibt nur das Lesen. Die Aussagen zur Steuerung des Hyper stammen deshalb
aus Zendure-HA.

## Ziel

Speicher, die nur MQTT sprechen, sollen sich in der Suite so sicher verhalten wie zenSDK-Speicher:
Der Controller regelt nur mit aktuellen Werten, Befehle kommen an, der Zellschutz greift.

## Was alpha.18 schon löst

| Nr. | Stand alpha.7 | Stand alpha.18 | Kurz |
|---|---|---|---|
| A1 | teilweise | **besser** | Report 503 nach 300 s ohne Meldung (`stale_after_s`, 0 = aus). Bei getrennter MQTT-Verbindung weiter bis zu 300 s 200 |
| A2 | teilweise | teilweise | unverändert: Standard `deviceAutomation`, Zurücksetzen von `autoModel`, Bezeichnungen v1/v2 vertauscht |
| A3 | teilweise | **erledigt** | `packData` getrennt gespeichert, in der Antwort neben `properties`, je Pack-Seriennummer zusammengeführt |
| A4 | schlechter | **weitgehend** | QoS 1, Bestätigung je `messageId` (auch `properties/write/reply` und Abgleich mit dem Report), eine Wiederholung nach 8 s |
| A5 | im Kern gelöst | **besser** | Seriennummer ersatzweise aus Konfiguration, Report oder `deviceId`. Leistung weiter keine Pflicht |
| A6 | schlechter | **Kern erledigt** | Schreiben wieder 502 bei echtem Sendefehler. `error` weiter freier Text, `keepalive` weiter 30, kein 500 |
| A7 bis A11 | offen | offen | A11: Laufzeitfelder wie `_hemsUp` werden jetzt nie gespeichert (siehe A11) |
| A12 | besser | **besser** | nur eigene Topics, Neustart nach Update geprüft, Suite-ZIP erkannt, Diagnosebericht geschwärzt, `install.ps1` startet |
| Datenabbildung `acMode` | offen | **erledigt** | Hyper: `acMode` aus der Leistung abgeleitet (Netzbezug > 0 → 1, Abgabe > 0 → 2) |

**Zuerst beheben:**

1. Hyper ohne Flash-Verschleiß steuern (A2). Einziger kritischer Punkt ohne Fortschritt, im Feldtest bestätigt: Standard „hemsep“, kein
   Zurücksetzen von `autoModel`, `hemsState` beim Wechsel zurücknehmen. Bis dahin beim Hyper „Zugang“ auf **v1 (hemsep)**.
2. Wartezeit beim Schreiben begrenzen, insgesamt deutlich unter 4 s (siehe „Neu in alpha.8 bis alpha.18“).
3. 503 beim Lesen, sobald MQTT getrennt ist; Grenze ohne Lebenszeichen von 300 auf 180 s (Rest von A1).
4. Ohne `dryRun` 503, solange `outputHomePower` und `gridInputPower` fehlen (Rest von A5).

## Neu in alpha.8 bis alpha.18

**Wartezeit beim Schreiben (neues Risiko).** `_publish_cmd` wartet nach jedem Senden bis zu 5 s auf die Bestätigung des Brokers
(`wait_for_publish(5.0)`). Bei `properties/write` (SolarFlow, `minSoc`, `gridReverse` …) kommen bis zu 2 s Warten auf die Bestätigung
des Geräts dazu, sobald das Gerät einmal bestätigt hat. Der Controller wartet beim Schreiben höchstens 4 s. Mit einem Broker auf demselben
Rechner ist das unkritisch (Millisekunden). Bei einem langsamen oder entfernten Broker läuft der Controller in seine Zeitgrenze und meldet
einen Schreibfehler, obwohl der Befehl angekommen sein kann. Besser: höchstens etwa 1,5 s warten, sonst sofort antworten.

**Wiederholung beim Hyper.** Die Wiederholung nach A4 greift auch für `deviceAutomation` und `hemsEP`, wenn der Hyper einmal bestätigt hat.
Schreibt `deviceAutomation` in den Flash (A2), ist jede Wiederholung ein weiterer Schreibvorgang. Wiederholt wird höchstens einmal und nur
der neueste Sollwert – das begrenzt die Wirkung.

**Ersatzwerte für AIO 2400 und Geräte ohne Akku.** Beim AIO 2400 setzt der Adapter `acMode` 2 und errechnet `socLimit` aus Ladestand,
`minSoc` und `socSet`, wenn das Gerät sie nicht meldet. Bei Geräten ohne Akku (Konfiguration `battery: false`, `packNum` 0 oder nach
130 s ohne `electricLevel`) setzt er `electricLevel` 100, `socLimit` 1 und `acMode` 2. Das weicht bewusst von A5 („nie Standardwerte“) ab,
ist aber nachvollziehbar: Ohne diese Werte bliebe das Gerät dauerhaft bei 503. Gemeldete Werte werden nie überschrieben. Die automatische
Erkennung nach 130 s kann einen Akku-Speicher, der in dieser Zeit kein `electricLevel` schickt, fälschlich als „ohne Akku“ einstufen
(Vermutung, nicht nachgestellt).

**`install.ps1`.** Die Punkte 1, 2, 3 und 5 aus alpha.7 sind behoben: `param` steht am Anfang, die Aufgabe wird mit
`Register-ScheduledTask` angelegt, `py -3` wird bevorzugt, `WindowsApps` ausgeschlossen, die Firewall-Regeln gelten nur für „Privat“.
Offen:

- Die Firewall-Regel wird weiter mit `-ErrorAction SilentlyContinue` angelegt, ein Fehler bleibt unbemerkt.
- Die Prüfung von `$LASTEXITCODE` nach `Register-ScheduledTask` ist wirkungslos, weil das ein Cmdlet ist und kein externes Programm.
- Das UI-Passwort steht weiter bei jedem Lauf im Klartext im Fenster.

**Tests des Adapters.** `tests/unit_test.py` bricht unter Windows ab, wenn Mosquitto nicht installiert ist: Der Test schreibt nach
`C:\Program Files (x86)\mosquitto\zendure-addon.conf` statt in einen Testordner. Ob alpha.18 die Tests besteht, ist damit offen.

**„Suite holen“** erkennt jetzt `zendure_suite.zip` (Inhalt ohne Ordner `shelly_script`). Die Prüfsumme wird weiter nicht geprüft.

**Versionsnummer** stimmt wieder (`APP_VERSION = "0.2.0-alpha.18"`).

## Feldtest Hyper 2000 (Issue #6 im Adapter, 25.–28.12.2026)

Ein Nutzer hat einen Hyper 2000 (Firmware laut Adapter 3.1.3) mit dem Adapter an der Suite betrieben, der Broker lief auf einem anderen
Rechner (Mosquitto in Home Assistant). Grundlage sind Logauszüge, zwei Reports und der Diagnosebericht aus dem Issue. Gemessen wurde nichts
systematisch, die Aussagen gelten für dieses eine Gerät.

**Bestätigt:**

- **`acMode` (offene Frage 7):** Der Hyper meldet beim Entladen weiter `acMode: 1`. Der Controller nahm deshalb `gridInputPower` (0 W) als
  Ist-Leistung und schickte nur etwa die Hälfte des nötigen Sollwerts (Bezug rund 250 W, Hyper lieferte rund 250 W, Sollwert rund 250 statt
  500 W). Mit alpha.17 (`acMode` aus der Leistung abgeleitet) lagen Sollwert und Leistung am 28.12. unter Last eng beieinander, der Report
  zeigte `acMode: 2` und `outputHomePower` 281 W. Erst danach war die Regelung ruhig.
- **`packData` (offene Frage 2):** Der Hyper sendet je Pack `sn`, `socLevel`, `minVol`, `maxVol`, `maxTemp`, `totalVol`, `power`,
  `state`, unter Last auch `batcur` (hier mit Vorzeichen, z. B. −25). Der Zellschutz der Suite hat damit Werte. `BatVolt` steht beim Hyper
  auf 0.
- **Bestätigung (offene Frage 3):** Jeder Leistungsbefehl über `function/invoke` wurde innerhalb von etwa 1 s mit passender `messageId`
  bestätigt, auch bei Befehlen alle 3–4 s.
- **Leistung im vollen Report (offene Frage 10):** `outputHomePower` und `gridInputPower` kommen im Report nach `getAll`, nicht nur über
  `properties/energy`. Eine `sn` des Hubs schickt der Hyper **nicht**; die Antwort an den Controller enthält sie nur dank des Ersatzes aus
  alpha.14.
- **Grenzen am Gerät:** Laden von Hand, Entladestopp bei `minSoc` (`socLimit: 2` bei Ladestand = Reserve) und feste Entladung
  funktionierten mit „v1 (hemsep)“.
- **`hemsState` wird gemeldet:** Der Report enthält `hemsState` (0 im Leerlauf vor dem Umstellen, 1 im Betrieb mit `hemsEP`). Das
  widerspricht der Aussage aus Zendure-HA, der Hyper melde es nicht zurück (A11).

**Beobachtet, Risiko bestätigt:**

- **A2, Zurücksetzen von `autoModel`:** Mit „v2“ (`deviceAutomation`, Standard) stand im Log über eine halbe Stunde etwa jede Minute
  „autoModel war 8 -> auf 0 gesetzt“. Der Adapter hebt den eigenen Befehl also tatsächlich laufend auf, mit je einem Schreibvorgang. Ein
  ruhiger Betrieb war erst mit „v1 (hemsep)“ möglich.
- **A2/A11, `hemsState` bleibt:** Nach „v1“ blieb der Hyper im HEMS. Laut Adapter-Entwickler muss der Nutzer ihn beim Zurückschalten auf
  „v2“ in der Zendure-App selbst aus dem HEMS nehmen. Mit HEMS aktiv speiste auch Zendure-HA nur etwa die Hälfte ein.
- **A6, Broker auf anderem Rechner:** Der Hyper verliert die Verbindung zum Broker in unregelmäßigen Abständen. Der Nutzer startet den
  Broker per Node-RED nach 5 Minuten ohne Verbindung neu. Genau hier wirken `keepalive` 30 s und die Grenze von 300 s (A1).
- **A9:** Der Adapter-Entwickler bestätigt `allow_anonymous true` beim selbst eingerichteten Broker; für MQTT Explorer brauche es keinen
  Benutzer.

**Neu gefunden:**

- **Diagnosebericht zeigt „SN FEHLT“,** obwohl die Antwort an den Controller eine Seriennummer enthält. `build_diagnostics` liest die rohe,
  vom Gerät gemeldete `sn`, nicht `effective_sn`. Besser: beide zeigen („vom Gerät: fehlt, verwendet: Konfiguration“).
- **`getAll: 1` steht in `properties`.** Die Antwort auf die volle Abfrage wird wie ein Report übernommen, samt dem Abfrageschlüssel.
  Für Controller und zendash harmlos, im Report aber irreführend.
- **Ratschlag zur Regelung:** Wegen des Schwingens (Ursache war die Halbierung) empfahl der Adapter-Entwickler `interval` 4500 ms und
  `dampingFactor` 0,5. Nach dem Fix in alpha.17 war das nicht mehr nötig. Regelparameter sollten nicht verstellt werden, um einen Fehler des
  Adapters auszugleichen.
- **Installation vom falschen Branch:** Der Nutzer hatte einen alten Fix-Branch ausgecheckt und bekam bei jedem „git pull“ wieder alpha.5.
  alpha.18 warnt jetzt bei einem Stand außerhalb von `main`.

## Kurzfassung

- **Vor dem Regeln (`dryRun` aus) zwingend:** A1 bis A6. Stand alpha.18: A3 erledigt, A4 und A6 weitgehend, A1 und A5 teilweise, A2 offen.
- **Vor einer allgemeinen Empfehlung in der Doku:** zusätzlich A7 bis A9.
- **Danach:** A10 bis A12.
- Bis A1 bis A6 erfüllt sind: Adapter nur mit `dryRun` oder unter Aufsicht betreiben.
- **Sofort möglich beim Hyper (Zwischenlösung):** im Assistenten beim Gerät „Zugang“ auf **v1 (hemsep)** stellen, bevor `dryRun`
  ausgeschaltet wird (A2). Danach warten, bis Ladestand, `minSoc` und `socSet` im Dashboard stehen (A8).

## Risikobetrachtung

Schaden: hoch = Gerät, Akku oder unkontrollierter Netzbezug/-einspeisung, mittel = falsche Regelung oder Einstellung, gering = Komfort.

| Nr. | Risiko | Schaden | Wahrscheinlichkeit | Beleg | Dringlichkeit |
|---|---|---|---|---|---|
| A1 | Regelung mit veralteten Werten, Ausfall wird nicht erkannt | hoch | hoch, bei jedem Ausfall | Code | **kritisch** |
| A2 | Hyper: Steuerbefehl schreibt vermutlich in den Flash, zudem hebt der Adapter ihn vermutlich selbst auf | hoch | unbestätigt, dann bei jedem Stellbefehl | Aussagen aus Zendure-HA, Code; keine Messung | **kritisch, zuerst klären** |
| A3 | Werte hinter `packData` sind für den Controller unsichtbar; Packwerte gehen bei Teilmeldungen verloren | hoch | hängt von der Reihenfolge der ersten Nachrichten ab | nachgestellt | **kritisch, zuerst beheben** |
| A4 | Befehl geht verloren, Controller hält ihn bis zur nächsten Änderung für ausgeführt | hoch | gering bis mittel, nicht gemessen | Code | **hoch** |
| A5 | Leistung fehlt nach Neustart, Regelung rechnet mit 0 W; ohne Seriennummer im Report dauerhaft 503 | mittel | unbekannt | nachgestellt | **hoch** |
| A6 | Fehler werden als Erfolg gemeldet oder lösen Fehlalarm aus | mittel | mittel, Fehlalarm nur beim ACE 1500 ohne Hub | Code | **hoch** |
| A7 | Leistungswerte kommen zu langsam, Regelung schwingt | mittel | unbekannt | offen, messen | **hoch** |
| A8 | `minSoc`/`socSet` kommt nicht am Gerät an oder gilt unter HEMS nicht | mittel | unbekannt | Code, Readme, Zendure-HA; nicht getestet | **hoch** |
| A9 | Fremde im Heimnetz können Speicher steuern | hoch | gering | Code | **hoch** |
| A10 | Speicher läuft nach Ausfall mit letztem Befehl weiter | mittel | gering | Code, Zendure-HA | mittel |
| A11 | Fremdes HEMS steuert unbemerkt mit | mittel | gering | Ableitung | mittel |
| A12 | Aufwendige Installation, unnötige Last am Broker | gering | mittel | Code | niedrig |

## Anforderungen in der Reihenfolge der Dringlichkeit

### A1 – Veraltete Werte erkennen (kritisch)

**Heute (alpha.18):** Der Adapter fordert beim Verbinden und alle 60 s einen vollen Report an (`properties/read` mit `getAll`).
Seit alpha.13 antwortet er beim Lesen mit 503 („report veraltet“, mit `age` und `max`), wenn ein Gerät länger als `stale_after_s` nichts
gemeldet hat (Standard 300 s, 0 = aus). Als Lebenszeichen zählt jede Meldung, auch `properties/energy`. Wechsel zwischen 503 und 200
stehen im Log, `api/status` zeigt `stale`.

- **Gerät weg, Broker läuft:** nach 300 s 503. Schreiben ergibt weiter 200, solange der Broker die Nachricht annimmt.
- **MQTT getrennt:** Lesen ergibt weiter bis zu 300 s 200, der Verbindungsstatus wird beim Lesen nicht geprüft. Schreiben ergibt 502.

**Offen:** 503 sofort bei getrennter Verbindung, Grenze 180 statt 300 s, Alter des Reports getrennt von `properties/energy` führen.

**Anforderung:**

- Beim Verbinden und danach alle 60 s den vollen Report anfordern:
  `iot/<prodkey>/<deviceId>/properties/read` mit `{"properties": ["getAll"]}`.
- HTTP 503, sobald MQTT getrennt ist oder 3 Minuten lang kein Lebenszeichen kam.
- Als Lebenszeichen zählen `properties/report` und `properties/energy`. Ladestand und Sperren kommen nur im Report,
  deshalb zusätzlich dessen Alter getrennt führen und ins Log schreiben.

MQTT liefert nur Änderungen. Eine reine Altersprüfung ohne regelmäßige Anfrage würde ein ruhendes Gerät
fälschlich als offline melden. Beides gehört deshalb zusammen.

**Vorbild:** Zendure-HA 1.4.0 fragt alle 60 s und meldet offline nach 5 Minuten. 2.0.0-pre7 wartet bei MQTT 40 Minuten, weil
manche Geräte längere Pausen machen. Für eine Regelung ist beides zu lang. 3 Minuten sind ein **Startwert**: Der Mitschnitt
(Schritt 0) muss zeigen, ob der Hyper auf jede Anfrage antwortet.

**Abnahme:** Broker stoppen → sofort 503, Controller meldet „Geraet nicht erreichbar“. Gerät vom Strom → 503 nach
spätestens 3 Minuten. Gerät 30 Minuten in Ruhe → durchgehend 200.

### A2 – Hyper ohne Flash-Verschleiß steuern (kritisch)

**Heute:** Der Weg ist seit alpha.5 im Assistenten je Hyper wählbar: „v2“ = `deviceAutomation`, „v1“ = `hemsEP`. Das ist gut.
Standard bleibt aber `deviceAutomation` mit `autoModel: 8`. Daraus folgen zwei Risiken:

1. **Flash-Verschleiß (nicht gemessen):** Die Entwickler von Zendure-HA schreiben, dass `deviceAutomation` in den Flash des Hyper
   schreibt. Eine Stelle nennt nur das Laden, eine andere den Befehl allgemein. Der Controller sendet bei jeder Änderung ab der
   Hysterese, höchstens alle 4 s. Trifft die Aussage zu, verstößt das gegen den Grundsatz der Suite, im Regelbetrieb nie in den
   Flash zu schreiben.
2. **Selbst aufgehoben (Vermutung):** Meldet das Gerät `autoModel` ungleich 0, sendet der Adapter `autoModel: 0`, höchstens einmal
   pro Minute. Das steht so im Code. `8` bedeutet „Geräteautomatik“, also genau den eigenen Befehl. Dass der Hyper dann stoppt, ist
   naheliegend, aber nicht belegt. Weil der Controller unveränderte Sollwerte nicht wiederholt, könnte der Speicher stehen bleiben.
   In alpha.5 unverändert (nachgestellt), bis alpha.18 unverändert im Code. **Im Feldtest bestätigt:** Mit „v2“ setzte der Adapter
   `autoModel` etwa jede Minute von 8 auf 0 zurück (siehe „Feldtest Hyper 2000“).

**Bezeichnungen vertauscht:** Der Adapter nennt `deviceAutomation` „v2 (akt.)“ und `hemsEP` „v1“, jeweils mit Verweis auf Zendure-HA.
Dort ist es umgekehrt: Die stabile Reihe 1.4.6 nutzt `deviceAutomation`, 2.0.0-pre7 nutzt `hemsEP`.

**Wechsel von v1 auf v2:** `hemsState` bleibt am Gerät auf 1, der Adapter nimmt es nicht zurück (nachgestellt). Laut Zendure-HA hat HEMS
dann Vorrang vor anderen Vorgaben. Ob das auch `deviceAutomation` betrifft, ist offen.

**Drei Wege im Vergleich:**

| Weg | Flash laut Zendure-HA | Regelung | Im Adapter |
|---|---|---|---|
| `deviceAutomation` | ja, durchgehend so beschrieben (teils nur Laden) | verträgt sich nicht mit dem Zurücksetzen von `autoModel` | Standard („v2“) |
| `hemsEP` mit `hemsState: 1` | **widersprüchlich:** 2.0.0-pre1 bis pre6 „schreibt in den Flash“, pre7 „wirkt im RAM“ | setzt sofort um, meldet Leistung schnell | wählbar („v1“) |
| Grenzen direkt (`acMode`, `outputLimit`, `inputLimit`) bei `autoModel: 0` | nein (RAM) | Leistung kommt verzögert, Sollwert kann schwingen | für den Hyper nicht vorhanden |

Einig sind sich die Quellen darin, dass jedes Schreiben von `hemsState` in den Flash geht.

**Anforderung:**

- `deviceAutomation` nicht mehr als Standard für den Hyper, nur auf ausdrücklichen Wunsch und dann **ohne** Zurücksetzen von `autoModel: 8`.
- Vorläufig `hemsEP` als Standard, weil es der aktuelle Stand von Zendure-HA ist. `hemsState` **einmal** auf 1, danach **einmal**
  `socSet` und `minSoc`, dann alle Leistungen über `hemsEP`, auch 0 W.
- Auswahl nach dem Verfahren benennen, z. B. „hemsEP“ und „deviceAutomation“, nicht „v1“ und „v2“.
- Beim Wechsel von `hemsEP` auf `deviceAutomation` erst 0 W, dann **einmal** `hemsState: 0` senden.
- `hemsState` nur beim ersten Befehl senden und wenn das Gerät länger weg war.
- Direkte Grenzen als zweite Möglichkeit einbauen, falls sich `hemsEP` als Flash-Schreiber herausstellt.
- Vor der allgemeinen Freigabe bei Zendure oder den Entwicklern von Zendure-HA nachfragen, welcher Weg den Flash schont.

**Vorbild:** Zendure-HA 2.0.0-pre7 und `main` (23.12.2026), Klasse `ZendureHyper`. Die stabile Reihe 1.4.x nutzt weiter `deviceAutomation`,
dort ohne Zurücksetzen.

**Abnahme:** 10 Minuten mit konstant 300 W entladen, ohne Abbruch. Im MQTT-Mitschnitt höchstens ein `hemsState`, kein `deviceAutomation`.

### A3 – Zellschutz: `packData` weitergeben (kritisch)

**Erledigt in alpha.8:** `packData` wird getrennt von `properties` gespeichert, in der Antwort auf gleicher Ebene ausgegeben und je
Pack-Seriennummer zusammengeführt. Packs ohne `sn` in der Meldung werden übergangen. Offen bleibt nur die Bestätigung am Gerät (siehe unten).

Stand alpha.7 (zur Einordnung, beide Fehler waren nachgestellt):

1. **Falsche Stelle in der Antwort:** `packData` liegt **in** `properties`, an der Stelle, an der es zuerst ankam. Der Controller liest nur
   den Text **vor** `packData`. Alles, was erst danach zum ersten Mal gemeldet wird, sieht er nicht:
   - Kommt `packData` als Erstes, fehlen ihm alle Werte. Er meldet „Fehler beim Parsen“, obwohl der Adapter mit 200 antwortet.
   - Kommt nur die Leistung danach, rechnet er mit 0 W.

   Das bleibt so bis zum nächsten Neustart des Adapters. zendash ist kaum betroffen, nur `heatState` und `is_error`.
2. **Teilmeldungen löschen Packwerte:** Die Liste wird komplett ersetzt. Meldet ein Pack nur seinen Ladestand, sind danach `minVol` und
   `maxTemp` weg, ebenso alle anderen Packs. Der Watchdog hat dann keine Zellspannung.

**Was bleibt:** Ladestandsgrenze (`minSoc`, `socLimit`) und der Schutz im Akku selbst. Es fehlt die zusätzliche Sicherung der Suite.

**Noch nicht bestätigt:** dass der Hyper `packData` mit `minVol` wirklich sendet. Dafür spricht, dass Zendure-HA `packData` in 1.4.0 und
2.0.0-pre7 genau so aus den MQTT-Nachrichten liest (offene Frage 2).

**Anforderung:**

- `packData` getrennt von `properties` speichern und in der Antwort **hinter** `properties` ausgeben, auf gleicher Ebene:
  `{"sn":…,"properties":{…},"packData":[…]}`. So liefert es auch das zenSDK.
- `packData` je Pack-Seriennummer zusammenführen, nicht überschreiben. Auch hier kommen oft nur geänderte Werte. Die Felder sind in der älteren MQTT-Doku von Zendure
  für SolarFlow beschrieben, der Hyper baut darauf auf.
- Mindestens `sn`, `socLevel`, `minVol`, `maxVol`, `maxTemp`, in den Einheiten des zenSDK
  (`minVol` in 0,01 V, `maxTemp` in Zehntel-Kelvin).
- Liefert ein Gerät diese Werte nicht: Feld weglassen, nie einen Ersatzwert. In der Doku klar sagen, dass der Zellschutz fehlt.

**Abnahme:** Diagnose zeigt bei „schwaechste Zelle“ einen Wert statt `?`, passend zur Zendure-App oder zu Home Assistant.
Dazu zwei automatische Tests: `packData` als erste Nachricht → der Controller liest alle Werte. Teilmeldung eines Packs → die übrigen Packwerte bleiben.

### A4 – Befehle bestätigen und wiederholen (hoch)

**Heute (alpha.18):** Der Adapter sendet Steuerbefehle mit QoS 1. Jeder Befehl wird mit seiner `messageId` vorgemerkt. Als bestätigt
gilt er bei `function/invoke/reply` oder `properties/write/reply` mit dieser `messageId`, bei `properties/write` auch, wenn der nächste
Report alle geschriebenen Werte zeigt. Fehlt die Bestätigung nach 8 s, sendet ein eigener Thread den Befehl **einmal** neu – nur wenn das
Gerät schon einmal bestätigt hat und kein neuerer Befehl gesendet wurde. `getAll` zählt nicht als Steuerbefehl. Kann der Adapter nicht
senden, antwortet er mit 502, der Controller wiederholt dann im nächsten Takt.

Der Controller merkt sich den Sollwert weiter und sendet erst wieder, wenn er sich um mindestens die Hysterese (Standard 12 W), die
Richtung oder `smartMode` ändert.

**Offen:**

- Die gemeldete Leistung wird nicht mit dem Sollwert verglichen. Beim Hyper (`function/invoke`) gilt nur die Bestätigung.
- Höchstens eine Wiederholung statt drei, keine weitere Wiederholung jede Minute, kein Logeintrag nach dem letzten Fehlschlag.
- Wartezeit beim Schreiben bis zu 5 s plus 2 s, siehe „Neu in alpha.8 bis alpha.18“.

Stand alpha.7 zum Vergleich: QoS 0, immer 200, nur die letzte `messageId` gemerkt.

**Anforderung:**

- Bestätigung je Leistungsbefehl über dessen eigene `messageId` zuordnen.
- Zusätzlich die gemeldete Leistung prüfen. Eine Bestätigung heißt nur „angekommen“, nicht „ausgeführt“.
- Kommt nach 5 s weder Bestätigung noch passende Leistung: wiederholen, höchstens dreimal, immer nur den neuesten Sollwert.
- Danach Eintrag im Log und jede Minute ein weiterer Versuch.
- **503 für den Report erst nach dem Mitschnitt einführen** und nur, wenn beides fehlt. Bestätigt der Hyper Befehle nicht,
  würde er sonst dauernd als nicht erreichbar gelten und gar nicht mehr geregelt.
- Beim Vergleich der Leistung Grenzen beachten: Ein voller, leerer oder gedrosselter Speicher liefert zu Recht weniger.
- Wiederholungen nur mit einem Befehl, der den Flash schont (A2).
- Die HTTP-Antwort an den Controller nicht verzögern (dessen Zeitlimit beim Schreiben: 4 s).

**Offen:** Bestätigt der Hyper `hemsEP` zuverlässig? Zendure-HA 2.0.0-pre7 wertet diese Antwort aus, das spricht dafür (offene Frage 3).

**Abnahme:** Eine Nachricht im Test unterdrücken → der Befehl kommt beim nächsten Versuch an. Gerät ohne Bestätigungen → bleibt geregelt,
solange die Leistung passt.

### A5 – Erst antworten, wenn die Werte vollständig sind (hoch)

**Heute:** Seit alpha.5 antwortet der Adapter mit 503, bis `electricLevel`, `acMode`, `socLimit` und die Seriennummer da sind. Das ist im
Kern gelöst. Punkt 2 unten ist seit alpha.14 erledigt: Die Seriennummer kommt ersatzweise aus der Konfiguration, aus `snNumber`/`sn` im
Report-Inhalt oder zuletzt aus der `deviceId`. Für AIO 2400 und Geräte ohne Akku setzt der Adapter fehlende Kernwerte selbst ein (siehe
„Neu in alpha.8 bis alpha.18“). Punkt 1 ist offen. Stand alpha.7:

1. **Leistung ist keine Pflicht.** Begründung im Code: `outputHomePower` und `gridInputPower` kämen nur über `properties/energy` und
   fehlten bei manchen Hyper dauerhaft (genannt: Firmware 3.1.3). Das ist **nicht bestätigt**: Zendure-HA 1.4.6 liest beide beim Hyper aus
   `properties/report` und wertet `properties/energy` dafür gar nicht aus. Möglich ist, dass sie nur bei Änderung kommen und ohne
   `getAll` (A1) lange fehlen. Fehlen sie, rechnet der Controller mit 0 W, obwohl der Speicher vielleicht entlädt.
2. **Seriennummer nur noch aus dem Report.** alpha.4 nahm ersatzweise die aus der Konfiguration. Schickt ein Gerät keine `sn` mit, bleibt es
   jetzt dauerhaft bei 503, auch wenn alle Werte da sind (nachgestellt). Ob das vorkommt, ist nicht bekannt.

**Anforderung:**

- Kernwerte wie in alpha.5 beibehalten: `electricLevel`, `acMode`, `socLimit`.
- Seriennummer aus dem Report, sonst aus der Gerätekonfiguration. 503 nur, wenn beide fehlen.
- Die Anfrage beim Verbinden und danach alle 60 s (A1) füllt alle Werte.
- `outputHomePower` und `gridInputPower`: Solange sie fehlen, bei `dryRun` 200 (Anzeige möglich), ohne `dryRun` 503. **Ohne gemeldete
  Leistung lässt sich nicht regeln.** Fehlen sie nach der ersten vollen Antwort weiter, einmal ins Log schreiben.

**Vergleich mit Zendure-HA:** Es wartet nicht auf ein vollständiges Bild. Teilmeldungen gelten sofort, geprüft werden nur wenige
Werte, für den Rest gelten Standardwerte.

| | 1.4.6 (stabil) | 2.0.0-pre7 |
|---|---|---|
| `getAll` | beim Start, dann alle 60 s | einmal bei jedem Verbinden |
| Regelt erst, wenn da sind | `socSet` und `packData` (Kapazität über 0) | `outputHomePower` oder `gridInputPower` |
| Nach Neustart gemerkt | keiner dieser Messwerte | `minSoc`, `socSet`, Kapazität |
| `electricLevel` fehlt | 0 %: kein Entladen, Laden möglich | ebenso |
| `socLimit` fehlt | 0: Sperre wird nicht erkannt | ebenso |
| `minSoc` fehlt | 0 % | gemerkter Wert, beim allerersten Start 10 % |
| Leistung fehlt | 0 W, auch wenn der Speicher entlädt | wartet auf den ersten Leistungswert |
| `packData` fehlt | regelt nicht | ohne gemerkte Kapazität vorübergehend wie ein Wechselrichter ohne Akku |

**Folgerung:** Die Anforderung ist bewusst strenger. Der Controller deutet fehlende Werte sonst als 0 W oder „keine Sperre“.
Der Adapter setzt deshalb nie Standardwerte ein, sondern antwortet mit 503.

**Offen:** Sendet der Hyper die Leistung im vollen Report und eine `sn`? (offene Frage 10)

**Abnahme:** Adapter während des Entladens neu starten → keine Antwort mit 200 ohne Kernwerte und Leistung (`dryRun` aus).

### A6 – Fehlerantworten ehrlich und eindeutig (hoch)

Der Controller wertet nur eines aus: HTTP 200 = in Ordnung, alles andere = Fehler. Deshalb darf 200 nur kommen,
wenn die Werte aktuell sind bzw. der Befehl angenommen ist.

**Heute:**

- 503 kommt seit alpha.5 auch bei fehlenden Kernwerten, die Antwort nennt sie in `missing`. Das ist gut. Seit alpha.13 auch nach 300 s
  ohne Meldung (A1), nicht aber bei getrennter MQTT-Verbindung.
- `error` enthält freien Text („no report yet“, „report unvollstaendig“, „report veraltet“) statt eines festen Kurznamens.
- **Seit alpha.8:** Schreiben ergibt wieder 502, wenn der Befehl nicht gesendet werden konnte, bei `properties/write` auch ohne Bestätigung des Brokers.
  „Vorgemerkt“ (ACE 1500) bleibt 200. 429 kommt nicht mehr vor.
- Ob gesendet wird, hängt am gemerkten Verbindungsstatus. Wird der Broker beendet, stimmt der sofort. Bricht nur das Netz zwischen Adapter
  und Broker weg, fällt das wegen `keepalive=30` erst nach etwa 30 bis 60 s auf. Das betrifft nur einen Broker auf einem
  anderen Rechner, voreingestellt ist derselbe (`127.0.0.1`).
- Seit alpha.8 wartet der Adapter auf die Bestätigung des Brokers (QoS 1, bis zu 5 s). Ein Netzabbruch fällt so beim Schreiben schneller auf,
  dafür kann die Antwort an den Controller länger als dessen Zeitlimit (4 s) dauern.
- ACE 1500 ohne Hub: „vorgemerkt“ kam in alpha.5 als 429 und zählte im Controller als Fehler. Seit alpha.6 kommt es als 200 mit
  `"success": false`, echte Sendefehler seit alpha.8 als 502. Das entspricht der Soll-Tabelle bis auf `success`.
- In `do_GET` und `do_POST` ist nur ungültiges JSON abgefangen. Bei einem anderen unerwarteten Fehler bricht die Verbindung ab, ohne Grund.
  Ein konkreter Auslöser im Normalbetrieb ist nicht bekannt.
- Ungültige Leistungswerte werden zu 0 W, der Adapter sendet Standby und antwortet mit 200. Ausnahme SolarFlow: Dort gehen sie
  ungeprüft weiter. Der Controller der Suite sendet immer Zahlen.
- „Vorgemerkt“ wird weiter am Anfang eines Textes erkannt (`queued until`) und entscheidet seit alpha.8 zwischen 200 und 502.

**Soll beim Lesen:**

| Lage | HTTP | `error` |
|---|---|---|
| Werte vollständig und aktuell | 200 | – |
| MQTT getrennt | 503 | `mqtt_offline` |
| Kein Lebenszeichen seit 3 Minuten (A1) | 503 | `device_offline` |
| Pflichtwerte fehlen noch (A5) | 503 | `incomplete`, dazu `missing` wie in alpha.5 |
| Letzter Befehl weder bestätigt noch an der Leistung erkennbar (A4, erst nach dem Mitschnitt) | 503 | `command_unconfirmed` |
| Gerätename oder Pfad unbekannt | 404 | `unknown_device`, `not_found` |
| Unerwarteter Fehler | 500 | `internal` |

**Soll beim Schreiben:**

| Lage | HTTP | Inhalt |
|---|---|---|
| An den Broker übergeben | 200 | `"success": true` |
| Vorgemerkt (ACE 1500), wird sicher nachgeholt | 200 | `"success": true, "queued": true` |
| `dryRun` | 200 | `"success": true, "dryRun": true` |
| Gerät kann den Befehl nicht, z. B. Laden beim AIO 2400 | 200 | `"success": true, "unsupported": true`, dazu Eintrag im Log |
| Anfrage unvollständig, kein JSON oder Leistung keine Zahl | 400 | `bad_request`, nichts senden |
| Gerätename oder Pfad unbekannt | 404 | `unknown_device`, `not_found` |
| MQTT getrennt oder `publish()` meldet einen Fehler | 502 | `mqtt_offline`, `publish_failed` |
| Unerwarteter Fehler | 500 | `internal` |

**Anforderung:**

- Beide Tabellen umsetzen. Zu jedem Fehler ein fester Kurzname in `error` und ein lesbarer Text in `info`.
- `keepalive` auf 10 s senken. Ein Netzabbruch fällt dann nach etwa 10 bis 20 s auf.
- Rückgabewert von `publish()` prüfen, als Ergänzung. Ob ein Befehl wirklich ankommt, zeigt nur A4.
- Den Status als eigenen Wert zurückgeben, nicht aus dem Text ableiten.
- Den Grund für 500 nur ins Log des Adapters schreiben, nicht in die Antwort.
- Je Zeile der Tabellen ein automatischer Test. Seit alpha.8 gibt es zusätzlich `tests/reliability_test.py`; unter Windows ohne Mosquitto
  bricht `tests/unit_test.py` ab (siehe „Neu in alpha.8 bis alpha.18“).

„Nicht möglich“ bleibt bewusst bei 200: Bei einem Fehler würde der Controller denselben Befehl alle 4 s wiederholen.

**Abnahme:** Alle Tests laufen durch. Broker beenden → sofort 502 beim Schreiben und 503 beim Lesen.
Nur bei einem Broker auf einem anderen Rechner: dessen Netzwerkkabel ziehen → dasselbe nach spätestens 25 s.
ACE 1500 mit schnell wechselnden Sollwerten → keine Störungsmeldung.

### A7 – Tempo der Leistungswerte messen (hoch)

**Risiko:** Der Controller rechnet alle 4 s mit Netzwert plus Ist-Leistung. Kommt die Ist-Leistung per MQTT deutlich
später, passen beide nicht zusammen, und die Regelung kann schwingen.

**Anforderung:**

- Mit `hemsEP` (A2) sendet der Hyper laut Zendure-HA etwa alle 1,5 s die Leistung über `properties/energy`. Der Adapter
  übernimmt sie schon. Mit direkten Grenzen kam die Leistung in Zendure-HA zu spät, und der Sollwert schwang. Beides ist dort
  beobachtet, mit dem Controller der Suite aber nicht gemessen.
- Nach jedem Befehl gezielt nachfragen: `properties/read` mit `["outputHomePower", "gridInputPower"]` (Vorbild: 2.0.0-pre7).
- Im Log die Zeit zwischen Befehl und passender Leistungsmeldung festhalten.
- Ergebnis je Modell in die Doku. Bei zu großem Verzug eigene Werte für Dämpfung und Hysterese empfehlen.

**Abnahme:** Messung über mindestens einen Tag, danach Berichtsstatistik mit einem zenSDK-Speicher vergleichen.
Grenzwert nach der ersten Messung festlegen.

### A8 – `minSoc` und `socSet` prüfen (hoch)

**Heute (im Code bestätigt):** Weder Adapter noch Controller prüfen, ob die Werte am Gerät angekommen sind.

**Wann sie verloren gehen können:**

- Laut Readme des Adapters ignoriert der Hyper `properties/write`, solange `autoModel` nicht 0 ist. Belegt ist das bei ZenMaster
  nur für `acMode`, `inputLimit` und `outputLimit`. Für `minSoc` und `socSet` ist es **nicht bestätigt**.
- Mit `hemsEP` (A2) entfällt dieser Grund, weil `autoModel` dann 0 ist. Dafür führt das Gerät laut Zendure-HA unter HEMS **eigene**
  SoC-Grenzen. Der Adapter schreibt sie beim Einschalten von `hemsState` einmal, nimmt dafür aber die zuletzt gemeldeten Werte.
  Sind die nach einem Neustart noch nicht da (A5), schreibt er **nichts**, und die HEMS-Grenzen bleiben unbekannt.

**Anforderung:**

- `hemsState` erst einschalten, wenn das Gerät `minSoc` und `socSet` seit dem Start des Adapters gemeldet hat. Standardwerte zählen
  nicht. Zendure-HA 2.0.0-pre7 prüft das nicht: Ist noch nichts gemerkt, schriebe es 10 % und 90 % ins Gerät.
- Nach dem Schreiben mit dem nächsten vollen Report vergleichen und Abweichungen im Log melden.
- Bei Abweichung höchstens dreimal erneut schreiben, denn jedes Schreiben dieser Werte geht laut Zendure-HA in den Flash.

**Abnahme:** `minSoc` während des Entladens im Dashboard ändern → der Report zeigt nach spätestens 3 Minuten den neuen Wert, und das
Gerät hört bei dieser Grenze auf zu entladen. Der zweite Teil ist wichtig, weil HEMS andere Grenzen haben kann als gemeldet.

### A9 – Zugriff absichern (hoch)

**Heute (im Code bestätigt):** Das vom Adapter eingerichtete Mosquitto erlaubt anonymen Zugriff aus dem ganzen Heimnetz
(`allow_anonymous true`, Port 1883 und 8883). Zugangsdaten für die Speicher legt er zwar an, nötig sind sie aber nicht.
Die HTTP-Schnittstelle (Port 8090) hat keinen Schutz. Bei zenSDK-Speichern ist das ebenso.
Ein selbst eingerichteter Broker, z. B. in Home Assistant, ist davon nicht betroffen.

**Anforderung:**

- Eigenen Broker-Benutzer für den Adapter anlegen, **danach** `allow_anonymous false`. Heute hat der Adapter keinen eigenen Zugang
  und würde sich sonst selbst aussperren.
- Vorher am Gerät prüfen, dass sich der Speicher mit den angelegten Zugangsdaten anmeldet.
- Schreibzugriffe auf Port 8090 wahlweise auf die Adresse des Controllers beschränken.
- Doku: keine Portfreigabe ins Internet.
- Das Passwort für den Assistenten nicht ins Log schreiben. Erzeugt der Adapter es selbst, landet es seit alpha.5 dauerhaft in `addon.log`
  (in alpha.18 unverändert; der neue Diagnosebericht schwärzt es, die Logdatei selbst nicht).

**Abnahme:** Anmeldung am Broker ohne Zugangsdaten wird abgelehnt, Speicher und Adapter bleiben verbunden.

### A10 – Verhalten nach einem Ausfall (mittel)

**Risiko:** Fällt der Controller aus, läuft der Speicher mit dem letzten Befehl weiter. Der Adapter hat dagegen nichts eingebaut (im
Code bestätigt). Beim Hyper unter HEMS beschreibt Zendure-HA genau dieses Verhalten. Bei zenSDK-Speichern bremst die Suite einen
Ausfall des Controllers ebenfalls nicht ab, das Risiko ist also nicht neu.

**Anforderung:** Kommt 5 Minuten lang keine Abfrage vom Controller, sendet der Adapter Standby (abschaltbar).

- Im Sparmodus setzt der Controller die Abfragen bis zu 44 s aus, 5 Minuten sind also lang genug.
- Abfragen von zendash zählen nicht, sonst greift der Schutz nie. Unterscheiden lassen sich beide nur über die IP-Adresse. Die des
  Controllers muss deshalb eingetragen sein, sonst nur warnen statt abschalten.

**Grenze:** Fällt der Broker oder der Adapter selbst aus, kann der Adapter nichts mehr senden. Der Hyper läuft dann vermutlich
ebenfalls weiter (offene Frage 5).

**Abnahme:** Controller-Script stoppen → Speicher nach 5 Minuten im Standby.

### A11 – Fremdes HEMS erkennen (mittel)

**Heute:** `properties/energy` wird immer als Leistungsmeldung übernommen, ohne zu prüfen, wer HEMS eingeschaltet hat.

Mit `hemsEP` (A2) schaltet der Adapter `hemsState` selbst ein. `properties/energy` ist dann normal und kein Fehler.

Das Gerät meldet `hemsState` laut Zendure-HA nicht zurück. Im Feldtest stand `hemsState` aber im Report (0 bzw. 1), der Adapter könnte es
also dort lesen statt es sich zu merken. Der Adapter merkt sich das Einschalten im Geräteeintrag (`_hemsUp`). Seit
alpha.10 werden solche Laufzeitfelder nie mehr in die Konfiguration geschrieben. Nach jedem Neustart des Adapters ist das Einschalten also
vergessen: Er sendet `hemsState: 1` beim ersten Leistungsbefehl erneut (laut Zendure-HA ein Schreibvorgang in den Flash), `hemsState` bleibt
am Gerät ohnehin an.

**Anforderung:**

- Gezielt und sofort speichern, dass der Adapter `hemsState` selbst eingeschaltet hat, und beim Zurücknehmen wieder löschen. Sonst gäbe es nach jedem Neustart eine falsche Warnung.
- Kommt `properties/energy`, ohne dass der Adapter `hemsState` je eingeschaltet hat (z. B. im `dryRun`), warnen:
  „HEMS ist möglicherweise von anderer Seite aktiv, Speicher in der Zendure-App aus dem HEMS entfernen“.

**Grenze:** Ist `hemsState` durch den Adapter an, lässt sich ein zusätzliches fremdes HEMS so nicht erkennen.

**Abnahme:** Warnung im `dryRun` bei HEMS über die App, keine Warnung im eigenen Betrieb mit `hemsEP`, auch nicht nach einem Neustart
des Adapters.

### A12 – Betrieb vereinfachen (niedrig)

**Erledigt in alpha.5:** Logdatei `addon.log` mit Datum, bei 1 MB wird gewechselt, eine alte Datei bleibt.

**Offen:**

- ~~Nur die Topics der eigenen Geräte abonnieren statt `#`.~~ Erledigt in alpha.10 (`iot/<prod>/<dev>/#` und `/<prod>/<dev>/#`).
- Home-Assistant-App anbieten, weil Mosquitto dort oft schon läuft. Heute gibt es nur Installationsskripte.
- Zustand auch ohne Anmeldung über Port 8090 abrufbar machen, nur lesend: Version, MQTT verbunden, Alter des letzten Reports. Im
  Assistenten gibt es diese Angaben schon (`api/status`, Port 8790), aber nur mit Anmeldung. Die Diagnose der Suite kommt so nicht heran.
- Logzeilen sammeln und z. B. alle 10 Minuten schreiben, wie beim Proxy. Heute wird jede Zeile sofort geschrieben, auch jeder Stellbefehl.
  Das belastet SD-Karten.
- Die Log-Anzeige im Assistenten bleibt nach 600 Zeilen stehen, weil die Position falsch gezählt wird (`LOGS[n:]`). In alpha.18 unverändert.
- **Erledigt bis alpha.15:** „Nach Update suchen“ holt das neueste Release nach Datum (alpha.11). Der Neustart wird geprüft; unter systemd
  beendet sich der Prozess selbst und wird neu gestartet, sonst sagt die Meldung, dass von Hand neu zu starten ist (alpha.15).
- **Erledigt in alpha.8/alpha.18:** `install.ps1` startet wieder; Rest siehe „Neu in alpha.8 bis alpha.18“.
- Neu in alpha.18: Diagnosebericht mit geschwärzten Passwörtern, Tokens und Seriennummern, Download eines Log-Ausschnitts, Branch und
  Commit im Fuß des Assistenten, Warnung bei einem Stand außerhalb von `main`.

## Datenabbildung: MQTT → REST-Schnittstelle der Suite

(Stand alpha.5, Änderungen bis alpha.18 in der Tabelle nachgetragen) Der Adapter übersetzt beim **Lesen** fast nichts: Er reicht alle Felder aus `properties` mit gleichem Namen und gleicher
Einheit durch. Umbenannt werden nur die zwei Werte aus `properties/energy`. Beim **Schreiben** übersetzt er die Leistung
je Gerätetyp.

Spalte „Diagnose“: Wert kam in der Nutzer-Diagnose vom 25.12.2026 an (noch mit alpha.4, ein Speicher, Modell dort nicht genannt).
„–“ = dort nicht zu erkennen.

### Lesen: `GET /<name>/properties/report`

| REST-Feld | Quelle MQTT | Abbildung | Controller | zendash | Diagnose | Wenn es fehlt |
|---|---|---|---|---|---|---|
| `sn` | `sn` im Report | 1:1, ersatzweise Konfiguration, Report-Inhalt, `deviceId` (alpha.14) | ja | nein | – | 503 (A5), nur wenn alle fehlen |
| `electricLevel` | `properties` | 1:1, % | ja | ja | ja | 503 |
| `acMode` | `properties` | 1:1, 1 = Laden/Standby, 2 = Entladen. Hyper: aus der Leistung abgeleitet, AIO: 2 wenn fehlend (alpha.16/17) | ja | ja | ja | 503 |
| `outputHomePower` | `properties`, auch `outputPower` aus `energy` | 1:1 bzw. umbenannt, W | ja, bei `acMode` 2 | ja | ja | 0 W |
| `gridInputPower` | `properties`, auch `chargePower` aus `energy` | 1:1 bzw. umbenannt, W | ja, bei `acMode` 1 | ja | ja | 0 W |
| `socLimit` | `properties` | 1:1, 0 normal, 1 voll, 2 leer. AIO: errechnet wenn fehlend (alpha.16) | ja | ja | ja | 503 |
| `socStatus` | `properties` | 1:1, 1 = Kalibrierung | ja | nein | – | Kalibrierung wird nicht erkannt |
| `gridReverse` | `properties` | 1:1, 1 erlaubt, 2 gesperrt | ja | ja | ja | Anzeige `n/a` |
| `gridOffPower` | `properties` | 1:1, W | nur mit `debug` | ja | nein | keine Offgrid-Anzeige |
| `gridOffMode` | `properties` | 1:1 | nein | ja | ja | keine Offgrid-Anzeige |
| `minSoc`, `socSet` | `properties` | 1:1, Zehntel-% | nein | ja | ja | kein Abgleich mit der Einstellung |
| `solarInputPower` | `properties` | 1:1, W | nein | ja | ja | keine PV-Anzeige |
| `packInputPower`, `outputPackPower` | `properties` | 1:1, W | nein | ja | ja | keine Akkuleistung |
| `hyperTmp` | `properties` | 1:1, Zehntel-Kelvin | nein | ja | ja | keine Temperatur, keine Warnung |
| `heatState` | `properties` | 1:1 | nein | ja | ja | keine Heizungsanzeige |
| `is_error` | `properties` | 1:1 | nein | ja | **nein** | Kälteschutz wird nicht erkannt |
| `packData[].minVol` | `packData` | neben `properties`, je Pack zusammengeführt (alpha.8) | nein | ja | **nein** | **kein Zellschutz** (A3) |
| `packData[].maxTemp` | `packData` | neben `properties`, je Pack zusammengeführt (alpha.8) | nein | ja | **nein** | kein Kälte-Weckruf nach Packtemperatur (A3) |
| `packData[].sn`, `socLevel` | `packData` | neben `properties`, je Pack zusammengeführt (alpha.8) | nein | ja | **nein** | keine Einzelwerte je Pack (A3) |

**Kritische Annahme bei `acMode`:** Der Controller nimmt je nach `acMode` nur einen der beiden Leistungswerte. Der Hyper
wird aber über `deviceAutomation` bzw. `hemsEP` gesteuert, nicht über `acMode`. Meldet er beim Laden weiter `acMode: 2`, rechnet der
Controller mit 0 W und regelt falsch. Seit alpha.17 leitet der Adapter beim Hyper `acMode` aus der gemeldeten Leistung ab:
Netzbezug > 0 → 1, Abgabe > 0 → 2, bei 0/0 bleibt der gemeldete Wert. Laut Commit trat der Fehler auf (Sollwert nur halb so hoch wie nötig).

### Schreiben: `POST /<name>/properties/write`

| REST-Feld der Suite | Wann | Hyper heute (Standard) | Hyper Ziel (A2) | SolarFlow über MQTT |
|---|---|---|---|---|
| `acMode` 2 + `outputLimit` > 0 | Entladen | `deviceAutomation`, Programm 2, `outPower`, `autoModel: 8` | `hemsEP`, `outputPower`, `mode: 9` | 1:1 als `properties/write` |
| `acMode` 1 + `inputLimit` > 0 | Laden, auch manuell | `deviceAutomation`, Programm 1, `chargingPower`, `autoModel: 8` | `hemsEP`, `chargePower`, `mode: 9`, `chargeMode: 3` | 1:1 |
| beide Limits 0 | Standby | `deviceAutomation`, Programm 0, `autoModel: 0` | `hemsEP` mit 0 W | 1:1 |
| `smartMode` | mit jedem Leistungsbefehl | **entfällt** | entfällt | 1:1 |
| `minSoc`, `socSet` | Start, Änderung im Dashboard | 1:1, nach 2 s zusätzlich `fetchHems` | ebenso, mit Kontrolle (A8) | 1:1 |
| `gridReverse` | Start, Exportsperre | 1:1 | 1:1 | 1:1 |
| `gridOffMode` | Änderung im Dashboard | 1:1 | 1:1 | 1:1 |
| `sn` | immer | nicht geprüft | nicht geprüft | nicht geprüft |

Andere Geräte (heute):

| Gerät | Entladen | Laden |
|---|---|---|
| AIO 2400 | `deviceAutomation`, Programm 2, `outPower` | nicht möglich → Standby |
| ACE 1500 am Hub | `deviceAutomation`, Programm 2, `outPower` | `deviceAutomation`, Programm 2, `chargingPower` |
| ACE 1500 allein | nicht möglich → 0 W | `inputLimit` in 50-W-Schritten, höchstens alle 30 s, sonst HTTP 429 |
| Hub 1200/2000 | `deviceAutomation`, Programm 2, Leistung als Zahl | nur über einen verbundenen ACE 1500, sonst Standby |

### Antworten des Adapters (heute, alpha.18)

Soll-Tabelle: siehe A6.

| HTTP | Bedeutung heute | Reaktion des Controllers |
|---|---|---|
| 200 | Lesen: Kernwerte vorhanden, letzte Meldung höchstens 300 s alt. Schreiben: gesendet (vom Broker bestätigt) oder vorgemerkt | gilt als aktuell bzw. ausgeführt |
| 400 | Anfrage ohne `properties` oder kein JSON | Schreibfehler, neuer Versuch |
| 429 | bis alpha.5: ACE 1500, Befehl vorgemerkt. Seit alpha.6 entfallen | – |
| 502 | seit alpha.8 wieder: MQTT getrennt, Senden gescheitert; bei `properties/write` auch ohne Bestätigung des Brokers | Schreibfehler, neuer Versuch |
| 503 | noch kein Report, Kernwerte fehlen, keine Seriennummer (auch kein Ersatz) oder seit 300 s keine Meldung | Gerät nicht erreichbar |
| 404 | Gerätename unbekannt | Gerät nicht erreichbar bzw. Schreibfehler |

## Umsetzung in Schritten

| Schritt | Inhalt | Ergebnis |
|---|---|---|
| 0 | MQTT-Mitschnitt am Hyper: Ruhe, Laden, Entladen, volle Abfrage | offene Fragen geklärt |
| 1 | A3 (Stelle von `packData`), A1, A2, Rest von A5 | Werte lesbar und verlässlich, Steuerung ohne Flash-Verschleiß |
| 2 | Rest von A3, A4, A6 | Zellschutz, bestätigte Befehle, ehrliche Fehlercodes, **Regeln freigegeben** |
| 3 | A7, A8, A9 | Aufnahme in die Doku der Suite möglich |
| 4 | A10, A11, A12 | Komfort und zusätzliche Sicherheit |

Schritt 0 läuft mit `dryRun` und braucht keine Änderung am Adapter, nur einen MQTT-Client.
Laden und Entladen dabei über die bisherige Steuerung auslösen.

## Aufgabenteilung

- **Adapter (anderer Entwickler):** A1 bis A12.
- **Suite:** Controller und zendash bleiben unverändert. Empfohlen, aber nicht nötig: Bei Schreibfehlern den HTTP-Code ins
  Controller-Log schreiben, wie beim Lesen seit 5.3.10 (A6). Hinweis in der Doku, dass MQTT-Speicher experimentell sind,
  bis Schritt 3 erledigt ist.

## Nicht Teil des Konzepts

- Adapter als Shelly-Script: Der Broker bliebe trotzdem nötig, dazu käme ein dritter Shelly mit wenig Speicher.
- Umstellung des Speichers auf den lokalen Broker (geht nur per Bluetooth, dafür gibt es fertige Werkzeuge).

## Offene Fragen

1. Welcher Weg schreibt beim Hyper wirklich in den Flash? Folgt er `hemsEP` zuverlässig, und bleibt `hemsState` nach einem Neustart des Geräts gesetzt? (A2)
2. ~~Sendet er `packData` mit `minVol` und `maxTemp`? (A3)~~ Ja, je Pack (Feldtest).
3. ~~Bestätigt er jeden Befehl über `function/invoke/reply`? (A4)~~ Ja, bei `hemsEP` innerhalb von etwa 1 s (Feldtest).
4. Wie schnell meldet er eine geänderte Leistung? (A7)
5. Was macht er, wenn der Broker ausfällt? (A10)
6. Gelten die Antworten auch für AIO 2400, ACE 1500 und Hub 1200/2000?
7. ~~Meldet er beim Laden `acMode: 1` und beim Entladen `acMode: 2`?~~ Nein, beim Entladen weiter 1; seit alpha.17 leitet der Adapter es ab (Feldtest).
8. Antwortet er auf jede Anfrage mit `getAll`, auch in Ruhe? (A1)
9. Schreibt `deviceAutomation` auch bei AIO 2400, ACE 1500 und Hub in den Flash? Zendure-HA nutzt es dort weiter. (A2)
10. ~~Meldet er `outputHomePower` und `gridInputPower` im vollen Report oder nur über `properties/energy`? Schickt er eine `sn` mit? (A5)~~
    Leistung ja, im vollen Report; `sn` des Hubs nein (Feldtest).
11. Überstimmt ein gesetztes `hemsState` auch `deviceAutomation`? (A2)

## Fundstellen

| Thema | Datei |
|---|---|
| Sammeln der Werte, `autoModel`-Rücksetzung | Adapter `addon.py`, `on_mqtt_message` |
| Antworten an den Controller | Adapter `addon.py`, `FacadeHandler.do_GET`, `do_POST`, `_publish_cmd` |
| Wahl des Verfahrens beim Hyper | Adapter `addon.py`, `api/device/hyper_proto`; `wizard.html`, `accessSelect` |
| Übersetzung der Befehle | Adapter `addon.py`, `mqtt_publish_write`, `mqtt_send_power` |
| Gelesene Felder | Controller `readDevice`, `jv` (liest nur vor `packData`), zendash `extractHub` und `scanPacks` |
| Broker-Einstellungen | Adapter `addon.py`, `broker_setup` |
| Volle Abfrage, Offline-Grenze, `packData` | Zendure-HA 1.4.0 `device.py`, `dataRefresh`, `power_get`, `mqttProperties` |
| Unvollständige Werte beim Start | Zendure-HA 1.4.6 `device.py`, `power_get`, `mqttProperties`; 2.0.0-pre7 `zendure/solarflow.py`, `update_properties`, `device.py`, `distribution.py` |
| Hyper über `deviceAutomation` (alt) | Zendure-HA 1.4.0 `devices/hyper2000.py` |
| Hyper über `hemsEP` („wirkt im RAM“) | Zendure-HA 2.0.0-pre7 `zendure/solarflow.py`, `ZendureHyper`; Commit `1978bc1` |
| Hyper über direkte Grenzen (`hemsEP` „schreibt in den Flash“) | Zendure-HA 2.0.0-pre1 bis pre6, gleiche Klasse |
| Offizielle Feldbeschreibung | Zendure `zenSDK` `docs/en_properties.md`, `developer-device-data-report` `README.md` |
| Gemerkter Sollwert | Controller `zerooutput_multi_kvs_src.js`, `applyOutputs`, `writeDevice` |
| Zellschutz | zendash `zendash_watch_src.js`, `scanPacks` |
