# Konzept: MQTT-Adapter für Legacy-Speicher (Hyper 2000 u. a.) – Anforderungen nach Risiko

Stand: 26.12.2026 – Entwurf, in alpha.7 teilweise umgesetzt.

Grundlage: Quelltext von `3IUN/zendure-shelly-suite-addon-mqtt` 0.2.0-alpha.5 (`main`, Commit `0cb5844`, 26.12.2026), nachgeprüft an
0.2.0-alpha.7 (Tag `v0.2.0-alpha.7`, Commit `3283f8b`, 26.12.2026, im Code steht weiter `APP_VERSION = "0.2.0-alpha.5"`), Controller 5.4.2,
zendash 4.9.0, dazu als Vorbild Zendure-HA 1.4.0 (A5: 1.4.6) und 2.0.0-pre7 (17.12.2026, Vorabversion). **Nur Quelltext gelesen, nichts am Gerät getestet.**
Mit „nachgestellt“ markierte Punkte wurden mit künstlichen Nachrichten gegen den Code des Adapters geprüft.
Was Vermutung ist, steht als solche dabei.

Offizielle Zendure-Doku: Das zenSDK führt den Hyper nicht als unterstütztes Gerät und erklärt `autoModel` nicht. Die ältere
MQTT-Doku (`developer-device-data-report`) beschreibt nur das Lesen. Die Aussagen zur Steuerung des Hyper stammen deshalb
aus Zendure-HA.

## Ziel

Speicher, die nur MQTT sprechen, sollen sich in der Suite so sicher verhalten wie zenSDK-Speicher:
Der Controller regelt nur mit aktuellen Werten, Befehle kommen an, der Zellschutz greift.

## Was alpha.7 schon löst

| Nr. | Stand alpha.5 | Stand alpha.7 | Kurz |
|---|---|---|---|
| A1 | offen | **teilweise** | `getAll` beim Verbinden und alle 60 s. Report kommt aber weiter mit 200, egal wie alt die Werte sind oder ob MQTT getrennt ist |
| A2 | teilweise | teilweise | unverändert: Standard `deviceAutomation`, Zurücksetzen von `autoModel`, Bezeichnungen v1/v2 vertauscht |
| A3 | teilweise | teilweise | unverändert: `packData` an falscher Stelle, wird bei Teilmeldungen ersetzt |
| A4 | offen | **schlechter** | Schreiben immer 200 → der Controller wiederholt verlorene Befehle nicht mehr; `getAll` überschreibt die gemerkte `messageId` |
| A5 | im Kern gelöst | im Kern gelöst | 503-Prüfung nach kurzem Ausbau (alpha.6) wieder aktiv; Leistung keine Pflicht, kein Ersatz für die Seriennummer |
| A6 | teilweise | **schlechter** | Schreiben immer 200, auch bei getrennter MQTT-Verbindung; 429 entfällt; `keepalive` weiter 30 |
| A7 bis A11 | offen | offen | |
| A12 | teilweise | **besser** | Update und Suite nur aus Releases (auch Pre-Releases, ohne Prüfsumme); Installation nach `%LOCALAPPDATA%`, Aufgabe und Firewall abwählbar. **Aber:** `install.ps1` bricht unter Windows sofort ab (siehe „Neu in alpha.6/alpha.7“) |

**Zuerst beheben:**

1. Beim Schreiben wieder einen Fehlercode (502) zurückgeben, wenn der Befehl nicht gesendet wurde (A4, A6).
2. `install.ps1` reparieren (A12): Start, Aufgabe, Python-Suche, Fehlerprüfung (Punkte 1 bis 5 unter „Neu in alpha.6/alpha.7“).
3. Die Stelle von `packData` in der Antwort (A3). Sie kann dazu führen, dass der Controller den Speicher gar nicht mehr lesen kann.
4. 503 beim Lesen, wenn MQTT getrennt ist oder 3 Minuten kein Lebenszeichen kam (Rest von A1).

## Neu in alpha.6/alpha.7

**Schreiben antwortet immer mit 200 (Commit `b5c492f`, kritisch).** Auch wenn MQTT getrennt ist oder `publish()` scheitert,
antwortet der Adapter beim Schreiben mit 200; der Erfolg steht nur im Text (`success`), den der Controller nicht auswertet. Der Controller
hält den Befehl damit für ausgeführt und sendet ihn erst bei der nächsten Änderung des Sollwerts erneut.

