# Konzept: Ladeberechnung der Preissteuerung – Teilladung bei kleiner Entladeleistung

Stand 27.12.2026, Proxy 9.1.1 (noch nicht veröffentlicht). **Gebaut in 9.1.1: L2** (feste Grenze in der Rechnung), siehe „Stand der Umsetzung“. Anlass: Diskussion #210 „Es wird nur Teilladung vorgeschlagen, obwohl mehr möglich ist“.
Arbeitspapier, nicht Teil der Nutzer-Doku (auf der Doku-Seite ausgeschlossen über `konzept_*.md`). Grundlagen der Preissteuerung:
`zendash_watch_API_ZenSDK/konzept_preissteuerung.md`.

## Stand der Umsetzung

| Punkt | Stand |
| --- | --- |
| L2 feste Grenze in `danach()` | **gebaut in 9.1.1**, in `plan_now()` und `plan_day()`, Erklärzeile `xL4g` |
| L1 Restwert nach morgen 24:00 | mit fester Grenze durch L2 schon abgedeckt (Variante a für diesen Fall), ohne feste Grenze offen |
| V0 06:00-Grenze | mit fester Grenze durch L2 entschärft (nachts zählt keine Viertelstunde mehr), Grenze selbst offen (L6) |
| L3, L6 Menge morgen aus dem erwarteten Ladestand | offen |
| L4 gemessene Entladeleistung | offen |
| Erklärtext „Menge morgen vorläufig“ | **gebaut in 9.1.2** (Tageskarte `vVorl`, Erklärung `xL1m`); nachts rechnet der Proxy mit dem echten Ladestand (in #210 am 27.12.: Vorschau 6,1 kWh, nachts 0,65 kWh um 06:00) |
| Erklärtext „mehr passt nicht hinein“ | offen (kommt mit L3/L6) |
| L5 Einkaufspreis | zurückgestellt |

## Ziel

- Die Rechnung „Laden lohnt bis … ct“ soll nicht mehr kippen, wenn eine Ladung länger reicht als die bekannten Preise.
- Die Entladeleistung, mit der gerechnet wird, soll zur Wirklichkeit passen, ohne dass der Nutzer sie schätzen muss.
- Bestehende Einstellungen bleiben gültig, kein Feld wird umbenannt.

## Hauptproblem

**Die Ladeberechnung bewertet gespeicherten Strom nur bis zum Ende der bekannten Preise (morgen 24:00). Reicht eine Ladung
länger, sinkt der gerechnete Wert der Ladung, und eine volle Ladung „lohnt“ nie.**

Ablauf in `plan_now()` (`preise.py`):

1. `n_ent(kwh)`: Wie viele Viertelstunden reicht die Ladung? `ceil(kWh × Wirkungsgrad / Entladeleistung × 4)`.
2. `danach(a, z, cnt)`: Mittelwert der `cnt` teuersten Viertelstunden nach dem Laden bis zum Ende der Preise.
3. „Lohnt bis“ = Mittelwert × Wirkungsgrad − Verschleiß.
4. `laden()`: Für jede Ladelänge wird der Gewinn `kWh × (lohnt bis − Ladepreis)` gerechnet, die beste Länge gewinnt.

Ist `cnt` größer als die Zahl der restlichen Viertelstunden, nimmt `danach()` einfach **alle**, auch die billigen. Die Energie, die über
morgen 24:00 hinausreicht, bekommt gar keinen Wert. Je größer die Ladung, desto tiefer der Mittelwert, und am Ende gewinnt die kleinste Ladung.

### Fall #210 (Screenshot „Entscheidung erklären“ und Diagnose vom 27.12.2026, 16:39 bzw. 17:49)

| Wert | Fall #210 |
| --- | --- |
| Mittlere Entladeleistung (`entlade_w`) | 100 W. Sicher aus den Zahlen der Erklärung: 8 Viertelstunden für 0,2 kWh und 29 für 0,8 kWh ergeben nur mit 90 % Wirkungsgrad und 100 W genau diese Werte. Laut Diagnose entlädt der SF 2400 gerade mit 85 W, **der Wert ist für dieses Haus also realistisch** |
| Wirkungsgrad, Verschleiß | 90 %, 3,2 ct/kWh |
| Grenzen | „Entladen ab“ 22,8 ct fest, „Laden bei höchstens“ leer (Rechnung), „Akku aufheben“ an |
| Ladestand | 91 % (beide Geräte), Reserve 10 %, Ladegrenze 100 % |
| Volle Ladung (Reserve bis Ladegrenze) | 7,2 kWh × 85 % = 6,1 kWh, mit 3200 W = 8 Viertelstunden |
| Viertelstunden für die volle Ladung | 220 (bei 600 W: 37) |
| Viertelstunden von morgen 06:15 bis 24:00 | 71 |
| Ergebnis morgen | „Die volle Menge lohnt sich nicht“, geladen wird 1 von 8 Viertelstunden (0,8 kWh, 06:00–06:15, 16,9 ct) |
| Ergebnis heute | 0,2 kWh fehlen (1 Viertelstunde, 23:45, 17,5 ct); „lohnt bis 12,6 ct“, bewertet mit den 8 teuersten Viertelstunden **bis morgen 06:00** (Schnitt 17,5 ct) → nicht laden |
| Verlauf | Eine volle Ladung reicht 3–4 Tage (SoC am Abend 24.12. 94 %, 25.12. 80 %, 26.12. 46 %) |

Die Rechnung ist in sich richtig. Die Schwäche liegt im Modell. Die kleine Entladeleistung macht sie sichtbar.

**Der Plan liegt trotzdem fast richtig, nur aus falschen Gründen:**

- Heute nicht laden ist richtig. 23:45 kostet 17,5 ct, morgen 06:00 nur 16,9 ct.
- Morgen um 06:00 passt nur hinein, was jetzt fehlt (0,2 kWh), plus was heute Abend noch entladen wird. Bei 16:30–21:15 mit 85–100 W sind das
  rund 0,5 kWh. Es passen also etwa 0,7 kWh, geladen werden 0,8 kWh: **Der Speicher wird praktisch voll.**
- Falsch sind die Begründungen „lohnt sich nicht“ und „volle Menge 6,1 kWh“. Der Nutzer liest „Teilladung, lohnt nicht“, gemeint ist eigentlich
  „mehr passt nicht hinein“.

### Nachrechnung mit echten Preisen

`plan_now()` (Proxy 9.1.1 vor dem Fix L2) mit den Börsenpreisen DE-LU vom 27./28.12.2026 (energy-charts, aus dem Preis-Zwischenspeicher des Proxys),
Aufschlag 14,18 ct, MwSt 19 %, den Einstellungen aus der Diagnose und Start 16:30. Geräte: 800 W + 2400 W, Reserve 10 %, Ladegrenze 95 %, Ladestand 92 %.
Mit 100 W kommt genau der Screenshot heraus (17,5 ct, lohnt bis 12,5 ct; morgen 1 von 8, 0,8 kWh, 29 Viertelstunden, 25,3 ct, 19,6 ct).

| Entladeleistung | Heute | Morgen | Lohnt bis (morgen) |
| --- | --- | --- | --- |
| 100 W | nicht laden (lohnt bis 12,5 ct) | 1 von 8 Viertelstunden = 0,8 kWh, 06:00, 16,9 ct | 19,6 ct |
| 400 W | nicht laden (lohnt bis 13,0 ct) | 5 von 8 = 4,0 kWh, 03:30–04:45, 16,9 ct | 19,1 ct |
| 600 W | nicht laden (lohnt bis 13,0 ct) | 7 von 8 = 5,6 kWh, ab 03:45, 16,9 ct | 19,3 ct |

**Bewertung:**

- **Für einen Tag rechnet das Modell folgerichtig.** Mit „Entladen ab 22,8 ct“ gibt es morgen rund 35 Viertelstunden zum Entladen (15:15–23:45).
  Bei 400 W sind das etwa 3,5 kWh Abgabe, also rund 3,9 kWh Ladung bei 90 % Wirkungsgrad. Das passt zu den 4,0 kWh. Bei 100 W lassen sich morgen nur
  etwa 0,9 kWh zu mindestens 22,8 ct verkaufen, die 0,8 kWh sind für morgen allein betrachtet ebenfalls stimmig.
- **Auch bei 600 W bleibt es eine Teilladung** (7 von 8). Der letzte Block bräuchte weitere Entlade-Viertelstunden um 22–23 ct, damit gleichen
  sich Laden und Verkaufen fast aus. Korrekt gerechnet.
- **Bei kleiner Last fehlt der Blick über morgen hinaus.** Bei 100 W reicht eine Ladung 3–4 Tage, die Tage danach zählen nicht (Hauptproblem, L1).
- **Heute wird bei jeder Entladeleistung nicht geladen.** Das Ergebnis ist richtig (morgen früh 16,9 ct statt 17,5 ct heute 23:45). Die Begründung
  „lohnt bis 12,5/13,0 ct“ stammt aber aus der 06:00-Grenze mit Nachtpreisen und ist falsch (V0).
- **Die Menge für morgen passt nicht in den Akku** (V2). Bei 92 % ist um 03:30 nur Platz für etwa 0,2 kWh plus die Entladung von heute Abend
  (bei 100 W rund 0,5 kWh, bei 400 W rund 1,7 kWh). Der Speicher hört an der Ladegrenze von selbst auf, das schadet nicht, aber die angezeigte Menge stimmt nicht.
- V0 und V2 machen vor allem die **Erklärung** falsch, kaum das Ergebnis. L1 ändert das Ergebnis bei Ladungen, die mehrere Tage reichen.

Nachrechnen: Script `plan_now()` mit `PLAN_DEFAULT` + Einstellungen oben, Börsenpreise aus `zendure_prices.json` in €/MWh (÷ 10 = ct/kWh).
Für L1 bis L6 als Testfall in `zeitplan_tests/` übernehmen (Preise als feste Liste im Test, keine Datei).

## Verstärkende Punkte

### V0: Die Ladung von heute zählt nur bis zum Laden morgen (06:00-Grenze)

Für die Ladung von heute endet die Bewertung beim Beginn der Ladung von morgen: `ende = M["best"] + nT`, sobald morgen eine Ladung lohnt
(`plan_now()`, Abschnitt „Heute“). Im Fall #210 ist das 06:00, die billigste Viertelstunde von morgen.

**Absicht:** Morgen um 06:00 wird ohnehin wieder geladen. Was heute geladen wird, muss vorher verbraucht sein, sonst zählten die teuren Abendstunden
von morgen für beide Ladungen doppelt.

**Fehler:** Die Annahme „bis 06:00 verbraucht“ stimmt nur, wenn nachts wirklich entladen wird. Mit „Akku aufheben“ und „Entladen ab 22,8 ct“ wird
zwischen 24:00 und 06:00 gar nicht entladen, keine Viertelstunde kostet so viel. Die Rechnung mittelt trotzdem genau diese Nachtpreise
(„die 8 teuersten bis 06:00 im Schnitt 17,5 ct“) und folgert „lohnt nur bis 12,6 ct“. In Wirklichkeit bleibt die Energie im Akku und wird morgen
ab 15:15 zu mindestens 22,8 ct verbraucht. Die Ladung von morgen fällt dafür kleiner aus.

Das ist der Teil, den der Nutzer in #210 meint: „nur bis 6 Uhr morgens der Tageshöchstpreis genommen, obwohl später deutlich teurer verkauft werden kann“.
Hier hat er recht.

V0 hängt eng mit V1 (es zählen Viertelstunden ohne Entladung) und V2 (die Ladung von morgen beginnt angeblich leer) zusammen. Gelöst wird es durch
L2 und L3 gemeinsam, siehe L6.

### V1: Die feste Grenze „Entladen ab“ fehlt in `danach()`

Mit „Akku aufheben“ und fester Grenze (`entlade_min_ct`, im Fall 22,8 ct) entlädt der Akku nur ab dieser Grenze. `danach()` mittelt aber
auch Viertelstunden darunter, also Preise, zu denen nie entladen wird. Der Mittelwert ist dadurch zu niedrig.

Die Warnung „Grenzen passen nicht zusammen“ (`warn` in `plan_day`) greift nur, wenn auch „Laden bei höchstens“ fest gesetzt ist.

### V2: Die Lademenge für morgen beginnt immer bei der Reserve

Für morgen rechnet `plan_now()` mit einer vollen Ladung von der Reserve (`minSoc`) bis zur Ladegrenze (`maxSoc`), Kommentar „Morgen: von der
Reserve bis Laden bis“. Für heute zählt der echte Ladestand. Mit „Akku aufheben“, hoher Grenze „Entladen ab“ und kleiner Entladeleistung
ist der Akku morgen früh aber noch fast voll (#210: 91 %). Geplant wird dann eine Menge, die nicht in den Akku passt. Genau diese Menge
schiebt die Rechnung über das Ende der Preise hinaus.

### V3: Die Entladeleistung muss der Nutzer schätzen

Im Fall #210 ist der Wert nicht falsch eingetragen (100 W, gemessen 85 W). V3 ist dort also nicht die Ursache. Der Punkt bleibt aber für alle
anderen Nutzer, die den Wert nicht kennen.

Das Feld „Mittlere Entladeleistung“ begrenzt die Geräte nicht. Es rechnet nur Energie in Zeit um, und zwar an zwei Stellen: in der Ladeberechnung
und bei „Akku aufheben“ (wie viele teure Viertelstunden zum Entladen frei sind). Beide Fehlrichtungen schaden:

| Wert | Folge |
| --- | --- |
| zu niedrig | viele Entlade-Viertelstunden, auch billige; Laden „lohnt“ kaum; Akku wird zu billig verbraucht |
| zu hoch | wenige, sehr teure Entlade-Viertelstunden; Laden „lohnt“ zu teuer; mit „Akku aufheben“ bleibt Strom liegen, der Rest kommt aus dem Netz |

Die Reserve (`minSoc`) gilt in beiden Fällen. „Komplett leer“ wird der Speicher nie.

## Mögliche Lösungen

### L1: Restwert für Energie hinter dem Ende der Preise (Hauptproblem)

Viertelstunden, die über morgen 24:00 hinaus fehlen, bekommen einen angenommenen Preis, statt billige Viertelstunden nachzuziehen.

- **Variante a, „übermorgen wie morgen“ (empfohlen):** Die fehlenden Viertelstunden zählen mit dem Mittel der teuersten Viertelstunden von morgen.
  So viele, wie an einem Tag entladen würden. Einfach und nah an der Wirklichkeit, solange die Preise von Tag zu Tag ähnlich verlaufen.
- **Variante b, feste Grenze:** Ist „Entladen ab“ gesetzt, zählen die fehlenden Viertelstunden mit diesem Preis. Vorsichtig, aber nur mit fester Grenze möglich.
- **Variante c, Deckel:** `cnt` auf die Viertelstunden bis zum Ende begrenzen und die überschüssige Energie mit 0 bewerten. Ehrlich, aber
  zu vorsichtig. Volle Ladungen würden weiter abgewertet, nur weniger stark.

Offen: Ob der Restwert einen Abschlag bekommt (Unsicherheit, Zeit bis zur Nutzung).

### L2: `danach()` beachtet die feste Grenze (V1) – gebaut in 9.1.1

Mit „Akku aufheben“ und fester Grenze „Entladen ab“ zählen nur Viertelstunden ab dieser Grenze.
Ohne „Akku aufheben“ bleibt es wie heute: Dann entlädt der Akku ohnehin, sobald das Haus Strom braucht.

**Umsetzung (9.1.1):**

- `plan_now()`: `fest = sparen and entlade_min_ct is not None`; `danach()` lässt Viertelstunden unter der Grenze weg. Gleiche Bedingung in `plan_day()`
  (Vorschau ohne Ladestand), damit beide gleich rechnen.
- Reicht die Ladung länger als die Viertelstunden ab der Grenze, nimmt `danach()` den Schnitt der vorhandenen. Der Rest der Ladung zählt also mit dem Schnitt
  der Entlade-Viertelstunden von morgen. Das ist L1 Variante a, nur für diesen Fall. Vertretbar, weil mit fester Grenze ohnehin nur zu mindestens
  Grenze × Wirkungsgrad − Verschleiß verkauft wird (#210: 22,8 × 0,9 − 3,2 = 17,3 ct).
- Gibt es bis zum Ende keine Viertelstunde ab der Grenze, ist `dAvg` leer, Ergebnis „vNoD“ („bleibt keine Viertelstunde zum Entladen“), es wird nicht geladen.
  Das betrifft auch die Ladung von heute vor dem Laden morgen früh (V0): Nachts erreicht kein Preis die Grenze.
- „Entscheidung erklären“ hat eine neue Zeile `xL4g` (DE/EN/FR): „Gezählt werden nur Viertelstunden ab „Entladen ab“ … ct, darunter entlädt der Akku nicht“.
- Ergebnis Fall #210 (echte Preise, 100/400/600 W): morgen volle Ladung 8 von 8 (03:15–05:15, 16,9 ct, lohnt bis 19,4 ct) statt 1 von 8. Heute weiter kein Laden,
  jetzt mit „vNoD“ statt „lohnt nur bis 12,5 ct“. Ohne feste Grenze unverändert 1 von 8.
- Tests: `test_preise_plan.py` 1e–1h. Die Referenzfälle aus der Browser-Rechnung (`preise_plan_faelle.json`, unverändert) gelten mit fester Grenze nur noch für
  die Werte, die nicht davon abhängen. In zwei Fällen (10, 29, „Entladen ab 60 ct“, kein Preis erreicht das) wird nicht mehr geladen. Alle 23 Tests bestehen.

**Bekannte Grenze:** Ist heute Abend billiger als morgen früh, gibt es aber bis zum Laden morgen keine Viertelstunde ab der Grenze, lädt heute nichts,
morgen dafür zum etwas höheren Preis. Seit 8.7.3 rückt das Laden von morgen schon in billigere Viertelstunden vor Mitternacht vor („vVorM“), das fängt den
häufigsten Fall ab. Ganz gelöst wird es erst mit L6.

### L3: Lademenge für morgen aus dem erwarteten Ladestand (V2)

Statt „ab der Reserve“: erwarteter Ladestand morgen = Ladestand jetzt − was bis zum Laden morgen voraussichtlich entladen wird
(Entlade-Viertelstunden bis dahin × Entladeleistung). Die Menge für morgen ist dann höchstens das, was bis zur Ladegrenze fehlt.
Die Bausteine gibt es schon (`n_real`, Entlade-Abschnitte `segs`).

Offen: Ob sich die Anzeige „Menge morgen“ dadurch im Laufe des Abends sichtbar ändert und wie die Seite das erklärt.

### L4: Entladeleistung messen statt schätzen (V3)

- `feed_status()` übernimmt aus `status_api` bisher nur den Ladestand. Dieselbe Antwort enthält je Speicher die Abgabe ans Haus (`home`, `outputHomePower`).
  `soc_tick()` holt sie bei aktiver Preissteuerung ohnehin spätestens alle 2 min (`bg=read`, keine zusätzliche Abfrage der Speicher).
- Gezählt werden nur Messungen mit Entladung (Summe über einer Schwelle, wie `analyse.py`: 10–15 W), wahlweise nur in den „d“-Viertelstunden.
- Gleitendes Mittel über 7–14 Tage, klein in einer Datei gespeichert (z. B. Stundenmittel), damit es einen Neustart übersteht.
- Feld „Mittlere Entladeleistung“: **leer = gemessen**, mit Wert gilt der Wert (Muster wie Ladeleistung und „Laden bei höchstens“). Bis genug
  Messwerte da sind: 600 W.
- Anzeige auf der Seite und in der Diagnose, z. B. „gemessen: 380 W (9 Tage)“.
- Grenze: Gemessen wird, was der Speicher abgibt, nicht was das Haus bräuchte. Zeiten mit leerem oder gesperrtem Akku fallen durch die Schwelle heraus.
- Nicht gewählt als Quelle: `verlauf_15min.csv` der Berichtsstatistik. Die ist optional, wird nur nachts ausgewertet und ist eine fremde Datei.

Offen: Bestehende Nutzer mit eingetragenem Wert behalten ihren Wert. Soll die Seite einen Hinweis zeigen, wenn Messung und Eintrag stark abweichen?

### L6: Heute und morgen als ein Bestand rechnen (V0)

Die beiden Ladungen werden nicht mehr getrennt bewertet, sondern über einen gemeinsamen Bestand:

1. Erwarteter Ladestand beim Laden morgen = jetzt − Entladung bis dahin. Gezählt werden nur Viertelstunden, in denen wirklich entladen wird (L2).
2. Was heute geladen wird und bis dahin nicht verbraucht ist, bleibt im Akku. Es zählt mit den Entlade-Viertelstunden nach dem Laden morgen
   und verkleinert die Menge von morgen (L3).
3. Die 06:00-Grenze entfällt dann. Doppelt gezählt wird nichts, weil beide Ladungen dieselben Entlade-Viertelstunden teilen und die Menge von morgen
   entsprechend sinkt.
4. Für den Vergleich „heute laden oder morgen“ entscheidet nur noch der Ladepreis: Ist er morgen billiger, wird morgen geladen (im Fall #210 06:00 mit 16,9 ct statt 23:45 mit 17,5 ct).

Offen: Ob sich die Anzeige „Menge morgen“ im Laufe des Abends ändert (mit jeder entladenen Viertelstunde) und wie die Seite das erklärt.

### Erklärtext anpassen

Unabhängig von der Rechnung soll die Seite sagen, was wirklich gilt:

- „Mehr passt nicht hinein“ statt „Die volle Menge lohnt sich nicht“, wenn der erwartete Ladestand die Menge begrenzt.
- Bei der Bewertung nennen, welche Viertelstunden zählen (nur ab „Entladen ab“), und ob ein Restwert nach morgen 24:00 dabei ist.

### L5: Durchschnittlicher Einkaufspreis des gespeicherten Stroms (Vorschlag aus #210)

Der Proxy merkt sich, zu welchem Preis die Energie im Akku geladen wurde, und entlädt nur über diesem Preis plus Verlust. Das ist eine
größere Funktion: PV-Anteil, Ladestand je Gerät und Neustarts müssten mitgeführt werden. **Zurückgestellt**, L1 bis L3 decken den Fall ab.

### Sofort, ohne Code (Antwort für #210)

- Der Plan für morgen lädt den Speicher praktisch voll (0,8 kWh um 06:00 bei rund 0,7 kWh freiem Platz). Falsch ist die Begründung
  „lohnt sich nicht“, nicht das Ergebnis. Ab 9.1.1 rechnet die Preissteuerung mit fester Grenze nur noch mit Viertelstunden ab der Grenze (L2):
  volle Ladung statt Teilladung, die Nachtpreise zählen nicht mehr.
- Die Entladeleistung von 100 W passt zu seinem Haus, kein Handlungsbedarf.
- Seine Einstellung von Hand (Laden bei höchstens 17,3 ct, Entladen ab 22,76 ct) führt zum selben Ergebnis und ist bis zur Korrektur ein guter Weg.
  Mit fester Grenze für das Laden prüft die Seite auch, ob beide Grenzen zusammenpassen.
- Leer wird der Speicher nie, die Reserve (`minSoc`) gilt immer.
- Entscheidungslog (Link auf der Strompreis-Seite) gern anhängen. Ab 9.1.1 stehen die Einstellungen auch in der Diagnose.

## Abgrenzung

- Das Modell bleibt ein AC-Preislademodell (siehe Geltungsbereich in `konzept_preissteuerung.md`). Eine Solarprognose gehört nicht hierher.
- Kein Eingriff in den Controller und in die Shelly-Scripte, alles läuft im Proxy (`preise.py`) und auf der Strompreis-Seite.

## Tests

- Erledigt in 9.1.1 (L2): `test_preise_plan.py` 1e–1h, Fall #210 mit echten Preisen als feste Liste.
- Noch offen für L1/L3/L6: Fälle in `zeitplan_tests/` für `plan_now()`: kleine Entladeleistung (Ladung reicht über das Ende hinaus), feste Grenze „Entladen ab“ mit
  „Akku aufheben“, hoher Ladestand am Abend vor dem Laden morgen.
- Bestehende Fälle mit Standardwerten (600 W) dürfen sich nicht ändern, solange die Ladung innerhalb der Preise endet.
- `python3 zeitplan_tests/run_all.py` muss bestehen.

## Reihenfolge (Vorschlag)

1. ~~L2: feste Grenze in der Rechnung.~~ Gebaut in 9.1.1, behebt den Fall #210.
2. Antwort in #210: Fix in 9.1.1, bis dahin die Einstellung von Hand.
3. L3 + L6: Menge morgen aus dem erwarteten Ladestand, 06:00-Grenze weg, Erklärtext „mehr passt nicht hinein“.
4. L1 (Variante a) ohne feste Grenze: Restwert nach morgen 24:00, für Ladungen, die mehrere Tage reichen.
5. L4: gemessene Entladeleistung.
6. L5 nur, wenn danach noch Bedarf besteht.

Jede Stufe einzeln: lokal bauen, Tests, Doku DE/EN/FR (`dashboard*.md`, Abschnitt Strompreis), Changelog, Release erst nach Freigabe.
