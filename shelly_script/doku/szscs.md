<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](szscs_EN.md) · [:fr: Français](szscs_FR.md)

# Simple Zendure Shelly Cloudless System

* Du hast **einen** oder **mehrere** SolarFlow (SF800 oder neuer, zenSDK-fähig)?
* Du hast einen Shelly Pro 3EM oder ein anderes Smartmeter mit lokaler Schnittstelle?, siehe [Kompatible Geräte](kompatible_geraete.md)
* Du willst eine lokale Regelung – ohne Cloud?
* Du willst wenig Aufwand und etwas, das einfach funktioniert?
* Home Assistant & Co. sind (noch) keine Option für dich?

_Prinzip_: **Install** – **Run** – **Forget**

🎉 HERE YOU ARE 🎉

<img width="400" alt="Shelly Suite: Funktionen, Plattformen, Shellys und Speicher im Überblick" src="../img/shelly-suite.svg" />

## Drei Funktionen auf zwei Shellys – ohne Cloud

Auf dem **Controller-Shelly** läuft die Regelung, auf dem **Dashboard-Shelly** zenDash-API und Watchdog – beide Funktionen dort einzeln abschaltbar. Welches Script wohin gehört und wie die Teile zusammenspielen: [So arbeiten die Teile zusammen](architektur.md).

### 1. Der Controller – die Regelung

* regelt auf einen **Sollwert** (z. B. 0 W Netzbezug)
* mit **Hysterese** und **Dämpfung**, damit nichts pendelt
* **Laden & Entladen**, verteilt auf alle SolarFlow
* Einstellungen im laufenden Betrieb änderbar (KVS) – aus dem Dashboard oder z. B. aus Home Assistant

📖 [Getting Started](../Controller/readme.md) · [Im Alltag](../Controller/benutzerdoku.md) · [Alle Details](../Controller/gesamtdoku.md)

### 2. Das Dashboard – der Überblick

* **Live-Anzeige** von Netzbezug, Ladestand und Leistung je SolarFlow
* **Eingreifen:** Sollwert, Reserve (minSoc), Entladen/Laden erlauben, feste Entladeleistung
* **Manuelles Laden mit Auto-Stop** – ist der Akku voll, geht der SolarFlow von selbst zurück in die Regelung (auch bei geschlossenem Dashboard)
* **„100 %: vor N Tagen“** – zeigt, wann jeder Akku zuletzt ganz voll war
* auf Deutsch, Englisch und Französisch, am PC, Tablet oder Handy

Das Dashboard ist eine Webseite, die über einen kleinen **Proxy** läuft – als fertiges Programm für Windows und Mac (siehe [Downloads](#downloads)), als Python-Script, auf einer Synology oder als App in Home Assistant.

📖 [Dashboard einrichten und bedienen](../zendash_watch_API_ZenSDK/dashboard.md)

### 3. Der Watchdog – die Meldungen

* **Morgen- und Abend-Übersicht** mit Ladestand, Temperatur und Zellspannung
* Meldung bei **Akku voll**
* **Warnung** bei zu niedriger Zellspannung oder zu hoher Temperatur
* Meldung, wenn ein SolarFlow **nicht erreichbar** ist – und Entwarnung, sobald er wieder da ist
* Hinweis, wenn ein Akku **seit 20 Tagen nicht mehr voll** war
* Versand per **Signal**, **WhatsApp** oder **Webhook**; je SolarFlow einstellbar, ob er überwacht wird

📖 [zenDash-API + Watchdog](../zendash_watch_API_ZenSDK/readme.md)

## Dazu im Dashboard-Proxy – Automatik und Auswertung

Diese Teile laufen im Dashboard-Proxy, nicht auf den Shellys. Damit sie ohne dich schalten und aufzeichnen, muss der Proxy **rund um die Uhr** laufen, z. B. als Home-Assistant-App oder auf einer Synology ([was rund um die Uhr laufen muss](architektur.md#was-rund-um-die-uhr-laufen-muss)).

### 4. Der Zeitplan – die Automatik

* **Lade- und Entladefenster** nach Uhrzeit, auch an Sonnenauf- und -untergang gekoppelt
* **Reserve (minSoc) je Monat** – z. B. im Winter mehr als im Sommer
* **Auto-Kalibrierung** – lädt einen Akku auf 100 %, wenn er zu lange nicht voll war
* **Kälte-Weckruf** – lädt einen Akku im Kälteschutz kurz aus dem Netz, damit er wieder heizt

📖 [Zeitplan](../zendash_watch_API_ZenSDK/dashboard_zeitplan.md)

### 5. Der Strompreis – wann es sich lohnt

* holt die **Börsenpreise** (Day-Ahead) und zeigt, wann sich Laden, Entladen oder Warten lohnt
* **Probelauf** zum Mitlesen; selbst schalten lässt sich das erst mit „Schalten“ (ab Werk aus, experimentell)

📖 [Strompreis](../zendash_watch_API_ZenSDK/dashboard_strompreis.md)

### 6. Die Statistik – wie gut geregelt wird

* **Berichtsstatistik:** schreibt das Log des Controllers mit und erstellt jede Nacht einen Bericht zur Regelgüte
* **Verläufe** auf Wunsch in [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md) oder [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md)

📖 [Berichtsstatistik](../zendash_watch_API_ZenSDK/dashboard.md#berichtsstatistik)

## 👉 So startest du

Helfer herunterladen, Fragen beantworten, hochladen – nach 10 Minuten läuft deine Regelung. Die drei Schritte stehen auf der **[Startseite](../readme.md#-hier-starten)**, die ausführliche Anleitung beim **[Configurator](../Multiconfigurator/readme.md)**.

## Du bist Dir noch unsicher?

Lies diese Prinzipien, an die sich das Projekt hält:

[Prinzipien](prinzipien.md)

und wie ich Qualität sicherstelle

[Insight Development](https://github.com/surfer1264/Zendure-Stuff/wiki/Multi-Controller-Development-%E2%80%90-Inside-%E2%80%90)

## Was du brauchst

Zwei Shellys (idealerweise einer davon ein **Shelly Pro 3EM**, der gleich den Netzbezug misst), ein Smartmeter und zenSDK-fähige SolarFlow im selben Netz. Die SolarFlow müssen in der Zendure-App aus dem **HEMS** heraus. Alles dazu: **[Voraussetzungen und kompatible Geräte](kompatible_geraete.md)**.

## Downloads

Alle Programme mit Anleitung, auch für Synology, Home Assistant und Python: **[Downloads](downloads.md)**.

## Update

Helfer starten, **„Updaten“** wählen – deine Einstellungen bleiben erhalten. Was sonst noch zu aktualisieren ist und ob die Versionen zusammenpassen: **[Update](update.md)**.

---

**Achtung:** Der Configurator ersetzt nicht den Blick in die Dokumentation – vor allem bei den Regelparametern.

## Shelly und Smartmeter

Getestete Shellys, unterstützte Smartmeter und wie du den Speicher deines Shelly selbst prüfst: **[Kompatible Geräte](kompatible_geraete.md)**.

## Fazit

* Alles lokal
* Flexibel
* keine Cloud
* keine Ausreden mehr: „Mein System geht nicht, die Cloud ist wieder kaputt“
* für alle Hubs mit zenSDK