Die Begründung im Commit („sonst gilt das Gerät beim Controller als offline“) trifft nicht zu: Ein Schreibfehler zählt im Controller nur
als Fehler der Art `write`. Der Speicher bleibt in der Regelung, und der Befehl wird im nächsten Zyklus (4 s) wiederholt
(`writeDevice`, `zerooutput_multi_kvs_src.js`). Diese Wiederholung fällt mit „immer 200“ weg. Als offline gilt ein Speicher nur, wenn
der **Report** nicht mit 200 kommt – das ist beim Lesen gewollt (A1, A5).

**`install.ps1`, das Installationsscript des Add-ons unter Windows (geprüft an alpha.7, Windows PowerShell 5.1).** Es startet nicht.
Die Punkte 1 bis 3 sind nachgestellt.

1. **Abbruch beim Start.** `param(...)` steht nach `$ErrorActionPreference = "Stop"`. PowerShell erkennt `param` dann nicht als
   Parameterblock, sondern sucht einen Befehl dieses Namens: „Die Benennung "param" wurde nicht … erkannt“. Wegen `Stop` endet das Script
   sofort, noch vor der Anfrage nach Admin-Rechten. Bei „Mit PowerShell ausführen“ schließt sich das Fenster gleich wieder.
   Lösung: `param` als erste Anweisung, `$ErrorActionPreference` danach.
2. **Aufgabe wird nicht gestartet.** `schtasks /end … 2>$null` schreibt bei der Erstinstallation einen Fehler, weil die Aufgabe noch nicht
   läuft. In Windows PowerShell 5.1 wird daraus zusammen mit `Stop` ein Abbruch. Die Aufgabe ist dann angelegt, aber nicht gestartet;
   Browser und Login-Anzeige folgen nicht. Lösung: `2>$null` weglassen oder den Aufruf in `try {} catch {}` fassen.
3. **Aufgabenzeile bei Leerzeichen kaputt.** PowerShell 5.1 entfernt beim Aufruf von `schtasks /tr` die inneren Anführungszeichen. Aus
   `cd /d "C:\x y"` werden zwei Teile. Ohne Leerzeichen in Benutzername, Python-Pfad und `-SuiteDir` geht es noch gut, sonst wird die
   Aufgabe falsch oder gar nicht angelegt. Lösung: `Register-ScheduledTask` mit `New-ScheduledTaskAction -Execute … -Argument …
   -WorkingDirectory …` statt `schtasks`.
4. **Fehler werden verschluckt.** `schtasks … | Out-Null` und `pip install … | Out-Null` prüfen den Rückgabewert nicht. Scheitert etwas,
   meldet das Script trotzdem „Fertig“. So fehlte bei einem Test die Aufgabe `ZendureMqttAddon`, ohne Meldung. Lösung: `$LASTEXITCODE`
   prüfen und abbrechen bzw. melden.
5. **Falsches Python.** `Find-Python` nimmt das erste `python` im Suchpfad. Das ist oft die Weiterleitung zum Microsoft Store unter
   `WindowsApps`, die als SYSTEM nicht läuft. Lösung: `py -3` bevorzugen, `WindowsApps` ausschließen und den echten Pfad über
   `sys.executable` ermitteln.
6. **Firewall.** Die Regeln werden ohne Rückfrage angelegt (abwählbar nur mit `-NoFirewall`), ohne Angabe eines Profils, also auch für
   öffentliche Netze. „angelegt“ erscheint auch, wenn `New-NetFirewallRule` gescheitert ist (`-ErrorAction SilentlyContinue`). Besser:
   nur auf Wunsch, nur Profil „Privat“, Ergebnis prüfen. Für den Betrieb auf demselben Rechner ist keine Regel nötig.
7. **Kleinere Punkte.** Das UI-Passwort steht bei jedem Lauf im Klartext im Fenster. `-SuiteDir` wirkt nur über die Aufgabe, mit `-NoTask`
   nicht, obwohl der Kommentar eine Umgebungsvariable verspricht. Mit `-NoTask` öffnet sich trotzdem der Browser auf den Assistenten,
   der dann nicht läuft.

**`getAll` alle 60 s (Commit `9421394`).** Gut für A1 und A5. Nebenwirkung: `_publish_cmd` merkt sich bei jeder Nachricht die `messageId`,
auch bei `getAll`. Die Bestätigung eines Stellbefehls wird so öfter nicht mehr zugeordnet (A4, wirkt heute nur im Log).

