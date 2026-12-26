# Konzept: MQTT-Adapter für Legacy-Speicher (Hyper 2000 u. a.) – Anforderungen nach Risiko

Stand: 26.12.2026 – Entwurf, nicht umgesetzt.

Grundlage: Quelltext von `3IUN/zendure-shelly-suite-addon-mqtt` 0.2.0-alpha.4 (25.12.2026), Controller 5.4.2,
zendash 4.9.0, dazu als Vorbild Zendure-HA 1.4.0 und 2.0.0-pre7 (17.12.2026, Vorabversion). **Nur Quelltext gelesen, nichts am Gerät oder im Lauf getestet.**
Was Vermutung ist, steht als solche dabei.

Offizielle Zendure-Doku: Das zenSDK führt den Hyper nicht als unterstütztes Gerät und erklärt `autoModel` nicht. Die ältere
MQTT-Doku (`developer-device-data-report`) beschreibt nur das Lesen. Die Aussagen zur Steuerung des Hyper stammen deshalb
aus Zendure-HA.

## Ziel

Speicher, die nur MQTT sprechen, sollen sich in der Suite so sicher verhalten wie zenSDK-Speicher:
Der Controller regelt nur mit aktuellen Werten, Befehle kommen an, der Zellschutz greift.

## Kurzfassung

- **Vor dem Regeln (`dryRun` aus) zwingend:** A1 bis A6.
- **Vor einer allgemeinen Empfehlung in der Doku:** zusätzlich A7 bis A9.
- **Danach:** A10 bis A12.
- Bis A1 bis A6 erfüllt sind: Adapter nur mit `dryRun` oder unter Aufsicht betreiben.
- **Sofort möglich beim Hyper (Zwischenlösung):** im Geräteeintrag `"hyper_proto": "hemsep"` setzen, bevor `dryRun` ausgeschaltet wird (A2).

## Risikobetrachtung

Schaden: hoch = Gerät, Akku oder unkontrollierter Netzbezug/-einspeisung, mittel = falsche Regelung oder Einstellung, gering = Komfort.

| Nr. | Risiko | Schaden | Wahrscheinlichkeit | Beleg | Dringlichkeit |
|---|---|---|---|---|---|
| A1 | Regelung mit veralteten Werten, Ausfall wird nicht erkannt | hoch | hoch, bei jedem Ausfall | Code | **kritisch** |
| A2 | Hyper: Steuerbefehl schreibt vermutlich in den Flash, zudem hebt der Adapter ihn vermutlich selbst auf | hoch | unbestätigt, dann bei jedem Stellbefehl | Aussagen aus Zendure-HA, Code; keine Messung | **kritisch, zuerst klären** |
| A3 | Zusätzlicher Schutz der Suite bei Unterspannung einer Zelle fehlt | hoch | gering bis mittel | Code | **kritisch** |
| A4 | Befehl geht verloren, Controller hält ihn bis zur nächsten Änderung für ausgeführt | hoch | gering bis mittel, nicht gemessen | Code | **hoch** |
| A5 | Unvollständige Werte nach Neustart des Adapters | mittel | hoch, bei jedem Neustart | Code | **hoch** |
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
angezeigt (`report_age`), nicht beim Ausliefern geprüft.

- **Gerät weg, Broker läuft:** Lesen und Schreiben ergeben 200. Der Controller merkt den Ausfall nicht.
- **MQTT getrennt:** Lesen ergibt weiter 200, Schreiben 502. Der Controller sieht nur Schreibfehler, und nur dann, wenn er
  gerade einen neuen Sollwert sendet. Das Gerät gilt weiter als erreichbar.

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

**Heute:** Standard ist `deviceAutomation` mit `autoModel: 8`, im Code bestätigt. Daraus folgen zwei Risiken:

1. **Flash-Verschleiß (nicht gemessen):** Die Entwickler von Zendure-HA schreiben, dass `deviceAutomation` in den Flash des Hyper
   schreibt. Eine Stelle nennt nur das Laden, eine andere den Befehl allgemein. Der Controller sendet bei jeder Änderung ab der
   Hysterese, höchstens alle 4 s. Trifft die Aussage zu, verstößt das gegen den Grundsatz der Suite, im Regelbetrieb nie in den
   Flash zu schreiben.
