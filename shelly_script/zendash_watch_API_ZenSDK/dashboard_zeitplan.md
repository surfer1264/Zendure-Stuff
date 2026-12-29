<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](dashboard_zeitplan_EN.md) · [:fr: Français](dashboard_zeitplan_FR.md)

# Zeitplan

[← zurück zum Dashboard](dashboard.md)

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
- **Voller Akku** (`socLimit` 1) während einer Sperre: Freigegeben wird erst, wenn **alle** Geräte voll sind (ab 9.2.2). Dann verbietet der Regler das Einspeisen (`gridReverse` 2), und ohne Freigabe käme der Solarstrom nicht ins Haus. Ist nur ein Gerät voll, bleibt es gesperrt: Die Firmware leitet seinen Solarstrom durch, und der Export lädt die anderen Geräte. Wieder gesperrt wird jedes Gerät einzeln, sobald es nicht mehr als voll gemeldet wird und sein Akku mehr als 30 W abgibt.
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
