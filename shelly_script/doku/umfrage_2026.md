<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# Umfrage 2026: Fragen und Antworten

[← zurück zur Startseite](../readme.md) · [Was die Suite kann](szscs.md) · [Voraussetzungen und kompatible Geräte](kompatible_geraete.md)

61 Personen haben vom 27. bis 31. Dezember 2026 geantwortet: **40 nutzen die Suite, 21 noch nicht**. Hier stehen ihre Wünsche und der häufigste Hinderungsgrund, nach Themen gebündelt, jeweils mit Analyse, möglicher Lösung und Empfehlung. Danke an alle, die mitgemacht haben!

**So ist die Seite zu lesen:**

- Zitate stehen im Wortlaut, ohne Namen.
- **Nutzen** und **Aufwand** sind Schätzungen. Aufwand: *klein* = bis etwa ein Tag, *mittel* = mehrere Tage, *groß* = Wochen, meist mit Feldtest.
- Muss der Bedarf erst geklärt werden, ist der Aufwand **unbekannt**.
- **Entscheidung Autor** ist meine aktuelle Entscheidung.
- Die Umfrage ist nicht repräsentativ. Viele Wünsche nennt nur eine Person.

---

## Auf einen Blick

| Nr. | Thema | Nennungen | Nutzen | Aufwand | Empfehlung | Entscheidung Autor |
|---|---|---|---|---|---|---|
| 1 | [Weitere PV-Anlagen anzeigen](#1-kann-das-dashboard-weitere-pv-anlagen-anzeigen) | 3 | mittel | – | auf 9.2.0 aktualisieren | **Erledigt mit 9.2.0** |
| 2 | [Fehlernummern im Dashboard](#2-warum-werden-fehler-wie-14-oder-75-nicht-angezeigt) | 1 | mittel | – | Diagnose oder Zendure-App nutzen | **Teilweise umgesetzt mit 9.4.0**, ohne Deutung der Fehler |
| 3 | [Neustart der Speicher](#3-kann-ich-den-speicher-aus-dem-dashboard-neu-starten) | 1 | gering | lokal nicht möglich | nicht umsetzen | **Keine Umsetzung möglich** |
| 4 | [Mehrere Systeme](#4-kann-ich-zwei-oder-drei-systeme-in-einem-dashboard-sehen) | 1 | unklar | unbekannt | Anforderung klären | **Bedarf klären** |
| 5 | [Android-App](#5-gibt-es-eine-android-app) | 1 | hoch | | Zugriff auf das Dashboard per VPN | **Keine Umsetzung** |
| 6 | [Zeitplan ohne laufenden Proxy](#6-muss-der-proxy-für-zeitplan-und-kalibrierung-immer-laufen) | 2 | hoch | für Nutzer klein | Proxy 24/7 betreiben | **Keine Umsetzung**, keine Alternative zum Proxy 24/7 |
| 7 | [Zeitplan je Gerät](#7-kann-jedes-gerät-einen-eigenen-zeitplan-haben) | 1 | nicht erkennbar | groß | konkretes Problem beschreiben | **Keine Umsetzung** |
| 8 | [Einfachere Updates](#8-geht-das-update-einfacher) | 1 | – | – | **schon vorhanden**: Configurator oder Auto-Update | **Keine weitere Umsetzung** |
| 9 | [Peakshaving](#9-kann-die-suite-lastspitzen-kappen-peakshaving) | 2 | gering | groß | nicht umsetzen | **Derzeit keine Umsetzung geplant** |
| 10 | [Bypass bei wenig Sonne](#10-kann-wenig-solarstrom-direkt-ins-haus-gehen) | 1 | keiner, eher Nachteil | nicht möglich | Entlade-Sperre erhöhen und Zeitplan nutzen | **Keine Umsetzung** |
| 11 | [Home Assistant](#11-bekomme-ich-die-werte-als-entitäten-in-home-assistant) | 1 | mittel | für Nutzer klein bis mittel | vorhandene Vorlage und API nutzen | **Keine weitere Umsetzung** |
| 12 | [E-Auto und Wallbox](#12-wie-verträgt-sich-die-suite-mit-einer-wallbox) | 1 | mittel | für Nutzer klein | Entladen per Automation sperren | **Keine weitere Umsetzung in der Suite** |
| 13 | [Akkudetails](#13-wo-sehe-ich-temperatur-und-zellspannung-der-akkus) | 1 | – | – | auf 9.1.0 aktualisieren | **Erledigt mit 9.1.0** |
| 14 | [Berichtsstatistik](#14-wo-finde-ich-die-berichtsstatistik-im-dashboard) | 1 | – | – | Berichtsstatistik einschalten | **Keine weitere Umsetzung**, erledigt mit 8.10.0 |
| 15 | [Versorgung bei vollen Akkus](#15-was-passiert-wenn-alle-akkus-voll-sind) | 1 | – | – | Einstellung `dynamic` prüfen | **Bereits vorhanden** mit `dynamic` |
| 16 | [Preisplaner je Speicher](#16-kann-der-preisplaner-jeden-speicher-einzeln-begrenzen) | 1 | mittel | mittel | Ladegrenze je Gerät nutzen | **Zurückgestellt** |
| 17 | [Wetter- und PV-Prognose](#17-kann-die-suite-prognosen-für-wetter-und-pv-nutzen) | 1 | mittel | groß | Zeitplan und Entlade-Sperre nutzen | **Zurückgestellt** |
| 18 | [Ältere Geräte (Hyper, Hub)](#18-mein-speicher-kann-kein-zensdk-geht-es-trotzdem) | 13 | hoch | groß | Fremdprojekt [zendure-shelly-suite-addon-mqtt](https://github.com/3IUN/zendure-shelly-suite-addon-mqtt) | **Keine direkte Umsetzung in der Shelly Suite**, aber Anbindung bei Nutzung der Bridge |

---

## Zahlen zur Nutzung

Angaben der **40 Personen**, die die Suite schon nutzen (Stand 31. Dezember 2026). Mehrfachnennungen waren möglich, die Prozentwerte ergeben deshalb zusammen mehr als 100 %.

### Welche Teile der Suite werden genutzt?

![Genutzte Teile der Suite, 40 Nutzer: Controller 40, Watchdog und API 35, Configurator 34, Dashboard 32, Zeitplaner 19, Berichtsstatistik 16, ThingSpeak 4, ThingsBoard 3, Preisplaner 2](../img/umfrage_2026_komponenten.svg)

- **Der Controller läuft bei allen**, Watchdog und API sowie das Dashboard bei mindestens acht von zehn.
- **Den Zeitplaner nutzt knapp die Hälfte**, die Berichtsstatistik vier von zehn.
- **Der Preisplaner** kommt bisher nur zweimal vor.

### Welche Zugangswege werden genutzt?

![Zugangswege, 40 Nutzer: Home Assistant (App) 22, Windows (EXE) 16, Python nativ 10, Synology (App) 2, Mac (Executable) 1](../img/umfrage_2026_zugangswege.svg)

- **Home Assistant** ist der häufigste Weg, 14 Personen nutzen nur diesen.
- **25 Personen nutzen einen Weg, 13 zwei Wege**, zum Beispiel Windows zusammen mit Home Assistant. Zwei Personen haben nichts angegeben.
- „Python nativ“ fasst Windows, Mac, Linux und Raspberry Pi OS zusammen, so stand es in der Umfrage.

---

## Ich nutze die Suite schon

40 Personen, Weiterempfehlung im Schnitt **9,78 von 10**. Rund die Hälfte hat keinen offenen Wunsch, zum Beispiel:

> „Nix, für meine Ansprüche passt es so perfekt!“

---

### Geräte und Anzeige

#### 1. Kann das Dashboard weitere PV-Anlagen anzeigen?

> „Möglichkeit eine dritte externe PV-Anlage einzubinden“
>
> „vielleicht noch eine Schnittstelle für einen 3.shelly (ich weiß man darf nur 1Balkonraftwerk :-) )“
>
> „Anzeige aller PV […]“

**Analyse:** Der Energiefluss konnte bis 9.1 nur **bis zu zwei** Shellys als zusätzliche [Einspeisung](../zendash_watch_API_ZenSDK/dashboard.md#einspeisung-im-energiefluss) abfragen und addiert ihre Werte. Zwei Teilnehmer stießen genau an diese Grenze. Die Regelung ist nicht betroffen, denn sie richtet sich nach dem Smartmeter und berücksichtigt jede Anlage im Haus ohnehin.

**Lösung:** Umgesetzt mit Dashboard-Proxy 9.2.0 (Release 11.44): **bis zu vier** Shellys für die Einspeisung, eingerichtet auf der neuen Seite **Shellys einrichten** (Menü **Ansicht**). Dort findet eine Suche die Shellys im Heimnetz, ein Klick übernimmt sie. Im Energiefluss steht weiter ein gemeinsamer Knoten mit der Summe aller Anlagen.

- **Nutzen:** mittel. Der angezeigte Hausverbrauch stimmt auch bei drei oder vier Anlagen.
- **Aufwand:** erledigt.

**Empfehlung:** Auf Dashboard-Proxy 9.2.0 aktualisieren und die weiteren Shellys unter **Ansicht → Shellys einrichten** eintragen.

**Entscheidung Autor:** Erledigt mit Dashboard-Proxy 9.2.0.

---

#### 2. Warum werden Fehler wie 14 oder 75 nicht angezeigt?

> „Anzeige von Problemen wenn Fehler z.B. Error 14 oder 75 auftreten statt Standby im Dashboard“

**Analyse:** Das Dashboard zeigt, was die Speicher **lokal** in ihrem Report melden. Fehlernummern wie 14 oder 75 sind darin nicht enthalten. Diese Meldungen kommen aus der Zendure-Cloud und erscheinen deshalb nur in der Zendure-App.

**Lösung:** Seit **9.4.0** liest der Dashboard-Proxy zumindest den Fehlerzustand aus der **lokalen Konsole** der Speicher. Er steht je Speicher in der **Diagnose**, unverändert so, wie der Speicher ihn meldet. Nötig ist Netzwerk-Firmware 3.x, Einzelheiten unter [Speicherkonsole](../zendash_watch_API_ZenSDK/dashboard.md#speicherkonsole).

Was die gemeldeten Werte bedeuten, ist nicht dokumentiert. Deshalb fehlt die Interpretation, und das Dashboard zeigt keinen Klartext an. Ob sie den Nummern aus der App entsprechen, ist ebenfalls offen. Eine Abfrage der Cloud widerspräche dem Grundgedanken der Suite, ohne Cloud zu arbeiten.

- **Nutzen:** mittel. Ein Fehlerzustand ist auch ohne Zendure-App zu finden, aber nicht zu deuten.
- **Aufwand:** Auslesen ist erledigt. Eine Anzeige mit Klartext braucht zuerst eine Dokumentation von Zendure.

**Empfehlung:** Speist ein Speicher unerwartet nichts ein, eine Diagnose erstellen und zusätzlich in der Zendure-App nach einer Fehlermeldung sehen.

**Entscheidung Autor:** Teilweise umgesetzt mit Dashboard-Proxy 9.4.0. Keine Deutung der Fehler, solange die Dokumentation fehlt.

---

#### 3. Kann ich den Speicher aus dem Dashboard neu starten?

> „z.B. die Möglichkeit zum Reboot der SF Geräte (außerhalb der App)?“

**Analyse:** Im lokalen Setup war ein Neustart der Speicher bisher noch nie erforderlich.

**Lösung:** Lokal ist keine Lösung möglich.

- **Nutzen:** gering, weil der Bedarf bisher nicht aufgetreten ist.
- **Aufwand:** entfällt, lokal nicht umsetzbar.

**Empfehlung:** Nicht umsetzen.

**Entscheidung Autor:** Keine Umsetzung möglich.

---

#### 4. Kann ich zwei oder drei Systeme in einem Dashboard sehen?

> „Das ich 2 oder 3 seperate systeme auf dem Dashboard anzeigen kann“

**Analyse:** Die Anforderung ist unklar: Was ist mit „Systeme“ gemeint? Das Dashboard zeigt schon heute **alle konfigurierten SolarFlows** an. Zusätzlich kann es [zwei Einspeisepunkte](../zendash_watch_API_ZenSDK/dashboard.md#einspeisung-im-energiefluss) über Shellys anzeigen.

**Lösung:** Erst möglich, wenn die Anforderung klar ist.

- **Nutzen:** noch nicht einzuschätzen.
- **Aufwand:** unbekannt.

**Empfehlung:** Wer diesen Wunsch hat, beschreibt seinen Aufbau bitte kurz in den [Discussions](https://github.com/surfer1264/Zendure-Stuff/discussions): Welche Geräte gibt es, und was soll zusätzlich zu sehen sein?

**Entscheidung Autor:** Bedarf klären.

---

#### 5. Gibt es eine Android-App?

> „Android App“

**Analyse:** Das Dashboard ist eine Webseite und läuft auf jedem Handy im Heimnetz. Eine eigene App würde dieselben Daten zeigen und bräuchte weiterhin den Proxy.

**Lösung:** Dashboard im Handy-Browser öffnen und **„Zum Startbildschirm hinzufügen“** wählen. Auf einem alten Android-Handy kann sogar der Proxy selbst laufen: [Android (Termux)](../zendash_watch_API_ZenSDK/termux.md).

- **Nutzen:** hoch. Das Dashboard ist auf dem Handy immer griffbereit.

**Empfehlung:** Per **VPN** ins Heimnetz auf das Dashboard zugreifen, dann funktioniert es auch unterwegs. Viele Router bringen ein VPN schon mit, eine Anleitung für die Fritz!Box steht unter [Zugriff von unterwegs](../zendash_watch_API_ZenSDK/termux.md#6-fritzbox-und-zugriff-von-unterwegs). Den Proxy **nie** per Portweiterleitung ins Internet stellen, denn er hat [keinen Passwortschutz](../zendash_watch_API_ZenSDK/dashboard.md#gut-zu-wissen).

**Entscheidung Autor:** Keine Umsetzung.

---

### Zeitplan, Betrieb und Updates

#### 6. Muss der Proxy für Zeitplan und Kalibrierung immer laufen?

> „das nicht stängig der proxy mitlaufen müßte um die schaltzeiten auszuführen“
>
> „Automatische Kalibrierung startet nur wenn Dashboard gestartet wird- Kalibrierung von alleine starten ohne Dashboardaktivierung“

**Analyse:** Ja. [Zeitplan und Auto-Kalibrierung](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md) laufen im **Proxy**. Die Webseite im Browser darf geschlossen sein, das Programm dahinter muss laufen. Ist der Proxy aus, schaltet der Zeitplan nicht mehr, und der letzte Zustand bleibt stehen.

Regelung und [Meldungen aufs Handy](../zendash_watch_API_ZenSDK/readme.md#nachrichten) (z. B. Akku voll, Speicher nicht erreichbar, Zellspannung zu niedrig) laufen dagegen auf den Shellys, auch ohne Proxy.

Die Schaltzeiten zusätzlich im Shelly abzulegen, wäre zu aufwendig:

- Jedes Fenster bräuchte je Gerät eigene Einträge für Beginn und Ende. Bei mehreren Fenstern, Wochentagen und Geräten werden das schnell viele, und jede Änderung müsste an zwei Stellen gepflegt werden.
- Sonnenzeit, Kalibrierung, Strompreis und die Prüfung der Zellspannung vor dem Freigeben würden fehlen.
- Der Speicher des Dashboard-Shellys ist schon gut ausgelastet ([Speicherbedarf](zendash_speichermodell.md)).

**Lösung:** Den Proxy auf einem Gerät betreiben, das rund um die Uhr läuft: [Home Assistant](install_ha.md), [Synology](install_synology.md), Raspberry Pi oder ein [altes Android-Handy](../zendash_watch_API_ZenSDK/termux.md).

- **Nutzen:** hoch. Zeitplan, Kalibrierung, Strompreis und Statistik arbeiten zuverlässig, ohne dass ein PC laufen muss.
- **Aufwand:** für Nutzer klein: einmal einrichten, dazu etwas Strom.

**Empfehlung:** Wer Zeitplan oder Kalibrierung nutzt, betreibt den Proxy 24/7. Nur für den Blick ins Dashboard reicht es, ihn bei Bedarf zu starten.

**Entscheidung Autor:** Keine Umsetzung. Zu einem Proxy im Dauerbetrieb (24/7) gibt es keine Alternative.

---

#### 7. Kann jedes Gerät einen eigenen Zeitplan haben?

> „Zeitplaner für jedes Geräte seperat einstellen können.“

**Analyse:** Die Suite betrachtet mehrere SolarFlows immer als **ein ganzes System**. So werden sie gesteuert und angezeigt, und deshalb gilt [ein Zeitplan](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md) für alle.

Zeitpläne einzelner Geräte könnten sich widersprechen: Ein Gerät läuft zum Beispiel in Nulleinspeisung, während das andere aus dem Netz lädt. Dann würde das erste Gerät den Ladestrom des zweiten ausgleichen und Energie nur von einem Akku in den anderen schieben. Alle Kombinationen von Zeitplänen müssten gegeneinander geprüft werden.

**Lösung:** Derzeit keine. Zuerst muss das konkrete Problem dahinter klar sein.

- **Nutzen:** aktuell nicht erkennbar, warum Geräte eigene Zeitpläne haben sollten.
- **Aufwand:** groß, wegen der vielen Kombinationen.

**Empfehlung:** Wer einen konkreten Fall hat, beschreibt ihn bitte in den [Discussions](https://github.com/surfer1264/Zendure-Stuff/discussions): Was soll welches Gerät wann tun, und warum reicht der gemeinsame Plan nicht?

**Entscheidung Autor:** Keine Umsetzung.

---

#### 8. Geht das Update einfacher?

> „Leichter durchführbare Updates (Schaltfläche bei Updates).“

**Analyse:** Die Schaltfläche gibt es schon. Der **Configurator** vergleicht die Versionen auf den Shellys mit GitHub, zeigt die Änderungen und spielt sie mit **„Jetzt updaten“** ein. Die Einstellungen bleiben erhalten. Ganz ohne Browser und zeitgesteuert geht es mit dem **Auto-Update**.

**Lösung:** Schon vorhanden: [Update mit dem Configurator](../Multiconfigurator/readme.md#4-update) oder [Auto-Update](../Multiconfigurator/readme.md#9-auto-update-auto_updatepy). Wie du die übrigen Teile aktualisierst, steht unter [Update](update.md).

**Empfehlung:** Den [Configurator](../Multiconfigurator/readme.md#4-update) nutzen. Wer sich nicht darum kümmern möchte, richtet das [Auto-Update](../Multiconfigurator/readme.md#9-auto-update-auto_updatepy) ein.

**Entscheidung Autor:** Keine weitere Umsetzung.

---

### Regelung

#### 9. Kann die Suite Lastspitzen kappen (Peakshaving)?

> „Peakshaving“

Auch eine Person, die die Suite noch nicht nutzt, nennt das als Grund:

> „Peakshaving ist der Knackpunkt“

**Analyse:** Die Suite ist für klassische **Balkonkraftwerke** mit Speicher gemacht. Sie regelt den Netzbezug auf etwa null. Peakshaving: Damit habe ich mich noch nicht auseinandergesetzt.

Für normale Haushalte ist das meines Erachtens kaum relevant. 

- **Nutzen:** für normale Haushalte gering.
- **Aufwand:** groß. Der Eingriff liegt im Kern der Regelung und braucht Simulation und Feldtest.

**Entscheidung Autor:** Derzeit keine Umsetzung geplant.

---

#### 10. Kann wenig Solarstrom direkt ins Haus gehen?

> „Automatischer Bypass bei Solarenergie unter Grundlast (Wattzahl einstellbar, z.B. immer Bypass wenn Solarenergie unter 90 Watt).“

**Analyse:** Hinter dem Wunsch steht die Idee, dass der Umweg über den Akku Energie kostet. Dieses Effizienzproblem gibt es praktisch nicht:

- **Speichern kostet kaum etwas.** Solarstrom kommt fast verlustfrei in den Akku.
- **Die Verluste entstehen im Wechselrichter**, also auf dem Weg ins Haus. Bei kleiner Leistung sind sie besonders hoch: Um 90 W ins Haus zu bringen, braucht es rund 110 bis 120 W.

Wenig Solarstrom direkt durchzuleiten, wäre also sogar ungünstiger. Besser ist es, ihn zu speichern und später mit höherer Leistung abzugeben.

Eine Regel wie „immer Bypass unter 90 W“ klappt auch technisch nicht: Der Bypass der SolarFlows ist im normalen Betrieb **nicht steuerbar**. Die Abgabe ersatzweise auf die Solarleistung zu begrenzen, würde ständiges Nachregeln bedeuten. Denn der SolarFlow kennt die maximal verfügbare PV-Leistung nicht, und bei steigendem Bedarf müsste jedes Mal ausprobiert werden, ob die Module mehr liefern.

**Lösung:** Mit vorhandenen Einstellungen das Gegenteil tun, erst sammeln und dann gezielt entladen:

1. Im Dashboard die [Entlade-Sperre](../zendash_watch_API_ZenSDK/dashboard.md#was-du-einstellen-kannst) von 3 auf zum Beispiel **20 %** stellen. Ist der Akku bis zur Reserve (`minSoc`) entladen, wird er dann nur geladen, bis er 20 % darüber liegt.
2. Im [Zeitplan](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md) das Entladen auf die Zeit mit typisch hohem Verbrauch legen, zum Beispiel den Abend.

- **Nutzen:** Der Wechselrichter arbeitet seltener und mit höherer Leistung, die Verluste sinken.
- **Aufwand:** zwei Einstellungen. Für den Zeitplan muss der Proxy dauerhaft laufen (siehe Thema 6).

**Empfehlung:** Bei wenig Sonne, vor allem im Winter, Entlade-Sperre und Zeitplan kombinieren.

**Entscheidung Autor:** Keine Umsetzung.

---

### Anbindung an andere Systeme

#### 11. Bekomme ich die Werte als Entitäten in Home Assistant?

> „dass man Zugriff auf die Entitäten in HA hat“

**Analyse:** Das geht schon heute über die lokalen Schnittstellen der Shellys. Für die Einstellungen des Controllers gibt es eine fertige Vorlage, die Sollwert, Reserve und Freigaben in Home Assistant liest und schreibt. Live-Werte wie Leistung und Ladestand liefert die API des Dashboard-Shellys. Die App für Home Assistant selbst legt keine Entitäten an.

**Lösung:** Mit vorhandenen Mitteln in Home Assistant einrichten:

- **Einstellungen:** [Vorlage für Home Assistant](../Controller/kvs.md#nutzung-über-home-assistant)
- **Live-Werte:** REST-Sensoren auf [`status_api`](../zendash_watch_API_ZenSDK/API.md#status_api) des Dashboard-Shellys

Einschätzung:

- **Nutzen:** mittel. Werte und Einstellungen stehen für eigene Karten und Automationen bereit.
- **Aufwand:** für Nutzer klein bis mittel, etwas YAML ist nötig.

**Empfehlung:** Die Vorlage nutzen und nur die Werte abfragen, die wirklich gebraucht werden. Automationen sollen Einstellungen nur bei echtem Bedarf schreiben, weil sie im [Flash des Shellys](../Controller/kvs.md#flash-verschleiß) liegen.

**Entscheidung Autor:** Keine weitere Umsetzung.

---

#### 12. Wie verträgt sich die Suite mit einer Wallbox?

> „Wissen wie ich ein EV ( ich habe einen Zappi) damit bedienen kann.“

**Analyse:** Beide Geräte regeln nach dem Netzanschluss. Ohne Absprache entlädt sich der Hausspeicher ins Auto, weil der Controller den hohen Verbrauch ausgleichen will. Umgekehrt sieht eine Wallbox mit Überschussladen wenig Überschuss, solange die Speicher ihn selbst aufnehmen.

**Lösung:** Eine Automation, zum Beispiel in Home Assistant, sperrt das Entladen, solange das Auto lädt: `zdmc_devN_dischargeAllowed` auf `0`, danach wieder auf `1` (siehe [Nutzung über Home Assistant](../Controller/kvs.md#nutzung-über-home-assistant)). Voraussetzung ist, dass Home Assistant den Ladezustand der Wallbox kennt.

- **Nutzen:** mittel. Der Hausspeicher bleibt für das Haus.
- **Aufwand:** klein, zwei Schreibvorgänge je Ladung. Eine direkte Steuerung der Wallbox durch die Suite wäre groß und müsste je Hersteller gepflegt werden.

**Empfehlung:** Das Entladen während des Ladens per Automation sperren. Wer schon eine funktionierende Automation hat, teilt sie gern in den [Discussions](https://github.com/surfer1264/Zendure-Stuff/discussions).

**Entscheidung Autor:** Keine weitere Umsetzung in der Suite.

---

### Schon vorhanden

#### 13. Wo sehe ich Temperatur und Zellspannung der Akkus?

> „Anzeige aller PV, Detailinfo zu den Akkus (Temp, Volt niedrigste Zelle, höchste Zelle)“

**Analyse:** Das ist seit **9.1.0** eingebaut. Viele Teilnehmer nutzten bei der Umfrage noch 9.0.4 und kennen das neue Fenster deshalb nicht. Zur PV-Anzeige siehe [Weitere PV-Anlagen](#1-kann-das-dashboard-weitere-pv-anlagen-anzeigen).

**Lösung:** Dashboard-Proxy aktualisieren, dann das Symbol rechts im Kopf der Gerätekarte antippen. Das Fenster [Alle Werte](../zendash_watch_API_ZenSDK/dashboard.md#alle-werte) zeigt je Akkupack Ladestand, Leistung, kleinste und größte Zellspannung und Temperatur.

- **Nutzen:** Unterschiede zwischen den Akkupacks fallen früh auf.
- **Aufwand:** nur das [Update des Dashboard-Proxys](update.md#programme-auf-deinem-rechner).

**Empfehlung:** Auf 9.1.0 oder neuer aktualisieren.

**Entscheidung Autor:** Erledigt mit Dashboard-Proxy 9.1.0.

---

#### 14. Wo finde ich die Berichtsstatistik im Dashboard?

> „Berichtsstatistik innerhalb des Dashboard, Inhalt ist ok.“

**Analyse:** Seit **8.10.0** erstellt der Proxy den Bericht selbst. Er öffnet sich aber als eigene Seite und ist ab Werk ausgeschaltet. Ein anderer Teilnehmer bittet ausdrücklich, „das Dashboard nicht weiter unnötig aufblähen“.

**Lösung:** Im Menü „Ansicht“ die [Berichtsstatistik](../zendash_watch_API_ZenSDK/dashboard.md#berichtsstatistik) einschalten. Danach steht der Bericht in der Fußzeile und unter der Taste **B**.

- **Nutzen:** Der Bericht ist mit einem Klick erreichbar, das Dashboard bleibt übersichtlich.
- **Aufwand:** einmal einschalten.

**Empfehlung:** Die eigene Seite nutzen.

**Entscheidung Autor:** Keine weitere Umsetzung, bereits erledigt mit Dashboard-Proxy 8.10.0.

---

#### 15. Was passiert, wenn alle Akkus voll sind?

> „Das das Haus versorgt wird, wenn beide Solarflow800pro voll sind und nicht mehr eingespeist wird, als der Verbrauch des Hauses. Ansonsten einfach nur Perfect.“

**Analyse:** Genau das macht die Einstellung `gridReverseMode` mit dem Wert **`dynamic`** (Standard): Haben alle SolarFlows 100 % erreicht, sperrt der Controller den Export ins Netz, und das Haus wird weiter versorgt. Sobald wieder Platz in einem Akku ist, gibt er den Export wieder frei. Mit `always1` ist Export dagegen immer erlaubt, dann fließt der Überschuss ins Netz.

**Lösung:** Im Configurator bei der Frage zum Netzexport bei vollen Akkus **Automatisch** wählen. Das entspricht `dynamic`. Einzelheiten: [Bypass-Verhalten](../Controller/gesamtdoku.md#6d-bypass-verhalten).

- **Nutzen:** Kein ungewollter Export. Solarstrom, den das Haus gerade nicht braucht, bleibt dafür ungenutzt.
- **Aufwand:** eine Einstellung prüfen.

**Empfehlung:** Erst die Einstellung prüfen. Wird trotzdem deutlich eingespeist oder das Haus nicht versorgt, hilft die [Fehlersuche](fehlersuche.md#hilfe-holen), am besten mit Diagnose.

**Entscheidung Autor:** Bereits vorhanden, keine weitere Umsetzung.

---

### Strompreis und Prognose

#### 16. Kann der Preisplaner jeden Speicher einzeln begrenzen?

> „Im Preisplaner-Modus sollte es bei mehreren Akkus möglich sein, für jeden Speicher ein eigenes Ladelimit festzulegen (z. B. Akku 1 nur bis 80 % laden oder ganz ausschließen, während Akku 2 bis 100 % lädt).“

**Analyse:** Der [Preisplaner](../zendash_watch_API_ZenSDK/dashboard_strompreis.md) behandelt alle Speicher als ein System, wie der Zeitplan (siehe Thema 7). „Laden bis“ gilt für alle Geräte gemeinsam. Zusätzlich beachtet er die Ladegrenze (`maxSoc`) jedes einzelnen Geräts. Sie gilt aber immer, nicht nur beim Laden nach Preis.

**Lösung:** Eine Einstellung „Laden bis“ je Speicher und ein Schalter „nimmt am Preisplan teil“. Die Rechnung müsste dann mit unterschiedlichen Lademengen je Gerät umgehen.

- **Nutzen:** mittel, für Anlagen mit mehreren verschieden genutzten Speichern.
- **Aufwand:** mittel. Betroffen sind Rechnung, Vorschau, Schalten und Bedienung.

**Empfehlung:** Bis dahin die Ladegrenze je Gerät in der Konfiguration setzen, wenn sie dauerhaft gelten darf.

**Entscheidung Autor:** Zurückgestellt.

---

#### 17. Kann die Suite Prognosen für Wetter und PV nutzen?

> „mir fällt doch noch was ein: Wetter bzw PV Prognosen“

**Analyse:** Die Suite regelt nach Messwerten und kennt den Ertrag der nächsten Stunden nicht. Für die Nulleinspeisung ist das nicht nötig. Hilfreich wäre eine Prognose vor allem für den [Preisplaner](../zendash_watch_API_ZenSDK/dashboard_strompreis.md): Er rechnet heute nur für Speicher, die ausschließlich aus dem Netz geladen werden. Mit eigener Solaranlage müsste er abschätzen, wie viel die Sonne noch liefert.

**Lösung:** Der Proxy holt eine Prognose von einem Wetterdienst und berücksichtigt sie beim Laden und Entladen.

- **Nutzen:** mittel, vor allem für Speicher mit Solarmodulen und dynamischem Stromtarif.
- **Aufwand:** groß. Nötig sind Angaben zu Standort und Modulen, ein Dienst im Internet und eine Rechnung, die mit falschen Prognosen zurechtkommt.

**Empfehlung:** Bis dahin mit [Zeitplan](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md) und [Entlade-Sperre](../zendash_watch_API_ZenSDK/dashboard.md#was-du-einstellen-kannst) arbeiten (siehe Thema 10).

**Entscheidung Autor:** Zurückgestellt.

---

## Ich nutze die Suite noch nicht

21 Personen. Rund die Hälfte hat einen Speicher, den die Suite nicht unterstützt. Einmal wurde Peakshaving genannt, siehe [Thema 9](#9-kann-die-suite-lastspitzen-kappen-peakshaving). Die übrigen Gründe, etwa fehlende Zeit, fehlende Shellys oder kein Bedarf, sind hier nicht ausgeführt.

---

### 18. Mein Speicher kann kein zenSDK. Geht es trotzdem?

> „Habe leider 3 Hyper, und somit ausgeschlossen.“
>
> „Mein Hyper kann kein zenSDK“
>
> „Ich habe leider ein HUB 2000“
>
> „Geräte nicht kompatibel, Neukauf nicht geplant.“

Zehn Personen nennen diesen Grund: fünfmal Hyper, zweimal Hub 1200, einmal Hub 2000, zweimal ohne Modell. Auch drei Personen, die die Suite schon nutzen, wünschen sich das, zum Beispiel:

> „MQTT-Schnittstelle für ältere Geräte […]“
>
> „Hub2000 Integration“

**Analyse:** Die Suite spricht mit den Speichern über **zenSDK** (siehe [kompatible Zendure-Speicher](kompatible_geraete.md#zendure-speicher)). Ältere Geräte verstehen nur MQTT. Dafür gibt es ein eigenständiges Fremdprojekt: **[zendure-shelly-suite-addon-mqtt](https://github.com/3IUN/zendure-shelly-suite-addon-mqtt)**. Es übersetzt zwischen MQTT und zenSDK, sodass der Controller ältere Speicher wie zenSDK-Geräte ansprechen kann. Das Projekt ist noch in einer frühen Phase (Alpha). Aus der Praxis kennen wir bisher einen Feldtest mit einem Hyper 2000. Für Hub 1200 und Hub 2000 fehlen uns Erfahrungen, Laden aus dem Netz geht dort nur mit einem ACE 1500.

**Lösung:**

| Weg | Nutzen | Aufwand |
|---|---|---|
| Fremdprojekt [zendure-shelly-suite-addon-mqtt](https://github.com/3IUN/zendure-shelly-suite-addon-mqtt) zusätzlich zur Suite nutzen | hoch: Controller, Dashboard und Zeitplan auch mit älteren Geräten | für Nutzer mittel: Rechner im Dauerbetrieb und MQTT-Broker nötig, Alpha-Stand |
| Andere Lösung nutzen, die ältere Geräte unterstützt: [Vergleich](Einordnung.md) | hoch, ohne die Suite | je nach Lösung, meist Home Assistant oder ioBroker nötig |
| MQTT direkt in die Suite einbauen | hoch, alles aus einer Hand | groß, passt schlecht zum knappen Speicher des Shellys und braucht Tests je Modell |

**Empfehlung:** Wer ältere Geräte hat und gern testet, sieht sich das Fremdprojekt an und lässt den Probebetrieb (`dryRun`) zuerst eingeschaltet. Fragen und Fehler dazu bitte [dort melden](https://github.com/3IUN/zendure-shelly-suite-addon-mqtt/issues), nicht bei der Suite. Niemand sollte allein für die Suite einen neuen Speicher kaufen.

**Entscheidung Autor:** Keine direkte Umsetzung in der Shelly Suite, aber Anbindung bei Nutzung der Bridge [zendure-shelly-suite-addon-mqtt](https://github.com/3IUN/zendure-shelly-suite-addon-mqtt).

---

## Fehlt etwas?

Wünsche und Fehler gehören in die [Discussions](https://github.com/surfer1264/Zendure-Stuff/discussions) oder [Issues](https://github.com/surfer1264/Zendure-Stuff/issues) auf GitHub. Am meisten hilft eine kurze Beschreibung: Welche Geräte, welche Version, was soll am Ende anders sein?