**„Suite holen“ aus dem Release (Commit `e05c907`).** Der Adapter sucht im heruntergeladenen ZIP einen Ordner `shelly_script`.
`zendure_suite.zip` enthält die Dateien ohne diesen Ordner (geprüft an 11.41). Er nimmt deshalb immer den zweiten Weg: das
„Source code (zip)“ des Release-Tags, ungeprüft und mit allen Ordnern statt nur der Suite-Teile. Besser: `zendure_suite.zip` laden, Prüfsumme
gegen `zendure_suite.zip.sha256` prüfen, Dateien laut `suite.json` entpacken – oder die Installation dem Helfer der Suite überlassen
(„Auf diesem Rechner installieren“).

**Versionsnummer:** Im Code steht weiter `0.2.0-alpha.5`, das Release heißt alpha.7. Die Anzeige im Assistenten stimmt nicht.

## Kurzfassung

- **Vor dem Regeln (`dryRun` aus) zwingend:** A1 bis A6.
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

**Heute:** Der Adapter sammelt Werte im Speicher und liefert sie bis zu seinem Neustart mit HTTP 200 aus, auch wenn MQTT
getrennt oder das Gerät weg ist. Der Zeitstempel des letzten Reports wird gespeichert, aber nur im Assistenten
angezeigt (`report_age`), nicht beim Ausliefern geprüft. Seit alpha.6 fordert der Adapter beim Verbinden und alle 60 s einen
vollen Report an (`properties/read` mit `getAll`). Das füllt fehlende Werte schneller, prüft aber beim Ausliefern weder Alter noch Verbindung.

- **Gerät weg, Broker läuft:** Lesen und Schreiben ergeben 200. Der Controller merkt den Ausfall nicht.
- **MQTT getrennt:** Lesen ergibt weiter 200 (nachgestellt mit 1 Stunde alten Werten). Schreiben ergab in alpha.5 502, seit alpha.6
  ebenfalls 200 mit `"success": false` im Text. Der Controller wertet den Text nicht aus und sieht damit gar keinen Fehler mehr.
  Das Gerät gilt weiter als erreichbar.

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
   In alpha.5 unverändert (nachgestellt).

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

**Heute:** Seit alpha.5 übernimmt der Adapter `packData`, auch aus Nachrichten ohne `properties`. Zwei Fehler bleiben (beide nachgestellt):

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

**Heute (im Code bestätigt):** „Gesendet“ gilt als Erfolg. Der Adapter sendet mit QoS 0, also ohne Zustellgarantie. Der Controller
merkt sich den Sollwert und vergleicht ihn nie mit der gemeldeten Leistung. Er sendet erst wieder, wenn sich der Sollwert um
mindestens die Hysterese (Standard 12 W), die Richtung oder `smartMode` ändert.

**Seit alpha.6 schlechter:** Der Adapter antwortet beim Schreiben immer mit 200, auch wenn er nicht senden konnte. Bisher sendete der
Controller nach einem Fehler im nächsten Takt (4 s) neu. Diese Wiederholung entfällt jetzt.

**Folge:** Geht eine Nachricht verloren, bleibt der alte Zustand bis zur nächsten Änderung, z. B. Entladen statt Standby.
Bei schwankendem Verbrauch sind das oft nur Sekunden, bei gleichmäßiger Last (nachts) auch viel länger. Wie oft
Nachrichten verloren gehen, ist nicht bekannt. In einem stabilen Heimnetz dürfte es selten sein.

**Bestätigung heute:** Der Adapter liest `function/invoke/reply`, speichert den Zeitpunkt und schreibt ihn ins Log, mehr nicht. Er merkt
sich nur die letzte `messageId`. Sendet er kurz danach etwas anderes (z. B. `autoModel: 0`), geht die Bestätigung unter.
Einfache Schreibbefehle (`properties/write`, z. B. `minSoc`) werden darüber gar nicht erfasst, siehe A8.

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
Kern gelöst. Offen sind zwei Punkte:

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

- 503 kommt seit alpha.5 auch bei fehlenden Kernwerten, die Antwort nennt sie in `missing`. Das ist gut. Ausfälle führen weiter zu 200 (A1).
- `error` enthält freien Text („no report yet“, „report unvollstaendig“) statt eines festen Kurznamens.
- **Seit alpha.6:** Schreiben ergibt immer 200, Erfolg steht nur im Text (`success`, `info`). 502 und 429 kommen nicht mehr vor.
  Der Controller wertet nur den HTTP-Status aus. Nicht gesendete Befehle bleiben damit unbemerkt und werden nicht wiederholt.
