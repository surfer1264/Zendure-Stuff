# Konzept: Preissteuerung – die nächsten Schritte

Stand 21.12.2026, Dashboard und Proxy 8.8.0. Die Seite beschreibt, wie der Proxy den Akku nach Strompreis steuert und was noch offen ist. Arbeitspapier, nicht Teil der Nutzer-Doku (auf der Doku-Seite ausgeschlossen über `konzept_*.md`).

**Geltungsbereich:** Das Modell bis 8.7.3 ist ein reines AC-Preislademodell. Es gilt nur für AC-Lader, die ausschließlich aus dem Netz laden, ohne Dachanlage und ohne PV-Überschuss. Für Speicher mit Überschuss oder eigenen Modulen muss ein PV-Prognosemodell eingebunden werden. Vorüberlegung dazu im Abschnitt „Ladequelle“ (zurückgestellt). Ein Hinweis darauf steht in der Nutzer-Doku (`dashboard*.md`, Abschnitt Strompreis).

## Wo wir stehen

| Version | Schritt | Stand |
|---|---|---|
| 8.2.0–8.3.1 | Preise holen und anzeigen, Endpreis, Ersatzquelle SMARD | fertig |
| 8.4.0 | „Entscheidung erklären“ zum Kopieren | fertig |
| 8.5.0 | Feste Preisgrenzen oder Rechnung, Rechnung im Proxy (`plan_day`) | fertig |
| 8.6.0/8.6.1 | **Probelauf:** Entscheidung live alle 30 s, Grund, Abgleich mit dem Zeitplan, Log und `zendure_preise_probelauf.json`; Schalter „Schalten“ ohne Funktion | fertig |
| 8.7.0 | Echter Ladestand ab jetzt (3b), über Mitternacht (3c), Wirkungsgrad leer = 81 % | fertig |
| 8.7.1 | Teilladung: lohnt die volle Menge nicht, die Menge mit dem größten Gewinn | fertig |
| 8.7.2 | Fehler aus dem Probelauf: vor dem Laden nur entladen über Ladepreis ÷ Wirkungsgrad + Verschleiß; Entscheidung gilt für die ganze Viertelstunde | fertig |
| 8.7.3 | Laden von heute über Mitternacht; Block von morgen rückt in den billigeren Abend vor; Probelauf-Log nur bei anderer Handlung | fertig |
| 8.7.4/8.7.5 | Endpreis vorausgewählt; Entscheidungslog als Datei | fertig |
| 8.8.0 | **Schalten:** laden, entladen und warten werden umgesetzt, Pause bei Eingriff von Hand (Schritte 4 und 5) | gebaut, Test am Gerät offen |

Grundsätze, die bleiben:

- Der Proxy schreibt nie selbst in die KVS des Shelly. Geschaltet wird nur über den Zeitplan, der das heute schon sicher kann (Bestätigung, Hand-Erkennung, Wiederholungen).
- „Schalten“ ist ab Werk aus.
- Im Preismodus gibt es nur laden, entladen, warten (entschieden 20.12.). Fehlt etwas (Preis, Aufschlag, Gerätedaten, Ladestand), gilt bei Ladequelle „Netz“ warten: Eine wirtschaftliche Entscheidung ist nicht möglich. Für „Sonne/Überschuss“ wäre es Nulleinspeisung (siehe Ladequelle, zurückgestellt).

## Schritt 3b: echter Ladestand im Probelauf (8.7.0, gebaut)

**Warum:** Heute nimmt die Rechnung ohne Laden aus dem Netz an, dass der Akku halb voll ist. Beispiel aus dem Test: angenommen 11 Viertelstunden Entladen, wirklich (51 % − 45 % Reserve) × 5,4 kWh = 0,32 kWh, also etwa 3 Viertelstunden.

**Was:**

