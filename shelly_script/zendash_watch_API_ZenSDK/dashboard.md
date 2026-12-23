<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](dashboard_EN.md) · [:fr: Français](dashboard_FR.md)

# Dashboard einrichten und bedienen

[← zurück zu zenDash-API + Watchdog](readme.md)

Das Dashboard zeigt live Netzbezug, Ladestand und Leistung der Speicher. Darüber lassen sich Einstellungen des Controllers ändern und ein Speicher manuell aus dem Netz laden.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/e97eb10d-fdc8-4017-aea4-978091dc903e" />

🎬 **Video:** [Das Dashboard in Aktion](../videos/suite_dashboard.mp4) (1¼ Min.) · [alle Videos](../doku/videos.md)

## Wie das zusammenhängt

Die Shelly-Firmware lehnt Abfragen aus einer fremden Webseite ab. Deshalb läuft im Heimnetz ein **Proxy**: Er liefert die Dashboard-Seite aus und fragt den Shelly stellvertretend ab.

```text
Browser  ──►  Proxy (PC/NAS/HA/Raspi)  ──►  Dashboard-Shelly (zenDash-API)  ──►  Controller-Shelly (KVS)
```

!!! danger "❗ Für Zeitplan und ThingSpeak/ThingsBoard muss der Proxy IMMER laufen"
    **Zeitplan** (Lade- und Entladefenster, Auto-Kalibrierung, minSoc-Reserve, Kälte-Weckruf) und der Upload zu **ThingSpeak/ThingsBoard** laufen im Proxy, nicht auf den Shellys.

    **Ist der Proxy aus, schaltet der Zeitplan nicht mehr.** Der zuletzt geschriebene Zustand bleibt einfach stehen – z. B. „Entladen gesperrt“ oder ein Laden aus dem Netz, das dann erst bei 100 % endet. Hochgeladen wird in der Zeit nichts.

    Dafür den Proxy dauerhaft betreiben: als [Home-Assistant-App](#als-app-in-home-assistant), auf einer [Synology](#dauerbetrieb-auf-einer-synology), einem Raspberry Pi oder einem [alten Android-Handy](termux.md). Nur für das Dashboard reicht es, ihn bei Bedarf zu starten – Regeln (Controller) und Meldungen (Watchdog) laufen auch ohne Proxy auf den Shellys.

## Bedienung

Das Dashboard läuft unter `http://<Proxy-Adresse>:8000/`.

### Aufbau der Seite

| Bereich | Inhalt |
| --- | --- |
| **Kopfzeile** | Status-Punkt mit Uhrzeit und Datum, daneben Sonnenauf- und -untergang. **Schloss**, Menü **⚙ Ansicht** |
| **Übersicht – Jetzt** | Netzbezug/Einspeisung und Solarflow-Leistung (Summe aller Speicher), je mit Verlaufskurve |
| **Übersicht – Regelung** | Sollwert, Entlade-Sperre und Fix-Entladung für alle Speicher |
| **Geräte / Energiefluss** | Umschalter zwischen [Gerätekarten](#gerätekarte) und [Energiefluss](#energiefluss), daneben der Knopf **Details** |
| **Fußzeile** | Version, Update-Hinweis, Abfragefehler, **Hilfe**. **Mehr ▾** zeigt Einrichtung (IP/Script-ID, ThingSpeak, ThingsBoard, Log-Bericht), Verlauf und letzte Aktualisierung |

**Status-Punkt:** Grün = letzte Abfrage (alle 4 s) erfolgreich. Rot mit „Verbindungsproblem“ = mindestens zwei Abfragen in Folge gescheitert. Auf schmalen Bildschirmen wird nur der Punkt rot; Antippen zeigt die Erklärung.

**„▾ Übersicht“** klappt die Übersicht ein. Eingeklappt steht dort eine Kurzfassung, z. B. `Soll 0 W · Netz 12 W · Speicher 340 W`.

**Sonnenzeiten:** Der Proxy liest einmal am Tag den Standort aus der Konfiguration des Dashboard-Shellys (`Sys.GetConfig`). Ohne Standort am Shelly fehlt die Anzeige; eintragen lässt er sich in der Weboberfläche des Shellys unter Standort/Zeitzone. Auf schmalen Bildschirmen ausgeblendet.

### Sperren und Entsperren

<img width="800" alt="image" src="https://github.com/user-attachments/assets/86987a45-4b82-4e8b-be50-9265ecce5c3d" />

Die Seite startet **gesperrt** und zeigt nur an („Nur Anzeige“). Das **Schloss** gibt die Bedienung frei. Nach 60 s ohne Eingabe und nach jedem Neuladen sperrt sie sich wieder.

### Menü „Ansicht“

| Eintrag | Wirkung |
| --- | --- |
| **Ansichtsgröße** (A1–A3) | Schrift und Bedienelemente: Normal, Groß (Standard), Sehr groß |
| **Tag-/Nachtsicht** | wechselt zwischen **Automatik**, **Hell** und **Dunkel** (ab 8.3.0). Automatik ist der Standard: Das Dashboard folgt der Einstellung des Geräts, auch bei offener Seite. Wann es wechselt, stellst du am Gerät ein (iPhone, iPad und Mac: Erscheinungsbild „Automatisch“, Android: Zeitplan für das dunkle Design). Die Wahl gilt je Gerät und Browser, auch für Zeitplan, Strompreis und Diagnose |
| **Sprache** | DE → EN → FR. Standard: Sprache des Browsers |
| **Vollbild** | blendet die Browserleisten aus, nur wenn der Browser das kann |
| **Ansicht zurücksetzen** ↺ | Größe, Tag/Nacht, Details, Übersicht und Hintergrund auf Standard. Die Sprache bleibt |
| **Zeitplan** | öffnet den [Zeitplan](#zeitplan), nur wenn der Proxy ihn kennt |
| **Strompreis** | öffnet den [Strompreis](#strompreis), nur wenn der Proxy ihn kennt |
| **Berichtsstatistik** | öffnet die [Berichtsstatistik](#berichtsstatistik), nur wenn der Proxy sie kennt (ab 8.10.0) |
| **Einspeisung** | zusätzliche Einspeisung im Energiefluss, siehe [Einspeisung im Energiefluss](#einspeisung-im-energiefluss) |

Alle Einstellungen außer **Einspeisung** gelten **pro Browser** und bleiben nach dem Neuladen erhalten. Die Sperre wird nicht gemerkt.

### Tastenkürzel

Nicht beim Tippen in Eingabefeldern und nicht mit Strg, Alt oder Cmd.

| Taste | Wirkung |
| --- | --- |
| **Z** | öffnet den [Zeitplan](#zeitplan) |
| **P** | öffnet den [Strompreis](#strompreis), dort führt **P** zurück zum Dashboard |
| **B** | öffnet den Bericht der Log-Auswertung (wenn einer da ist), dort führt **B** zurück zum Dashboard |
| **S** | öffnet die [Berichtsstatistik](#berichtsstatistik) (wenn sie im Proxy vorhanden ist), dort führt **S** zurück zum Dashboard |
| **T** | **Details** ein/aus |
| **O** | **Übersicht** auf-/zuklappen |
| **H** | öffnet diese Anleitung (Hilfe) |
| **?** | zeigt die Kürzel kurz an |
| **Esc** | schließt das Menü „Ansicht“ |

### Gerätekarte

Der Umschalter **Geräte | Energiefluss** wechselt die Ansicht. Der runde Knopf **Details** (`</>`) daneben blendet KVS-Schlüssel (z. B. `zdmc_setpoint`), IP-Adressen und Rohcodes (`acMode`, `socLimit`, `gridReverse`) ein. Beide Einstellungen gelten pro Browser.

| Bereich | Inhalt |
| --- | --- |
| **Kopf** | Name, Online-Punkt, Flamme bei eingeschalteter Heizung (`heatState` = 1), Schneeflocke, solange das Gerät im Kälteschutz ist, weil ein Akku unter 0 °C war (`is_error` = 1 und kühlstes Akkupack unter 10 °C, ab zendash 4.8.0). Zustand am AC-Anschluss: „speist ein“, „bezieht vom Netz“, „Offgrid“ (nur Offgrid-Ausgang ≥ 5 W), „Bereitschaft“ (PV kann dabei laden). Bei Störung „nicht erreichbar“ bzw. „veraltet“ |
| **Leistung** | Leistung am AC-Anschluss |
| **Ladebalken** | Ladestand (SOC). Schraffiert: unter der Reserve (`minSoc`) und über der Ladegrenze. Darunter Arbeitsfenster, z. B. `Bereich 15–100 %`, und nutzbarer Anteil. Rechts „100 %: vor N Tagen“, Antippen zeigt das Datum ([Letzte Vollladung](readme.md#letzte-vollladung)) |
| **Werte** | PV, Akku (+ lädt, − entlädt) und Offgrid. Darunter Temperatur und schwächste Zelle |
| **Hinweise** | nur Abweichungen: voll oder leer gesperrt, `socSet`/`minSoc` abweichend, Export verboten, Entladen gesperrt, manuelles Laden aktiv, in HEMS eingebunden (ab 8.11.0, siehe [HEMS](#hems)). Sonst „Keine Hinweise“. Ab 6.8.0 mit zendash 4.7.0 steht der Grund dabei: „Entladen gesperrt · Spannungssperre / Zeitplan / von Hand / extern (z. B. Home Assistant)“. Liegt die schwächste Zelle unter der Warnschwelle des Watchdogs (`minVoltWarn`), erscheint rot „Zelle unter Warnschwelle“, auch wenn Entladen erlaubt ist |
| **Zeitplan** | nur bei aktivem [Zeitplan](#zeitplan): Zustand und nächster Wechsel, z. B. „Plan · gesperrt bis 17:00“, darunter eine Leiste für heute (türkis = Nulleinspeisung, orange = Entladen fix, blau = Laden, roter Strich = jetzt). Antippen öffnet den Zeitplan |
| **Einstellungen** | Reiter **Regelung · Offgrid · Laden**, nur im entsperrten Zustand. „Offgrid“ nur bei Geräten mit Offgrid-Ausgang. Beim Laden der Seite und beim Entsperren steht jede Karte auf „Regelung“; nicht übernommene Entwürfe werden verworfen |
| **Technische Details** | Rohwerte, nur mit **Details**. Ab zendash_watch 4.9.0 auch je Akkupack „Akku 1“, „Akku 2“ …: wärmster Messwert und schwächste Zelle. `outputHomePower` ist die vom Gerät gemeldete Abgabe ans Haus (ab 8.0.3). Die Leistung in der Karte wird dagegen aus PV, Akku und Offgrid berechnet. Ab 8.2.0 steht dieser Wert als „gerechnet“ darunter: Weichen beide dauerhaft ab, hängt der Wert im Gerät |

### HEMS

Ab 8.11.0 zeigt die Gerätekarte den Hinweis **„In HEMS eingebunden – Zendure regelt mit“**, wenn ein Speicher in der Zendure-App in HEMS eingebunden ist. HEMS regelt dann zusätzlich zum Controller. Für die Regelung durch den Controller HEMS in der Zendure-App für diesen Speicher ausschalten.

- Der Proxy fragt dafür die lokale Konsole des Speichers (neuere Firmware): `POST http://<IP-Speicher>/rpc` mit `{"method":"HEMS.GetLcnStatus"}`. Maßgeblich ist `sysState`: 0 = nicht in HEMS, jeder andere Wert = in HEMS.
- Gefragt wird nur bei offenem Dashboard, je Speicher höchstens alle 5 Minuten. Die Antwort ist etwa 600 Bytes groß. Die Shellys sind nicht beteiligt.
- Antwortet ein Speicher nicht oder kennt seine Firmware die Konsole noch nicht, gibt es keinen Hinweis.
- Unter **Details** steht die Zeile HEMS immer (ab 8.11.1): der Rohwert, z. B. `3 · HEMS_MASTER_LCN_METER_CTRL_SURPLUS · ID …`, „nicht abfragbar (Firmware ohne lokale Konsole)“ oder `–`, solange keine Daten vorliegen.
- Die **Diagnose** für den Support fragt jeden Speicher beim Erstellen frisch ab und schreibt das Ergebnis in den Abschnitt „HEMS“: in HEMS oder nicht, Firmware ohne Konsole, nicht erreichbar (ab 8.11.1). Im Selbstcheck erscheint HEMS nicht.

### Energiefluss

Zeigt PV, Gerät, Akku, Haus, Netz und Offgrid. Punkte laufen in Flussrichtung, schneller und dicker bei mehr Leistung. Netz und Haus gelten immer für alle Geräte (Haus = Netzsaldo + Summe der Ausgänge + [Einspeisung](#einspeisung-im-energiefluss)). Offgrid erscheint nur, wenn ein Gerät der Auswahl eine Offgrid-Steckdose hat; ist sie aus, steht dort „Steckdose aus“.

| Bedienelement | Wirkung |
| --- | --- |
| **Geräteauswahl** (oben links) | Gesamt oder ein einzelnes Gerät. Passt sie nicht in eine Zeile, lässt sie sich waagerecht wischen. Wird gemerkt |
| **Hintergrund** (runder Knopf, oben rechts) | schaltet **Aus → Bild → Bewegung** durch, das Symbol zeigt den Zustand. Standard: Aus. Fehlt ohne Standort am Shelly |
| **Vollbild** (Knopf mit vier Ecken) | nur Handy und Tablet im Querformat: Energiefluss über das ganze Display. Beenden mit demselben Knopf, der Zurück-Geste oder durch Drehen ins Hochformat |

**Hintergrund:** Sonne, Mond und Himmel folgen Uhrzeit, Jahreszeit und Mondphase, gerechnet aus Sonnenauf- und -untergang. Liefert die PV deutlich weniger als an den besten Tagen der letzten zwei Wochen zur selben Uhrzeit, wird der Himmel trüber. Je nach Monat: Schnee (Dezember–Februar), Blüte (April/Mai), Getreidefeld (Spätsommer), Laub (Herbst); auf der Südhalbkugel um ein halbes Jahr versetzt. „Bewegung“ lässt Wolken ziehen und Sterne funkeln, im Hochsommer mit Sternschnuppen. Im hellen Modus wechselt der Energiefluss bei dunklem Himmel in die Farben des dunklen Modus. Bei „Bewegung reduzieren“ am Gerät steht alles still.

**Vollbild:** Das Display bleibt an, wenn der Browser es erlaubt (nur über https, z. B. Home Assistant). Auf dem iPhone bleiben in Safari die Browserleisten sichtbar, als Home-Bildschirm-App nicht.

Auf schmalen Bildschirmen lässt sich der Energiefluss seitlich schieben.

#### Einspeisung im Energiefluss

Für eine weitere Einspeisung im Haushalt (z. B. Balkonkraftwerk), die ein Shelly misst. Ohne diese Angabe zeigt der Energiefluss den Hausverbrauch um diese Leistung zu niedrig. Die Regelung ist nicht betroffen.

Einrichten unter **Ansicht → Einspeisung**:

| Feld | Wirkung |
| --- | --- |
| **Schalter** | ein/aus, speichert sofort |
| **Name** | Beschriftung des Knotens, höchstens 24 Zeichen |
| **IP-Adresse Shelly 1 / 2** | bis zu zwei Shellys, Werte werden addiert |
| **Speichern** | fragt jede Adresse testweise ab. Bei Fehler wird nichts gespeichert, die Meldung nennt die Adresse. Bei Erfolg steht die aktuelle Leistung in der Bestätigung |

- Gespeichert beim Proxy (`zendure_einspeisung_config.json`), gilt für alle Browser.
- Der Proxy fragt die Shellys nur ab, solange jemand den Energiefluss ansieht. Unterstützt: Plug/1PM/2PM (`Switch`, Kanal 0), PM Mini (`PM1`), EM (`EM1`, Kanal 0), Pro 3EM (`EM`, Summe), Gen1 (`/status`, 3EM als Summe). Kein Passwortschutz am Shelly.
- Es zählt der Betrag der Leistung; unter 5 W gilt 0.
- Der Knoten erscheint nur bei **Gesamt**. Ist ein Shelly offline, steht „1 von 2 offline“; sind alle offline, wird der Knoten grau und fehlt in der Hausrechnung.

### Zeitplan

<img width="709" alt="Zeitplan: eine Zeitleiste mit Wochentagen, Geräte mit Schalter „folgt Plan“ und eingeklappte Bereiche" src="../img/zeitplan_de.png" />

Der Proxy gibt das Entladen nach Uhrzeit frei, sperrt es und lädt zu festen Zeiten aus dem Netz. Geplant werden **Entladefenster** und **Ladefenster**. Was außerhalb der Fenster gilt, wählst du unter der Fensterliste (**Außerhalb der Fenster**, ab 6.6.0): **Gesperrt** (Standard, wie bisher) oder **Nulleinspeisung**. Ein Plan gilt für alle Geräte. Fenster dürfen sich nicht überschneiden, aber direkt aneinander anschließen. Folgen Laden und Entladen direkt aufeinander (auch Nulleinspeisung außerhalb der Fenster), bleibt die erste Minute gesperrt: An der Planzeit wird das alte Fenster abgeschlossen, eine Minute später das neue begonnen. So schreibt der Proxy Beenden und Beginnen nie gleichzeitig in die KVS, und das Gerät wechselt die Richtung über Standby.

Betriebsart je Fenster:

- **Nulleinspeisung** – der Regler folgt dem Zähler.
- **Entladen fix** – feste Leistung (`zdmc_dischargeFixed`), von `dischargeStartupPower` bis zur Summe `maxOutput` aller Geräte.
- **Laden** – aus dem Netz, optional mit **Leistung** je Gerät (ab 6.5.0, 50 W bis Max) und **bis %** (1–99). Leistung leer = volle Leistung (`maxInputPower` je Gerät); ein Gerät mit kleinerem `maxInputPower` lädt mit seinem Maximum. „bis %“ leer = bis zum Fensterende oder bis der Akku voll ist. Leistung und „bis %“ stehen nebeneinander, die Erklärung darunter.
- **Gesperrt** (ab 6.6.0) – kein Entladen. Nützlich mit „Außerhalb der Fenster: Nulleinspeisung“, um gezielt Sperrzeiten festzulegen.

**Sonnenzeit** (ab 8.0.0): Oben im Block **Fenster** wählst du **Feste Uhrzeiten** oder **Sonnenzeit**. Mit Sonnenzeit gibt es genau **ein** Fenster, das zu Sonnenaufgang oder Sonnenuntergang beginnt oder endet, wahlweise mit **Versatz** bis ±60 min (z. B. „Sonnenuntergang +30 min – Sonnenaufgang“). Das Fenster wandert übers Jahr mit dem Sonnenstand; außerhalb gilt die Einstellung **Außerhalb der Fenster**. Weil es nur dieses eine Fenster gibt, kann sich nichts überschneiden.

- **Folgetag oder selber Tag:** Am Folgetag endet das Fenster nur, wenn es ab Sonnenuntergang (oder ab 12:00) bis Sonnenaufgang (oder bis 12:00) läuft, z. B. „Sonnenuntergang – Sonnenaufgang“ oder „Sonnenuntergang – 06:00“. Alles andere endet am selben Tag, z. B. „Sonnenuntergang – 22:00“ oder „Sonnenaufgang – 08:00“ (ab 8.0.0).
- **Tage ohne Fenster** (ab 8.0.0): Liegt bei einem Fenster am selben Tag der Start nicht vor dem Ende, etwa weil die Sonne im Hochsommer erst nach 22:00 untergeht, gibt es an diesem Tag kein Fenster. Die Fensterliste zeigt dann „heute kein Fenster“ und für das gespeicherte Fenster, an wie vielen Tagen im Jahr und in welchen Zeiträumen das vorkommt, z. B. „entfällt an 37 Tagen im Jahr: 07.06.–13.07.“.
- **Umschalten** zwischen festen Uhrzeiten und Sonnenzeit löscht nach Rückfrage die bisherigen Fenster.
- **Standort:** Die Sonnenzeiten kommen aus dem Standort des Shellys (wie beim täglichen Abgleich der Reserve). Ohne Standort lässt sich Sonnenzeit nicht wählen und nicht speichern. Ist der Standort zeitweise nicht abrufbar, gilt der zuletzt bekannte. Fehlt er ganz (z. B. nach einem Neustart des Proxys ohne Standort im Shelly), gelten 06:00 für Sonnenaufgang und 18:00 für Sonnenuntergang, jeweils mit Versatz; das steht einmal am Tag im Proxy-Protokoll und auf `/zeitplan`.
- Die Fensterliste zeigt die heutigen Uhrzeiten, z. B. „heute 16:43–08:15“; das Proxy-Protokoll nennt sie einmal am Tag (`[zeitplan] Sonnenfenster heute …`).

Öffnen über **Ansicht → Zeitplan**, Taste **Z** oder `http://<Proxy-Adresse>:8000/zeitplan`. Zurück zum Dashboard mit **←** oder wieder **Z**.

**Voraussetzung:** Watchdog im zendash-Script an (`watchdog.enabled: true`). Geschaltet werden nur überwachte Geräte (`watch: true`).

| Bereich | Inhalt |
| --- | --- |
| **Zeitplan aktiv** | Plan an/aus, die Fenster bleiben erhalten |
| **Zeitleiste** | **eine** für alle Geräte (ab 8.1.0): oben, was der Plan gerade vorgibt, dann die Tage **Mo bis So** (heute unterstrichen) und die Leiste (türkis = Nulleinspeisung, orange = Entladen fix, blau = Laden, grau = gesperrt, roter Strich = jetzt). Antippen eines Tages zeigt dessen Plan. Darunter stehen dieselben Zeiten als Text. Die Leiste zeigt Änderungen schon vor dem Speichern. Beim Blättern bleibt sie stehen, solange der Block „Fenster“ offen ist (ab 8.2.0, in 8.1.0 immer) |
| **Geräte** | je Gerät Zustand und Schalter **folgt Plan**. Geräte, die nicht folgen, schaltet der Proxy nie (z. B. für eine Offgrid-Steckdose) |
| **Klappblöcke** | ab 8.1.0: Fenster, minSoc-Reserve, Auto-Kalibrierung, Kälte-Weckruf und „So arbeitet der Plan“. Zugeklappt zeigen sie einen Kurzstand, höchstens einer ist offen. Die Erklärtexte stehen unten im Block unter **Hilfe** |
| **Wonach richten sich die Fenster?** | im Block „Fenster“, ab 8.0.0: **Feste Uhrzeiten** (mehrere Fenster) oder **Sonnenzeit** (ein Fenster, siehe oben) |
| **Fenster** | Liste der Fenster. Antippen öffnet: Von/Bis, Betriebsart (bei „Entladen fix“ mit Leistung, bei „Laden“ mit Leistung und Ziel „bis %“), Wochentage, Kurzwahl „täglich · Mo–Fr · Sa, So“. Fenster über Mitternacht zählen zum Starttag |
| **Außerhalb der Fenster** | ab 6.6.0: **Gesperrt** (Standard) oder **Nulleinspeisung**. Mit Nulleinspeisung zeigt die Zeitleiste die Lücken türkis |
| **Plan speichern** | erscheint nach einer Änderung, gilt sofort |

**Schaltregeln:**

- Geschaltet wird **nur zu den Planzeiten**. Änderungen von Hand gelten bis zum nächsten Wechsel; die Karte zeigt „von Hand · bis …“. Wird der Schalter auf den Planstand zurückgestellt, übernimmt der Plan wieder.
- **Sperren** gelingt immer. **Freigeben** nur, wenn die schwächste Zelle über `minVoltReset` liegt (Standard 3,1 V); sonst neuer Versuch alle 2 min („wartet auf Zellspannung“).
- **Manuelles Laden** pausiert den Plan für dieses Gerät.
- **Voller Akku** (`socLimit` 1) während einer Sperre: Das Gerät wird freigegeben, damit Solarstrom durchkommt.
- **Gerät offline:** Sperren wirkt trotzdem, Freigeben erst nach Rückkehr. Anzeige „Plan · Gerät offline“.

**Ladefenster:**

- **Start** am Fensterbeginn wie **Manuelles Laden starten**: Entladen und Laden vom Netz aus, Ladeleistung die Leistung des Fensters bzw. `maxInputPower` („Max“). Die Gerätekarte zeigt „manuelles Laden aktiv“ und z. B. „Plan · lädt bis 06:00“ oder „Plan · lädt mit 400 W bis 80 %, längstens bis 06:00“.
- **Leistung ändern im laufenden Fenster:** Nach dem Speichern schreibt der Proxy je Gerät nur das neue `zdmc_devN_inputLimit`; das Laden läuft weiter.
- **Kein Start**, wenn das Gerät das Ziel schon erreicht hat, voll ist (`socLimit` 1) oder schon manuell lädt. Ist es offline, startet das Laden, sobald es im Fenster wieder erreichbar ist.
- **Ende** beim Ziel, bei vollem Akku (`socLimit` 1, unabhängig von `socSet`) oder am Fensterende. Danach gilt wieder der Zustand von vor dem Laden bzw. was außerhalb der Fenster eingestellt ist. Akku voll oder Laden im Dashboard beendet erkennt der Zeitplan sofort. Sieht es ohne solches Signal nach „lädt nicht mehr“ aus, glaubt er das ab 6.6.1 erst nach drei Prüfungen hintereinander (rund 2 Minuten). Eine kurze Netzstörung nimmt ihm das Laden so nicht ab; das Proxy-Protokoll meldet sie (`[zeitplan] … pruefe erneut`, mit zendash ab 4.6.2 `zendash kann die KVS nicht lesen`).
- **Abbrechen:** **Manuelles Laden beenden** in der Gerätekarte. Im selben Fenster startet der Plan nicht neu.
- **Neustart des Proxys** im Fenster: Ein laufendes Laden wird wie geplant beendet, ein neues startet erst im nächsten Ladefenster.

**Gut zu wissen:**

- Der Plan läuft im Proxy nach dessen Uhrzeit. Bei mehr als 3 min Abweichung zur Uhr des Handys erscheint ein Hinweis. Ist der Proxy aus, bleibt der letzte Zustand stehen.
- Geschrieben werden nur `zdmc_devN_dischargeAllowed` und `zdmc_dischargeFixed`, im Ladefenster zusätzlich `zdmc_devN_reverse` und `zdmc_devN_inputLimit`, mit minSoc-Reserve `zdmc_devN_minSoc`. Zwischen den Planzeiten prüft der Proxy alle 2 min, während eines Ladefensters jede Minute, mit den Werten, die ohnehin abgefragt werden.
- Die Fix-Leistung gilt für alle Geräte, die entladen dürfen, auch für solche, die dem Plan nicht folgen. Lädt ein Gerät aus Überschuss, verteilt sich die Fix-Leistung auf die übrigen.
- Speicherort: `zendure_schedule_config.json` neben der Proxy-Konfiguration (Home Assistant: `/data`), dazu `zendure_minsoc_state.json` (zuletzt angewendeter Monat der minSoc-Reserve) und `zendure_calib_state.json` (laufende Auto-Kalibrierung) und `zendure_coldkick_state.json` (Kälte-Weckruf).

**minSoc-Reserve** (ab 6.4.0):

- Eigener Abschnitt auf `/zeitplan`: Schalter und je Monat ein Wert für die Reserve (`minSoc`), z. B. im Winter höher als im Sommer. Ein Wert gilt für alle Geräte. Der aktuelle Monat ist hervorgehoben. Ab 8.1.0 zeigen zwölf Balken darüber den Verlauf übers Jahr, Antippen führt zum Feld des Monats. Die Balken reichen bis 50 %, ab einem Wert über 50 % bis 100 %.
- Gesetzt wird zum Monatswechsel, beim Einschalten, nach dem Speichern geänderter Werte und nach einem Proxy-Start, wenn ein Monatswechsel verpasst wurde.
- **Täglicher Abgleich zum Sonnenuntergang:** Der Proxy vergleicht die Reserve aller Geräte mit dem Monatswert und schreibt nur bei Abweichung. Eine Reserve, die du im Dashboard von Hand änderst, gilt also bis zum nächsten Sonnenuntergang. Die Uhrzeit wird aus dem Standort des Shellys berechnet (wie die Anzeige im Dashboard); ist dort kein Standort eingetragen, gleicht der Proxy um 18:00 ab. Die Seite zeigt die Uhrzeit an.
- Ein Gerät nach dem anderen im Minutenabstand und nie in einer Minute, in der der Zeitplan schreibt. Beginnt am Monatsersten um 00:00 ein Ladefenster, folgt die Reserve eine Minute später.
- Erlaubt sind 10 % bis `maxSoc` − 5 (maßgeblich ist das Gerät mit dem kleinsten `maxSoc`). Nimmt ein Gerät den Wert nicht an, wird es bis zum nächsten Wechsel ausgelassen; die Seite zeigt den Hinweis.
- Jeder Schritt steht im Proxy-Protokoll als `[zeitplan] minSoc-Reserve …`.

**Auto-Kalibrierung** (ab 6.7.0):

- Eigener Abschnitt auf `/zeitplan`: Schalter, **Start ab** (Uhrzeit, ab 7.7.0 wahlweise **zum Sonnenuntergang**), bei mehreren fälligen Geräten **gleichzeitig** oder **nacheinander**, je Gerät ein Schalter und der Abstand **5 bis 29 Tage**.
- **Fällig** ist ein Gerät, wenn es seit dem Abstand nicht mehr wirklich bei 100 % war (`lastFull` aus zendash, auch eine Vollladung per Solar zählt). Ohne erfasste Vollladung zählt der Proxy ab dem Einschalten. Die Seite zeigt je Gerät „zuletzt voll“ und „fällig am“.
- Am Tag der Fälligkeit ab der Startzeit lädt der Proxy das Gerät aus dem Netz mit voller Leistung (`maxInputPower`), bis zendash bei 100 % selbst stoppt. Läuft der Proxy zur Startzeit nicht, startet er später am selben Tag.
- **Zum Sonnenuntergang** (Häkchen unter „Start ab“, ab 7.7.0): Start ab dem Sonnenuntergang am Standort des Shellys, wie beim täglichen Abgleich der Reserve (minSoc). Kennt der Shelly keinen Standort, gilt die eingestellte Uhrzeit als Ersatz; `/zeitplan` zeigt, welche Zeit heute gilt. Vorteil: Nach einem Sonnentag ist der Akku am Abend meist am vollsten und braucht am wenigsten Netzstrom. Nachteil: Solange kalibriert wird, entlädt das Gerät am Abend nicht.
- **Vorrang:** Solange die Kalibrierung läuft, ist das Gerät für Zeitplan, Ladefenster und Entladeplan nicht vorhanden – wie ein ausgenommenes Gerät. Lädt ein Ladefenster gerade, übernimmt die Kalibrierung ohne Unterbrechung und lädt mit voller Leistung bis 100 %. Danach gilt sofort wieder, was der Plan für diese Zeit vorsieht. Die Kalibrierung läuft auch bei ausgeschaltetem Zeitplan.
- **Dashboard:** Auf der Gerätekarte steht deutlich „Kalibrierung läuft – lädt auf 100 % (seit …)“, auf `/zeitplan` „Kalibrierung läuft – Pläne pausiert“.
- **Abbrechen:** im Dashboard „Manuelles Laden“ beenden. Neuer Versuch am nächsten Tag ab der Startzeit. Nach 12 Stunden ohne 100 % bricht der Proxy selbst ab.
- **Nicht gestartet** wird bei Ladegrenze am Gerät (`socSet`) unter 100 %, ohne Watchdog bzw. ohne `watch: true` und bei schon vollem Akku. Läuft gerade ein manuelles Laden, wartet die Kalibrierung, bis es endet.
- Der Zustand liegt in `zendure_calib_state.json`. Nach einem Proxy-Neustart setzt der Proxy eine laufende Kalibrierung fort (bzw. startet sie neu, wenn das Gerät zwischendurch aufgehört hat zu laden).
- Jeder Schritt steht im Proxy-Protokoll, z. B. `[zeitplan] SF800: Kalibrierung faellig (zuletzt voll vor 14 Tagen) - aus dem Plan genommen, Laden mit 800 W` und `… Kalibrierung fertig (Akku voll nach 5 h 12 min) - zurueck im Plan`.
- **SoC-Aufzeichnung** (ab 7.8.0): Der Proxy merkt sich je Gerät einmal am Tag zum Sonnenuntergang + 10 min den SoC und die Tage seit der letzten Vollladung, immer die letzten 30 Tage, für alle Geräte – auch ohne eingeschaltete Kalibrierung. Ohne Standort im Shelly gilt 18:10. Die Werte liegen in `zendure_calib_state.json` und stehen im Diagnosepaket. Sie steuern nichts, sondern dienen einer späteren Auswertung, wann sich eine Kalibrierung mit wenig Netzstrom lohnt.

**Kälte-Weckruf** (ab 7.4.0, braucht zendash 4.8.0):

- **Wofür:** Einige Geräte, beobachtet am SolarFlow 2400 Pro, nehmen im Kälteschutz keinen Solarstrom an und heizen deshalb auch nicht. Ein kurzes Laden aus dem Netz weckt Heizung und Solar. Geräte, die mit der ersten Sonne von selbst heizen, brauchen das nicht.
- Eigener Abschnitt auf `/zeitplan`, **ab Werk aus**: Schalter, Ladeleistung (Vorgabe 50 W), Höchstdauer (Vorgabe 4 h), Kickstart nach Sonnenaufgang (0 bis 60 min, Vorgabe 60, ab 7.5.0) und je Gerät ein Schalter. Läuft auch bei ausgeschaltetem Zeitplan.
- **Start:** wenn das Gerät im Kälteschutz ist (`is_error` = 1 und kühlstes Akkupack unter 10 °C, wie bei der Schneeflocke), frühestens zur eingestellten Zeit nach Sonnenaufgang und nur bis Sonnenuntergang. Ohne Standort im Shelly zählt die Zeit ab 08:00 (mit der Vorgabe also ab 09:00), Schluss ist dann um 18:00.
- **Ende:** wenn Fehler und Heizung 2 min durchgehend aus sind, spätestens nach der Höchstdauer. Liegt der Kälteschutz dann noch an, folgt nach 30 min ein zweiter Weckruf. Mehr als zwei je Gerät und Tag gibt es nicht.
- **Vorrang:** Solange er läuft, schaltet kein Plan das Gerät, und es speist nichts ins Haus ein, auch keinen Solarstrom. Danach gilt sofort wieder der Plan.
- **Netzbezug:** Reicht die Sonne nicht, kommt der Strom bis zur eingestellten Leistung aus dem Netz oder aus einem anderen Speicher.
- **Nicht gestartet** wird bei vollem Akku, laufendem Laden oder laufender Kalibrierung und ohne Watchdog bzw. ohne `watch: true`.
- **Abbrechen:** im Dashboard „Manuelles Laden“ beenden. An diesem Tag startet dann keiner mehr.
- Jeder Schritt steht im Proxy-Protokoll, z. B. `[zeitplan] Kaelte-Weckruf SF2400: gestartet (1/2 heute), Laden mit 50 W, kuehlstes Pack 0 Grad - aus dem Plan genommen`.

### Was du einstellen kannst

<img width="800" alt="image" src="https://github.com/user-attachments/assets/37cd6a69-93e6-4e93-bd67-9ba32e7488b6" />

Alle Einstellungen gehen an den Controller und wirken beim nächsten Regeltakt. Nach dem Speichern erscheint eine Bestätigung. Danach ist das Bedienelement 4 s gesperrt.

**Übersicht → Regelung** (alle Speicher):

| Bedienelement | Wirkung | Bereich |
| --- | --- | --- |
| **Sollwert** | Zielwert für den Netzbezug. Negativ = leicht einspeisen, positiv = leicht beziehen. Darunter die Toleranz (Hysterese) | −40 bis +40 W, 5-W-Schritte |
| **Entlade-Sperre** | Nach Entladen bis zur Reserve (`minSoc`) gibt ein Speicher erst ab Reserve + diesem Wert wieder ab. Nach einem Neustart des Controllers erst ab dem nächsten Erreichen der Reserve wirksam. Eingabe mit ↵ bzw. „Fertig“. Gesperrt (Wert 3), wenn bei einem Speicher Ladegrenze (`maxSoc`) − Reserve (`minSoc`) < 14 Punkte. Ab Controller 5.2.4 | 3 bis (kleinstes `maxSoc` − `minSoc`) − 11 % |
| **Fix-Entladung** | feste Entladeleistung statt Regelung. Eingabe mit ↵ bzw. „Fertig“. Aktiv: Die Sollwert-Kachel zeigt einen Hinweis | `0` = aus, sonst ab `dischargeStartupPower` (Standard 40 W) |

**Gerätekarte → Regelung:**

| Bedienelement | Wirkung | Bereich |
| --- | --- | --- |
| **Entladen erlaubt** | Speicher darf ins Haus abgeben. Nach einer [Entladesperre wegen Unterspannung](readme.md#entladesperre-bei-unterspannung) von Hand wieder einschalten | an/aus |
| **Laden vom Netz erlaubt** | Speicher darf Überschuss aus dem Netz aufnehmen | an/aus |
| **Reserve (`minSoc`)** | Unter diesen Ladestand wird nicht entladen; wird auch am Gerät gesetzt. −/+ in 1-%-Schritten (gedrückt halten = schnell), dann **Übernehmen** oder **Verwerfen**. Reiterwechsel oder Sperren verwirft. Eine Erhöhung wird abgelehnt, wenn die Entlade-Sperre nicht mehr passt (`minSoc` ≤ `maxSoc` − 11 − Entlade-Sperre) | 10 % bis 5 Punkte unter der wirksamen Ladegrenze (kleinerer Wert aus `maxSoc` und `socSet`) |

**Gerätekarte → Laden:**

| Bedienelement | Wirkung | Bereich |
| --- | --- | --- |
| **Ladeleistung aus dem Netz** | wählt die Leistung, noch ohne Wirkung | Stufen aus `maxInputPower`, z. B. bei 800 W: Aus · 200 · 400 · 600 · Max |
| **Manuelles Laden starten / beenden** | startet bzw. beendet das Laden | – |

Beim Start schaltet das Dashboard für diesen Speicher „Entladen erlaubt“ und „Laden vom Netz erlaubt“ aus, der Speicher ist damit aus der Regelung genommen („Aktiv mit … W“). Beim Beenden wird der vorherige Zustand wiederhergestellt. Bei vollem Akku beendet das Script das Laden selbst, auch bei geschlossenem Dashboard ([Auto-Stop](readme.md#manuelles-laden-und-auto-stop)). Bricht der Vorgang ab, erscheint eine Warnung; dann Schalter und Ladeleistung prüfen.

**Gerätekarte → Offgrid** (nur Geräte mit Offgrid-Steckdose):

| Bedienelement | Wirkung | Bereich |
| --- | --- | --- |
| **Offgrid-Modus (`gridOffMode`)** | schaltet die Offgrid-Steckdose, speichert sofort in `zdmc_devN_gridOffMode`. Markiert = gespeicherter Modus. „Am Gerät: …“ zeigt den Ist-Wert, bei Abweichung orange | Aus (`2`) · Ein (`0`) · Öko (`1`, schaltet bei Leerlauf ab – nicht immer zuverlässig) |

Der Controller überträgt den Modus nur bei einer Änderung in der KVS, nicht beim Start und nicht nach einer Änderung in der App. Ohne gespeicherten Modus bleibt die Steckdose unverändert („noch nicht in der KVS“). Um einen in der App geänderten Modus zurückzuholen, kurz einen anderen Modus wählen und dann den gewünschten. Ab Controller 5.3.8 und Dashboard-Script 4.1.0.

**Nicht im Dashboard änderbar:** Hysterese und Ladegrenze (`maxSoc`) – im Configurator bzw. CONFIG-Block.

### Was die Anzeige zeigt

| Anzeige | Bedeutung |
| --- | --- |
| **Netzbezug / Einspeisung** | Netzsaldo mit Richtung und Vergleich zum Sollwert, Kurve der letzten 2 min |
| **Solarflow-Leistung** | Summe aller Speicher (+ gibt ab, − lädt), Ø Ladestand, Kurve. Die Kurven beginnen nach dem Neuladen neu |
| **Schwächste Zelle** | nur unter Last aussagekräftig. Bei überwachten Speichern mit Sperrschwelle („Sperre < 2,90 V“): gelb unter `minVoltReset`, rot unter `minVoltWarn`. Sonst gelb unter 3,0 V, rot unter 2,8 V |
| **Status** | Klartext, z. B. „voll, Laden gesperrt“, „leer, Entladen gesperrt“, „Export verboten“. Mit **Details** zusätzlich der Rohcode (`socLimit 1`, `gridReverse 2`) |
| **Abweichungen** | Gerät weicht von der Konfiguration ab, z. B. „Ladegrenze 90 % · abweichend, Konfiguration 100 %“, „Reserve am Gerät 15 % · abweichend, KVS 20 %“. Reserve und Offgrid erst nach etwa 1 min Abweichung. Ursache meist App oder Home Assistant |
| **Kurzfassung** | „Entladen: erlaubt · Netzladen: gesperrt“ |
| **Fußzeile** | Versionen (gelb bei unpassendem Script), letzte Aktualisierung, **Hilfe**, Links zu ThingSpeak und ThingsBoard ([ThingSpeak](thingspeak.md), [ThingsBoard](thingsboard.md)). `config_api` und `status_api` nur mit **Details** |

**Erklärungen:** Gepunktet unterstrichene Begriffe zeigen beim Antippen oder Überfahren mit der Maus eine kurze Erklärung.

**Aktualisierung:** Messwerte alle 4 s, Einstellungen anderer (z. B. Home Assistant) nach spätestens etwa 30 s. Im Hintergrund-Tab pausieren die Abfragen.

**Verbindungsprobleme:** Ein einzelner Aussetzer bleibt unsichtbar. Nach zwei gescheiterten Abfragen in Folge erscheinen Grund (z. B. „HTTP 502 bei status_api (Zeitüberschreitung)“) und „Verbindungsproblem“; die Karten werden blass („veraltet“), Animationen halten an. Der Proxy zählt Fehler je Tag (Zeitüberschreitung nach 5 s, bei `config_api` 10 s; „nicht erreichbar“; Fehler vom Shelly). Gab es heute Fehler, steht im Fuß **„Abfragefehler heute: …“**. Rohdaten: `/proxy_fehler`.

Abfragetakt, Schnittstelle und Wertebereiche: [API-Beschreibung](API.md).

### Strompreis

Ab 8.2.0 zeigt der Proxy auf `/preise` den Börsenstrompreis (Day-Ahead, Viertelstunden) für heute und morgen. Daraus rechnet er, wann sich Laden, Entladen oder Warten lohnt. Ab Werk ist das nur eine Vorschau, geschaltet wird erst mit dem Schalter „Schalten“ (ab 8.8.0).

**Nur für reine AC-Lader:** Die Rechnung („Nach Preis steuern“) geht davon aus, dass der Akku nur aus dem Netz geladen wird, also zum Börsenpreis. Sie passt nicht für Speicher, die Überschuss einer Dachanlage aufnehmen oder mit eigenen Modulen laden. Deren Strom im Akku kostet praktisch nichts, dafür bräuchte die Rechnung eine Solarprognose. Die ist noch nicht eingebaut.

**Lohnt sich das?** Die [Preis-Simulation 2026](https://surfer1264.github.io/Zendure-Stuff/zendash_watch_API_ZenSDK/preis_simulation/preis_simulation.html) rechnet mit den echten Börsenpreisen vom 1.1. bis 20.12.2026, was die Preissteuerung gebracht hätte. Akku, Aufschlag, Verbrauch und Festpreis sind einstellbar, jeder Tag lässt sich einzeln ansehen. Verbrauch und Akku sind angenommen, das Ergebnis zeigt also die Größenordnung.

- **Ab Werk aus.** Solange es aus ist, fragt der Proxy nichts im Internet ab. Einschalten auf `/preise` unter „Einstellungen“.
- **Quelle:** Energy-Charts (Fraunhofer ISE), ohne Anmeldung. Die Preise stammen von der Bundesnetzagentur | SMARD.de und stehen unter CC BY 4.0, der Hinweis steht unten auf der Seite. Fällt Energy-Charts aus, holt der Proxy die Preise für DE-LU und AT direkt von SMARD (ab 8.3.1), ohne dass etwas einzustellen ist. Unten steht dann „über smard.de“.
- **Gebotszone:** DE-LU, AT, CH, NL, BE, FR, CZ, PL, DK1, DK2, HU, SI, IT-NORTH, NO2 oder SE4. Energy-Charts liefert alle Zonen in Euro.
- **Abruf:** einmal für heute und morgen. Die Preise für morgen gibt es nach der Auktion. Der Proxy fragt ab 13:30 alle 15 min, ab 20:00 stündlich (ab 8.3.0), bis die Preise da sind. Bei Fehlern versucht er es nach 15 min wieder, bei „zu viele Anfragen“ nach der Wartezeit des Servers. Gespeichert in `zendure_prices.json` (gestern, heute, morgen), die Einstellungen in `zendure_preise_config.json`.
- **Endpreis:** (Börsenpreis + Aufschlag) × (1 + MwSt). Der Aufschlag ist alles, was der Tarif auf den Börsenpreis legt (Netzentgelt, Umlagen, Stromsteuer, Marge), netto in ct/kWh. Ohne Aufschlag zeigt die Seite nur den Börsenpreis. Mit Aufschlag ist der Endpreis vorausgewählt, die letzte Auswahl „Börse | Endpreis“ merkt sich der Browser (ab 8.7.4).
- **Anzeige:** Preis jetzt, Balken je Viertelstunde für heute und morgen (günstig, mittel, teuer, negativ), Min, Max, Mittel und Anzahl negativer Viertelstunden. Ein Tipp auf einen Balken zeigt Uhrzeit und Preise. Waagerechte Linien stehen alle 10 ct (ab 8.3.0), bei kleiner Spanne alle 5 oder 2 ct, über 100 ct Spanne alle 50 ct.
- **Hilfe je Einstellung:** Neben jeder Einstellung steht ein „?“. Maus darüber, antippen oder mit der Tastatur ansteuern zeigt, was sie bewirkt.
- **Entscheidungen:** Schalter „Nach Preis steuern“ mit Laden aus dem Netz (Laden bis, Ladeleistung, Laden bei höchstens) sowie Akku für teure Stunden aufheben (Entladen ab, mittlere Entladeleistung). Negative Viertelstunden sind für das Laden aus dem Netz einfach sehr billige Viertelstunden, entladen wird dann nicht. Der Proxy speichert die Werte. Der Proxy rechnet daraus die Vorschau (ab 8.5.0, vorher die Seite; `POST /prices/plan` rechnet mit noch nicht gespeicherten Werten): ein Farbstreifen unter jedem Tag (laden, entladen, warten), die Zeiten und ob sich Laden lohnt. Der Abendpreis ist gegeben, daraus folgt der höchste sinnvolle Ladepreis: Entladepreis × Wirkungsgrad − Verschleiß. Kostet der günstigste Zeitraum weniger, lohnt Laden (ab 8.5.0 so erklärt). Die Vorschau nimmt an, dass der Akku um Mitternacht halb voll ist.
- **Werte aus den Geräten** (ab 8.3.0): Ladeleistung (`maxInputPower`), Reserve (`minSoc`) und Ladegrenze (`maxSoc`) kommen aus `config_api`. „Ladeleistung“ leer = Summe der Geräte, ein Wert begrenzt sie. Die Kapazität liefern die Geräte nicht, sie wird unter „Einstellungen → Akku“ eingetragen, und zwar die ganze Kapazität aller Akkus von 0 bis 100 % (die Reserve zieht die Rechnung je Gerät selbst ab), dort ab 8.7.3 auch Wirkungsgrad und Verschleiß (gelten für Laden und Entladen). Der Proxy liest mit, was ohnehin abgerufen wird, und fragt nur bei offener Seite selbst, höchstens alle 5 min.
- **Wann wird geladen?** (Hilfe zum Ausklappen, ab 8.3.0) Die Seite sucht den billigsten zusammenhängenden Zeitraum und prüft, ob sich Laden mit Wirkungsgrad und Verschleiß lohnt. Lohnt die volle Menge nicht, lädt sie die Teilmenge mit dem größten Gewinn (ab 8.7.1). Empfohlener Wirkungsgrad: 81 % (90 % Laden × 90 % Entladen), leeres Feld = 81 % (ab 8.7.0). Das gilt, solange „Laden bei höchstens“ (`lade_max_ct`) leer ist.
- **Feste Preisgrenzen** (ab 8.5.0): „Laden bei höchstens“ (`lade_max_ct`) und „Entladen ab“ (`entlade_min_ct`) wirken jedes für sich. Leer = die Rechnung entscheidet. Mit Wert = feste Grenze für jede einzelne Viertelstunde: Geladen wird in jeder Viertelstunde, die höchstens so viel kostet, bis „Laden bis“ oder die Ladegrenze (maxSoc) erreicht ist. Entladen wird in jeder Viertelstunde, die mindestens so viel kostet, bis die Reserve (minSoc) erreicht ist. Dazwischen wartet der Akku. Die Rechnung „lohnt sich“ steht dann nur zur Information da. Passen die beiden Grenzen nicht zusammen, nennt die Seite den höchsten sinnvollen Ladepreis (Entladegrenze × Wirkungsgrad − Verschleiß), sonst entstehen Mehrkosten. Bis 8.4 waren die Felder nur zusätzliche Einschränkungen der Rechnung.
- **Entscheidung erklären** (Knopf unter den Balken, ab 8.4.0): erklärt für heute und morgen Schritt für Schritt, warum geladen, entladen oder gewartet wird, mit den Einstellungen und Zahlen dahinter. **Kopieren** legt den Text in die Zwischenablage, z. B. für ein GitHub-Issue. Adressen und Gerätenamen stehen nicht darin.
- **Probelauf** (ab 8.6.0): Ist „Nach Preis steuern“ an, prüft der Proxy alle 30 s, was er in der laufenden Viertelstunde tun würde: laden, entladen oder warten (ab 8.7.3 gibt es im Preismodus nur diese drei; ohne Preisregel heißt entladen: Nulleinspeisung wie gewohnt). Die Seite zeigt das mit Grund unter „Probelauf“. Jeder Wechsel steht mit Grund im Proxy-Log (`[preise] Probelauf …`) und in `zendure_preise_probelauf.json` (14 Tage), die Wechsel der letzten 24 h auch auf der Seite, in „Entscheidung erklären“ und in der Diagnose. Der Link „Entscheidungslog herunterladen“ speichert die vollen 14 Tage als Datei (ab 8.7.5). **Vorrang** (ab 8.7.3): Preis oder Zeitplan, nie beides. Mit „Nach Preis steuern“ und „Schalten“ ruhen alle Zeitplan-Fenster (im Probelauf schaltet der Zeitplan weiter), nur Kalibrierung und Kälte-Weckruf gehen vor. Mit „Schalten“ nennt die Seite den Zeitplan nicht mehr (ab 8.10.1), es gibt dann nur den Preis. Im Probelauf ohne „Schalten“ steht „Der Preis hätte anders entschieden“, wenn ein Fenster etwas anderes tut, weil das Fenster ja schaltet (ab 8.8.0). Ohne Aufschlag oder ohne Preis für jetzt gilt warten, weil keine wirtschaftliche Entscheidung möglich ist. Ohne Gerätedaten (Reserve, Ladegrenze) entscheidet er nicht und holt sie selbst beim Shelly (ab 8.6.1). **Echter Ladestand** (ab 8.7.0): Probelauf und Vorschau für heute rechnen ab der laufenden Viertelstunde mit dem Ladestand der Geräte (`status_api`, nur gelesen). Liegen die Preise für morgen vor, rechnen sie über Mitternacht bis morgen 24:00. Ohne aktuellen Ladestand wartet der Probelauf und die Vorschau rechnet wie bisher den ganzen Tag. **Vor einem Laden** (ab 8.7.2) wird nur entladen, wenn der Preis über Ladepreis ÷ Wirkungsgrad + Verschleiß liegt, sonst müsste die Energie danach teurer nachgeladen werden. Eine Entscheidung gilt für die ganze Viertelstunde, außer Einstellungen, Preise oder Gerätedaten ändern sich, der Akku ist leer oder das Ladeziel erreicht. Ins Log kommt ein Wechsel nur bei anderer Handlung (ab 8.7.3). Das Laden von heute darf über Mitternacht laufen, wenn die Preise für morgen da sind; beginnt das Laden morgen um 00:00, rückt es in billigere Viertelstunden vor Mitternacht vor. Ist der Akku an der Reserve, bleibt es bei Nulleinspeisung, gesperrt wird dafür nicht (ab 8.10.1). Wird bis morgen 24:00 nicht geladen, zählt bis zum Sonnenaufgang morgen die Ladung von jetzt, nachts lädt keine Sonne nach; erst danach gilt der Akku als halb voll (ab 8.10.1, Sonnenaufgang aus dem Standort des Shellys, sonst 08:00). Solarstrom kennt die Rechnung nicht. Der Probelauf schaltet nichts. Kommt der Ladestand mitten in einer Viertelstunde nicht an, gilt die letzte Entscheidung bis zur nächsten (ab 8.8.0).
- **Schalten** (ab 8.8.0, vorher ohne Funktion): **Testmodus, experimentell.** Bisher nur mit simulierten Geräten geprüft, bitte die Speicher anfangs beobachten. Schalter unter „Nach Preis steuern“, ab Werk aus. Ist er an, setzt der Proxy die Entscheidungen um. Ein bis 8.7.5 gesetztes „an“ wird beim Update ausgeschaltet, bitte neu einschalten.
  - **Voraussetzung:** Watchdog im zendash-Script an (`watchdog.enabled: true`). Geschaltet werden alle Geräte mit `watch: true`. Die Liste „folgt Plan“ des Zeitplans gilt hier nicht.
  - **Laden** (`charge`): aus dem Netz bis „Laden bis“. Die Ladeleistung wird im Verhältnis der Höchstleistungen aufgeteilt, z. B. 3000 W auf 800 W und 2400 W: 750 W und 2250 W. Leer = jedes Gerät mit seinem Maximum.
  - **Entladen** (`zero`): Nulleinspeisung. **Warten** (`locked`): Entladen gesperrt, der Strom kommt aus dem Netz. Auch ein voller Akku wartet.
  - Die Geräte werden nacheinander geschaltet. Zwischen Laden und Entladen liegt eine Minute Standby.
  - **Zeitplan:** Alle Fenster ruhen, auch außerhalb der Fenster gilt der Preis. Kalibrierung und Kälte-Weckruf gehen auf ihrem Gerät vor, die anderen folgen weiter dem Preis. Die minSoc-Reserve läuft weiter.
  - **Eingriff von Hand pausiert den Preisplan für alle Geräte.** Dazu zählen Entladen sperren oder freigeben, manuelles Laden starten oder beenden und die Fix-Leistung, im Dashboard oder in Home Assistant. Das geänderte Gerät bleibt, wie es ist. Bei den anderen endet das Laden, Entladen wird freigegeben. Wurde Laden beendet, wird auch dieses Gerät freigegeben. Aus dem Dashboard erkennt der Proxy das nach höchstens einer Minute, von anderswo nach drei bis vier Minuten. Voller Akku, Spannungssperre, eine geänderte Reserve oder ein Gerät offline zählen nicht.
  - **Fortsetzen:** Die Pause endet von selbst, sobald der Preisplan zu einer anderen Handlung wechselt, früher mit dem Knopf „Preisplan fortsetzen“ auf `/preise`. Warten nur wegen fehlender Daten beendet sie nicht. Beim Fortsetzen übernimmt der Preis wieder alle Geräte, auch laufendes manuelles Laden. Bis dahin steht der Hinweis auf `/preise`, `/zeitplan` und in jeder Gerätekarte. Die Pause übersteht einen Neustart des Proxys.
  - **Anzeige in der Gerätekarte:** „Strompreis · lädt“, „· Nulleinspeisung“ oder „· wartet, Entladen gesperrt“, mit „bis ca.“ zum voraussichtlich nächsten Wechsel. Der Preisplan rechnet jede Viertelstunde neu, die Uhrzeit kann sich verschieben.
  - **Ausschalten:** Laden endet, Entladen wird freigegeben (bei Spannungssperre erst nach Erholung), danach gilt wieder der Zeitplan.
  - **Proxy-Neustart:** Die aktuelle Entscheidung gilt sofort wieder. Fällt der Proxy länger aus, bleibt der letzte Zustand stehen: Laden endet bei vollem Akku, Entladen an der Reserve, eine Sperre bleibt bis zum nächsten Start.
  - Zustand in `zendure_preis_schalten.json` neben der Proxy-Konfiguration.
- Im Menü „Ansicht“ steht der Eintrag **Strompreis**, wenn der Proxy `preise.py` hat.

### Berichtsstatistik

Ab 8.10.0 erstellt der Proxy den [Bericht der Log-Auswertung](../stat/auswertung/readme.md) selbst. Log-Grabber, `analyse.cmd` und ein Rechner, der nachts läuft, sind dafür nicht mehr nötig. Das gilt für alle Arten, den Proxy zu betreiben: Python, Programm unter Windows oder macOS und App in Home Assistant.

- **Ab Werk aus.** Einschalten im Menü „Ansicht“ unter **Berichtsstatistik** (Seite `/statistik`). Solange der Schalter aus ist, verbindet sich der Proxy nicht mit dem Controller und legt keine Dateien an.
- **Mitschreiben:** Der Proxy liest das Log des Controller-Shellys mit, eine Datei pro Tag. Die Adresse des Controllers kennt er von zendash (ab 4.7.1). Seriennummern und Schlüssel werden vor dem Schreiben ersetzt.
- **Voraussetzung:** Am Controller-Shelly muss „WebSocket debug“ an sein (Shelly-Webseite → Settings → Debug). Ist es aus, sagt die Seite das und schaltet es auf Knopfdruck ein. Ein Controller-Shelly mit Passwort wird noch nicht unterstützt.
- **Auswertung jede Nacht um 00:20**, dazu der Knopf **Jetzt auswerten**. Der Bericht erscheint wie bisher unter **„Auswertung: Log-Bericht“** in der Fußzeile, Taste **B**.
- **Ablage:** Ordner `statistik` neben der Proxy-Konfiguration (Home Assistant: `/data/statistik`). Logs bleiben 60 Tage. Geschrieben wird alle 10 Minuten, gleich gepackt, gut 300 KB pro Tag (schont SD-Karten).
- Einstellungen der Auswertung (Zeitraum, Geräte, Grenzwerte) gelten wie in der Vorlage `analyse_config.json`. Wer sie ändern will, legt `analyse_config_local.json` in den Ordner `statistik`.

## Installation

Es gibt **einen** Proxy (`zendure_proxy.py`). Nur der Start unterscheidet sich:

| Variante | Geeignet für | Start | Browser öffnet sich |
| --- | --- | --- | --- |
| **Fertiges Programm** | Windows oder Mac mit Apple Silicon, ohne Python | Doppelklick | ja |
| **Python-Script** | PC, Laptop, Raspberry Pi | `python3 zendure_proxy.py` | ja (mit Bildschirm) |
| **Synology** | Dauerbetrieb auf dem NAS | als Paket (ab 8.10.2) oder Aufgabenplaner | nein |
| **Home Assistant** | Home Assistant OS | als App | nein |

Die Einrichtung ist überall gleich: Proxy starten, im Browser aufrufen, IP und Script-Nummer des Dashboard-Shellys eintragen. Für Dauerbetrieb eignet sich ein Gerät, das immer läuft (NAS, Home Assistant, Raspberry Pi, Mini-PC).

### Voraussetzungen

- Script [zenDash-API + Watchdog](readme.md) auf dem Dashboard-Shelly mit **`api.enabled: true`**.
- Zum **Einstellen** im Controller `kvsEnabled: true` und `kvsForceReseed: false`. Ohne KVS zeigt das Dashboard nur an.
- Für Python-Script und Synology: **Python 3.7 oder neuer** ([python.org](https://www.python.org/downloads/)), keine weiteren Pakete.
- Außer beim fertigen Programm die Dateien aus [diesem Ordner](.):
  - [`zendure_proxy.py`](zendure_proxy.py) – Proxy
  - [`zendure-dashboard-neu.html`](zendure-dashboard-neu.html) – Dashboard-Seite, im selben Ordner oder eine Ebene höher
  - [`zeitplan.py`](zeitplan.py) – [Zeitplan](#zeitplan), optional
  - [`preise.py`](preise.py) – [Strompreis](#strompreis), optional
  - [`ts_bridge.py`](ts_bridge.py) – Cloud-Upload, optional

> **Versionen:** Dashboard/Proxy und Script haben eigene Versionsnummern, die Fußzeile zeigt beide (z. B. „v6.0.2 · Script v4.6.0“). Gelb = Script zu alt. Eine neuere Version auf GitHub meldet „⬆ Update … verfügbar“ (abschalten mit `--no-update-check`).

### Als Python-Prozess starten

1. **Script-Nummer nachsehen:** Weboberfläche des Dashboard-Shellys → **Scripts**, z. B. `id: 1`. Vom Configurator hochgeladen heißt das Script `zd`.
2. **Test:** `http://<IP-des-Dashboard-Shelly>/script/<Script-Nummer>/status_api` im Browser aufrufen. Es muss eine Zeile mit Daten erscheinen.
3. **Starten:** Im Ordner mit den Dateien ein Terminal öffnen:

    ```bash
    python3 zendure_proxy.py
    ```

    Unter Windows oft `python` oder `py`. Das Fenster bleibt offen, beenden mit `Strg+C`. Die Startübersicht zeigt gefundene HTML-Datei, Speicherort der Konfiguration und unter **Im Netz** die Adresse für andere Geräte, z. B. `http://<Proxy-IP>:8000/`.

4. **Einrichten:** Beim ersten Aufruf erscheint die Einrichtungsseite. **Shelly-IP** (des **Dashboard-Shellys**, nicht des Controllers) und **Script-ID** eintragen, **„Speichern & testen“**. Bei Fehler wird nichts gespeichert. Die Einstellungen liegen in `zendure_proxy_config.json`; ändern unter `http://<Proxy-Adresse>:8000/setup`.

Hinweise: immer `http://`, nicht `https://`. Windows-Firewall beim ersten Start: **„Zugriff zulassen“** (privates Netzwerk).

### Als Programm unter Windows oder macOS

Fertiges Programm mit eingebauter Dashboard-Seite:

- [Windows](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe)
- [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) – nur Apple Silicon (M1 oder neuer)

1. In einen **eigenen Ordner mit Schreibrecht** legen, z. B. `C:\Users\<name>\zendure\` – nicht unter `C:\Programme`.
2. Per **Doppelklick** starten. Konsolenfenster offen lassen, der Browser öffnet die Einrichtungsseite.
3. Windows SmartScreen: **„Weitere Informationen“ → „Trotzdem ausführen“**. macOS: wie beim Helfer, siehe [macOS-Anleitung](../Multiconfigurator/local_helper/mcos_helper.md) (Dateiname `Dashboard_smdc-macos`).
4. Windows-Firewall: **„Zugriff zulassen“** (privates Netzwerk).
5. Einrichten wie unter [Als Python-Prozess starten](#als-python-prozess-starten), Schritt 4.

Beenden: Konsolenfenster schließen oder `Strg+C`. Prüfsummen (`.sha256`) auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest), Anleitung unter [Integrität des Downloads prüfen](../Multiconfigurator/readme.md#integrität-des-downloads-prüfen).

### Dauerbetrieb auf einer Synology

Ab 8.10.2 gibt es den Proxy als **Paket für DSM 7**: Installation im Paket-Zentrum, Start beim Hochfahren, Start und Stopp per Knopf, mit Zeitplan, Strompreis und Berichtsstatistik.

👉 **[Anleitung für das Synology-Paket](Synology_zendure_proxy/INSTALLATION.md)**

Ohne Paket (z. B. DSM 6) über den Aufgabenplaner:

1. **Python prüfen:** `which python3 && python3 --version` (ab 3.7). Fehlt es, im Paketzentrum **Python 3** installieren (Pfad `/var/packages/Python3*/target/bin/python3`).
2. **Dateien ablegen:** `zendure_proxy.py`, `zeitplan.py` und `zendure-dashboard-neu.html` in einen eigenen Ordner, z. B. `/volume1/homes/<benutzer>/zendure` – nicht in den `web`-Ordner.
3. **Aufgabe anlegen:** Systemsteuerung → Aufgabenplaner → Erstellen → **Ausgelöste Aufgabe** → Benutzerdefiniertes Skript. Ereignis **Hochfahren**, Benutzer **root**:

    ```bash
    /bin/python3 /volume1/homes/<benutzer>/zendure/zendure_proxy.py -q
    ```

4. **Starten:** Aufgabe markieren → **Ausführen**. Sie bleibt dauerhaft als „läuft“ stehen.
5. **Firewall:** bei aktiver Firewall Regel für TCP **8000** anlegen.
6. **Einrichten:** `http://<IP-der-Synology>:8000/` aufrufen, weiter wie [Schritt 4](#als-python-prozess-starten).

Die Konfigurationsdatei gehört `root`. Nach einem Absturz startet der Aufgabenplaner den Proxy nicht neu; dafür alternativ einen Container im Container Manager nutzen (`python:3-slim`, Ordner als Volume, Port 8000, Neustartrichtlinie „immer“).

### Als App in Home Assistant

Unter Home Assistant OS läuft der Proxy als App, startet mit Home Assistant und nach einem Absturz neu.

👉 **[Anleitung für die Home-Assistant-App](HA_zendure_proxy/INSTALLATION.md)**

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Kurz: Repository `https://github.com/surfer1264/ha-zendure-apps` im App Store hinzufügen, „Zendure Dashboard Proxy“ installieren und starten, `http://<IP-von-Home-Assistant>:8000/` aufrufen und einrichten. Updates bietet Home Assistant selbst an.

> **Achtung:** Updates immer per **Aktualisieren** einspielen. Nach Deinstallieren und Neuinstallieren ist die Einrichtung zu wiederholen.

### Dauerbetrieb auf einem Android-Handy

Ein ausgedientes Handy ohne SIM-Karte kann den Proxy mit **Termux** rund um die Uhr betreiben, Zugriff von unterwegs über das VPN der Fritz!Box.

👉 **[Anleitung: Proxy auf einem alten Android-Handy (Termux)](termux.md)** – von [@romualdcz](https://github.com/romualdcz), aus der [GitHub-Diskussion #170](https://github.com/surfer1264/Zendure-Stuff/discussions/170)

### Startoptionen

Für Python-Script und Programm (aus einer Konsole gestartet):

| Option | Wirkung |
| --- | --- |
| *(keine)* | alles wie bei `-q`, dazu eine Zeile je Anfrage (Zugriffsprotokoll) |
| `-q`, `--quiet` | ohne Zugriffsprotokoll: Startübersicht mit Versionen, Fehler beim Zugriff auf den Shelly, Zeitplan (`[zeitplan]`) und ab 6.3.0 jede Bedienung im Dashboard (`[dashboard]`, z. B. `SF800: Manuelles Laden gestartet (800 W)`). So läuft die Home-Assistant-App |
| `-s`, `--silent` | still: nur Startfehler (Port belegt, Dashboard-Datei fehlt, unbekannte Option) und Fehler beim Cloud-Upload |
| `--browser` / `--no-browser` | Browser beim Start immer / nie öffnen. Ohne Angabe: öffnen unter Windows, macOS und Linux-Desktop |
| `--bericht=PFAD` | Ort von `bericht.html` für `/bericht_zendure` |
| `--no-update-check` | keine Abfrage nach neuen Versionen |
| `-h`, `--help` | Hilfe |

Port (`PORT`, Standard 8000) und Schnittstelle (`BIND_ADDRESS`) stehen oben im Python-Script.

**Protokolldatei** (ab 8.9.0): Der Proxy schreibt sein Protokoll zusätzlich in `zendure_proxy.log` neben der Proxy-Konfiguration (Home Assistant: `/data`) und liest es beim Start wieder ein. So übersteht es Neustart und Update. Behalten werden die letzten 1000 bis 1200 Zeilen, höchstens 14 Tage, das sind rund 100 KB. Geschrieben wird gesammelt alle 10 Minuten und beim Beenden. Wird der Rechner hart ausgeschaltet oder das Konsolenfenster geschlossen, fehlen höchstens die letzten 10 Minuten. Einzelne Anfragen und Uploads (nur ohne `-q`) stehen nicht darin. Herunterladen: Seite [Diagnose](#wenn-es-nicht-klappt).

### Bericht der Log-Auswertung

Unter `http://<Proxy-Adresse>:8000/bericht_zendure` zeigt der Proxy den Bericht der [Log-Auswertung](../stat/auswertung/readme.md) (`bericht.html` aus `analyse.py`). Gesucht wird:

1. am Ort aus `--bericht=PFAD` oder Umgebungsvariable `ZENDURE_BERICHT`,
2. sonst neben `zendure-dashboard-neu.html`, der Konfiguration, dem Script bzw. Programm und in `stat/auswertung`.

Home-Assistant-App: `/share/zendure/bericht.html`. Mit Bericht zeigt die Fußzeile den Link **„Auswertung: Log-Bericht“**.
Ist die [Berichtsstatistik](#berichtsstatistik) an und hat schon einen Bericht, zeigt der Proxy diesen zuerst.

## Adressen des Proxys

Alle Adressen hängen an `http://<Proxy-Adresse>:8000/`, in Home Assistant an die Adresse der App.

| Adresse | Inhalt |
| --- | --- |
| `/` | Dashboard (`/klassisch` und `/neu` leiten hierher) |
| `/setup` | Einrichtung: IP und Script-Nummer |
| `/zeitplan` | [Zeitplan](#zeitplan), braucht `zeitplan.py` |
| `/preise` | [Strompreis](#strompreis), braucht `preise.py` (ab 8.2.0) |
| `/diagnose` | [Diagnose](#wenn-es-nicht-klappt): Selbstcheck und Diagnosepaket für den Support (ab 7.0.0) |
| `/diag_api` | Selbstcheck und Diagnosepaket als JSON (`?namen=1`: Gerätenamen behalten) |
| `/thingspeak`, `/thingsboard` | Cloud-Upload einrichten ([ThingSpeak](thingspeak.md), [ThingsBoard](thingsboard.md)), braucht `ts_bridge.py` |
| `/bericht_zendure` | [Bericht der Log-Auswertung](#bericht-der-log-auswertung) |
| `/statistik` | [Berichtsstatistik](#berichtsstatistik), braucht `statistik.py` (ab 8.10.0) |
| `/statistik_status` | Stand der Berichtsstatistik als JSON; POST `/statistik` schaltet ein und aus |
| `/proxy_fehler` | Fehlerzähler als JSON |
| `status_api`, `config_api`, `kvs_set_api?data={…}` | Messwerte, Einstellungen lesen und schreiben, vom Shelly durchgereicht ([API-Referenz](API.md)) |
| `/schedule` | Zeitplan lesen (GET) und speichern (POST) |
| `/prices`, `/prices/config` | Strompreise und Einstellungen lesen (GET), Einstellungen speichern (POST) |
| `/prices/weiter` | Pausierten Preisplan fortsetzen (POST, ab 8.8.0) |
| `/prices/probelauf` | Entscheidungslog der letzten 14 Tage als Datei (GET, ab 8.7.5) |
| `/einspeisung` | [Einspeisung](#einspeisung-im-energiefluss) lesen (GET, `?mess=1` mit aktueller Leistung) und speichern (POST) |
| `/versions` | Versionen und Versions-Manifest |
| `/hems` | [HEMS-Status](#hems) je Speicher als JSON (ab 8.11.0) |
| `/standort` | Standort des Dashboard-Shellys für die Sonnenzeiten |

## Gut zu wissen

- **Kein Passwortschutz:** Jeder im Heimnetz kann das Dashboard öffnen und Einstellungen ändern, auch unter `/setup`. Den Proxy **nie** per Portweiterleitung ins Internet stellen.
- **Script-Nummer:** Beim Update über den Configurator bleibt sie gleich. Wird das Script neu angelegt, ändert sie sich – dann unter `/setup` eintragen, ohne Neustart.
- **Neue Dashboard-Version:** Python-Script und Synology mit Aufgabenplaner: `zendure-dashboard-neu.html` austauschen und die Seite neu laden. Programm: neu herunterladen. Synology-Paket: neue `.spk` über „Manuelle Installation“ installieren. Home Assistant: App aktualisieren.

## Wenn es nicht klappt

**Erster Schritt: Diagnose** (ab 7.0.0) – in der Fußzeile des Dashboards neben „Hilfe“, oder direkt `http://<Proxy>:8000/diagnose`.

- **Selbstcheck:** prüft Versionen (ab 7.1.0 mit zendash 4.7.1 auch die des Controllers und ob sein Script läuft), Erreichbarkeit des Shellys und der KVS, Geräte offline, Watchdog, Zeitplan, gesperrtes Entladen samt Grund, Zellen unter der Warn- und unter der Freigabeschwelle, Geräte und Akkupacks unter 5 °C, Fehler beim Zugriff und (ab 7.7.1) einen fehlenden Standort im Shelly, wenn Reserve, Kalibrierung zum Sonnenuntergang oder Kälte-Weckruf ihn brauchen. Rot = Fehler, gelb = Warnung, blau = Hinweis.
- **Diagnose für den Support:** fasst Versionen, Befunde, Gerätewerte, Zeitplan (ab 7.7.1 mit „Standort vorhanden/fehlt“ und den heutigen Sonnenzeiten, ohne Koordinaten; ab 7.8.0 mit dem SoC zum Sonnenuntergang der letzten 30 Tage), `config_api`, `status_api`, (ab 7.2.0) Speicher, Fehler und Laufzeit von zendash- und Controller-Script und die letzten 300 Zeilen des Proxy-Protokolls in einer Textdatei zusammen. Adressen, Seriennummern, Schlüssel, Mailadressen und Benutzernamen in Pfaden werden ersetzt, Gerätenamen wahlweise auch. Vor dem Weitergeben lesen – die Seite zeigt den ganzen Text. **Ganzes Protokoll (14 Tage)** (ab 8.9.0) lädt zusätzlich alle gespeicherten Protokollzeilen herunter, ebenso ersetzt.
- **Frage stellen:** öffnet eine neue Frage in den [GitHub-Diskussionen](https://github.com/surfer1264/Zendure-Stuff/discussions) mit Vorlage. Die Diagnosedatei dort anhängen.

| Symptom | Lösung |
| --- | --- |
| Seite leer, „Failed to fetch“ | HTML-Datei per Doppelklick geöffnet. Über `http://localhost:8000/` öffnen |
| Einrichtungsseite statt Dashboard | Proxy nicht eingerichtet oder `zendure_proxy_config.json` fehlt bzw. ist beschädigt. Neu einrichten |
| „Speichern & testen“ meldet Fehler | IP oder Script-Nummer falsch – mit dem Test aus [Schritt 2](#als-python-prozess-starten) prüfen. IP des **Dashboard-Shellys** verwenden |
| „Fehler beim Laden der Konfiguration“ | Shelly nicht erreichbar oder Script-Nummer geändert – `/setup` prüfen |
| Versionshinweis in der Fußzeile gelb | Script zu alt – Script aktualisieren |
| 404 unter `http://localhost:8000/` | `zendure-dashboard-neu.html` fehlt neben dem Proxy und eine Ebene höher. Die Startübersicht listet die Suchorte |
| Einrichtung lässt sich nicht speichern | kein Schreibrecht im Ordner (z. B. `C:\Programme`) |
| Einstellungen wirken nicht | im Controller `kvsEnabled: true` setzen |
| Einstellungen nach Neustart des Controllers weg | im Controller `kvsForceReseed: false` setzen |
| Kein Eintrag „Zeitplan“ im Menü | `zeitplan.py` fehlt neben dem Proxy |
| Kein Eintrag „Strompreis“ im Menü | `preise.py` fehlt neben dem Proxy |
| Keine Zeitplan-Zeile in der Gerätekarte | Zeitplan aus, keine Fenster, Gerät folgt dem Plan nicht oder wird vom Watchdog nicht überwacht (`watch: true`) |
| Zeitplan schaltet zur falschen Uhrzeit | Uhrzeit bzw. Zeitzone des Proxy-Rechners prüfen; `/zeitplan` zeigt die Proxy-Zeit |
| Vom Handy nicht erreichbar | `http://` statt `https://`, IP aus „Im Netz“, Firewall-Freigabe |
| Nichts lässt sich bedienen | Seite gesperrt – Schloss antippen |
| KVS-Schlüssel, IP-Adressen, Rohcodes fehlen | Knopf **Details** (`</>`) oder Taste **T** |
| „Konnte Port 8000 nicht oeffnen“ | Proxy läuft schon oder Port belegt |