2. **Selbst aufgehoben (Vermutung):** Meldet das Gerät `autoModel` ungleich 0, sendet der Adapter `autoModel: 0`, höchstens einmal
   pro Minute. Das steht so im Code. `8` bedeutet „Geräteautomatik“, also genau den eigenen Befehl. Dass der Hyper dann stoppt, ist
   naheliegend, aber nicht belegt. Weil der Controller unveränderte Sollwerte nicht wiederholt, könnte der Speicher stehen bleiben.

**Drei Wege im Vergleich:**

| Weg | Flash laut Zendure-HA | Regelung | Im Adapter |
|---|---|---|---|
| `deviceAutomation` | ja, durchgehend so beschrieben (teils nur Laden) | verträgt sich nicht mit dem Zurücksetzen von `autoModel` | Standard |
| `hemsEP` mit `hemsState: 1` | **widersprüchlich:** 2.0.0-pre1 bis pre6 „schreibt in den Flash“, pre7 „wirkt im RAM“ | setzt sofort um, meldet Leistung schnell | vorhanden, `"hyper_proto": "hemsep"` |
| Grenzen direkt (`acMode`, `outputLimit`, `inputLimit`) bei `autoModel: 0` | nein (RAM) | Leistung kommt verzögert, Sollwert kann schwingen | für den Hyper nicht vorhanden |

Einig sind sich die Quellen darin, dass jedes Schreiben von `hemsState` in den Flash geht.

**Anforderung:**

- `deviceAutomation` nicht mehr als Standard für den Hyper, nur auf ausdrücklichen Wunsch und dann **ohne** Zurücksetzen von `autoModel: 8`.
- Vorläufig `hemsEP` als Standard, weil es der aktuelle Stand von Zendure-HA ist. `hemsState` **einmal** auf 1, danach **einmal**
  `socSet` und `minSoc`, dann alle Leistungen über `hemsEP`, auch 0 W.
- `hemsState` nur beim ersten Befehl senden und wenn das Gerät länger weg war.
- Direkte Grenzen als zweite Möglichkeit einbauen, falls sich `hemsEP` als Flash-Schreiber herausstellt.
- Vor der allgemeinen Freigabe bei Zendure oder den Entwicklern von Zendure-HA nachfragen, welcher Weg den Flash schont.

**Vorbild:** Zendure-HA 2.0.0-pre7 und `main` (23.12.2026), Klasse `ZendureHyper`. Die stabile Reihe 1.4.x nutzt weiter `deviceAutomation`,
dort ohne Zurücksetzen.

**Abnahme:** 10 Minuten mit konstant 300 W entladen, ohne Abbruch. Im MQTT-Mitschnitt höchstens ein `hemsState`, kein `deviceAutomation`.

### A3 – Zellschutz: `packData` weitergeben (kritisch)

**Heute (im Code bestätigt):** Der Adapter liest nur `properties`. `packData` kommt in seinem Code nicht vor. Enthält eine
Nachricht nur `packData`, bricht er die Verarbeitung ab. zendash bekommt weder `minVol` noch `maxTemp`, der Watchdog kann bei
Unterspannung weder warnen noch sperren. Auffällig ist das kaum: In der Diagnose steht der Watchdog weiter auf „an“.

**Was bleibt:** Ladestandsgrenze (`minSoc`, `socLimit`) und der Schutz im Akku selbst. Es fehlt die zusätzliche Sicherung der Suite.

**Noch nicht bestätigt:** dass der Hyper `packData` mit `minVol` wirklich sendet. Dafür spricht, dass Zendure-HA `packData` in 1.4.0 und
2.0.0-pre7 genau so aus den MQTT-Nachrichten liest (offene Frage 2).

**Anforderung:**

