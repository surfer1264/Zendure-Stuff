<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# ThingsBoard-Upload

[← zurück zu zenDash-API + Watchdog](readme.md) · [Dashboard einrichten](dashboard.md) · [API-Beschreibung](API.md) · [ThingSpeak-Upload](thingspeak.md)

Der Dashboard-Proxy `zendure_proxy.py` kann die Messwerte deiner Speicher jede Minute an [ThingsBoard](https://thingsboard.io) senden – an die ThingsBoard Cloud oder an einen eigenen ThingsBoard-Server. Dort bekommst du einen dauerhaften Verlauf und frei gestaltbare Dashboards, in denen du Werte mehrerer Geräte direkt kombinieren kannst.

Der Upload ist optional und läuft **unabhängig vom [ThingSpeak-Upload](thingspeak.md)**: Du kannst beide parallel nutzen, nur einen davon oder keinen. Die Logik steckt in derselben Datei wie bei ThingSpeak, `ts_bridge.py`. Ohne diese Datei läuft der Proxy ganz normal, nur ohne Cloud-Upload.

> **Hinweis zum Datenschutz:** Mit dem Upload an die ThingsBoard Cloud verlassen die Messwerte dein Heimnetz. Deine Zendure-Geräte und der Shelly brauchen dafür keinen Internetzugang, nur der Rechner, auf dem der Proxy läuft. Mit einem [eigenen Server](#eigener-thingsboard-server) bleibt alles bei dir. Mehr dazu unter [Betreiber und Datenschutz](#betreiber-und-datenschutz).

## Inhalt

- [ThingsBoard-Upload](#thingsboard-upload)
  - [Inhalt](#inhalt)
  - [Was du brauchst](#was-du-brauchst)
  - [ThingsBoard vorbereiten](#thingsboard-vorbereiten)
  - [Proxy einrichten](#proxy-einrichten)
  - [So arbeitet der Upload](#so-arbeitet-der-upload)
  - [Geräte und Werte](#geräte-und-werte)
  - [Vorlagen: Regelgüte](#vorlagen-regelgüte)
  - [Kontingent im Free-Tarif](#kontingent-im-free-tarif)
    - [Aufbewahrung: nur 30 Tage](#aufbewahrung-nur-30-tage)
    - [Laufzeit](#laufzeit)
  - [Wie stelle ich sicher, im Free-Plan zu bleiben?](#wie-stelle-ich-sicher-im-free-plan-zu-bleiben)
    - [Das Prinzip: Speichertage](#das-prinzip-speichertage)
    - [Was passiert, wenn das Limit erreicht ist](#was-passiert-wenn-das-limit-erreicht-ist)
    - [Checkliste: diese Einstellungen prüfen](#checkliste-diese-einstellungen-prüfen)
    - [Richtwerte zum Vergleichen](#richtwerte-zum-vergleichen)
    - [Wenn es doch passiert ist](#wenn-es-doch-passiert-ist)
  - [Eigener ThingsBoard-Server](#eigener-thingsboard-server)
  - [Betreiber und Datenschutz](#betreiber-und-datenschutz)
  - [Meldungen im Log](#meldungen-im-log)
  - [Fehlersuche](#fehlersuche)
  - [Downloads](#downloads)

---

## Was du brauchst

- **zendash_watch ab 3.5.0** auf dem Dashboard-Shelly. Ältere Versionen funktionieren auch, liefern aber nur Ladestand, PV, Zellspannung und Netzsaldo. Die übrigen Leistungswerte fehlen dann.
- **Den Proxy** `zendure_proxy.py`, eingerichtet wie in der [Dashboard-Anleitung](dashboard.md) beschrieben.
- **`ts_bridge.py`** im selben Ordner wie der Proxy.
- **Einen ThingsBoard-Zugang:** entweder ein Konto bei der ThingsBoard Cloud (für Europa `https://eu.thingsboard.cloud`) – der kostenlose Tarif reicht für bis zu 3 Speicher, **bewahrt die Daten aber nur 30 Tage auf**, siehe [Kontingent](#kontingent-im-free-tarif) – oder einen [eigenen Server](#eigener-thingsboard-server).
- Der Proxy muss dauerhaft laufen, z. B. auf dem NAS oder als Home Assistant App. Läuft er nicht, wird nichts gesendet.

## ThingsBoard vorbereiten

Du brauchst **ein Gerät pro Speicher** und **ein Gerät für den Netzzähler**.

1. In ThingsBoard unter *Entities → Devices* mit **+** ein Gerät anlegen, z. B. mit dem Namen des Speichers.
2. Das Gerät öffnen und **„Copy access token“** anklicken. Das Token kommt gleich in den Proxy.
3. Für jeden weiteren Speicher wiederholen.
4. Ein weiteres Gerät für den Netzzähler anlegen, z. B. „Netz“, und auch dessen Token kopieren.

Der Netzsaldo ist bewusst ein eigenes Gerät: Er gehört zu keinem Speicher, sondern zum Zähler. So liegt er nur einmal in ThingsBoard statt in jedem Speicher doppelt.

## Proxy einrichten

1. `ts_bridge.py` neben `zendure_proxy.py` legen und den Proxy starten. In der Startmeldung steht dann:

    ```link
    ThingsBoard: http://localhost:8000/thingsboard
    ```

    Steht dort `Cloud-Upload: nicht verfuegbar (ts_bridge.py fehlt)`, liegt die Datei nicht im richtigen Ordner.

2. `http://<proxy-host>:8000/thingsboard` im Browser öffnen.
3. **Server-Adresse** prüfen. Vorbelegt ist `https://eu.thingsboard.cloud`. Für einen eigenen Server z. B. `http://nas:8080` eintragen.
4. Auf **„Geräte vom Shelly laden“** tippen. Für jeden Speicher erscheint ein Eingabefeld, darunter eines für **„Netz (Netzsaldo)“**.
5. Die Access Tokens eintragen.
6. Unter **„Werte je Speicher“** die Werte anhaken, die gesendet werden sollen. Vorausgewählt sind die sieben Standardwerte, siehe [Geräte und Werte](#geräte-und-werte).
7. **„Upload aktiv“** anhaken und **„Speichern & Tokens testen“**.

Beim Speichern prüft der Proxy jedes neue Token. Dazu schreibt er beim Gerät ein Attribut `zendashBridgeTest` mit der aktuellen Uhrzeit – du findest es in ThingsBoard beim Gerät unter *Attributes*. Das kostet keinen Datenpunkt. Ist ein Token falsch, siehst du das sofort. Änderst du die Server-Adresse, prüft der Proxy alle Tokens neu.

Die Einstellungen landen in `zendure_thingsboard_config.json` neben dem Proxy (in der Home Assistant App unter `/data`). Beim Umzug des Proxys, z. B. vom PC aufs NAS, kannst du die Datei einfach mitkopieren.

**Werteauswahl:** Sie gilt für alle Speicher gemeinsam und steht als `fields` in `zendure_thingsboard_config.json`. Mindestens ein Wert muss angehakt sein. Ändert sich nur die Auswahl, prüft der Proxy die Tokens nicht erneut. Abgewählte Werte bleiben in ThingsBoard mit ihrem bisherigen Verlauf erhalten, es kommen nur keine neuen dazu. Ältere Konfigurationen ohne `fields` senden weiter die sieben Standardwerte.

**Ändern und entfernen:** Ein leeres Feld behält das bisherige Token, ein `-` entfernt das Gerät aus dem Upload. Hinterlegte Tokens zeigt die Seite nur gekürzt an (`****AB12`).

**Tageszähler:** Oben auf der Seite steht, wie viele Datenpunkte heute schon gesendet wurden (seit Mitternacht bzw. seit Start des Proxys), siehe [Meldungen im Log](#meldungen-im-log).

**Sicherheit:** Die Seite hat kein Passwort, genau wie `/setup` und `/thingspeak`. Jeder in deinem Netz, der den Proxy erreicht, kann den Upload ein- oder ausschalten und Tokens ersetzen, aber keine hinterlegten Tokens auslesen.

<img width="500" alt="image" src="https://github.com/user-attachments/assets/1896d8e2-fb6d-477f-9ceb-f8fc45432610" />

## So arbeitet der Upload

ThingSpeak und ThingsBoard teilen sich das Einsammeln der Werte. Der Ablauf ist deshalb derselbe wie beim [ThingSpeak-Upload](thingspeak.md#so-arbeitet-der-upload):

**Fester Minutentakt.** Ist der Upload aktiv, geht zu jeder vollen Minute für jedes Gerät ein Eintrag an ThingsBoard. Der Zeitstempel ist genau die volle Minute, egal wann der Proxy gerade gesendet hat.

**Echte Werte, kein Mittelwert.** Gesendet werden die Werte der letzten frischen Antwort von `status_api` vor der vollen Minute, höchstens etwa 8 s alt.

**Keine Zusatzlast bei offenem Dashboard.** Solange ein Dashboard offen und sichtbar ist, liest der Proxy dessen Abfragen nur mit. Ohne Dashboard fragt er etwa 12 s vor der vollen Minute zweimal selbst ab – einmal zum Wecken, einmal für den frischen Stand. Das gilt für beide Ziele zusammen, nicht doppelt.

**Beide Ziele unabhängig.** ThingSpeak und ThingsBoard senden gleichzeitig. Ist eines der beiden nicht erreichbar, bremst das das andere nicht.

**Alles aus heißt keine Anfragen.** Erst wenn **weder** ThingSpeak **noch** ThingsBoard aktiv ist, stellt der Proxy keine einzige Anfrage an die zendash-API und liest auch nicht beim Dashboard mit. Solange eines der beiden läuft, wird abgefragt.

**Fehlende Werte werden weggelassen.** Liefert `status_api` einen Wert nicht, fehlt er im Eintrag, statt als 0 zu erscheinen.

| Situation | Was gesendet wird |
|---|---|
| Speicher online | Alle vorhandenen Werte |
| Gerät ohne PV-Eingang | Ohne `solarInputPower` |
| Keine Pack-Daten (`minVol` null oder 0) | Ohne `minVol` |
| Speicher offline | In dieser Minute nichts |
| Netzzähler offline | Für „Netz“ in dieser Minute nichts |
| Shelly nicht erreichbar | In dieser Minute nichts |

Anders als bei ThingSpeak schickt der Proxy bei fehlenden Daten keinen leeren Eintrag – das spart Datenpunkte. Im Diagramm entsteht eine Lücke.

Lehnt ThingsBoard eine Meldung ab oder ist das Internet weg, versucht der Proxy es nach 5 s noch einmal. Scheitert auch das, fehlt diese Minute. Nachgeliefert wird nichts.

## Geräte und Werte

**Speicher** – ein Gerät pro Speicher, Schlüssel wie im Zendure-Report. Welche Werte gesendet werden, legst du auf `/thingsboard` unter „Werte je Speicher“ fest:

| Schlüssel | Inhalt | Einheit | Quelle in `status_api` | Standard |
|---|---|---|---|---|
| `electricLevel` | Ladestand | % | `soc` | an |
| `solarInputPower` | PV-Eingang | W | `pv` | an |
| `outputHomePower` | Abgabe ans Haus | W | `home` | an |
| `gridInputPower` | Aufnahme aus dem Netz | W | `gridIn` | an |
| `packInputPower` | Entladen aus dem Akku | W | `packIn` | an |
| `outputPackPower` | Laden in den Akku | W | `packOut` | an |
| `minVol` | Niedrigste Zellspannung | V | `minVol` ÷ 100 | an |
| `batteryPower` | Akkuleistung, **+ = Akku entlädt, − = Akku lädt** | W | berechnet: `packIn` − `packOut` | aus |
| `offGridPower` | Leistung am Offgrid-Ausgang | W | `offGrid` (ab zendash_watch 3.5.9) | aus |
| `temp` | Gerätetemperatur, ganze Grad | °C | `temp` (ab zendash_watch 3.5.9) | aus |
| `packTempLow` | Kühlstes Akkupack, ganze Grad | °C | `packTempLow` (ab zendash_watch 4.3.0) | aus |
| `socLimit` * | Ladegrenzen-Status: 0 frei, 1 voll, 2 leer | – | `socLimit` | aus |
| `socSet` * | Obere Ladegrenze am Gerät | % | `socSet` (ab zendash_watch 3.5.1) | aus |
| `minSoc` * | Untere Entladegrenze am Gerät | % | `minSocHw` (ab zendash_watch 3.5.4) | aus |
| `heatState` * | Heizung: 0 aus, 1 an | – | `heatState` (ab zendash_watch 4.2.0) | aus |

`batteryPower` spart ein berechnetes Feld in ThingsBoard: Statt `packInputPower` und `outputPackPower` einzeln reicht dieser eine Wert, wenn du nur die Akkuleistung brauchst. Er fehlt, wenn einer der beiden Ausgangswerte fehlt. `offGridPower` fehlt bei Geräten ohne Offgrid-Steckdose.

`packTempLow` ist der kleinste `maxTemp`-Wert aller Packs. Jedes Pack meldet nur seinen wärmsten Wert, die kälteste Zelle kann also darunter liegen. `temp`, `packTempLow` und `heatState` fehlen, wenn das Gerät sie nicht meldet oder das Shelly-Script zu alt ist.

Die mit * markierten Werte ändern sich selten. Sie werden deshalb nur gesendet, wenn sie sich ändern, dazu einmal am Tag, nach einem Neustart des Proxys und nach jedem Speichern auf `/thingsboard`. Sie kosten daher kaum Datenpunkte.

**Netz** – ein Gerät für den Netzzähler:

| Schlüssel | Inhalt | Einheit | Quelle in `status_api` |
|---|---|---|---|
| `gridPower` | Netzsaldo, positiv = Bezug | W | `grid.power` |

Zusätzlich wählbar, Standard **aus** (Häkchen „Sollwert des Controllers (W) als Attribut“ auf `/thingsboard`, ab Proxy 6.1.0):

| Schlüssel | Art | Inhalt | Einheit | Quelle |
| --- | --- | --- | --- | --- |
| `setpoint` | Attribut (*Attributes* → *Client attributes*) | konfigurierter Sollwert des Controllers, 0 = Nulleinspeisung | W | `config_api` → `setpoint` |

- Gesendet wird nur bei Änderung, nach einem Neustart des Proxys und nach jedem Speichern auf `/thingsboard`. Attribute kosten keinen Datenpunkt.
- Braucht das Token für „Netz“.
- Quelle sind die `config_api`-Antworten, die das Dashboard ohnehin abruft. Ohne offenes Dashboard fragt der Proxy `config_api` höchstens alle 15 Minuten selbst ab, nach dem Minutenversand. Eine Änderung erscheint dann spätestens nach etwa 16 Minuten.

ThingsBoard speichert keine Einheiten. Die trägst du im jeweiligen Dashboard-Widget ein.

**Tipp für Dashboards:** Ein Zeitreihen-Widget kann Werte mehrerer Geräte in einem Diagramm zeigen, z. B. `electricLevel` aller Speicher übereinander oder `gridPower` zusammen mit `outputHomePower`. Anders als bei ThingSpeak brauchst du dafür kein Script.

## Vorlagen: Regelgüte

Im Ordner [`thingsboard`](../thingsboard) liegen fertige Vorlagen, mit denen ThingsBoard aus den hochgeladenen Werten die Regelgüte des Controllers auswertet:

| Datei | Was es ist | Nutzt |
|---|---|---|
| [`regelgüte_echtzeit-klassifizierung.json`](../thingsboard/regelgüte_echtzeit-klassifizierung.json) | berechnetes Feld (Script): ordnet jeden Messwert einer Klasse zu – in Toleranz, kleiner/großer Bezug, kleiner/großer Export, gesättigt, ungeregelt | `gridPower`, `outputHomePower`, `outputPackPower` |
| [`tägliche_regelgüte-statistik_shelly.json`](../thingsboard/tägliche_regelgüte-statistik_shelly.json) | berechnetes Feld (Aggregation): zählt die Klassen je Tag und bildet daraus einen Gütewert | Ergebnis der Echtzeit-Klassifizierung |
| [`regelgüte.json`](../thingsboard/regelgüte.json) | Dashboard „Regelgüte“ mit Netzsaldo, Klassenverteilung und täglichem Gütewert | beide berechneten Felder |

So gehst du vor:

1. Erst die beiden berechneten Felder importieren (bei Gerät bzw. Geräteprofil unter **Calculated fields** → Import), zuerst die Echtzeit-Klassifizierung, dann die Tagesstatistik.
2. Danach das Dashboard importieren (**Dashboards** → **+** → **Import dashboard**) und im Dashboard die Geräte bzw. Aliase auf deine Geräte aus [Geräte und Werte](#geräte-und-werte) stellen.

Die Menünamen können je nach ThingsBoard-Version leicht abweichen. Berechnete Felder speichern ihre Ergebnisse als zusätzliche Werte – das zählt mit zum [Kontingent](#kontingent-im-free-tarif).

## Kontingent im Free-Tarif

Der kostenlose Tarif der ThingsBoard Cloud erlaubt **5 Geräte** und pro Monat **1 Million Datenpunkte** sowie **30 Millionen Datenpunkt-Speichertage**. Ein Datenpunkt ist ein einzelner Wert. Speichertage sind Datenpunkte mal Aufbewahrungsdauer: Jeder Datenpunkt wird im Free-Tarif 30 Tage gespeichert und zählt deshalb sofort mit 30 Speichertagen. Die 30 Millionen entsprechen also genau 1 Million Datenpunkten im Monat – beide Grenzen sind gleich eng.

Ein Speicher liefert so viele Datenpunkte pro Minute, wie Werte angehakt sind – mit der Standardauswahl bis zu 7 –, das Netz-Gerät einen. Die Tabelle gilt für die Standardauswahl:

| Speicher | Geräte | Datenpunkte pro Minute | pro Tag | pro Monat (31 Tage) | Speichertage pro Monat |
|---|---|---|---|---|---|
| 1 | 2 | 8 | 11.520 | ca. 357.000 | ca. 10,7 Mio. |
| 2 | 3 | 15 | 21.600 | ca. 670.000 | ca. 20,1 Mio. |
| 3 | 4 | 22 | 31.680 | ca. 982.000 | ca. 29,5 Mio. – praktisch am Limit |
| 4 | 5 | 29 | 41.760 | ca. 1.295.000 | ca. 38,8 Mio. – zu viel |

**Bis 2 Speicher passt es sicher in den Free-Tarif.** Bei 3 Speichern bleibt kein Spielraum: Schon ein paar zusätzliche Werte, etwa aus eigenen Regeln oder Tests, reichen, um das Limit zu reißen.

**Weniger Werte, mehr Spielraum:** Mit der Werteauswahl sparst du gezielt. Wer z. B. statt `packInputPower` und `outputPackPower` nur `batteryPower` sendet, kommt mit 6 statt 7 Werten pro Speicher aus; mit 5 Werten passen auch 3 Speicher sicher in den Free-Tarif (16 Datenpunkte pro Minute, ca. 714.000 im Monat).

Wie viele Datenpunkte die Bridge tatsächlich gesendet hat, steht in jeder Log-Zeile (siehe [Meldungen im Log](#meldungen-im-log)). Den Verbrauch aus Sicht von ThingsBoard zeigt das **API-Usage-Dashboard**. Liegt dort deutlich mehr als im Log, kommen Daten aus einer anderen Quelle, siehe [Fehlersuche](#fehlersuche).

### Aufbewahrung: nur 30 Tage

Im Free-Tarif speichert ThingsBoard die Messwerte **30 Tage** lang, danach werden sie automatisch gelöscht. Die bezahlten Stufen bewahren 60 bis 365 Tage auf. In der kostenlosen Cloud siehst du also immer nur den letzten Monat – Monats- oder Jahresvergleiche sind dort nicht möglich.

Für langfristige Statistik eignen sich:

- **ThingSpeak parallel:** Die beiden Uploads laufen unabhängig voneinander. ThingsBoard für die aktuelle Sicht, Dashboards und die Handy-App, [ThingSpeak](thingspeak.md) für die Verläufe über Monate.
- **Eigener Server:** Mit der [Community Edition](#eigener-thingsboard-server) bestimmst du die Aufbewahrung selbst.
- **Export:** Daten lassen sich aus Tabellen-Widgets als CSV herunterladen, z. B. einmal im Monat.

### Laufzeit

Der Free-Tarif hat keine feste Laufzeit, kostet nichts und braucht keine Kreditkarte. ThingsBoard versteht ihn aber als Einstieg zum Ausprobieren, und die Tarife können sich ändern – der aktuelle Free-Tarif gilt für Konten ab dem 20. Januar 2026, ältere Konten laufen in den bisherigen Tarifen mit anderen Grenzen. **Kündigen löscht das Konto mit allen Geräten, Dashboards und Daten endgültig.**

Die Angaben in diesem Abschnitt entsprechen dem Stand September 2026. Deine tatsächlichen Grenzen zeigt ThingsBoard unter *Plan and billing*, maßgeblich ist die [Tarifübersicht von ThingsBoard](https://thingsboard.io/docs/paas/reference/subscriptions/).

## Wie stelle ich sicher, im Free-Plan zu bleiben?

Die Bridge allein bleibt mit 2 Speichern sicher im Free-Plan. Knapp wird es erst durch das, was du in ThingsBoard **selbst dazubaust** – Regelketten, berechnete Felder, Aggregationen. Ein einziges falsch eingestelltes Feld kann das Monatskontingent in wenigen Stunden aufbrauchen. Dieses Kapitel fasst zusammen, worauf es ankommt.

### Das Prinzip: Speichertage

Die engste Grenze sind die **Datenpunkt-Speichertage** (Free: 30 Mio. pro Monat):

```text
Speichertage = gespeicherte Datenpunkte × Aufbewahrungsdauer (TTL) in Tagen
```

Drei Folgen daraus:

- **Gezählt wird beim Speichern.** Jeder Wert wird im Moment des Schreibens sofort mit seiner vollen TTL verbucht. Daten nachträglich zu löschen, senkt den Zähler **nicht**.
- **Die TTL ist der Hebel.** Derselbe Wert kostet mit 2 Tagen TTL 15-mal weniger als mit 30 Tagen und 180-mal weniger als mit 365 Tagen.
- **Transport und Speicher werden getrennt gezählt.** Was ThingsBoard selbst berechnet (berechnete Felder, Aggregationen), taucht bei den Transport-Datenpunkten gar nicht auf – nur bei den Speichertagen. Ein unauffälliger Transport-Zähler heißt also nicht, dass alles in Ordnung ist.

### Was passiert, wenn das Limit erreicht ist

- ThingsBoard **deaktiviert das Speichern** von Zeitreihen für den Rest des Abrechnungszeitraums (bis zu einem Monat).
- Die Bridge sendet weiter, ThingsBoard **nimmt die Werte an, speichert sie aber nicht** – die Diagramme enden, die Transport-Zähler laufen weiter.
- Im Free-Plan gibt es **keine Warn-E-Mail** (E-Mails sind dort deaktiviert). Du merkst es erst an leeren Diagrammen.
- Einen Storage Pack zum Nachkaufen gibt es im Free-Plan nicht. Es bleibt nur Warten oder vorübergehend ein bezahlter Plan (siehe unten).

### Checkliste: diese Einstellungen prüfen

**1. Rohdaten der Bridge – Regelkette**
*Rule chains → Root Rule Chain* → Knoten **Save Time Series** → *Advanced settings* → **Default TTL** = `2592000` (30 Tage, in Sekunden).

**2. Jedes berechnete Feld mit Zeitreihen-Ausgabe**
Im Bereich *Output* **Custom TTL** bewusst setzen. `ttl: 0` (keine eigene TTL) nicht verwenden – das hat in der Praxis zu einer Verbuchung mit rund 2.500 Tagen pro Datenpunkt geführt. Faustregel:

| Art des Werts | Beispiel | TTL | Sekunden |
|---|---|---|---|
| Hilfswert, den nur eine Auswertung liest | Regelgüte-Bins | 2 Tage | `172800` |
| Minutenwert, der nur kurz interessiert | Batterieleistung | 2 Tage | `172800` |
| Rohdaten | Leistungen, Ladestand | 30 Tage | `2592000` |
| Stunden- und Tageswerte | Energie pro Stunde, Tagesgüte | 365 Tage | `31536000` |

Stunden- und Tageswerte kosten auch mit 365 Tagen wenig, weil es nur 24 bzw. 1 Wert pro Tag sind. Teuer sind lange TTLs nur bei Werten, die **jede Minute** entstehen.

**3. Aggregationen (Entity Aggregation)**
**`produceIntermediateResult` ausschalten.** Sonst schreibt ThingsBoard bei jedem neuen Eingangswert ein Zwischenergebnis mit allen Kennzahlen – mit der langen TTL der Statistik. Das war im Test der größte Kostentreiber. Den laufenden Wert (z. B. „Regelgüte heute“) zeigst du stattdessen mit einem Widget an, das beim Anzeigen selbst aggregiert (eigenes Zeitfenster + Aggregation). Das kostet keine Speichertage.

**4. Nur speichern, was du als Verlauf brauchst**
Werte, die nur als aktuelle Kachel erscheinen, mit `saveTimeSeries: false` und `saveLatest: true` anlegen. Und: keine Werte doppelt ablegen, die sich aus anderen ergeben (z. B. eine „Regelabweichung“, die identisch mit `gridPower` ist).

**5. Bedenke die Auslöser**
Ein berechnetes Feld rechnet neu, sobald **irgendeines** seiner Argumente einen neuen Wert bekommt. Liest ein Feld Werte von drei Geräten (z. B. Netz und zwei Speicher), läuft es **dreimal pro Minute** – und jeder Lauf wird gespeichert. Bei solchen Feldern ist eine kurze TTL besonders wichtig.

### Richtwerte zum Vergleichen

Im **API-Usage-Dashboard** zeigt das Diagramm „Speichertage stündliche Aktivität“ den Verbrauch pro Stunde. Mit 2 Speichern, Netz-Gerät und den oben genannten Einstellungen:

| Quelle | Speichertage pro Stunde |
|---|---|
| Rohdaten der Bridge (900 Datenpunkte × 30 Tage) | 27.000 |
| Batterieleistung, 2 Felder (2 Tage) | 240 |
| Regelgüte-Bins (bis 3 Läufe pro Minute, 2 Tage) | bis 2.500 |
| Stündliche Energiewerte, 2 × 5 Kennzahlen (365 Tage) | 3.650 |
| **Gesamt** | **ca. 32.000 – 33.500** |

Das ergibt rund **24 Mio. pro Monat** – etwa 20 % Reserve zum Free-Limit. Die Obergrenze pro Stunde, um im Free-Plan zu bleiben: **30 Mio. ÷ 744 Stunden ≈ 40.000**.

**Nach jeder Änderung** an Regelketten, berechneten Feldern oder Aggregationen eine volle Stunde abwarten und diesen Wert prüfen. Liegt er deutlich über 40.000, sofort nachsehen – nicht erst am Monatsende.

### Wenn es doch passiert ist

1. **Ursache beheben**, solange ohnehin nichts gespeichert wird (TTL, Zwischenergebnisse, doppelte Werte – siehe Checkliste).
2. **Entweder warten** bis zum nächsten Abrechnungszeitraum (siehe *Plan and billing*) und die Werte bis dahin in [ThingSpeak](thingspeak.md) sammeln,
3. **oder einen Monat eine bezahlte Stufe** (Prototype) buchen: Die Sperre ist sofort aufgehoben, und du kannst die Korrektur direkt am Stundenwert prüfen. Danach über **„Update plan“ → Free** zurückwechseln – **nicht** über „Cancel subscription“, das löscht das Konto mit allen Daten. Eine Erstattung für den angebrochenen Monat gibt es nicht.
4. **Lücke nachholen:** Die Werte der gesperrten Zeit liegen in ThingSpeak und lassen sich mit Originalzeitstempel an ThingsBoard nachsenden. Dabei jede Minute **einzeln** senden – Listen mit mehreren Minuten in einer Anfrage hat ThingsBoard im Test mit HTTP 500 abgelehnt. Berechnete Felder reagieren auch auf nachgeholte Werte und stempeln ihre Ergebnisse mit der aktuellen Uhrzeit; die Stundenwerte der laufenden Stunde werden dadurch verfälscht.

## Eigener ThingsBoard-Server

ThingsBoard gibt es als **Community Edition** kostenlos und quelloffen zum Selbstbetrieb, ohne Grenzen bei Geräten und Datenpunkten und mit einer Aufbewahrungsdauer, die du selbst festlegst. Läuft sie z. B. als Docker-Container auf deinem NAS, bleiben alle Daten in deinem Heimnetz – und die Verläufe so lange, wie dein Speicherplatz reicht.

Im Proxy trägst du dann nur die Adresse deines Servers ein, z. B. `http://nas:8080`. Alles andere ist gleich: Geräte anlegen, Tokens kopieren, eintragen.

Die Installation der Community Edition selbst beschreibt ThingsBoard in seiner [Installationsanleitung](https://thingsboard.io/docs/user-guide/install/installation-options/). Rechne mit etwas Arbeitsspeicher – ThingsBoard ist deutlich schwerer als der Proxy.

## Betreiber und Datenschutz

Dieser Abschnitt betrifft nur die ThingsBoard **Cloud**. Beim eigenen Server bleiben die Daten bei dir.

**Betreiber:** Vertragspartner der ThingsBoard Cloud ist ThingsBoard, Inc., ein Unternehmen mit Sitz in den USA.

**Speicherort:** Bei der Cloud-Region Europa (`eu.thingsboard.cloud`) werden die Daten im Rechenzentrum in Frankfurt gespeichert. Das ist ein Unterschied zu ThingSpeak, wo die Daten in den USA liegen können.

**Rechtlicher Rahmen:** Weil der Betreiber ein US-Unternehmen ist, kann er trotz EU-Speicherort US-Recht unterliegen, etwa dem CLOUD Act. Laut Nutzungsbedingungen bist du selbst dafür verantwortlich, dass deine Nutzung mit der DSGVO vereinbar ist. Details stehen in den [Nutzungsbedingungen der EU Cloud](https://thingsboard.io/products/paas/eu/terms-of-use/).

**Was übertragen wird:** Nur Leistungswerte, Ladestände, die Zellspannung, auf Wunsch die Ladegrenzen und Zeitstempel – keine Namen, Adressen, Geräte-Seriennummern oder IP-Adressen deiner Geräte. Die Gerätenamen in ThingsBoard vergibst du selbst. Ganz belanglos sind solche Verläufe trotzdem nicht: Am Hausverbrauch über den Tag lässt sich zum Beispiel ablesen, wann jemand zu Hause ist.

**Empfehlung:** Dashboards nicht öffentlich freigeben. Wer seine Daten nicht außer Haus geben möchte, nimmt einen eigenen Server oder lässt den Upload einfach aus.

Stand dieser Angaben: September 2026. Maßgeblich sind die aktuellen Seiten von ThingsBoard.

## Meldungen im Log

Beim Start und nach jedem Speichern zeigt der Proxy, was hochgeladen wird:

```text
[bridge] aktiv: ThingsBoard (Hub 0, Hub 1, Netz; je Hub: electricLevel, solarInputPower, ...)
```

Sind ThingSpeak und ThingsBoard aus, steht dort `[bridge] inaktiv - keine Abfragen`.

Im Normalbetrieb schreibt der Proxy pro Minute und Gerät eine Zeile:

```text
[thingsboard] Hub 0 2026-09-29T16:13:00Z gesendet (7 Werte; heute 20.160 Datenpunkte in 2.880 Nachrichten)
[thingsboard] Netz 2026-09-29T16:13:00Z gesendet (1 Wert; heute 20.161 Datenpunkte in 2.881 Nachrichten)
```

Mit Sollwert-Attribut zusätzlich, nur bei Änderung: `[thingsboard] Netz: Attribut setpoint = 0 gesendet`.

Der Tageszähler zählt alle erfolgreich an ThingsBoard gesendeten Datenpunkte seit Mitternacht (Ortszeit des Proxys). Er beginnt nach einem Neustart des Proxys bei null.

Ohne offenes Dashboard kommen davor zwei Zeilen dazu. Sie gelten für ThingSpeak und ThingsBoard gemeinsam:

```text
[bridge] kein Dashboard offen - eigene Abfrage status_api (wecken)
[bridge] eigene Abfrage status_api (frischer Stand)
```

Ist ein Speicher offline, steht dort:

```text
[thingsboard] Hub 1 2026-09-29T16:13:00Z: keine Daten (offline oder nicht geliefert)
```

Mit `-q` oder `-s` fallen diese Zeilen weg. Fehler erscheinen immer:

```text
[thingsboard] Hub 0 2026-09-29T16:13:00Z: verworfen (HTTP 401)
[bridge] Shelly nicht erreichbar: ...
```

## Fehlersuche

**`/thingsboard` meldet 404 bzw. die Startmeldung sagt „nicht verfuegbar“.**
`ts_bridge.py` liegt nicht neben `zendure_proxy.py`. Bei der exe: Die Datei muss beim Bauen im selben Ordner liegen, sonst baut PyInstaller ohne Cloud-Upload.

**„ThingsBoard lehnt das Token ab (HTTP 401)“ beim Speichern.**
Das Token ist falsch oder gehört zu einem anderen Server. Beim Gerät erneut „Copy access token“ nutzen und prüfen, ob die Server-Adresse stimmt (EU-Cloud: `eu.thingsboard.cloud`, nicht `thingsboard.cloud`).

**Fehlermeldung mit `SSL` oder `WRONG_VERSION_NUMBER`.**
Die Adresse beginnt mit `https://`, der Server spricht aber nur `http://` – typisch bei einem eigenen Server. Adresse mit `http://` eintragen. Ohne Angabe ergänzt der Proxy automatisch `https://`.

**Regelmäßig „verworfen (HTTP 429)“ im Log.**
Das Monatskontingent oder eine Ratenbegrenzung ist erreicht. Unter *Plan and billing* nachsehen. Bei 3 Speichern im Free-Tarif ist der Spielraum knapp.

**`outputHomePower`, `gridInputPower`, `packInputPower` und `outputPackPower` fehlen.**
Auf dem Dashboard-Shelly läuft noch zendash_watch vor 3.5.0. Das Script aktualisieren, zum Beispiel mit dem [Configurator](../Multiconfigurator/readme.md).

**ThingsBoard meldet, ein Limit sei erreicht, oder die Diagramme enden plötzlich.**
Siehe [Wie stelle ich sicher, im Free-Plan zu bleiben?](#wie-stelle-ich-sicher-im-free-plan-zu-bleiben). Im API-Usage-Dashboard nachsehen, welches Limit betroffen ist und wie hoch der Verbrauch ist, und mit dem Tageszähler im Log vergleichen. Liegt ThingsBoard deutlich darüber, schreibt noch etwas anderes in dein Konto, z. B. ein zweiter Proxy mit denselben Tokens (PC und NAS gleichzeitig), eine Home-Assistant-Integration oder eigene Regeln bzw. berechnete Felder, die zusätzliche Zeitreihen speichern. Die Bridge selbst schreibt nur an drei Stellen: einmal pro Minute die Telemetrie jedes Geräts, beim Speichern auf `/thingsboard` ein Test-Attribut pro geändertem Token und, wenn eingeschaltet, das Attribut `setpoint` beim Gerät „Netz“ bei jeder Änderung.

**ThingSpeak ist aus, trotzdem fragt der Proxy den Shelly ab.**
Das ist richtig, solange ThingsBoard aktiv ist. Beide Ziele nutzen dieselben Abfragen. Erst wenn beide aus sind, fragt der Proxy nichts mehr ab.

## Downloads

Welche Dateien du brauchst, hängt davon ab, wie der Proxy bei dir läuft. Der Upload selbst steckt in `ts_bridge.py`.

**Proxy mit Cloud-Upload** – eine Variante wählen:

| Variante | Was du herunterlädst | `ts_bridge.py` |
|---|---|---|
| Fertiges Programm (Windows, Mac mit Apple Silicon) | `zendure_proxy-windows.exe` bzw. `zendure_proxy-macos` aus dem [neuesten Release](https://github.com/surfer1264/Zendure-Stuff/releases/latest) | schon eingebaut |
| Home Assistant App | Installation siehe [Home-Assistant-App](HA_zendure_proxy/INSTALLATION.md) | schon eingebaut |
| Python-Script | [`zendure_proxy.py`](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py), [`zendure-dashboard-neu.html`](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure-dashboard-neu.html) und [`ts_bridge.py`](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/ts_bridge.py), alle drei in denselben Ordner | separat, siehe links |

**Vorlagen für die Regelgüte** (optional, siehe [Vorlagen: Regelgüte](#vorlagen-regelgüte)), in dieser Reihenfolge importieren:

1. [`regelgüte_echtzeit-klassifizierung.json`](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/thingsboard/regelg%C3%BCte_echtzeit-klassifizierung.json) – berechnetes Feld, Echtzeit-Klassifizierung
2. [`tägliche_regelgüte-statistik_shelly.json`](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/thingsboard/t%C3%A4gliche_regelg%C3%BCte-statistik_shelly.json) – berechnetes Feld, Tagesstatistik
3. [`regelgüte.json`](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/thingsboard/regelg%C3%BCte.json) – Dashboard „Regelgüte“

Die Links öffnen die Datei als Text im Browser. Zum Speichern: Rechtsklick auf den Link → **„Link speichern unter …“** (je nach Browser „Ziel speichern unter …“). Achte darauf, dass die Endung `.json` bzw. `.py` bleibt und nicht `.txt` angehängt wird.

Nicht herunterladen musst du `zendure_thingsboard_config.json`: Die legt der Proxy beim ersten Speichern auf `/thingsboard` selbst an. Sie enthält deine Access Tokens, gib sie nicht weiter.