- SoC je Gerät mitlesen. `status_api` rufen Dashboard und Zeitplan ohnehin ab, der Proxy liest mit wie bei `config_api`.
- Nutzbare Ladung jetzt = Kapazität × (SoC − Reserve) × Wirkungsgrad.
- Rechnung ab der laufenden Viertelstunde bis zum nächsten Laden statt für den ganzen Tag ab 00:00. Entladen wird in den teuersten Viertelstunden, für die die echte Ladung reicht.
- Die Vorschau im Diagramm rechnet die restlichen Stunden von heute genauso, damit Probelauf und Vorschau zusammenpassen. Vergangene Viertelstunden werden nur noch angezeigt.
- Kein SoC da: warten, wie bei fehlenden Gerätedaten (ab 8.7.3; vorher normal).

**Offen:**

- Die Kapazität kennt der Proxy nur für alle Geräte zusammen. Reicht der Mittelwert der SoC, oder braucht es die Kapazität je Gerät als Einstellung?
- Solarstrom lädt den Akku tagsüber nach. Ohne Prognose unterschätzt die Rechnung die Ladung am Abend. Vorschlag: vorerst so lassen und in der Erklärung nennen.

**So gebaut (8.7.0):** Mittelwert der SoC über die Geräte, wie beim Hub. Solarstrom steht in der Erklärung unter „Nicht berücksichtigt“. Ladestand aus `status_api` (mitgelesen, sonst `bg=read` alle 2 min, nach 10 min veraltet → normal). Die echte Ladung von jetzt gilt bis zum nächsten Laden, auch über Mitternacht (nachts lädt keine Sonne nach). Nur wenn bis morgen 24:00 gar nicht geladen wird, wird um Mitternacht geschnitten und morgen gilt der Akku als halb voll (Solar unbekannt). Bei gleich teuren Viertelstunden gewinnt jetzt immer die laufende, der Grund „Gleichstand“ kommt daher kaum noch vor.

## Schritt 3c: über Mitternacht rechnen (8.7.0, gebaut)

**Warum:** Heute rechnet jeder Tag für sich. Billiger Strom um 23:00 für den teuren Morgen danach fällt durch das Raster.

**Was:** Sobald die Preise für morgen da sind (ab etwa 13:30), heute und morgen als eine Zeitreihe ab jetzt rechnen. Vorher nur bis 24:00.

Lässt sich mit Schritt 3b zusammen bauen, weil beide „ab jetzt“ rechnen.

## Probelauf auswerten

- 1–2 Wochen bei den Testern aus Diskussion #190, am besten mit dynamischem Tarif.
- Prüfen anhand von Log und „Entscheidung erklären“ → Kopieren:
  - Passen die Entscheidungen zu dem, was man selbst tun würde?
  - Wie oft wechselt es? Springt es innerhalb einer Viertelstunde (Hinweis auf fehlende oder wechselnde Daten)?
  - Wie oft weicht der Preis von einem Zeitplan-Fenster ab?
- Beim Lesen beachten: Der Probelauf schaltet nicht, der Ladestand steigt nach „würde laden“ also nicht. Die Rechnung will danach immer wieder ab jetzt laden, das Ladefenster wandert (19.12.: 05:45, 06:45, 07:00). Wechsel nach dem ersten „würde laden“ sind daher nicht aussagekräftig.
- Grenze behoben (8.7.3): Lohnt morgen das Laden ab 00:00, rückt der Block in den heutigen Abend vor, solange die Viertelstunde davor billiger ist als seine letzte. Menge gleich, nur die Lage ändert sich. Vergleich mit der letzten Viertelstunde, nicht mit dem Durchschnitt (der könnte verschlechtern), und nur bei „billiger“, damit gleiche Preise nicht hin- und herspringen.
- Knappe Gewinne beobachten: Am 19.12. lohnte Laden für 32,0 ct bei höchstens sinnvollen 32,6 ct, Teilladung 0,9 kWh, zusammen etwa 0,5 ct am Tag, mit Verschleiß 0 ct. Falls das häufig ist: Mindestabstand zwischen Ladepreis und höchstem sinnvollem Ladepreis (z. B. 2 ct) erwägen.
- Optional: Tagesbilanz im Log (wie viel wäre geladen, entladen, gespart worden). Nur sinnvoll mit echtem Ladestand.

## Vor dem Schalten festlegen