- `packData` auch dann auswerten, wenn die Nachricht keine `properties` enthält.
- `packData` je Pack-Seriennummer zusammenführen, nicht überschreiben. Auch hier kommen oft nur geänderte Werte. Die Felder sind in der älteren MQTT-Doku von Zendure
  für SolarFlow beschrieben, der Hyper baut darauf auf.
- In der Antwort **hinter** `properties` ausgeben. Controller und zendash durchsuchen den Text in dieser Reihenfolge.
- Mindestens `sn`, `socLevel`, `minVol`, `maxVol`, `maxTemp`, in den Einheiten des zenSDK
  (`minVol` in 0,01 V, `maxTemp` in Zehntel-Kelvin).
- Liefert ein Gerät diese Werte nicht: Feld weglassen, nie einen Ersatzwert. In der Doku klar sagen, dass der Zellschutz fehlt.

**Abnahme:** Diagnose zeigt bei „schwaechste Zelle“ einen Wert statt `?`, passend zur Zendure-App oder zu Home Assistant.

### A4 – Befehle bestätigen und wiederholen (hoch)

**Heute (im Code bestätigt):** „Gesendet“ gilt als Erfolg. Der Adapter sendet mit QoS 0, also ohne Zustellgarantie. Der Controller
merkt sich den Sollwert und vergleicht ihn nie mit der gemeldeten Leistung. Er sendet erst wieder, wenn sich der Sollwert um
mindestens die Hysterese (Standard 12 W), die Richtung oder `smartMode` ändert.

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

**Heute:** Nach einem Neustart reicht der erste beliebige Wert für eine Antwort mit 200. Fehlt `electricLevel`,
meldet der Controller „Fehler beim Parsen“. Fehlt `acMode`, rechnet er mit 0 W, obwohl der Speicher vielleicht entlädt.
Fehlt `socLimit`, kennt er die Lade- und Entladesperre des Geräts nicht. Das ist im Code bestätigt.

Wie lange das Bild unvollständig bleibt, ist nicht gemessen. Der Adapter fordert keinen vollen Report an, deshalb fehlt ein Wert,
bis das Gerät ihn von sich aus sendet. Selten geänderte Werte wie `socLimit` können also länger fehlen.

**Anforderung:** HTTP 503, bis diese Werte mindestens einmal da waren: Seriennummer, `electricLevel`, `acMode`, `socLimit`,
`outputHomePower`, `gridInputPower`. Die Anfrage beim Verbinden (A1) füllt sie.

**Offen:** Sendet jedes Modell alle Pflichtwerte? Sonst die Liste je Modell festlegen.

**Abnahme:** Adapter während des Entladens neu starten → keine Antwort mit 200 ohne die Pflichtwerte.

### A6 – Fehlerantworten ehrlich und eindeutig (hoch)

Der Controller wertet nur eines aus: HTTP 200 = in Ordnung, alles andere = Fehler. Deshalb darf 200 nur kommen,
wenn die Werte aktuell sind bzw. der Befehl angenommen ist.

**Heute:**

- 503 kommt nur, solange noch gar kein Wert da ist. Ausfälle und Teilwerte führen zu 200 (A1, A5).
- 502 hängt am gemerkten Verbindungsstatus. Wird der Broker beendet, stimmt der sofort. Bricht nur das Netz zwischen Adapter
  und Broker weg, fällt das wegen `keepalive=30` erst nach etwa 30 bis 60 s auf. Das betrifft nur einen Broker auf einem
  anderen Rechner, voreingestellt ist derselbe (`127.0.0.1`).
- Der Rückgabewert von `publish()` wird ignoriert. Er hilft aber nur, wenn die Verbindung schon geschlossen ist. Bei einem
  Netzabbruch meldet auch er zunächst Erfolg.
- 429 (ACE 1500 ohne Hub) heißt „vorgemerkt“, zählt im Controller aber als Fehler. Er sendet im nächsten Takt neu (4 s), bei voller
  Wartezeit von 30 s also bis zu rund 7-mal. Ab 6 Fehlern in Folge meldet er eine Störung (Signal oder Webhook), falls eingerichtet.
