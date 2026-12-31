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

    Dafür den Proxy dauerhaft betreiben: als [Home-Assistant-App](../doku/install_ha.md), auf einer [Synology](../doku/install_synology.md), einem Raspberry Pi oder einem [alten Android-Handy](termux.md). Nur für das Dashboard reicht es, ihn bei Bedarf zu starten – Regeln (Controller) und Meldungen (Watchdog) laufen auch ohne Proxy auf den Shellys.

## Bedienung

Das Dashboard läuft unter `http://<Proxy-Adresse>:8000/`.

### Aufbau der Seite

| Bereich | Inhalt |
| --- | --- |
| **Kopfzeile** | Status-Punkt mit Uhrzeit und Datum, daneben Sonnenauf- und -untergang. **Schloss**, Menü **⚙ Ansicht** |
| **Übersicht – Jetzt** | Netzbezug/Einspeisung und Solarflow-Leistung (Summe aller Speicher), je mit Verlaufskurve |
| **Übersicht – Regelung** | Sollwert, Entlade-Sperre und Fix-Entladung für alle Speicher |
| **Geräte / Energiefluss** | Umschalter zwischen [Gerätekarten](#gerätekarte) und [Energiefluss](#energiefluss), daneben der Knopf **Details** |
| **Fußzeile** | Version, Update-Hinweis, Abfragefehler, **Hilfe**, **Diagnose** und **Bericht** (nur wenn ein Bericht da ist, ab 9.0.0). **Mehr ▾** zeigt Einrichtung (IP/Script-ID, ThingSpeak, ThingsBoard), Verlauf und letzte Aktualisierung |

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
| **Speicherkonsole** | öffnet die [Speicherkonsole](#speicherkonsole), nur wenn der Proxy sie kennt (ab 9.4.0) |
| **Shellys einrichten** | öffnet die Seite `/setup`: Dashboard-Shelly, Einspeisung, Shellys im Netz suchen (ab 9.2.0), siehe [Einrichten](#einrichten) |
| **Einspeisung** | Anzeige der zusätzlichen Einspeisung im Energiefluss ein/aus, Link „einrichten“ auf `/setup`, siehe [Einspeisung im Energiefluss](#einspeisung-im-energiefluss) |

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

Der Umschalter **Geräte | Energiefluss** wechselt die Ansicht. Der runde Knopf **Details** (`</>`) daneben blendet KVS-Schlüssel (z. B. `zdmc_setpoint`), IP-Adressen und den Block **Technische Details** auf jeder Gerätekarte ein. Beide Einstellungen gelten pro Browser.

| Bereich | Inhalt |
| --- | --- |
| **Kopf** | Name, Online-Punkt, Flamme bei eingeschalteter Heizung (`heatState` = 1), Schneeflocke, solange das Gerät im Kälteschutz ist, weil ein Akku unter 0 °C war (`is_error` = 1 und kühlstes Akkupack unter 10 °C, ab zendash 4.8.0). Zustand am AC-Anschluss: „speist ein“, „bezieht vom Netz“, „Offgrid“ (nur Offgrid-Ausgang ≥ 5 W), „Bereitschaft“ (PV kann dabei laden). Bei Störung „nicht erreichbar“ bzw. „veraltet“. Rechts daneben das Symbol für [Alle Werte](#alle-werte) (nur mit Proxy, ab 9.1.0) |
| **Leistung** | Leistung am AC-Anschluss |
| **Ladebalken** | Ladestand (SOC). Schraffiert: unter der Reserve (`minSoc`) und über der Ladegrenze. Darunter Arbeitsfenster, z. B. `Bereich 15–100 %`, und nutzbarer Anteil. Rechts „100 %: vor N Tagen“, Antippen zeigt das Datum ([Letzte Vollladung](readme.md#letzte-vollladung)) |
| **Werte** | PV, Akku (+ lädt, − entlädt) und Offgrid. Darunter Temperatur und schwächste Zelle |
| **Hinweise** | nur Abweichungen: voll oder leer gesperrt, `socSet`/`minSoc` abweichend, Export verboten, Entladen gesperrt, manuelles Laden aktiv, in HEMS eingebunden (ab 8.11.0, siehe [HEMS](#hems)). Sonst „Keine Hinweise“. Ab 6.8.0 mit zendash 4.7.0 steht der Grund dabei: „Entladen gesperrt · Spannungssperre / Zeitplan / von Hand / extern (z. B. Home Assistant)“. Liegt die schwächste Zelle unter der Warnschwelle des Watchdogs (`minVoltWarn`), erscheint rot „Zelle unter Warnschwelle“, auch wenn Entladen erlaubt ist |
| **Zeitplan** | nur bei aktivem [Zeitplan](#zeitplan): Zustand und nächster Wechsel, z. B. „Plan · gesperrt bis 17:00“, darunter eine Leiste für heute (türkis = Nulleinspeisung, orange = Entladen fix, blau = Laden, roter Strich = jetzt). Antippen öffnet den Zeitplan |
| **Einstellungen** | Reiter **Regelung · Offgrid · Laden**, nur im entsperrten Zustand. „Offgrid“ nur bei Geräten mit Offgrid-Ausgang. Beim Laden der Seite und beim Entsperren steht jede Karte auf „Regelung“; nicht übernommene Entwürfe werden verworfen |
| **Technische Details** | nur mit **Details**: Sollwert und Wert am Gerät (`minSoc`, `maxSoc` / `socSet`, Offgrid), Anzahl der Akkupacks (ab zendash_watch 4.9.0), kühlstes Pack, kleinste `minVol`, Sperrschwelle, HEMS, KVS-Schlüssel und IP. **Gelb** heißt: Soll und Gerät weichen ab (`minSoc` und Offgrid erst nach 75 s). `outputHomePower` ist die vom Gerät gemeldete Abgabe ans Haus, „gerechnet“ darunter die Abgabe aus PV, Akku und Offgrid. Weichen beide dauerhaft ab, hängt der Wert im Gerät. Ab 9.4.1 stehen `acMode`, `socLimit`, `gridReverse`, `heatState` und die Werte je Akkupack nur noch in [Alle Werte](#alle-werte). Gleiche Zeilen stehen in allen Karten nebeneinander; eine zu lange Bezeichnung wird mit „…“ gekürzt (ganz beim Darüberfahren) |

### HEMS

Ab 8.11.0 zeigt die Gerätekarte den Hinweis **„In HEMS eingebunden – Zendure regelt mit“**, wenn ein Speicher in der Zendure-App in HEMS eingebunden ist. HEMS regelt dann zusätzlich zum Controller. Für die Regelung durch den Controller HEMS in der Zendure-App für diesen Speicher ausschalten.

- Der Proxy fragt dafür die lokale Konsole des Speichers (neuere Firmware): `POST http://<IP-Speicher>/rpc` mit `{"method":"HEMS.GetLcnStatus"}`. Maßgeblich ist `sysState`: 0 = nicht in HEMS, jeder andere Wert = in HEMS.
- Gefragt wird nur bei offenem Dashboard, je Speicher höchstens alle 5 Minuten. Die Antwort ist etwa 600 Bytes groß. Die Shellys sind nicht beteiligt.
- Antwortet ein Speicher nicht oder kennt seine Firmware die Konsole noch nicht, gibt es keinen Hinweis.
- Unter **Details** steht die Zeile HEMS immer: „ja“, „nein“, „nicht abfragbar“ (Firmware ohne lokale Konsole) oder `–`, solange keine Daten vorliegen.
- Die **Diagnose** für den Support fragt jeden Speicher beim Erstellen frisch ab und schreibt das Ergebnis in den Abschnitt „HEMS“: in HEMS oder nicht, Firmware ohne Konsole, nicht erreichbar (ab 8.11.1). Im Selbstcheck erscheint HEMS nicht.

### Alle Werte

Ab 9.1.0 zeigt das Symbol rechts im Kopf der Gerätekarte alle Werte eines Speichers in einem eigenen Fenster: oben das Gerät, darunter je Akkupack ein Modul mit Ladestand, Leistung (▲ entlädt, ▼ lädt), Zellspannung min.–max., Spreizung und Temperatur. Antippen von Gerät oder Pack zeigt rechts (auf dem Handy darunter) alle Werte dazu.

- Nur mit Proxy. Ohne Proxy fehlt das Symbol. Es geht auch bei gesperrter Bedienung, denn es ändert nichts.
- Der Proxy fragt den Speicher (`GET http://<IP-Speicher>/properties/report`) nur, solange das Fenster offen ist: beim Öffnen und dann alle 32 s. Der Wechsel zwischen Gerät und Packs fragt nicht neu. Die Shellys sind nicht beteiligt.
- Angezeigt werden nur Werte mit bekannter Bedeutung, umgerechnet und mit Einheit, der Rohwert beim Darüberfahren. Seriennummern nur mit den letzten 4 Zeichen.
- Antwortet der Speicher nicht, bleibt der letzte Stand mit Hinweis und Alter stehen.

### Speicherkonsole

Ab 9.4.0 zeigt die Seite `/konsole` (Menü „Ansicht“ → **Speicherkonsole**), was die lokale Konsole der Speicher zusätzlich zum Report kennt: Laufzeit seit dem letzten Start, Firmware je Baugruppe, Energiezähler und Akkupacks. Unter **Einzelner Befehl** lassen sich weitere Werte abfragen und nach Text filtern.

- Nötig ist ein Speicher mit Netzwerk-Firmware 3.x. Ohne lokale Konsole zeigt die Seite einen Hinweis.
- **Nur lesend, nur auf Knopfdruck:** Seite öffnen oder Speicher antippen holt die Übersicht einmal, **Abfragen** genau einen Befehl. Danach fragt die Seite nichts mehr, auch wenn sie offen bleibt. Dieselbe Abfrage geht höchstens einmal je Minute an den Speicher. Die Shellys sind nicht beteiligt.
- Seriennummern, Schlüssel und IP-Adressen erscheinen immer als `***`. **Werte für Support kopieren** legt die Übersicht in die Zwischenablage. Vor dem Teilen kurz ansehen.
- Ab wann die Energiezähler zählen, ist nicht bekannt.
- Die **Diagnose** enthält je Speicher den Fehlerzustand (`Device.GetError`) so, wie der Speicher ihn meldet.
- Für die Kommandozeile gibt es dasselbe als Script: [zen_konsole](../zen_konsole/readme.md).

### Energiefluss

Zeigt PV, Gerät, Akku, Haus, Netz und Offgrid. Punkte laufen in Flussrichtung, schneller und dicker bei mehr Leistung. Netz und Haus gelten immer für alle Geräte (Haus = Netzsaldo + Summe der Ausgänge + [Einspeisung](#einspeisung-im-energiefluss)). Offgrid erscheint nur, wenn ein Gerät der Auswahl eine Offgrid-Steckdose hat; ist sie aus, steht dort „Steckdose aus“.

| Bedienelement | Wirkung |
| --- | --- |
| **Geräteauswahl** (oben links) | Gesamt oder ein einzelnes Gerät. Passt sie nicht in eine Zeile, lässt sie sich waagerecht wischen. Wird gemerkt |
| **Hintergrund** (runder Knopf, oben rechts) | schaltet **Aus → Bild → Bewegung** durch, das Symbol zeigt den Zustand. Standard: Aus. Fehlt ohne Standort am Shelly |
| **Vollbild** (Knopf mit vier Ecken) | nur Handy und Tablet im Querformat: Energiefluss über das ganze Display. Beenden mit demselben Knopf, der Zurück-Geste oder durch Drehen ins Hochformat |

**Hintergrund:** Sonne, Mond und Himmel folgen Uhrzeit, Jahreszeit und Mondphase, gerechnet aus Sonnenauf- und -untergang. Liefert die PV deutlich weniger als an den besten Tagen der letzten zwei Wochen zur selben Uhrzeit, wird der Himmel trüber und es kommen bis zu vier Wolken dazu. Tagsüber werfen die Wolken Schatten auf die Hügel, und das Solardach glänzt umso mehr, je mehr PV gerade ankommt. Je nach Monat: Schnee (Dezember–Februar), Blüte (April/Mai), Getreidefeld (Spätsommer), Laub (Herbst); auf der Südhalbkugel um ein halbes Jahr versetzt. „Bewegung“ lässt Wolken samt Schatten ziehen und Sterne funkeln, im Hochsommer mit Sternschnuppen. Im hellen Modus wechselt der Energiefluss bei dunklem Himmel in die Farben des dunklen Modus. Bei „Bewegung reduzieren“ am Gerät steht alles still.

**Vollbild:** Das Display bleibt an, wenn der Browser es erlaubt (nur über https, z. B. Home Assistant). Auf dem iPhone bleiben in Safari die Browserleisten sichtbar, als Home-Bildschirm-App nicht.

Auf schmalen Bildschirmen lässt sich der Energiefluss seitlich schieben.

#### Einspeisung im Energiefluss

Für eine weitere Einspeisung im Haushalt (z. B. Balkonkraftwerk), die ein Shelly misst. Ohne diese Angabe zeigt der Energiefluss den Hausverbrauch um diese Leistung zu niedrig. Die Regelung ist nicht betroffen.

Einrichten auf der Seite **Shellys einrichten** (`/setup`, ab 9.2.0), Karte **Einspeisung im Energiefluss**. Unter **Ansicht → Einspeisung** bleibt nur der Schalter für die Anzeige und der Link „einrichten“.

| Feld | Wirkung |
| --- | --- |
| **Anzeige im Energiefluss** | ein/aus, speichert sofort (gleicher Schalter wie unter **Ansicht → Einspeisung**) |
| **Name im Energiefluss** | Beschriftung des Knotens, höchstens 24 Zeichen |
| **Shelly 1 … 4** | bis zu vier Shellys, Werte werden addiert, ein gemeinsamer Knoten. Unter jeder Adresse stehen Typ, aktuelle Leistung und das gelesene Feld. ✕ leert die Zeile |
| **Speichern & testen** | fragt jede Adresse testweise ab. Bei Fehler wird nichts gespeichert, die Meldung nennt die Adresse |

Statt die Adresse herauszusuchen, geht auch **Shellys im Netz suchen** auf derselben Seite (siehe [Einrichten](#einrichten)): **Übernehmen** trägt einen gefundenen Shelly in die nächste freie Zeile ein, gespeichert wird danach mit **Speichern & testen**.

- Gespeichert beim Proxy (`zendure_einspeisung_config.json`), gilt für alle Browser.
- Der Proxy fragt die Shellys nur ab, solange jemand den Energiefluss ansieht. Unterstützt: Plug/1PM/2PM (`Switch`, Kanal 0), PM Mini (`PM1`), EM (`EM1`, Kanal 0), Pro 3EM (`EM`, Summe), Gen1 (`/status`, 3EM als Summe). Keine Kanalwahl: Bei Geräten mit mehreren Kanälen zählt Kanal 0. Kein Passwortschutz am Shelly.
- Es zählt der Betrag der Leistung; unter 5 W gilt 0.
- Der Knoten erscheint nur bei **Gesamt**. Ist ein Shelly offline, steht „1 von 2 offline“; sind alle offline, wird der Knoten grau und fehlt in der Hausrechnung.

### Zeitplan

Der Proxy gibt das Entladen nach Uhrzeit frei, sperrt es und lädt zu festen Zeiten aus dem Netz. Geplant werden **Entladefenster** und **Ladefenster**. Was außerhalb der Fenster gilt, wählst du unter der Fensterliste (**Außerhalb der Fenster**, ab 6.6.0): **Gesperrt** (Standard, wie bisher) oder **Nulleinspeisung**. Ein Plan gilt für alle Geräte. Fenster dürfen sich nicht überschneiden, aber direkt aneinander anschließen. Folgen Laden und Entladen direkt aufeinander (auch Nulleinspeisung außerhalb der Fenster), bleibt die erste Minute gesperrt: An der Planzeit wird das alte Fenster abgeschlossen, eine Minute später das neue begonnen. So schreibt der Proxy Beenden und Beginnen nie gleichzeitig in die KVS, und das Gerät wechselt die Richtung über Standby.

👉 Alles zum Zeitplan: **[Zeitplan](dashboard_zeitplan.md)**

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
| **Schwächste Zelle** | nur unter Last aussagekräftig. Bei überwachten Speichern (Sperrschwelle unter **Details**): gelb unter `minVoltReset`, rot unter `minVoltWarn`. Sonst gelb unter 3,0 V, rot unter 2,8 V |
| **Status** | Klartext, z. B. „voll, Laden gesperrt“, „leer, Entladen gesperrt“, „Export verboten“. Die Rohcodes (`socLimit`, `gridReverse`) stehen in [Alle Werte](#alle-werte) |
| **Abweichungen** | Gerät weicht von der Konfiguration ab, z. B. „Ladegrenze 90 % · abweichend, Konfiguration 100 %“, „Reserve am Gerät 15 % · abweichend, KVS 20 %“. Reserve und Offgrid erst nach etwa 1 min Abweichung. Ursache meist App oder Home Assistant |
| **Kurzfassung** | „Entladen: erlaubt · Netzladen: gesperrt“ |
| **Fußzeile** | Versionen (gelb bei unpassendem Script), letzte Aktualisierung, **Hilfe**, Links zu ThingSpeak und ThingsBoard ([ThingSpeak](thingspeak.md), [ThingsBoard](thingsboard.md)). `config_api` und `status_api` nur mit **Details** |

**Erklärungen:** Gepunktet unterstrichene Begriffe zeigen beim Antippen oder Überfahren mit der Maus eine kurze Erklärung.

**Aktualisierung:** Messwerte alle 4 s, Einstellungen anderer (z. B. Home Assistant) nach spätestens etwa 30 s. Im Hintergrund-Tab pausieren die Abfragen.

**Verbindungsprobleme:** Ein einzelner Aussetzer bleibt unsichtbar. Nach zwei gescheiterten Abfragen in Folge erscheinen Grund (z. B. „HTTP 502 bei status_api (Zeitüberschreitung)“) und „Verbindungsproblem“; die Karten werden blass („veraltet“), Animationen halten an. Der Proxy zählt Fehler je Tag (Zeitüberschreitung nach 5 s, bei `config_api` 10 s; „nicht erreichbar“; Fehler vom Shelly). Gab es heute Fehler, steht im Fuß **„Abfragefehler heute: …“**. Rohdaten: `/proxy_fehler`.

Abfragetakt, Schnittstelle und Wertebereiche: [API-Beschreibung](API.md).

### Strompreis

Ab 8.2.0 zeigt der Proxy auf `/preise` den Börsenstrompreis (Day-Ahead, Viertelstunden) für heute und morgen. Daraus rechnet er, wann sich Laden, Entladen oder Warten lohnt. Ab Werk ist das nur eine Vorschau, geschaltet wird erst mit dem Schalter „Schalten“ (ab 8.8.0).

👉 Alles zum Strompreis: **[Strompreis](dashboard_strompreis.md)**

### Berichtsstatistik

Ab 8.10.0 erstellt der Proxy den [Bericht der Log-Auswertung](../stat/auswertung/readme.md) selbst. Log-Grabber, `analyse.cmd` und ein Rechner, der nachts läuft, sind dafür nicht mehr nötig. Das gilt für alle Arten, den Proxy zu betreiben: Python, Programm unter Windows oder macOS und App in Home Assistant.

- **Ab Werk aus.** Einschalten im Menü „Ansicht“ unter **Berichtsstatistik** (Seite `/statistik`). Solange der Schalter aus ist, verbindet sich der Proxy nicht mit dem Controller und legt keine Dateien an.
- **Mitschreiben:** Der Proxy liest das Log des Controller-Shellys mit, eine Datei pro Tag. Die Adresse des Controllers kennt er von zendash (ab 4.7.1). Seriennummern und Schlüssel werden vor dem Schreiben ersetzt.
- **Voraussetzung:** Am Controller-Shelly muss „WebSocket debug“ an sein (Shelly-Webseite → Settings → Debug). Ist es aus, sagt die Seite das und schaltet es auf Knopfdruck ein. Ein Controller-Shelly mit Passwort wird noch nicht unterstützt. Läuft der Proxy als Python-Script, ist Python 3.8 oder neuer nötig.
- **Auswertung jede Nacht um 00:20**, dazu der Knopf **Jetzt auswerten**. Der Bericht erscheint in der Fußzeile unter **Bericht**, Taste **B**. Auf der Seite stehen dazu **Bericht öffnen** und **Herunterladen** (speichert `bericht_<Datum>.html`, ab 9.0.0).
- **Log herunterladen** (ab 9.0.2): Das mitgeschriebene Controller-Log der Tage **von** bis **bis** als eine Datei `shelly_debug_<von>_<bis>.log.gz`, voreingestellt gestern und heute, dazu die Knöpfe **Heute**, **Gestern** und **Gestern + heute**. Höchstens 7 Tage auf einmal, Tage ohne Log werden übersprungen. Heute ist vollständig: Zeilen, die noch nicht auf der Karte stehen, kommen mit. Ein nach einem Stromausfall abgebrochenes Stück wird ausgelassen, die Datei lässt sich mit jedem Entpackprogramm öffnen und eignet sich für die Log-Analyse.
- **Ablage:** Ordner `statistik` neben der Proxy-Konfiguration (Home Assistant: `/data/statistik`). Logs bleiben 60 Tage, die Tageswerte dauerhaft im Unterordner `archiv` (ab 9.3.0, nicht löschen). Geschrieben wird alle 10 Minuten, gleich gepackt, gut 300 KB pro Tag (schont SD-Karten).
- Einstellungen der Auswertung (Zeitraum, Geräte, Grenzwerte) gelten wie in der Vorlage `analyse_config.json`. Wer sie ändern will, legt `analyse_config_local.json` in den Ordner `statistik`.

## Installation

Es gibt **einen** Proxy (`zendure_proxy.py`), als Programm für Windows und Mac, als Python-Script, als Paket für Synology, als App in Home Assistant und auf einem Android-Handy. Wie du ihn auf deinem Gerät startest: **[Installation](../doku/installation.md)**.

### Voraussetzungen

- Script [zenDash-API + Watchdog](readme.md) auf dem Dashboard-Shelly mit **`api.enabled: true`**.
- Zum **Einstellen** im Controller `kvsEnabled: true` und `kvsForceReseed: false`. Ohne KVS zeigt das Dashboard nur an.

> **Versionen:** Dashboard/Proxy und Script haben eigene Versionsnummern, die Fußzeile zeigt beide (z. B. „v6.0.2 · Script v4.6.0“). Gelb = Script zu alt. Eine neuere Version auf GitHub meldet „⬆ Update … verfügbar“ (abschalten mit `--no-update-check`).

### Einrichten

1. **Script-Nummer nachsehen:** Weboberfläche des Dashboard-Shellys → **Scripts**, z. B. `id: 1`. Vom Configurator hochgeladen heißt das Script `zd`.
2. **Test:** `http://<IP-des-Dashboard-Shelly>/script/<Script-Nummer>/status_api` im Browser aufrufen. Es muss eine Zeile mit Daten erscheinen.
3. **Proxy starten**, wie unter [Installation](../doku/installation.md) für dein Gerät beschrieben, und im Browser aufrufen.
4. **Einrichten:** Beim ersten Aufruf erscheint die Seite **Shellys einrichten**. **IP-Adresse** (des **Dashboard-Shellys**, nicht des Controllers) und **Script-ID** eintragen, **„Speichern & testen“**. Bei Fehler wird nichts gespeichert. Die Einstellungen liegen in `zendure_proxy_config.json`; ändern später über **Ansicht → Shellys einrichten** oder `http://<Proxy-Adresse>:8000/setup`.

**Shellys im Netz suchen** (ab 9.2.0): Auf derselben Seite fragt **Suchen** alle 254 Adressen im Netz des Dashboard-Shellys ab (vor dem ersten Einrichten im Netz des Proxys), etwa 10 Sekunden. Die Suche läuft nur auf Knopfdruck und nur in privaten Netzen (`10.x`, `172.16–31.x`, `192.168.x`); das Netz lässt sich im Feld **Netz** ändern, z. B. im Home-Assistant-Docker-Netz. Je Treffer stehen Name, Typ, IP, Leistungsfeld und aktuelle Leistung. Läuft auf einem Shelly das Script zendash_watch, übernimmt **Als Dashboard-Shelly** IP und Script-ID. Shellys ohne Leistungsmessung und mit Passwort sind ausgegraut.

Hinweise: immer `http://`, nicht `https://`. Windows-Firewall beim ersten Start: **„Zugriff zulassen“** (privates Netzwerk).

## Technische Details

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

Home-Assistant-App: `/share/zendure/bericht.html`. Mit Bericht zeigt die Fußzeile den Link **Bericht**.
Ist die [Berichtsstatistik](#berichtsstatistik) an und hat schon einen Bericht, zeigt der Proxy diesen zuerst.

### Adressen des Proxys

Alle Adressen hängen an `http://<Proxy-Adresse>:8000/`, in Home Assistant an die Adresse der App.

| Adresse | Inhalt |
| --- | --- |
| `/` | Dashboard (`/klassisch` und `/neu` leiten hierher) |
| `/setup` | Shellys einrichten: Dashboard-Shelly, Einspeisung, Suche (ab 9.2.0) |
| `/setup/suche` | Shellys im /24-Netz suchen (POST, `{"netz": "192.168.178.0"}` optional, ab 9.2.0) |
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
| `/einspeisung` | [Einspeisung](#einspeisung-im-energiefluss) lesen (GET, `?mess=1` mit aktueller Leistung, `?detail=1` mit Typ und Feld je Shelly) und speichern (POST) |
| `/versions` | Versionen und Versions-Manifest |
| `/hems` | [HEMS-Status](#hems) je Speicher als JSON (ab 8.11.0) |
| `/report?dev=<id>` | [Alle Werte](#alle-werte): Report eines Speichers als JSON, nur Geräte aus `config_api` (ab 9.1.0) |
| `/konsole` | [Speicherkonsole](#speicherkonsole), braucht `konsole.py` und `zen_konsole.py` (ab 9.4.0) |
| `/konsole_geraete`, `/konsole_api?dev=<id>&cmd=<Befehl>` | Speicher und erlaubte Befehle, eine Antwort maskiert als JSON (ab 9.4.0) |
| `/standort` | Standort des Dashboard-Shellys für die Sonnenzeiten |

## Gut zu wissen

- **Kein Passwortschutz:** Jeder im Heimnetz kann das Dashboard öffnen und Einstellungen ändern, auch unter `/setup`. Den Proxy **nie** per Portweiterleitung ins Internet stellen.
- **Script-Nummer:** Beim Update über den Configurator bleibt sie gleich. Wird das Script neu angelegt, ändert sie sich – dann unter `/setup` eintragen, ohne Neustart.
- **Neue Dashboard-Version:** Python-Script und Synology mit Aufgabenplaner: `zendure-dashboard-neu.html` austauschen und die Seite neu laden. Programm: neu herunterladen. Synology-Paket: neue `.spk` über „Manuelle Installation“ installieren. Home Assistant: App aktualisieren.

## Wenn es nicht klappt

**Erster Schritt: Diagnose** (ab 7.0.0) – in der Fußzeile des Dashboards neben „Hilfe“, oder direkt `http://<Proxy>:8000/diagnose`.

- **Selbstcheck:** prüft Versionen (ab 7.1.0 mit zendash 4.7.1 auch die des Controllers und ob sein Script läuft), Erreichbarkeit des Shellys und der KVS, Geräte offline, Watchdog, Zeitplan, gesperrtes Entladen samt Grund, Zellen unter der Warn- und unter der Freigabeschwelle, Geräte und Akkupacks unter 5 °C, Fehler beim Zugriff und (ab 7.7.1) einen fehlenden Standort im Shelly, wenn Reserve, Kalibrierung zum Sonnenuntergang oder Kälte-Weckruf ihn brauchen. Rot = Fehler, gelb = Warnung, blau = Hinweis.
- **Diagnose für den Support:** fasst Versionen, Befunde, Gerätewerte, Zeitplan (ab 7.7.1 mit „Standort vorhanden/fehlt“ und den heutigen Sonnenzeiten, ohne Koordinaten; ab 7.8.0 mit dem SoC zum Sonnenuntergang der letzten 30 Tage), `config_api`, `status_api`, (ab 7.2.0) Speicher, Fehler und Laufzeit von zendash- und Controller-Script und die letzten 300 Zeilen des Proxy-Protokolls in einer Textdatei zusammen. Ab 9.1.1 ohne die laufenden Abrufe von Dashboard und Browser wie `GET /status_api … 200` (die Zeilen reichen so Stunden statt Minuten zurück, Abrufe mit Fehler bleiben) und mit allen Einstellungen der Preissteuerung (Zeile „Einstellungen“ unter Strompreis). Adressen, Seriennummern, Schlüssel, Mailadressen und Benutzernamen in Pfaden werden ersetzt, Gerätenamen wahlweise auch. Vor dem Weitergeben lesen – die Seite zeigt den ganzen Text. **Ganzes Protokoll (14 Tage)** (ab 8.9.0) lädt zusätzlich alle gespeicherten Protokollzeilen herunter, ebenso ersetzt.
- **Frage stellen:** öffnet eine neue Frage in den [GitHub-Diskussionen](https://github.com/surfer1264/Zendure-Stuff/discussions) mit Vorlage. Die Diagnosedatei dort anhängen.

Allgemeine Ursachen und die Fehlersuche der anderen Teile: **[Wenn etwas nicht klappt](../doku/fehlersuche.md)**. Speziell bei Dashboard und Proxy:

| Symptom | Lösung |
| --- | --- |
| Seite leer, „Failed to fetch“ | HTML-Datei per Doppelklick geöffnet. Über `http://localhost:8000/` öffnen |
| Einrichtungsseite statt Dashboard | Proxy nicht eingerichtet oder `zendure_proxy_config.json` fehlt bzw. ist beschädigt. Neu einrichten |
| „Speichern & testen“ meldet Fehler | IP oder Script-Nummer falsch – mit dem Test aus [Schritt 2](#einrichten) prüfen. IP des **Dashboard-Shellys** verwenden |
| „Fehler beim Laden der Konfiguration“ | Shelly nicht erreichbar oder Script-Nummer geändert – `/setup` prüfen |
| 404 unter `http://localhost:8000/` | `zendure-dashboard-neu.html` fehlt neben dem Proxy und eine Ebene höher. Die Startübersicht listet die Suchorte |
| Einrichtung lässt sich nicht speichern | kein Schreibrecht im Ordner (z. B. `C:\Programme`) |
| Kein Eintrag „Zeitplan“ im Menü | `zeitplan.py` fehlt neben dem Proxy |
| Kein Eintrag „Strompreis“ im Menü | `preise.py` fehlt neben dem Proxy |
| Keine Zeitplan-Zeile in der Gerätekarte | Zeitplan aus, keine Fenster, Gerät folgt dem Plan nicht oder wird vom Watchdog nicht überwacht (`watch: true`) |
| Zeitplan schaltet zur falschen Uhrzeit | Uhrzeit bzw. Zeitzone des Proxy-Rechners prüfen; `/zeitplan` zeigt die Proxy-Zeit |
| Nichts lässt sich bedienen | Seite gesperrt – Schloss antippen |
| KVS-Schlüssel, IP-Adressen fehlen | Knopf **Details** (`</>`) oder Taste **T**. Rohcodes wie `acMode`: [Alle Werte](#alle-werte) |
| „Konnte Port 8000 nicht oeffnen“ | Proxy läuft schon oder Port belegt |