| Frage | Vorschlag | Stand |
|---|---|---|
| Vorrang | **Entweder Preis oder Zeitplan, wie ein Umschalter.** Mit „Nach Preis steuern“ ruhen alle Zeitplan-Fenster (auch Sonnenfenster), der Preis steuert den ganzen Tag. Aus: Zeitplan wie bisher. Kalibrierung und Kälte-Weckruf bleiben vorrangig (Schutz der Akkus), Vorschlag | entschieden 20.12., im Probelauf ab 8.7.3 |
| Schalter | „Schalten“ getrennt von „Nach Preis steuern“, ab Werk aus | eingebaut, wirkt ab 8.8.0 |
| Rückfall | ohne Preis, Aufschlag, Gerätedaten oder Ladestand: **warten** (keine wirtschaftliche Entscheidung möglich). Bei Ladequelle „Sonne/Überschuss“: **Nulleinspeisung** | Netz: entschieden 20.12., im Probelauf ab 8.7.3. Sonne: zurückgestellt (braucht PV-Prognose) |
| Ladequelle | Einstellung „Netz“ oder „Sonne/Überschuss“ | zurückgestellt (braucht PV-Prognose), bis dahin gilt nur „Netz“ |
| Geräte | alle, die der Watchdog überwacht (`watch: true`). Die Zeitplan-Liste „ausgenommen“ gilt **nicht** | entschieden 21.12. |
| Hand-Eingriff | pausiert den Preisplan für **alle** Geräte bis zum nächsten Wechsel des Preisplans, früher mit dem Knopf „Preisplan fortsetzen“ (siehe unten) | entschieden 21.12. |
| Ladeleistung | ein Wert für alle, im Verhältnis der Höchstleistungen aufgeteilt, leer = Maximum | entschieden 21.12. |
| Proxy fällt aus | Ein laufendes Laden oder Warten bleibt in den KVS stehen. Laden endet bei vollem Akku (Auto-Stop in zendash), Entladen an der Reserve, Warten kostet nur Ersparnis | Lebenszeichen zurückgestellt 21.12., bis es Ausfälle gibt. Dadurch keine Änderung an den Shelly-Scripten |

## Ladequelle: Netz oder Sonne/Überschuss (zurückgestellt)

**Stand 20.12.:** Bleibt als Vorüberlegung stehen, wird nicht gebaut. Für Speicher mit Überschuss oder eigenen Modulen braucht die Rechnung zuerst ein PV-Prognosemodell (siehe „Später“). Erst damit lassen sich Ladefenster aus dem Netz und Laden mit Sonne sinnvoll gegeneinander abwägen. Die Versionsangaben „8.8.0“ unten sind daher nur Platzhalter.

**Warum:** Die Rechnung bis 8.7.3 nimmt an, dass jede kWh im Akku zum Netzpreis gekauft wurde. Das passt nur für reine AC-Lader mit Börsentarif. Lädt der Akku Überschuss von einer Dachanlage (AC-Lader) oder direkt von eigenen Modulen (PV-Lader), kostet die kWh im Akku praktisch nichts. Entladen lohnt dann fast immer, und ein Rückfall auf warten kostet Geld.

**Entschieden (20.12.):**

| | Netz (Typ A) | Sonne/Überschuss (Typ B und C) |
|---|---|---|
| Kosten einer kWh im Akku | Ladepreis | 0 ct (B und C vorerst gleich, ohne Einspeisevergütung) |
| Preisladen (aus dem Netz, Betriebsart `charge`) | ja, wie bisher | nein (vorerst) |
| Anderes Laden (Überschuss, Module) | gibt es nicht | geschieht von selbst, bei entladen und bei warten |
| Handlungen | laden, entladen, warten | entladen, warten |
| Fehlen Daten | warten | Nulleinspeisung |

Geprüft: Warten (Zeitplan „gesperrt“, `dischargeAllowed: false`) sperrt im Controller nur das Entladen, Laden bleibt unberührt (`gesamtdoku.md`, Kapitel Gewichte). Bei „Sonne“ lädt der Akku also auch beim Warten weiter mit Überschuss.

**Regel bei „Sonne“:**