- In `do_GET` und `do_POST` ist nur ungültiges JSON abgefangen. Bei einem anderen unerwarteten Fehler bricht die Verbindung ab, ohne Grund.
  Ein konkreter Auslöser im Normalbetrieb ist nicht bekannt.
- Ungültige Leistungswerte werden zu 0 W, der Adapter sendet Standby und antwortet mit 200. Ausnahme SolarFlow: Dort gehen sie
  ungeprüft weiter. Der Controller der Suite sendet immer Zahlen.
- Der Status 429 wird am Anfang eines Textes erkannt (`queued until`). Eine Textänderung würde ihn still zu 502 machen.

**Soll beim Lesen:**

| Lage | HTTP | `error` |
|---|---|---|
| Werte vollständig und aktuell | 200 | – |
| MQTT getrennt | 503 | `mqtt_offline` |
| Kein Lebenszeichen seit 3 Minuten (A1) | 503 | `device_offline` |
| Pflichtwerte fehlen noch (A5) | 503 | `incomplete` |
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
- Je Zeile der Tabellen ein automatischer Test. Heute ist an dieser Schnittstelle nur 429 abgedeckt.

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

- `hemsState` erst einschalten, wenn `minSoc` und `socSet` bekannt sind.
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

Das Gerät meldet `hemsState` laut Zendure-HA nicht zurück. Der Adapter merkt sich das Einschalten nur bis zu seinem Neustart,
`hemsState` bleibt am Gerät aber an.

**Anforderung:**

- Dauerhaft speichern, dass der Adapter `hemsState` selbst eingeschaltet hat. Sonst gäbe es nach jedem Neustart eine falsche Warnung.
- Kommt `properties/energy`, ohne dass der Adapter `hemsState` je eingeschaltet hat (z. B. im `dryRun`), warnen:
  „HEMS ist möglicherweise von anderer Seite aktiv, Speicher in der Zendure-App aus dem HEMS entfernen“.

**Grenze:** Ist `hemsState` durch den Adapter an, lässt sich ein zusätzliches fremdes HEMS so nicht erkennen.

**Abnahme:** Warnung im `dryRun` bei HEMS über die App, keine Warnung im eigenen Betrieb mit `hemsEP`, auch nicht nach einem Neustart
des Adapters.

### A12 – Betrieb vereinfachen (niedrig)

- Nur die Topics der eigenen Geräte abonnieren statt `#` (heute so im Code). Spürbar ist das nur an einem Broker mit viel anderem Verkehr.
- Home-Assistant-App anbieten, weil Mosquitto dort oft schon läuft. Heute gibt es nur Installationsskripte.
- Zustand auch ohne Anmeldung über Port 8090 abrufbar machen, nur lesend: Version, MQTT verbunden, Alter des letzten Reports. Im
  Assistenten gibt es diese Angaben schon (`api/status`, Port 8790), aber nur mit Anmeldung. Die Diagnose der Suite kommt so nicht heran.

## Datenabbildung: MQTT → REST-Schnittstelle der Suite

Der Adapter übersetzt beim **Lesen** fast nichts: Er reicht alle Felder aus `properties` mit gleichem Namen und gleicher
Einheit durch. Umbenannt werden nur die zwei Werte aus `properties/energy`. Beim **Schreiben** übersetzt er die Leistung
je Gerätetyp.

Spalte „Diagnose“: Wert kam in der Nutzer-Diagnose vom 25.12.2026 an (ein Speicher, Modell dort nicht genannt).
„–“ = dort nicht zu erkennen.

### Lesen: `GET /<name>/properties/report`