- Ob gesendet wird, hängt am gemerkten Verbindungsstatus. Wird der Broker beendet, stimmt der sofort. Bricht nur das Netz zwischen Adapter
  und Broker weg, fällt das wegen `keepalive=30` erst nach etwa 30 bis 60 s auf. Das betrifft nur einen Broker auf einem
  anderen Rechner, voreingestellt ist derselbe (`127.0.0.1`).
- Der Rückgabewert von `publish()` wird ignoriert. Er hilft aber nur, wenn die Verbindung schon geschlossen ist. Bei einem
  Netzabbruch meldet auch er zunächst Erfolg.
- ACE 1500 ohne Hub: „vorgemerkt“ kam in alpha.5 als 429 und zählte im Controller als Fehler (bis zu rund 7 Wiederholungen,
  ab 6 Fehlern in Folge Störungsmeldung). Seit alpha.6 kommt es als 200 mit `"success": false`. Die Fehlmeldung entfällt, aber
  ebenso jeder Hinweis auf echte Sendefehler.
- In `do_GET` und `do_POST` ist nur ungültiges JSON abgefangen. Bei einem anderen unerwarteten Fehler bricht die Verbindung ab, ohne Grund.
  Ein konkreter Auslöser im Normalbetrieb ist nicht bekannt.
- Ungültige Leistungswerte werden zu 0 W, der Adapter sendet Standby und antwortet mit 200. Ausnahme SolarFlow: Dort gehen sie
  ungeprüft weiter. Der Controller der Suite sendet immer Zahlen.
- „Vorgemerkt“ wird weiter am Anfang eines Textes erkannt (`queued until`). Seit alpha.6 ohne Folge für den HTTP-Status.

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
- Je Zeile der Tabellen ein automatischer Test. Abgedeckt sind heute 429, 503 bei fehlenden Kernwerten und 200 bei vollständigen.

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
- Das Passwort für den Assistenten nicht ins Log schreiben. Erzeugt der Adapter es selbst, landet es seit alpha.5 dauerhaft in `addon.log`.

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

Das Gerät meldet `hemsState` laut Zendure-HA nicht zurück. Der Adapter merkt sich das Einschalten im Geräteeintrag. In die Konfiguration kommt
es nur zufällig, wenn danach etwas anderes gespeichert wird (nachgestellt). Sonst ist es nach einem Neustart vergessen, `hemsState` bleibt am
Gerät aber an.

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

- Nur die Topics der eigenen Geräte abonnieren statt `#` (heute so im Code). Spürbar ist das nur an einem Broker mit viel anderem Verkehr.
- Home-Assistant-App anbieten, weil Mosquitto dort oft schon läuft. Heute gibt es nur Installationsskripte.
- Zustand auch ohne Anmeldung über Port 8090 abrufbar machen, nur lesend: Version, MQTT verbunden, Alter des letzten Reports. Im
  Assistenten gibt es diese Angaben schon (`api/status`, Port 8790), aber nur mit Anmeldung. Die Diagnose der Suite kommt so nicht heran.
- Logzeilen sammeln und z. B. alle 10 Minuten schreiben, wie beim Proxy. Heute wird jede Zeile sofort geschrieben, auch jeder Stellbefehl.
  Das belastet SD-Karten.
- Die Log-Anzeige im Assistenten bleibt nach 600 Zeilen stehen, weil die Position falsch gezählt wird. In alpha.5 unverändert.
- **Teilweise erledigt in alpha.6/alpha.7:** „Nach Update suchen“ holt nicht mehr `main`, sondern das neueste Release (auch Vorabversionen,
  ermittelt über die GitHub-API). Weiter offen: Er meldet Erfolg, ohne zu prüfen, ob der Neustart geklappt hat.
- `install.ps1` bricht in alpha.7 unter Windows sofort ab (`param` steht nicht am Anfang), siehe „Neu in alpha.6/alpha.7“.

## Datenabbildung: MQTT → REST-Schnittstelle der Suite