- Tagsüber (Sonnenaufgang bis Sonnenuntergang): entladen (Nulleinspeisung). Gibt es Überschuss, lädt der Akku ohnehin.
- Nachts bis zum nächsten Sonnenaufgang: Ist „Akku für teure Stunden aufheben“ (`sparen`) aus, immer entladen. Ist es an, rechnet die vorhandene Rechnung: echte Ladung jetzt × Wirkungsgrad, entladen in den teuersten Viertelstunden, für die sie reicht, sonst warten. Reicht die Ladung für die ganze Nacht, wird nie gewartet.
- Feste Entladegrenze (`entlade_min_ct`) gilt nachts wie bei „Netz“.
- Verschleiß zählt nicht: Bis zum Sonnenaufgang wird dieselbe Menge entladen, es geht nur um die Lage.
- Nach dem nächsten Sonnenaufgang plant die Rechnung nicht (die Ladung am Abend ist ohne Prognose unbekannt). Die Vorschau zeigt dort „Sonne“.
- Ist es tagsüber, gilt für die Vorschau der kommenden Nacht der Ladestand von jetzt (die Sonne kann noch nachladen; im Text nennen).

**Einbau (Vorschlag):**

- `PLAN_FIELDS`: neues Feld `("sonne", "b", None, None, False)`. Aus = Netz, also wie bisher. Kein neuer Feldtyp, kein Umbau alter Einstellungen.
- Seite: unter Einstellungen → Akku die Auswahl „Ladequelle: Netz / Sonne oder Überschuss“. Bei „Sonne“ sind „Aus dem Netz laden“, Ladepreis-Grenze und Verschleiß ausgegraut, mit Hinweis.
- `plan_now`: Bei `sonne` kein Laden (`cr` leer, Ladegrenze ignoriert). Die Viertelstunden von Sonnenaufgang bis Sonnenuntergang bekommen die Klasse `s` (entladen, Sonne). Der Abschnitt der Rechnung endet am nächsten Sonnenaufgang statt am nächsten Laden oder an morgen 24:00. Danach keine Klasse.
- Sonnenzeiten: aus dem Zeitplan (`win_sun`, Standort des Shelly). Ohne Standort gelten die Ersatzzeiten 06:00 und 18:00, Hinweis auf der Seite. `preise.start` bekommt dafür eine Funktion wie `zeitplan_jetzt`.
- `probe_decide`: Klasse `s` ergibt `act "d"` mit Grund `sun`. Rückfallgründe (`RUECK`) ergeben bei `sonne` `act "d"` statt `"h"`.
- Fehlen die Preise für morgen und die Nacht geht über Mitternacht: rechnen bis 24:00 mit der ganzen Ladung (entlädt eher zu früh als zu spät). Kommt selten vor, die Preise für morgen sind ab etwa 13:30 da.
- Tests in `test_preise_probe.py`: tagsüber entladen; Nacht reicht → nie warten; Nacht reicht nicht → teuerste Viertelstunden; Rückfall → entladen; `sparen` aus → immer entladen; `netz_laden` bei Sonne ohne Wirkung; ohne Standort Ersatzzeiten.
- Texte DE/EN/FR, Diagnose „Entscheidung erklären“, Hilfe, Doku `dashboard*.md`, Changelog 8.8.0.

**Offen, später:**

- Einspeisevergütung als Wert einer kWh im Akku (unterscheidet B von C bei Volleinspeisung).
- Preisladen auch bei „Sonne“ (Winter), erst mit Solarprognose oder Monatsschalter, sonst fehlt mittags der Platz für den Strom vom Dach.
- Sonnenaufgang als Ende der Nacht ist grob: Morgens deckt die Sonne das Haus oft erst 1–2 h später. Eventuell Versatz wie beim Sonnenfenster (±60 min).

## Schalten (Schritte 4 und 5, zusammen ab 8.8.0)

Laden und Warten kommen gemeinsam, weil der Preis sonst nur halb steuert. Beschlossen am 21.12.

**Ablauf**