| REST-Feld | Quelle MQTT | Abbildung | Controller | zendash | Diagnose | Wenn es fehlt |
|---|---|---|---|---|---|---|
| `sn` | `sn` im Report, sonst Gerätekonfiguration | 1:1 | ja | nein | – | Controller schreibt nichts |
| `electricLevel` | `properties` | 1:1, % | ja | ja | ja | Gerät gilt als nicht lesbar |
| `acMode` | `properties` | 1:1, 1 = Laden/Standby, 2 = Entladen | ja | ja | ja | Ist-Leistung wird als 0 W gerechnet |
| `outputHomePower` | `properties`, auch `outputPower` aus `energy` | 1:1 bzw. umbenannt, W | ja, bei `acMode` 2 | ja | ja | 0 W |
| `gridInputPower` | `properties`, auch `chargePower` aus `energy` | 1:1 bzw. umbenannt, W | ja, bei `acMode` 1 | ja | ja | 0 W |
| `socLimit` | `properties` | 1:1, 0 normal, 1 voll, 2 leer | ja | ja | ja | Lade-/Entladesperre des Geräts unbekannt |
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
| `packData[].minVol` | `packData` neben `properties` | **verworfen** | nein | ja | **nein** | **kein Zellschutz** (A3) |
| `packData[].maxTemp` | `packData` | **verworfen** | nein | ja | **nein** | kein Kälte-Weckruf nach Packtemperatur (A3) |
| `packData[].sn`, `socLevel` | `packData` | **verworfen** | nein | ja | **nein** | keine Einzelwerte je Pack (A3) |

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

### Antworten des Adapters (heute)

Soll-Tabelle: siehe A6.

| HTTP | Bedeutung heute | Reaktion des Controllers |
|---|---|---|
| 200 | Report vorhanden (Alter egal), Befehl gesendet oder `dryRun` | gilt als aktuell bzw. ausgeführt |
| 400 | Anfrage ohne `properties` oder kein JSON | Schreibfehler, neuer Versuch |
| 429 | ACE 1500: Befehl vorgemerkt | Schreibfehler, neuer Versuch |
| 502 | MQTT getrennt, Befehl nicht gesendet | Schreibfehler, neuer Versuch |
| 503 | noch kein Report seit dem Start | Gerät nicht erreichbar |
| 404 | Gerätename unbekannt | Gerät nicht erreichbar bzw. Schreibfehler |

## Umsetzung in Schritten

| Schritt | Inhalt | Ergebnis |
|---|---|---|
| 0 | MQTT-Mitschnitt am Hyper: Ruhe, Laden, Entladen, volle Abfrage | offene Fragen geklärt |
| 1 | A1, A2, A5 | Werte verlässlich, Steuerung ohne Flash-Verschleiß |
| 2 | A3, A4, A6 | Zellschutz, bestätigte Befehle, ehrliche Fehlercodes, **Regeln freigegeben** |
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

## Fundstellen

| Thema | Datei |
|---|---|
| Sammeln der Werte, `autoModel`-Rücksetzung | Adapter `addon.py`, `on_mqtt_message` |
| Antworten an den Controller | Adapter `addon.py`, `FacadeHandler.do_GET`, `do_POST`, `_publish_cmd` |
| Übersetzung der Befehle | Adapter `addon.py`, `mqtt_publish_write`, `mqtt_send_power` |
| Gelesene Felder | Controller `readDevice`, zendash `extractHub` und `scanPacks` |
| Broker-Einstellungen | Adapter `addon.py`, `broker_setup` |
| Volle Abfrage, Offline-Grenze, `packData` | Zendure-HA 1.4.0 `device.py`, `dataRefresh`, `power_get`, `mqttProperties` |
| Hyper über `deviceAutomation` (alt) | Zendure-HA 1.4.0 `devices/hyper2000.py` |
| Hyper über `hemsEP` („wirkt im RAM“) | Zendure-HA 2.0.0-pre7 `zendure/solarflow.py`, `ZendureHyper`; Commit `1978bc1` |
| Hyper über direkte Grenzen (`hemsEP` „schreibt in den Flash“) | Zendure-HA 2.0.0-pre1 bis pre6, gleiche Klasse |
| Offizielle Feldbeschreibung | Zendure `zenSDK` `docs/en_properties.md`, `developer-device-data-report` `README.md` |
| Gemerkter Sollwert | Controller `zerooutput_multi_kvs_src.js`, `applyOutputs`, `writeDevice` |
| Zellschutz | zendash `zendash_watch_src.js`, `scanPacks` |