(Stand alpha.5) Der Adapter übersetzt beim **Lesen** fast nichts: Er reicht alle Felder aus `properties` mit gleichem Namen und gleicher
Einheit durch. Umbenannt werden nur die zwei Werte aus `properties/energy`. Beim **Schreiben** übersetzt er die Leistung
je Gerätetyp.

Spalte „Diagnose“: Wert kam in der Nutzer-Diagnose vom 25.12.2026 an (noch mit alpha.4, ein Speicher, Modell dort nicht genannt).
„–“ = dort nicht zu erkennen.

### Lesen: `GET /<name>/properties/report`

| REST-Feld | Quelle MQTT | Abbildung | Controller | zendash | Diagnose | Wenn es fehlt |
|---|---|---|---|---|---|---|
| `sn` | `sn` im Report | 1:1 | ja | nein | – | 503 (A5) |
| `electricLevel` | `properties` | 1:1, % | ja | ja | ja | 503 |
| `acMode` | `properties` | 1:1, 1 = Laden/Standby, 2 = Entladen | ja | ja | ja | 503 |
| `outputHomePower` | `properties`, auch `outputPower` aus `energy` | 1:1 bzw. umbenannt, W | ja, bei `acMode` 2 | ja | ja | 0 W |
| `gridInputPower` | `properties`, auch `chargePower` aus `energy` | 1:1 bzw. umbenannt, W | ja, bei `acMode` 1 | ja | ja | 0 W |
| `socLimit` | `properties` | 1:1, 0 normal, 1 voll, 2 leer | ja | ja | ja | 503 |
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
| `packData[].minVol` | `packData` | in `properties`, wird ersetzt | nein | ja | **nein** | **kein Zellschutz** (A3) |
| `packData[].maxTemp` | `packData` | in `properties`, wird ersetzt | nein | ja | **nein** | kein Kälte-Weckruf nach Packtemperatur (A3) |
| `packData[].sn`, `socLevel` | `packData` | in `properties`, wird ersetzt | nein | ja | **nein** | keine Einzelwerte je Pack (A3) |

**Kritische Annahme bei `acMode`:** Der Controller nimmt je nach `acMode` nur einen der beiden Leistungswerte. Der Hyper
wird aber über `deviceAutomation` bzw. `hemsEP` gesteuert, nicht über `acMode`. Meldet er beim Laden weiter `acMode: 2`, rechnet der
Controller mit 0 W und regelt falsch. Das ist zu prüfen (offene Frage 7). Falls es so ist, muss der Adapter `acMode`
aus der gemeldeten Leistung ableiten: Netzbezug > 0 → 1, Abgabe > 0 → 2, sonst 1.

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

### Antworten des Adapters (heute, alpha.7)

Soll-Tabelle: siehe A6.

| HTTP | Bedeutung heute | Reaktion des Controllers |
|---|---|---|
| 200 | Lesen: Kernwerte vorhanden (Alter egal). Schreiben seit alpha.6: immer, Erfolg nur in `success` | gilt als aktuell bzw. ausgeführt |
| 400 | Anfrage ohne `properties` oder kein JSON | Schreibfehler, neuer Versuch |
| 429 | bis alpha.5: ACE 1500, Befehl vorgemerkt. Seit alpha.6 entfallen | – |
| 502 | bis alpha.5: MQTT getrennt, Befehl nicht gesendet. Seit alpha.6 entfallen | – |
| 503 | noch kein Report seit dem Start oder Kernwerte bzw. Seriennummer fehlen | Gerät nicht erreichbar |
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
2. Sendet er `packData` mit `minVol` und `maxTemp`? (A3)
3. Bestätigt er jeden Befehl über `function/invoke/reply`? (A4)
4. Wie schnell meldet er eine geänderte Leistung? (A7)
5. Was macht er, wenn der Broker ausfällt? (A10)
6. Gelten die Antworten auch für AIO 2400, ACE 1500 und Hub 1200/2000?
7. Meldet er beim Laden `acMode: 1` und beim Entladen `acMode: 2`? (Datenabbildung, vor dem Regeln klären)
8. Antwortet er auf jede Anfrage mit `getAll`, auch in Ruhe? (A1)
9. Schreibt `deviceAutomation` auch bei AIO 2400, ACE 1500 und Hub in den Flash? Zendure-HA nutzt es dort weiter. (A2)
10. Meldet er `outputHomePower` und `gridInputPower` im vollen Report oder nur über `properties/energy`? Schickt er eine `sn` mit? (A5)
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