- `preise.steuerung()` liefert die Betriebsart, `zeitplan.tick()` setzt sie um: laden = `charge`, entladen = `zero`, warten = `locked`. Das ist derselbe Weg wie für ein Fenster, mit Bestätigung, Wiederholung und 1,5 s Pause zwischen den Geräten.
- Zwischen Laden und Entladen liegt eine Minute Standby. Eine Prüfung „sind alle gesperrt?“ ist nicht nötig: Der Regler rechnet ladende Geräte heraus, manuelles Laden wird nie über die anderen Akkus ausgeglichen.
- Kalibrierung und Kälte-Weckruf gehen auf ihrem Gerät vor, die anderen folgen weiter dem Preis.
- Die Ladeleistung wird auf alle überwachten Geräte verteilt, auch wenn eines gerade kalibriert oder voll ist. Die anderen übernehmen seinen Anteil nicht (3000 W auf 800 + 2400: 750 + 2250 W).
- Fehlt der Ladestand mitten in der Viertelstunde, gilt die Entscheidung bis zur nächsten, danach warten.
- Nach einem Proxy-Neustart gilt die aktuelle Entscheidung sofort. Fehlen dann noch Daten, bleibt bis zur nächsten Viertelstunde alles, wie es ist.

**Eingriff von Hand**

- Zählt: Entladen sperren oder freigeben, manuelles Laden starten oder beenden, Fix-Leistung ändern, auch aus Home Assistant.
- Zählt nicht: voller Akku, Spannungssperre, Kalibrierung, Kälte-Weckruf, Gerät offline, geänderte Reserve.
- Folge: Der Preisplan pausiert für alle Geräte, die Zeitplan-Fenster ruhen weiter. Das geänderte Gerät bleibt, wie es ist. Die anderen: Laden beenden, Entladen freigeben.
- Die Pause endet von selbst, sobald der Preis eine andere Handlung will als beim Eingriff (z. B. laden → entladen), früher mit dem Knopf „Preisplan fortsetzen“ auf `/preise`. So legt eine vergessene Pause die Steuerung nicht tagelang still. Warten nur wegen fehlender Daten beendet sie nicht. Vor dem Laden liegt auch hier eine Minute Standby. Die Pause ist gespeichert und übersteht einen Neustart.
- Hinweis „Preisplan pausiert, von Hand geändert“ auf `/preise`, `/zeitplan` und in jeder Gerätekarte.

**Ausschalten** („Schalten“ oder „Nach Preis steuern“ aus): Laden beenden, Entladen freigeben (Spannungssperre beachten), danach gilt wieder der Zeitplan.

**Beim Bauen festgelegt**

- Wurde von Hand das Laden beendet, wird auch dieses Gerät freigegeben. Die Sperre danach stammt aus dem Vorzustand (Warten), nicht von Hand, und bliebe sonst unbemerkt stehen.
- Ein voller Akku wartet wie jeder andere. Der Zeitplan gibt ihn frei, damit Solarstrom durchkommt. Das passt nicht zum reinen AC-Lader.
- Ein bis 8.7.5 gesetztes „Schalten“ wird beim Update ausgeschaltet, weil es damals ohne Funktion war.

**Offen**

- Test an echten Geräten.
- Ist eines von mehreren Geräten offline, fehlt sein Ladestand, und nach 10 min warten alle. Alternative: ohne das fehlende Gerät weiterrechnen.

## Später

- Solarprognose in die Rechnung. Voraussetzung für Speicher mit Dachanlage oder eigenen Modulen (Abschnitt „Ladequelle“).
- Einspeisung bei negativen Preisen stoppen (in 8.2.0 bewusst gestrichen, wieder ansehen, wenn Schalten läuft).
- Feste Grenzen und Rechnung mischen, z. B. Rechnung mit Notbremse „nie über X ct laden“.

## Reihenfolge

1. ~~Echter Ladestand und Rechnung ab jetzt, zusammen mit Mitternacht (3b + 3c).~~ Fertig.
2. ~~Offene Fragen im Abschnitt „Vor dem Schalten festlegen“ entscheiden.~~ Entschieden 21.12.
3. ~~Laden und Warten scharf.~~ Gebaut in 8.8.0.
4. Test an echten Geräten, Probelauf-Log und Schalt-Log vergleichen.
5. Absicherung gegen Proxy-Ausfall nur, wenn es Ausfälle gibt (`konzept_proxy_lebenszeichen.md`).

Jede Stufe einzeln: lokal bauen, Tests, Doku DE/EN/FR, Changelog, Release erst nach Freigabe.
