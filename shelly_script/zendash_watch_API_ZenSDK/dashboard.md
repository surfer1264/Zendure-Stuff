<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](dashboard_EN.md) · [:fr: Français](dashboard_FR.md)

# Dashboard einrichten und bedienen

[← zurück zu zenDash-API + Watchdog](readme.md)

Das Dashboard zeigt dir live Netzbezug, Ladestand und Leistung deiner Speicher. Du kannst darüber auch Einstellungen des Controllers ändern und einen Speicher manuell aus dem Netz laden.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/e97eb10d-fdc8-4017-aea4-978091dc903e" />

🎬 **Video:** [Das Dashboard in Aktion](../videos/suite_dashboard.mp4) (1¼ Min.) · [alle Videos](../videos.md)


**Inhalt**

- [Dashboard einrichten und bedienen](#dashboard-einrichten-und-bedienen)
  - [Wie das zusammenhängt](#wie-das-zusammenhängt)
  - [Bedienung](#bedienung)
    - [Aufbau der Seite](#aufbau-der-seite)
    - [Sperren und Entsperren](#sperren-und-entsperren)
    - [Menü „Ansicht“](#menü-ansicht)
    - [Was du einstellen kannst](#was-du-einstellen-kannst)
    - [Was die Anzeige zeigt](#was-die-anzeige-zeigt)
  - [Installation: Welche Variante passt zu dir?](#installation-welche-variante-passt-zu-dir)
    - [Voraussetzungen](#voraussetzungen)
    - [Als Python Prozess starten](#als-python-prozess-starten)
    - [Als Programm unter Windows oder macOS](#als-programm-unter-windows-oder-macos)
    - [Dauerbetrieb auf einer Synology](#dauerbetrieb-auf-einer-synology)
    - [Als App in Home Assistant](#als-app-in-home-assistant)
    - [Startoptionen](#startoptionen)
  - [Adressen des Proxys](#adressen-des-proxys)
  - [Gut zu wissen](#gut-zu-wissen)
  - [Wenn es nicht klappt](#wenn-es-nicht-klappt)

---

## Wie das zusammenhängt

Der Browser darf die Daten nicht direkt beim Shelly abfragen – die Shelly-Firmware lehnt solche Zugriffe aus einer fremden Webseite ab. Deshalb läuft auf einem Rechner im Heimnetz ein kleiner **Proxy**: Er liefert die Dashboard-Seite aus und fragt den Shelly stellvertretend ab.

```text
Browser  ──►  Proxy (PC/NAS/HA/Raspi)  ──►  Dashboard-Shelly (zenDash-API)  ──►  Controller-Shelly (KVS)
```

---

## Bedienung

Die Startseite `http://<Proxy-Adresse>:8000/` zeigt das Dashboard. Beschrieben sind hier zuerst Kopfzeile, Übersicht, Regelung, Sperre und Menü, danach die [Gerätekarten und der Energiefluss](#neues-design-startseite) und der [Zeitplan](#zeitplan). Das klassische Dashboard ist seit 5.5.0 entfernt; die Adresse `/klassisch` führt auf die Startseite.

### Aufbau der Seite

| Bereich | Inhalt |
|---|---|
| **Kopfzeile** | Verbindungsstatus: Ein grüner Punkt heißt, die letzte Abfrage beim Shelly-Script (alle 4 s) hat geklappt; die Erklärung steht im Tooltip. Rot mit „Verbindungsproblem“ heißt, mindestens zwei Abfragen in Folge sind gescheitert. Der Punkt sitzt seit 5.8.2 in derselben Pille wie Uhrzeit und Datum. Dazu das **Schloss** und das Menü **⚙ Ansicht**. Auf schmalen Bildschirmen (Handy) zeigt das Menü nur ⚙, und statt „Verbindungsproblem“ wird nur der Punkt rot – Antippen zeigt die Erklärung |
| **Übersicht – Jetzt** | Messwerte: Netzbezug/Einspeisung und Solarflow-Leistung (Summe aller Speicher) mit Verlaufskurve |
| **Übersicht – Regelung** | Einstellungen für alle Speicher: Sollwert, Entlade-Sperre und Fix-Entladung |
| **Geräte** | je Speicher eine Karte mit Messwerten, Status, „Steuerung“ und „Manuelles Laden“ |
| **Fußzeile** | Versionen, Zeitpunkt der letzten Aktualisierung, Link **Hilfe** (diese Seite), Rohdaten und Cloud-Upload |

Ein Tipp auf die Zeile **„▾ Übersicht“** klappt die Übersicht ein. Eingeklappt steht dort eine Kurzfassung, z. B. `Soll 0 W · Netz 12 W · Speicher 340 W` – praktisch auf kleinen Bildschirmen, wenn nur die Gerätekarten interessieren. Der Zustand wird gemerkt.

### Sperren und Entsperren

Die Seite startet **gesperrt** – sie zeigt dann nur an, Hinweis „Nur Anzeige“ unter der Regelung. Ein Tipp auf das **Schloss** in der Kopfzeile gibt die Bedienung frei, das Symbol wechselt auf ein offenes Schloss. Nach 60 Sekunden ohne Eingabe sperrt sich die Seite von selbst wieder, ebenso nach jedem Neuladen. Gedacht ist das für Dashboards, die dauerhaft auf einem Tablet oder Zweitmonitor offen liegen.

Die **Reserve (`minSoc`)** wird mit −/+ eingestellt und erst mit „Übernehmen“ gespeichert – ein versehentliches Antippen ändert also nichts, ein eigenes Schloss braucht es dort nicht.

### Menü „Ansicht“

| Eintrag | Wirkung |
|---|---|
| **Ansichtsgröße** (A1–A3) | Schrift und Bedienelemente in drei Stufen: Normal, Groß (Standard), Sehr groß. Die frühere Stufe A4 (Maximal) gibt es seit 5.8.2 nicht mehr, eine gemerkte A4 wird zu A3 |
| **Tag-/Nachtsicht** | helle oder dunkle Darstellung. Ohne Umschalten folgt die Seite der Einstellung des Geräts. |
| **Sprache** | DE → EN → FR. Standard ist die Sprache des Browsers. |
| **Vollbild** | Browserleisten ausblenden; erscheint nur, wenn der Browser das kann |
| **Ansicht zurücksetzen** ↺ | Größe, Tag/Nacht, technische Details und Übersicht auf Standard. Die Sprache bleibt. |
| **Zeitplan** | öffnet die Seite [Zeitplan](#zeitplan) (`/zeitplan`). Erscheint nur, wenn der Proxy den Zeitplan kennt (ab 5.5.0). |
| **Einspeisung** | zeigt eine zusätzliche Einspeisung im Haushalt im Energiefluss an, siehe [Einspeisung im Energiefluss](#einspeisung-im-energiefluss). Ab 5.7.0. |

Die technischen Details stehen seit 5.8.1 nicht mehr im Menü, sondern als runder Knopf **Details** (Symbol `</>`) neben dem Umschalter **Geräte | Energiefluss** (siehe [Neues Design](#neues-design-startseite)).

Alle Einträge außer **Einspeisung** werden **pro Browser** gemerkt – ein Wandtablet startet nach einem Neuladen also wieder in seiner Ansicht. Die Sperre wird bewusst nicht gemerkt.

### Tastenkürzel

Ab 5.8.0 auf der Startseite. Sie gelten nicht, solange man in einem Eingabefeld tippt, und nicht zusammen mit Strg, Alt oder Cmd. So bleiben die Kürzel des Browsers frei.

| Taste | Wirkung |
|---|---|
| **Z** | öffnet den [Zeitplan](#zeitplan). Ohne Zeitplan im Proxy erscheint ein kurzer Hinweis. |
| **T** | **Details** (technische Details) ein/aus |
| **O** | **Übersicht** auf-/zuklappen |
| **?** | zeigt die Kürzel kurz unten an |
| **Esc** | schließt das Menü „Ansicht“ |

### Neues Design (Startseite)

Ab 4.0.0 ist das neue Design die Startseite `http://<Proxy-Adresse>:8000/`, seit 5.5.0 das einzige Dashboard. Lesezeichen auf die früheren Adressen `/neu` und `/klassisch` landen auf der Startseite. Zum Gerätebereich gibt es die zusätzliche Ansicht **Energiefluss**. Der Umschalter **Geräte | Energiefluss** steht neben der Überschrift; die Wahl wird pro Browser gemerkt. Auf schmalen Bildschirmen füllt er die ganze Breite und die Überschrift entfällt. Rechts daneben schaltet der runde Knopf **Details** (Symbol `</>`, eingeschaltet farbig umrandet) KVS-Schlüssel (z. B. `zdmc_setpoint`), IP-Adressen und Rohcodes (`acMode`, `socLimit`, `gridReverse`) ein und aus, ebenfalls pro Browser gemerkt (Tastenkürzel **T**). Ohne sie zeigt das Dashboard nur Klartext.

| Bereich der Gerätekarte | Inhalt |
|---|---|
| **Kopf** | Name, Online-Punkt, eine Flamme hinter dem Namen, solange die Heizung an ist (`heatState` = 1, ab Script 4.2.0), Zustand am AC-Anschluss in Worten: „speist ein“, „bezieht vom Netz“, „Offgrid“ (kein Austausch mit dem Hausnetz, Offgrid-Ausgang gibt mindestens 5 W ab) oder „Bereitschaft“. „Bereitschaft“ sagt hier nichts über den Akku: Die PV kann ihn dabei laden. Bei Störungen steht dort „nicht erreichbar“ bzw. „veraltet“ |
| **Leistung** | Leistung am AC-Anschluss, groß |
| **Ladebalken** | SOC; der Bereich unter der Reserve (`minSoc`) und über der Ladegrenze ist schraffiert. Darunter Bereich und nutzbarer Anteil, rechts „100 %: vor n Tagen“ |
| **Werte** | PV, Akku und Offgrid; Akku = PV − Ausgang − Offgrid (+ lädt, − entlädt). Darunter klein Temperatur und schwächste Zelle |
| **Hinweise** | nur Abweichungen: voll oder leer gesperrt, `socSet`/`minSoc` abweichend, Export verboten, Entladen gesperrt, manuelles Laden aktiv. Sonst „Keine Hinweise“ |
| **Zeitplan** | nur bei eingeschaltetem [Zeitplan](#zeitplan): eine Zeile mit dem Zustand und dem nächsten Wechsel, z. B. „Plan · gesperrt bis 17:00“ oder „Plan · fix 800 W bis 15:00“, darunter eine dünne Leiste für heute (türkis = Nulleinspeisung, orange = Entladen fix, roter Strich = jetzt). Antippen öffnet den Zeitplan |
| **Einstellungen** | Reiter **Regelung · Offgrid · Laden** – nur sichtbar, solange die Bedienung freigegeben ist. Nach dem Laden der Seite und nach jedem Entsperren steht jede Karte auf „Regelung“; nicht übernommene Änderungen (Reserve-Entwurf, gewählte Ladestufe) werden dabei verworfen. Der Reiter wird nicht gespeichert. „Offgrid“ erscheint nur bei Geräten mit Offgrid-Ausgang |
| **Technische Details** | eigener Block mit den Rohwerten, nur mit der Taste **Details** |

Auch die **Fußzeile** ist im neuen Design aufgeräumt: Sichtbar sind Version, Update-Hinweis, Abfragefehler und **Hilfe**. **Mehr ▾** klappt die Einrichtung auf (IP / Script-ID, ThingSpeak, ThingsBoard, Log-Bericht), dazu Verlauf und letzte Aktualisierung. Die Links zu `config_api` und `status_api` erscheinen nur bei eingeschalteten technischen Details.

Die Ansicht **Energiefluss** zeigt PV, Gerät, Akku, Haus, Netz und Offgrid. Offgrid erscheint nur, wenn im gewählten Ausschnitt ein Gerät eine Offgrid-Steckdose hat; ist sie am Gerät ausgeschaltet, steht dort „Steckdose aus“. Der Browser merkt sich, welche Geräte eine Steckdose haben, damit der Knoten nicht verschwindet, wenn ein Gerät kurz offline ist. Punkte laufen in Flussrichtung, schneller und dicker bei mehr Leistung. Oben lässt sich zwischen Gesamt und einzelnen Geräten wählen, die Wahl merkt sich der Browser; Netz und Haus gelten immer für alle Geräte (Haus = Netzsaldo + Summe der Ausgänge + [Einspeisung](#einspeisung-im-energiefluss), falls eingerichtet). Auf schmalen Bildschirmen lässt sich das Diagramm seitlich schieben.

#### Einspeisung im Energiefluss

Speist im Haushalt noch etwas anderes ein, etwa ein Balkonkraftwerk oder ein weiterer Wechselrichter, und misst das ein Shelly, kann der Energiefluss diese Leistung als eigenen Knoten über dem Haus zeigen. Ohne diese Angabe zeigt der Energiefluss den Hausverbrauch um genau diese Leistung zu niedrig an. Die Regelung betrifft das nicht – sie arbeitet nur mit dem Netzsaldo.

Einrichten im Menü **Ansicht → Einspeisung**:

- Schalter einschalten, einen **Namen** vergeben (z. B. „Balkon-PV“, höchstens 24 Zeichen) und die **IP-Adressen** von bis zu zwei Shellys eintragen, dann **Speichern**. Der Schalter allein speichert sofort.
- Beim Speichern fragt der Proxy jede Adresse einmal testweise ab. Antwortet ein Shelly nicht oder liefert er keinen Leistungswert, wird nichts gespeichert und die Meldung nennt die Adresse, z. B. „Nicht gespeichert: Shelly unter 192.168.x.x nicht erreichbar“. Klappt der Test, steht die aktuelle Leistung in der Bestätigung („Gespeichert · aktuell 312 W + 0 W“). Ausschalten speichert ohne Test.
- Gespeichert wird beim Proxy (`zendure_einspeisung_config.json`, in der Home-Assistant-App im Datenordner). Die Einstellung gilt damit für alle Browser.
- Der Proxy fragt die Shellys selbst ab, nur solange jemand den Energiefluss ansieht. Er erkennt den Typ: Plug/1PM/2PM (`Switch`, Kanal 0), PM Mini (`PM1`), EM (`EM1`, Kanal 0), Pro 3EM (`EM`, Summe) und Gen1-Geräte (`/status`; beim 3EM die Summe der drei Phasen). Ein Passwortschutz am Shelly wird nicht unterstützt.
- Je Shelly zählt der **Betrag** der Leistung – das Vorzeichen ist je nach Generation verschieden. Unter **5 W** gilt 0, damit der Ruheverbrauch eines Wechselrichters nachts nicht als Einspeisung zählt. Beide Werte werden addiert.

Anzeige: Der Knoten erscheint nur im **Energiefluss**, nur bei **Gesamt** und nur, wenn die Funktion eingeschaltet und eine Adresse eingetragen ist. Er zeigt Name und Summe; Punkte laufen ins Haus. Ist ein Shelly nicht erreichbar, steht „1 von 2 offline“ und es zählt nur der erreichbare. Sind alle nicht erreichbar, wird der Knoten grau mit „offline“, und die Einspeisung fehlt in der Hausrechnung.

Neben der Uhr oben rechts stehen Sonnenaufgang und Sonnenuntergang des Tages (☀ 07:00–16:39). Der Proxy liest dafür einmal am Tag den Standort aus der Konfiguration des Dashboard-Shellys (`Sys.GetConfig`, nicht über das Script); gerechnet wird im Browser. Hat der Shelly keinen Standort, fehlt die Anzeige – eintragen lässt er sich in der Weboberfläche des Shellys unter Standort/Zeitzone. Auf schmalen Bildschirmen ist die Anzeige ausgeblendet.

Im Energiefluss lässt sich oben rechts ein **Hintergrund nach Tageszeit** zuschalten: Ein runder Knopf schaltet bei jedem Antippen weiter **Aus → Bild → Bewegung**, sein Symbol zeigt den aktuellen Zustand (Standard: Aus, wird pro Browser gemerkt). Bei mehreren Speichern lässt sich die Geräteauswahl daneben waagerecht wischen, wenn sie nicht in eine Zeile passt. Die Sonne zieht von links (Osten) nach rechts (Westen), der Himmel wechselt stufenlos von Morgendämmerung über Tag und Abendrot bis zur Nacht mit Mond und Sternen; die Fenster des kleinen Hauses leuchten abends. Über das Jahr folgen Tageslänge, Sonnenhöhe und die Farben der Landschaft der Jahreszeit; der Mond zeigt seine echte Phase. Kommt deutlich weniger PV als an den besten Tagen der letzten zwei Wochen zur selben Uhrzeit, wird die Sonne etwas blasser und der Wolkenschleier dichter (die Vergleichswerte merkt sich der Browser; bei vollem Akku und in den ersten Tagen bleibt der Himmel klar). Dazu je nach Monat: Schnee auf Hügeln und Dach (Dezember bis Februar), blühende Bäume (April/Mai), ein goldenes Getreidefeld (Spätsommer) und buntes Laub (Herbst); auf der Südhalbkugel um ein halbes Jahr versetzt. Im hellen Modus zeigt der Energiefluss bei dunklem Himmel (ab der Dämmerung) die Farben des dunklen Modus, damit Linien und Kacheln auf dem Nachthimmel gut zu sehen sind. Bei „Bewegung“ ziehen zwei Wolken, die Sterne funkeln und im Hochsommer zieht nachts ab und zu eine Sternschnuppe. Gerechnet wird einmal pro Minute aus Sonnenauf- und -untergang; ohne Standort am Shelly fehlt der Schalter. „Ansicht zurücksetzen“ schaltet den Hintergrund wieder aus; bei „Bewegung reduzieren“ am Gerät steht alles still.

**Vollbild nur für den Energiefluss** (Handy und Tablet, nur im Querformat): Rechts neben dem Hintergrund-Knopf sitzt ein runder Knopf mit vier Ecken. Er holt den Energiefluss über das ganze Display, ohne seitliches Wischen; der Hintergrund läuft mit. Beenden mit demselben Knopf, mit der Zurück-Geste oder durch Drehen ins Hochformat. Solange es an ist, bleibt das Display an, wenn der Browser das erlaubt (nur über https, z. B. in Home Assistant). Am PC und im Hochformat gibt es den Knopf nicht. Auf dem iPhone bleiben in Safari die Browserleisten sichtbar; als App auf dem Home-Bildschirm füllt der Energiefluss das ganze Display.

### Zeitplan

Ab 5.5.0 kann der Proxy das Entladen nach Uhrzeit freigeben und sperren – z. B. nur morgens und abends, wenn im Haushalt viel verbraucht wird. Geplant werden **Entladefenster**: Darin darf entladen werden, außerhalb ist Entladen gesperrt. Ein Plan gilt für **alle Geräte**; der Regler verteilt im Fenster wie gewohnt selbst. Laden (Überschuss, Netzladen) ist davon nicht betroffen.

Ab 5.6.0 hat jedes Fenster eine **Betriebsart**:

- **Nulleinspeisung** – der Regler folgt dem Zähler wie ohne Plan.
- **Entladen fix** – fest eingestellte Leistung in Watt (`zdmc_dischargeFixed`), z. B. tagsüber 800 W, nachts 200 W. Erlaubt sind Werte ab `dischargeStartupPower` bis zur Summe `maxOutput` aller Geräte.

Außerhalb der Fenster ist Entladen immer gesperrt. Soll ohne Ausnahme nach Zähler geregelt werden, einfach den Zeitplan ausschalten. Fenster dürfen sich nicht überschneiden.

Öffnen über das Menü **Ansicht → Zeitplan** oder direkt `http://<Proxy-Adresse>:8000/zeitplan`.

**Voraussetzung:** Im zendash-Script muss der **Watchdog** an sein (`watchdog.enabled: true`). Der Plan schaltet nur Geräte, die der Watchdog überwacht (`watch: true`), denn er nutzt dessen Messwerte für vollen Akku und Zellspannung. Ist der Watchdog aus, zeigt die Seite einen Hinweis und der Plan schaltet nicht.

| Bereich | Inhalt |
|---|---|
| **Zeitplan aktiv** | schaltet den Plan an oder aus, ohne die Fenster zu löschen |
| **Heute** | je Gerät der Zustand, eine Zeitleiste für heute (türkis = Nulleinspeisung, orange = Entladen fix, grau = gesperrt, roter Strich = jetzt) und der Schalter **folgt**. Ein Gerät, das dem Plan nicht folgt, fasst der Proxy nie an – z. B. ein Speicher, der eine Offgrid-Steckdose versorgen muss |
| **Entladefenster** | Liste der Fenster. Antippen öffnet die Bearbeitung: Von/Bis, Betriebsart (bei „Entladen fix“ mit Leistung), Wochentage, Kurzwahl „täglich · Mo–Fr · Sa, So“. Fenster über Mitternacht (z. B. 22:00–02:00) zählen zum Starttag |
| **Plan speichern** | erscheint nach einer Änderung. Der gespeicherte Plan gilt sofort |

**So schaltet der Plan:**

- Geschaltet wird **nur zu den Planzeiten** (Beginn und Ende eines Fensters, auch jeder Wechsel der Betriebsart). Was du dazwischen von Hand umstellst – z. B. „Entladen erlaubt“ in der Gerätekarte – gilt bis zum nächsten Wechsel. Die Gerätekarte zeigt dann sofort „von Hand · bis …“. Stellst du den Schalter wieder auf den Stand des Plans, übernimmt der Plan das Gerät wieder. Für die Fix-Leistung gilt dasselbe; die Plan-Seite zeigt dann „Fix-Leistung von Hand …“.
- **Sperren** klappt immer. **Freigeben** nur, wenn die schwächste Zelle über `minVoltReset` des Watchdogs liegt (Standard 3,1 V). Sonst versucht der Proxy es alle zwei Minuten erneut, solange das Fenster offen ist („wartet auf Zellspannung“). So bleibt die Unterspannungssperre des Watchdogs wirksam.
- **Manuelles Laden** pausiert den Plan für dieses Gerät, solange es läuft. Am Ende stellt das manuelle Laden den vorherigen Zustand wieder her. Steht der Schalter dann wie im Plan, übernimmt der Plan sofort wieder; sonst zeigt die Karte „von Hand · bis …“ bis zum nächsten Wechsel.
- **Voller Akku** (`socLimit` 1) während einer Sperre: Der Proxy gibt das Gerät frei, damit Solarstrom durchkommt. Ist der Akku danach nicht mehr voll und gibt er selbst Strom ab, sperrt der Plan wieder.
- **Gerät offline:** Gesperrt wird trotzdem (der Plan schreibt nur die KVS im Regler-Shelly). Freigegeben wird erst, wenn das Gerät wieder erreichbar ist und die Zellspannung passt. Plan-Seite und Gerätekarte zeigen „Plan · Gerät offline“.
- Ohne Fenster tut der Plan nichts.

**Gut zu wissen:**

- Der Plan läuft **im Proxy** und richtet sich nach dessen Uhrzeit (in Home Assistant nach dessen Zeitzone). Weicht sie mehr als drei Minuten von der Uhr des Handys ab, zeigt die Seite einen Hinweis.
- Ist der Proxy aus, schaltet nichts – der letzte Zustand bleibt stehen. Nach einem Neustart greift der Plan beim nächsten Wechsel.
- Geschrieben werden nur `zdmc_devN_dischargeAllowed` und `zdmc_dischargeFixed`, über dieselbe Schnittstelle wie die Schalter im Dashboard. An den Shelly-Scripts ändert sich nichts.
- **Fix-Leistung und Laden:** Die Fix-Leistung ist ein gemeinsamer Wert und gilt für alle Geräte, die entladen dürfen – auch für Geräte, die dem Plan nicht folgen. „Laden erlaubt“ hat Vorrang: Gibt es Überschuss, lädt ein Gerät per AC und liefert in der Zeit keinen Fix-Anteil; die Fix-Leistung verteilt sich dann auf die übrigen Geräte.
- **Zuverlässig schalten:** Der Plan vergleicht seinen Sollzustand mit den Werten im Shelly und schreibt nur, was abweicht – alles in einem Aufruf, erst sperren, dann Fix-Leistung, zuletzt freigeben. Kommt nur ein Teil an, liest er beim nächsten Durchlauf (eine Minute) neu und schreibt den Rest.
- Der Plan liegt in `zendure_schedule_config.json` neben der Proxy-Konfiguration (Home Assistant: `/data`).
- An den Planzeiten schaltet der Proxy sofort. Dazwischen prüft er alle zwei Minuten auf vollen Akku, Zellspannung, manuelles Laden und Umstellen von Hand. Er liest dafür nur die Werte, die der Watchdog ohnehin holt (bzw. das offene Dashboard) – die Speicher werden nicht zusätzlich abgefragt.

### Was du einstellen kannst

Alle Einstellungen gehen an den Controller und wirken bei dessen nächstem Regeltakt. Nach dem Speichern erscheint kurz eine Bestätigung, z. B. „Gespeichert: Akku 1 · Reserve (minSoc) 20 %“.

**In der Übersicht unter „Regelung“** (für alle Speicher gemeinsam):

| Bedienelement | Wirkung | Bereich |
|---|---|---|
| **Sollwert** | Zielwert für den Netzbezug. Negativ = etwas einspeisen, positiv = etwas beziehen. Darunter steht die Toleranz (Hysterese): so weit darf der Netzbezug abweichen, bevor der Controller nachregelt. | −40 bis +40 W, in 5-W-Schritten |
| **Entlade-Sperre** | Hat ein Speicher bis zur Reserve (`minSoc`) entladen, gibt er erst ab Reserve (`minSoc`) + diesem Wert wieder Energie ab. Verhindert ständiges Ein- und Ausschalten an der Reserve (`minSoc`). Nach einem Neustart des Controllers wirkt die Entlade-Sperre erst, wenn der Speicher wieder bis zur Reserve (`minSoc`) entladen hat – liegt der Ladestand beim Start dazwischen, darf er zunächst entladen. Wert ins Feld eintippen und mit ↵ bzw. „Fertig“ übernehmen; ungültige Werte werden mit Meldung verworfen. Ist bei einem Speicher das Fenster Ladegrenze (`maxSoc`) − Reserve (`minSoc`) kleiner als 14 Punkte, ist das Feld gesperrt und es gilt 3. Wirkt erst ab Controller 5.2.4 – ältere Versionen ignorieren den Wert. | 3 bis (kleinstes Fenster Ladegrenze (`maxSoc`) − Reserve (`minSoc`) aller Speicher) − 11 %, ganze Zahlen |
| **Fix-Entladung** | Feste Entladeleistung statt Regelung. Wert ins Feld eintippen und mit ↵ bzw. „Fertig“ übernehmen. Solange sie aktiv ist, weist die Sollwert-Kachel darauf hin, dass der Sollwert gerade nicht ausgeregelt wird. | `0` = aus, sonst ab `dischargeStartupPower` (z. B. 35 W) |

**Auf jeder Gerätekarte im Reiter „Regelung“:**

| Bedienelement | Wirkung | Bereich |
|---|---|---|
| **Entladen erlaubt** | Darf dieser Speicher ins Haus abgeben? Hat der Watchdog das Entladen wegen Unterspannung gesperrt, steht der Schalter auf aus und muss von Hand wieder eingeschaltet werden ([Entladesperre](readme.md#entladesperre-bei-unterspannung)). | an/aus |
| **Laden vom Netz erlaubt** | Darf dieser Speicher Überschuss aus dem Netz aufnehmen? | an/aus |
| **Reserve (`minSoc`)** | Unter diesen Ladestand wird nicht entladen. Wird zusätzlich im Speicher selbst eingestellt. Die Obergrenze steht unter dem Wert („max … %“). Eine Erhöhung wird nicht gespeichert, wenn die Entlade-Sperre danach nicht mehr passt (Reserve (`minSoc`) höchstens Ladegrenze (`maxSoc`) − 11 − Entlade-Sperre) – es erscheint eine Meldung und der Wert springt zurück. Senken geht immer. Mit −/+ in 1-%-Schritten, gedrückt halten läuft schnell weiter; der neue Wert erscheint orange mit „Verwerfen“ und „Übernehmen“ und wird erst mit „Übernehmen“ gespeichert. Ein Reiterwechsel oder das Sperren verwirft ihn. | 10 % bis 5 Prozentpunkte unter der wirksamen Ladegrenze, also dem kleineren Wert aus Ladegrenze (`maxSoc`) und am Gerät eingestellter Ladegrenze (`socSet`) |

**Auf jeder Gerätekarte im Reiter „Laden“:**

| Bedienelement | Wirkung | Bereich |
|---|---|---|
| **Ladeleistung aus dem Netz** | wählt nur die Leistung, noch ohne Wirkung (wird nicht gespeichert) | feste Stufen aus `maxInputPower`: Aus, bis zu vier glatte Stufen (50/100/200/250/500 W) und Max, z. B. bei 800 W: Aus · 200 · 400 · 600 · Max |
| **Manuelles Laden starten / beenden** | startet bzw. beendet das Laden mit der gewählten Leistung | – |

**Auf jeder Gerätekarte im Reiter „Offgrid“** (nur bei Geräten mit Offgrid-Steckdose):

| Bedienelement | Wirkung | Bereich |
|---|---|---|
| **Offgrid-Modus (`gridOffMode`)** | Schaltet die Offgrid-Steckdose. Ein Klick speichert sofort in `zdmc_devN_gridOffMode`, der Controller überträgt den Modus beim nächsten Abgleich auf das Gerät. Markiert ist der gespeicherte Modus. Darunter steht der Modus, der gerade am Gerät eingestellt ist („Am Gerät: …“). Weicht er ab, steht er dort orange mit „abweichend, KVS …“. | Aus (`2`) · Ein (`0`, dauerhaft an) · Öko (`1`, soll sich bei Leerlauf selbst abschalten; das klappt nach bisheriger Beobachtung nicht immer – die Steckdose kann eingeschaltet bleiben) |

Der Controller schreibt den Modus nur, wenn er sich in der KVS ändert. Beim Start schreibt er ihn nicht, und eine Änderung in der App gleicht er nicht ab. Solange noch kein Modus gespeichert ist, lässt er die Steckdose unverändert. Dann ist der Modus am Gerät markiert und der Hinweis „noch nicht in der KVS“ steht darunter. Wurde der Modus in der App geändert, holt ein Klick auf den bereits markierten Modus ihn nicht zurück. Dafür kurz einen anderen Modus wählen und dann wieder den gewünschten, oder den Modus in der App zurückstellen. Dafür braucht es den Controller ab 5.3.8 und das Dashboard-Script ab 4.1.0.

Beim Start fragt das Dashboard einmal nach und schaltet dann für diesen Speicher „Entladen erlaubt“ und „Laden vom Netz erlaubt“ aus – der Speicher ist damit aus der Regelung genommen, der Hinweis neben dem Knopf zeigt „Aktiv mit … W“. Beim Beenden stellt es den vorherigen Zustand wieder her. Ist der Akku voll, beendet das Script das Laden selbst, auch bei geschlossenem Dashboard ([Auto-Stop](readme.md#manuelles-laden-und-auto-stop)). Bricht der Vorgang mittendrin ab (Shelly nicht erreichbar), erscheint ein Warnhinweis – dann Schalter und Ladeleistung auf der Karte prüfen.

Nach einer Eingabe ist das jeweilige Bedienelement 4 Sekunden gesperrt, damit nichts doppelt ausgelöst wird.

Nicht im Dashboard änderbar sind die **Hysterese** (Toleranz um den Sollwert, wird nur darunter angezeigt – nicht zu verwechseln mit der Entlade-Sperre) und die **Ladegrenze** (`maxSoc`). Beides stellst du im Configurator bzw. im CONFIG-Block ein.

### Was die Anzeige zeigt

- **Netzbezug / Einspeisung:** aktueller Netzsaldo mit Richtung („Bezug“ bzw. „Einspeisung“) und Vergleich zum Sollwert, dazu eine Verlaufskurve der letzten 2 Minuten.
- **Solarflow-Leistung:** Summe aller Speicher (+ = geben ab, − = laden), darunter der durchschnittliche Ladestand („Ø Ladestand … %“), ebenfalls mit Verlaufskurve. Beide Kurven haben unterschiedliche Maßstäbe und beginnen nach einem Neuladen der Seite wieder von vorn.
- **Je Speicher eine Karte** mit:
  - Name und Statuspunkt (grün = erreichbar); mit „Technische Details“ zusätzlich `[devN]` und IP-Adresse
  - Ladestand als Batteriesymbol und Zahl, daneben die Leistung mit Richtung („gibt ab“, „lädt“, „Bereitschaft“)
  - darunter das Arbeitsfenster, z. B. `Bereich 15–100 %` (Reserve (`minSoc`) bis Ladegrenze (`maxSoc`))
  - PV-Eingang, Offgrid-Leistung (nur bei Geräten mit Offgrid-Steckdose), Gerätetemperatur in °C und schwächste Zelle („Zelle min 3,28 V“) – aussagekräftig ist sie nur unter Last. Bei Speichern, die der Watchdog überwacht, steht dahinter die Sperrschwelle, z. B. „Sperre < 2,90 V“, und die Farbe richtet sich nach den Watchdog-Schwellen: gelb unter `minVoltReset`, rot unter `minVoltWarn`. Sonst gilt: gelb unter 3,0 V, rot unter 2,8 V.
  - „100 %: vor N Tagen“ – wann der Speicher zuletzt ganz voll war; Antippen zeigt das Datum ([mehr dazu](readme.md#letzte-vollladung))
  - Status in Klartext, z. B. „speist ein“, „voll, Laden gesperrt“, „leer, Entladen gesperrt“, „Export verboten“. Das erklärt die häufigsten „Warum tut der Speicher nichts?“-Fälle. Mit „Technische Details“ steht der Rohcode davor (`socLimit 1`, `gridReverse 2` …).
  - Hinweise, wenn am Gerät etwas anderes eingestellt ist als in der Konfiguration, z. B. „Ladegrenze 90 % · abweichend, Konfiguration 100 %“ (`socSet` ≠ `maxSoc`) oder „Reserve am Gerät 15 % · abweichend, KVS 20 %“ bzw. „Offgrid am Gerät Ein · abweichend, KVS Aus“. Die beiden letzten erscheinen erst, wenn die Abweichung länger als etwa eine Minute besteht. Meist wurde der Wert von außen geändert (App, Home Assistant).
  - darunter „Entladen: erlaubt · Netzladen: gesperrt“ als Kurzfassung der beiden Schalter
- **Fußzeile:** Versionen von Seite und Script (gelb, wenn sie nicht zusammenpassen), Zeitpunkt der letzten Aktualisierung, Link **Hilfe** auf diese Anleitung. `config_api` und `status_api` öffnen die Rohdaten als JSON in einem neuen Tab. **ThingSpeak** und **ThingsBoard** führen zu den Einrichtungsseiten für den Cloud-Upload ([ThingSpeak](thingspeak.md), [ThingsBoard](thingsboard.md)).

**Erklärungen per Antippen:** Viele Beschriftungen und Werte sind gepunktet unterstrichen – Sollwert, Entlade-Sperre, Fix-Entladung, die beiden Übersichtskacheln, Leistung, Arbeitsfenster, Zusatzzeile, Sperrschwelle; dazu die Status-Marken. Antippen (oder mit der Maus darauf zeigen) blendet eine kurze Erklärung ein.

Die Seite frischt die Messwerte alle 4 Sekunden auf. Einstellungen, die jemand anders geändert hat (z. B. über Home Assistant), erscheinen nach spätestens etwa einer halben Minute. Solange der Tab im Hintergrund liegt oder das Fenster minimiert ist, pausieren die Abfragen.

Technische Details zu Abfragetakt, Schnittstelle und Wertebereichen stehen in der [API-Beschreibung](API.md).

---

## Installation Welche Variante passt zu dir?

Es gibt **einen** Proxy (`zendure_proxy.py`), der überall gleich funktioniert. Nur die Art, wie du ihn startest, unterscheidet sich:

| Variante | Geeignet für | Start | Browser öffnet sich von selbst |
|---|---|---|---|
| **Fertiges Programm** | Windows oder Mac mit Apple Silicon, ohne Python | Doppelklick | ja |
| **Python-Script** | PC, Laptop, Raspberry Pi | `python3 zendure_proxy.py` | ja (nur mit Bildschirm) |
| **Synology** | Dauerbetrieb auf dem NAS | Aufgabenplaner | nein |
| **Home Assistant** | wer ohnehin Home Assistant OS betreibt | als eigene App | nein |

Die Einrichtung ist in allen Fällen gleich: Proxy starten, im Browser aufrufen, auf der Einrichtungsseite IP und Script-Nummer des Dashboard-Shelly eintragen. Ein Texteditor ist dafür nicht nötig.

Für die Anzeige nebenbei reicht jeder Rechner. Soll das Dashboard **immer** erreichbar sein, nimm etwas, das dauerhaft läuft: NAS, Home Assistant, Raspberry Pi oder Mini-PC. Ein Laptop, der zugeklappt wird, eignet sich dafür schlecht.

---

### Voraussetzungen

- Das Script [zenDash-API + Watchdog](readme.md) läuft auf deinem Dashboard-Shelly, mit **`api.enabled: true`**.
- Damit du im Dashboard auch **einstellen** kannst (Sollwert, Reserve, manuelles Laden …), muss im Controller `kvsEnabled: true` und `kvsForceReseed: false` gesetzt sein. Ohne KVS zeigt das Dashboard nur an.
- Für das Python-Script und die Synology: **Python 3.7 oder neuer** ([python.org](https://www.python.org/downloads/)). Es muss nichts zusätzlich installiert werden.
- Außer beim fertigen Programm die Dateien aus [diesem Ordner](.):
  - [`zendure_proxy.py`](zendure_proxy.py) – der Proxy
  - [`zendure-dashboard-neu.html`](zendure-dashboard-neu.html) – die Dashboard-Seite
  - [`zeitplan.py`](zeitplan.py) – der [Zeitplan](#zeitplan), optional (fehlt sie, gibt es keinen Zeitplan)
  - [`ts_bridge.py`](ts_bridge.py) – der Cloud-Upload, optional

  Die HTML-Datei darf **im selben Ordner** wie der Proxy liegen oder **eine Ebene höher**. Liegt an beiden Stellen eine, gewinnt die im selben Ordner.

> **Versionen:** Dashboard/Proxy und Script auf dem Shelly haben ab 5.0.0 eigene Versionsnummern. Die Fußzeile zeigt beide, z. B. „v5.0.0 · Script v4.1.0“. Gelb wird sie, wenn das Script älter ist als die Version, die das Dashboard mindestens braucht – dann das Script aktualisieren. Gibt es auf GitHub eine neuere Version, steht dort „⬆ Update … verfügbar“ (Proxy-Option `--no-update-check` schaltet die Abfrage ab).

---

### Als Python Prozess starten

**1. Script-Nummer nachsehen**

Der Proxy muss wissen, unter welcher IP-Adresse der Dashboard-Shelly erreichbar ist und welche Nummer das Script dort hat. In der Weboberfläche des Dashboard-Shelly unter **Scripts** steht die Nummer (z. B. `id: 1`). Über den Configurator hochgeladen, heißt das Script `zd`.

**2. Kurz testen, ob das Script antwortet**

Im Browser direkt aufrufen (IP und Nummer einsetzen):

```link
http://<IP-des-Dashboard-Shelly>/script/<Script-Nummer>/status_api
```

Es sollte eine Zeile mit Daten erscheinen. Kommt ein Fehler, läuft das Script nicht oder die Nummer stimmt nicht.

**3. Proxy starten**

Im Ordner mit den Dateien ein Terminal (Windows: Eingabeaufforderung) öffnen und starten:

```bash
python3 zendure_proxy.py
```

Unter Windows heißt der Befehl oft `python` oder `py` statt `python3`. Das Fenster muss offen bleiben, solange das Dashboard genutzt wird; beenden mit `Strg+C`.

Beim Start zeigt der Proxy eine kurze Übersicht:

```text
Zendure Dashboard Proxy
  Shelly:   noch nicht eingerichtet - Einrichtungsseite oeffnet automatisch
  HTML:     /home/pi/zendure/zendure-dashboard-neu.html
  Konfig:   /home/pi/zendure/zendure_proxy_config.json
  Lokal:    http://localhost:8000/
  Im Netz:  http://192.168.178.21:8000/  (von jedem Rechner im selben Netzwerk)
(Strg+C zum Beenden)
```

- **HTML** zeigt, welche Dashboard-Datei gefunden wurde.
- **Konfig** zeigt, wo die Einstellungen gespeichert werden.
- **Im Netz** ist die Adresse für Handy, Tablet und andere Rechner.

Auf einem Rechner mit Bildschirm öffnet sich der Browser automatisch.

**4. Einrichten**

Beim ersten Aufruf von `http://localhost:8000/` erscheint statt des Dashboards die **Einrichtungsseite**. Dort trägst du ein:

- **Shelly-IP** – die IP des **Dashboard-Shelly** (nicht die des Controller-Shelly!)
- **Script-ID** – die Nummer aus Schritt 1

Ein Klick auf **„Speichern & testen“** prüft sofort, ob unter dieser Adresse wirklich das Script antwortet. Bei einem Tippfehler erscheint eine Fehlermeldung, und nichts wird gespeichert. Klappt der Test, leitet die Seite direkt zum Dashboard weiter.

Die Einstellungen landen in der Datei `zendure_proxy_config.json` neben dem Proxy. Beim nächsten Start sind sie wieder da – die Einrichtung ist also nur einmal nötig. Ändern kannst du sie jederzeit unter:

```link
http://<Proxy-Adresse>:8000/setup
```

Danach ist das Dashboard auch von jedem anderen Gerät im Heimnetz erreichbar – mit der Adresse aus der Zeile **„Im Netz“**, z. B. `http://192.168.178.21:8000/`.

- immer `http://`, nicht `https://`
- die Seite startet **gesperrt** – das Schloss oben rechts gibt die Bedienung frei
- fragt Windows beim ersten Start nach der Firewall: **„Zugriff zulassen“** (privates Netzwerk)

---

### Als Programm unter Windows oder macOS

Für Rechner ohne Python gibt es den Proxy als fertiges Programm. Die Dashboard-Seite ist darin bereits eingebaut – du brauchst nur diese eine Datei:

- [Windows](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-windows.exe)
- [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-macos) – nur Macs mit Apple Silicon (M1 oder neuer)

1. Die Datei in einen **eigenen Ordner** legen, in dem du Schreibrecht hast, z. B. `C:\Users\<name>\zendure\`. Nicht unter `C:\Programme`, dort kann der Proxy seine Einstellungen nicht speichern.
2. Per **Doppelklick** starten. Ein Konsolenfenster öffnet sich (offen lassen), dazu der Browser mit der Einrichtungsseite.
3. Warnt Windows SmartScreen vor einer unbekannten App: **„Weitere Informationen“ → „Trotzdem ausführen“**. Unter macOS gelten dieselben Schritte wie beim Helfer – siehe [macOS-Anleitung](../Multiconfigurator/local_helper/mcos_helper.md) (dort den Dateinamen `zendure_proxy-macos` einsetzen).
4. Fragt die Windows-Firewall nach: **„Zugriff zulassen“** (privates Netzwerk), sonst ist das Dashboard vom Handy aus nicht erreichbar.
5. Einrichten wie in [Schritt 4](#als-python-prozess-starten) beschrieben. Die Datei `zendure_proxy_config.json` entsteht neben dem Programm.

Beenden: Konsolenfenster schließen oder `Strg+C`.

Zu jeder Datei liegt auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) eine `.sha256`-Datei zum Prüfen – wie beim Helfer beschrieben unter [Integrität des Downloads prüfen](../Multiconfigurator/readme.md#integrität-des-downloads-prüfen).

---

### Dauerbetrieb auf einer Synology

1. **Python prüfen.** DSM bringt meist schon eines mit:

    ```bash
    which python3 && python3 --version
    ```

    Ab 3.7 reicht es – der Proxy nutzt nur die Standardbibliothek. Häufig liegt der Interpreter unter `/bin/python3`. Kommt gar nichts, im Paketzentrum **Python 3** installieren; der Pfad ist dann `/var/packages/Python3*/target/bin/python3`.

2. **Dateien ablegen.** `zendure_proxy.py` und `zeitplan.py` in einen eigenen Ordner, z. B. `/volume1/homes/<benutzer>/zendure`, und `zendure-dashboard-neu.html` daneben oder eine Ebene höher. Nicht in den `web`-Ordner – der gehört der Web Station.
3. **Aufgabe anlegen.** Systemsteuerung → Aufgabenplaner → Erstellen → **Ausgelöste Aufgabe** → Benutzerdefiniertes Skript. Ereignis **Hochfahren**, Benutzer **root**, als Befehl der volle Pfad:

    ```bash
    /bin/python3 /volume1/homes/<benutzer>/zendure/zendure_proxy.py -q
    ```

4. **Sofort starten**, ohne Neustart: Aufgabe markieren → **Ausführen**.
5. **Firewall.** Ist sie unter Systemsteuerung → Sicherheit → Firewall aktiv, eine Regel für TCP **8000** anlegen. Port 8000 kollidiert nicht mit DSM selbst (5000/5001).
6. **Einrichten.** Von einem PC oder Handy aus `http://<IP-der-Synology>:8000/` aufrufen und wie in [Schritt 4](#als-python-prozess-starten) IP und Script-Nummer eintragen.

Die Aufgabe bleibt dauerhaft als „läuft“ stehen, weil der Proxy nicht endet. Das ist richtig so.

Weil die Aufgabe als `root` läuft, gehört die entstehende `zendure_proxy_config.json` ebenfalls `root`. Das ist für den Betrieb egal; nur wer die Datei später von Hand löschen oder ändern will, braucht dafür Administratorrechte.

Der Aufgabenplaner startet die Aufgabe beim Hochfahren, aber **nicht neu, wenn der Prozess abstürzt**. Wer das möchte, nimmt statt der Aufgabe einen Container im Container Manager (`python:3-slim`, Ordner als Volume, Port 8000, Neustartrichtlinie „immer“). Die Einstellungen landen dann im eingebundenen Ordner und überstehen auch ein Neuanlegen des Containers.

---

### Als App in Home Assistant

Wer Home Assistant OS betreibt, kann den Proxy dort als eigene App laufen lassen. Er startet dann mit Home Assistant und wird bei einem Absturz automatisch neu gestartet.

👉 **[Anleitung für die Home-Assistant-App](HA_zendure_proxy/INSTALLATION.md)**

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Kurz gesagt: das Repository `https://github.com/surfer1264/ha-zendure-apps` im App Store hinzufügen (Knopf oben), die App „Zendure Dashboard Proxy“ installieren, starten, `http://<IP-von-Home-Assistant>:8000/` aufrufen und einrichten wie in [Schritt 4](#als-python-prozess-starten). Neue Versionen bietet Home Assistant dann selbst als Update an.

> **Achtung:** Die Einstellungen liegen im dauerhaften Speicher der App und überstehen Updates. Neue Versionen deshalb immer per **Aktualisieren** einspielen – wird die App deinstalliert und neu installiert, ist die Einrichtung einmal zu wiederholen.

---

### Startoptionen

Gilt für das Python-Script (und das Programm, wenn du es aus einer Konsole startest):

| Option | Wirkung |
|---|---|
| *(keine)* | normal, mit einer Protokollzeile je Aufruf |
| `-q` | leise: Startübersicht ja, Protokoll nein – praktisch im Dauerbetrieb |
| `-s` | still: gar keine Ausgabe (Fehler erscheinen trotzdem) |
| `--browser` | Browser beim Start immer öffnen |
| `--no-browser` | Browser beim Start nie öffnen |
| `--bericht=PFAD` | Ort von `bericht.html` (Datei oder Ordner) für `/bericht_zendure`, siehe unten |
| `-h` | Hilfe anzeigen |

Ohne `--browser`/`--no-browser` entscheidet der Proxy selbst: Unter Windows, macOS und auf einem Linux-Desktop öffnet er den Browser, auf einer Synology, in Home Assistant oder in einer SSH-Sitzung nicht.

Port (`PORT`, Standard 8000) und Netzwerk-Schnittstelle (`BIND_ADDRESS`) stehen bei Bedarf oben im Python-Script.

### Bericht der Log-Auswertung

Der Proxy zeigt auch den Bericht der [Log-Auswertung](../stat/auswertung/readme.md) (`bericht.html` aus `analyse.py`) an:

```
http://<Proxy-Adresse>:8000/bericht_zendure
```

Die Auswertung selbst läuft nicht im Proxy. Er sucht die fertige `bericht.html`:

1. an dem Ort, den `--bericht=PFAD` oder die Umgebungsvariable `ZENDURE_BERICHT` nennt (Datei oder Ordner) – dann nur dort,
2. sonst neben der `zendure-dashboard-neu.html`, neben seiner Konfiguration, neben dem Script bzw. Programm und im Repo-Ordner `stat/auswertung`.

In der Home-Assistant-App gehört die Datei nach `/share/zendure/bericht.html`. Ein neu erzeugter Bericht erscheint beim nächsten Aufruf, ohne Neustart. Welche Datei der Proxy gefunden hat, steht in seiner Startübersicht.

Findet der Proxy einen Bericht, zeigt das Dashboard im Fuß der Seite den Link **„Auswertung: Log-Bericht“**. Ohne Bericht fehlt der Link.

### Verbindungsprobleme und Fehlerzähler

Ein einzelner Aussetzer bei der Abfrage des Shellys bleibt unsichtbar. Erst wenn zwei Abfragen hintereinander scheitern, erscheinen oben der Hinweis mit dem Grund (z. B. „HTTP 502 bei status_api (Zeitüberschreitung)“) und „Verbindungsproblem“. Die Gerätekarten werden dann blass, im neuen Design steht „veraltet“, und die Animationen halten an. Mit der nächsten erfolgreichen Abfrage ist alles wieder normal. Läuft eine Abfrage noch, fällt der nächste 4-s-Takt aus, damit sich am Shelly keine Anfragen stapeln.

Der Proxy zählt alle gescheiterten Anfragen an den Shelly, getrennt nach Zeitüberschreitung (keine Antwort in 5 s, bei den Einstellungen `config_api` in 10 s), „nicht erreichbar“ und Fehler vom Shelly. Der Zähler beginnt um Mitternacht und bei jedem Start des Proxys neu. Gab es heute Fehler, steht im Fuß des Dashboards **„Abfragefehler heute: …“** mit dem letzten Zeitpunkt; der Tooltip zeigt die Aufteilung. Rohdaten: `http://<Proxy-Adresse>:8000/proxy_fehler`. Jeder Fehler steht außerdem im Protokoll des Proxys, auch in der Home-Assistant-App.

---

## Adressen des Proxys

Alle Adressen hängen an `http://<Proxy-Adresse>:8000/`. In der Home-Assistant-App gelten dieselben Pfade hinter der Adresse der App.

**Seiten**

| Adresse | Inhalt |
|---|---|
| `/` | Dashboard |
| `/setup` | Einrichtung: IP und Script-Nummer des Dashboard-Shellys |
| `/zeitplan` | [Zeitplan](#zeitplan) für das Entladen, braucht `zeitplan.py` |
| `/thingspeak` | [ThingSpeak-Upload](thingspeak.md) einrichten, braucht `ts_bridge.py` |
| `/thingsboard` | [ThingsBoard-Upload](thingsboard.md) einrichten, braucht `ts_bridge.py` |
| `/bericht_zendure` | [Bericht der Log-Auswertung](#bericht-der-log-auswertung), wenn eine Berichtsdatei vorhanden ist |
| `/proxy_fehler` | Fehlerzähler des Proxys als JSON, siehe [Verbindungsprobleme und Fehlerzähler](#verbindungsprobleme-und-fehlerzähler) |

`/klassisch` und `/neu` führen auf die Startseite, damit alte Lesezeichen weiter funktionieren.

**Technische Adressen (JSON)**

| Adresse | Inhalt |
|---|---|
| `status_api` | Messwerte aller Speicher und des Netzes, vom Shelly durchgereicht. `?bg=wake` und `?bg=read` nutzt der Cloud-Upload |
| `config_api` | Einstellungen von Controller und Watchdog, vom Shelly durchgereicht |
| `kvs_set_api?data={…}` | Einstellungen schreiben, vom Shelly durchgereicht |
| `/schedule` | Zeitplan lesen (GET) und speichern (POST), so arbeitet die Seite `/zeitplan` |
| `/einspeisung` | Einstellung der [Einspeisung](#einspeisung-im-energiefluss) lesen (GET, mit `?mess=1` samt aktueller Leistung) und speichern (POST) |
| `/versions` | Version von Dashboard und Proxy und das zuletzt geholte Versions-Manifest |
| `/standort` | Breiten- und Längengrad des Dashboard-Shellys für die Sonnenzeiten |

Die drei `…_api`-Adressen beschreibt die [API-Referenz](API.md) im Detail.

## Gut zu wissen

- **Kein Passwortschutz:** Jeder im Heimnetz, der die Adresse kennt, kann das Dashboard öffnen und Einstellungen ändern – auch die Shelly-Adresse unter `/setup` – und den Bericht unter `/bericht_zendure` lesen. Den Proxy deshalb **nie** per Portweiterleitung ins Internet stellen.
- **Script-Nummer:** Beim **Update** über den Configurator bleibt die Nummer gleich. Wird das Script **neu angelegt** (erste Installation, „andere löschen“, Shelly-Wechsel oder Upload von Hand), bekommt es eine neue Nummer. Geht das Dashboard danach nicht mehr, unter `http://<Proxy-Adresse>:8000/setup` die neue Nummer eintragen. Ein Neustart des Proxys ist nicht nötig.
- **Layout:** Unter `http://<Proxy-Adresse>:8000/` läuft das Dashboard im neuen Aufbau – übersichtlicher gegliedert, Sperrknopf als deutlich markiertes Schloss, Status in Klartext, einklappbare Übersicht, technische Details (KVS-Schlüssel, IP-Adressen) nur auf Wunsch über die Taste **Details**. Im Menü „Ansicht“ gewählte Einstellungen werden gemerkt – siehe [Bedienung](#bedienung). Die früheren Adressen `/b`, `/neu` und `/klassisch` leiten auf das Dashboard weiter; das klassische Dashboard ist seit 5.5.0 entfernt.
- **Neue Dashboard-Version:** Beim Python-Script und auf der Synology einfach `zendure-dashboard-neu.html` austauschen und die Seite im Browser neu laden – der Proxy liest die Datei bei jedem Aufruf frisch ein. Beim fertigen Programm ist die Seite eingebaut, dort kommt sie mit einem neuen Download. In Home Assistant muss die App neu gebaut werden.

---

## Wenn es nicht klappt

| Symptom | Lösung |
|---|---|
| Seite leer, „Failed to fetch“ | Die HTML-Datei wurde per Doppelklick geöffnet. Immer über `http://localhost:8000/` öffnen. |
| Statt des Dashboards erscheint die Einrichtungsseite | Der Proxy ist noch nicht eingerichtet, oder `zendure_proxy_config.json` fehlt bzw. ist beschädigt. Einfach neu einrichten. |
| „Speichern & testen“ meldet einen Fehler | IP oder Script-Nummer stimmen nicht – mit dem Test aus [Schritt 2](#als-python-prozess-starten) prüfen. Die IP muss die des **Dashboard-Shelly** sein. |
| Roter Hinweis „Fehler beim Laden der Konfiguration“ | Der Shelly ist nicht (mehr) erreichbar oder die Script-Nummer hat sich geändert – unter `/setup` prüfen. |
| Versionshinweis in der Fußzeile ist gelb | Dashboard-Seite und Script haben unterschiedliche Versionen. Passende `zendure-dashboard-neu.html` bzw. das neue Programm holen. |
| 404 unter `http://localhost:8000/` | `zendure-dashboard-neu.html` liegt weder neben dem Proxy noch eine Ebene höher. Beim Start listet der Proxy alle Orte auf, an denen er gesucht hat. |
| Einrichtung lässt sich nicht speichern | Der Proxy darf in seinem Ordner nicht schreiben (z. B. unter `C:\Programme`). Ordner mit Schreibrecht wählen. |
| Einstellungen wirken nicht | Im Controller `kvsEnabled: true` setzen. |
| Kein Eintrag „Zeitplan“ im Menü | `zeitplan.py` fehlt neben dem Proxy, oder der Proxy ist älter als 5.5.0. |
| Zeitplan schaltet zur falschen Uhrzeit | Der Plan folgt der Uhr des Proxy-Rechners. Uhrzeit bzw. Zeitzone dort prüfen; die Seite `/zeitplan` zeigt unten die Proxy-Zeit. |
| Einstellungen nach Neustart des Controllers weg | Im Controller `kvsForceReseed: false` setzen. |
| Vom Handy nicht erreichbar | `http://` statt `https://`, richtige IP aus der Zeile „Im Netz“, Firewall-Freigabe prüfen. |
| Nichts lässt sich bedienen | Die Seite ist gesperrt – Schloss in der Kopfzeile antippen. |
| KVS-Schlüssel, IP-Adressen oder `acMode`/`socLimit` fehlen | Rechts neben **Geräte \| Energiefluss** den Knopf **Details** (`</>`) einschalten (oder Taste **T**). |
| „Konnte Port 8000 nicht oeffnen“ | Der Proxy läuft schon (z. B. in einem zweiten Fenster), oder ein anderes Programm belegt den Port. |
