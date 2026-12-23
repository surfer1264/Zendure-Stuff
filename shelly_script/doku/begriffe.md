<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](begriffe_EN.md) · [:fr: Français](begriffe_FR.md)

# Begriffe

[← zurück zur Startseite](../readme.md) · [Was die Suite kann](szscs.md)

Die Wörter, die in der ganzen Doku immer dasselbe meinen.

## Geräte und Programme

| Begriff | Bedeutung |
|---|---|
| **Speicher** | dein Zendure-Gerät (SolarFlow 800, SolarFlow 2400 Pro …), gesteuert über **zenSDK**, die lokale Schnittstelle der Geräte |
| **Akkupack** | ein Akku am Speicher; ein Speicher kann mehrere haben |
| **Controller-Shelly** | der Shelly, auf dem der Controller läuft, idealerweise ein Shelly Pro 3EM |
| **Dashboard-Shelly** | der zweite Shelly, auf dem zenDash-API + Watchdog läuft |
| **Controller** | das Regel-Script `zerooutput_multi_kvs` |
| **zenDash-API + Watchdog** | das Script `zendash_watch` auf dem Dashboard-Shelly: liefert die Daten fürs Dashboard und meldet Akku voll, Übertemperatur, Unterspannung oder Ausfälle |
| **Smartmeter** | misst den Netzbezug, z. B. ein Shelly Pro 3EM |
| **Helfer** | kleines Programm für deinen Rechner, das den Configurator startet und die Scripte auf die Shellys lädt |
| **Configurator** | die Seite im Browser, die alle Einstellungen abfragt und die Scripte erzeugt |
| **Dashboard-Proxy** | Programm auf PC, NAS oder Home Assistant, das das Dashboard bereitstellt; darin laufen auch Zeitplan, Strompreis und Statistik |
| **KVS** | Ablage im Shelly für Einstellungen, die du im laufenden Betrieb änderst (z. B. aus dem Dashboard). Wirkt nach wenigen Sekunden, ohne Neustart |

## Regelung und Einstellungen

| Begriff | Bedeutung |
|---|---|
| **Nulleinspeisung** | der Controller hält den Netzbezug nahe 0 W , nichts ungenutzt einspeisen |
| **Nullbezug** | der Controller hält den Netzbezug nahe 0 W nichts aus dem Netz holen |
| **Sollwert** (`setpoint`) | der Netzwert, auf den geregelt wird, meist 0 W |
| **Reserve** (`minSoc`) | bis zu diesem Ladestand wird höchstens entladen |
| **Ladegrenze** (`maxSoc`) | bis zu diesem Ladestand wird höchstens geladen |
| **SoC** | Ladestand in Prozent |
| **HEMS** | Energiemanagement in der Zendure-App. Die Speicher müssen dort **raus**, sonst steuert die Cloud dazwischen |

## Schutz und Automatik

| Begriff | Bedeutung |
|---|---|
| **Entladesperre bei Unterspannung** | der Watchdog sperrt das Entladen, wenn eine Zelle unter die Warnschwelle fällt, und gibt es nach Erholung wieder frei ([mehr](../zendash_watch_API_ZenSDK/readme.md#entladesperre-bei-unterspannung)) |
| **Kälteschutz** | Schutzzustand bei Kälte: Das Gerät meldet ab Frost einen Fehler (`is_error`) und bleibt darin, bis die Akkupacks wieder warm sind. Die Suite erkennt ihn am Fehler zusammen mit einem Akkupack unter 10 °C. Manche Geräte nehmen dann keinen Solarstrom an |
| **Kälte-Weckruf** | der Zeitplan lädt ein Gerät im Kälteschutz kurz aus dem Netz, damit es wieder heizt ([mehr](../zendash_watch_API_ZenSDK/dashboard.md#zeitplan)) |
| **Auto-Kalibrierung** | der Zeitplan lädt einen Akku auf 100 %, wenn er zu lange nicht voll war ([mehr](../zendash_watch_API_ZenSDK/dashboard.md#zeitplan)) |
| **SoC-Kalibrierung** | nicht dasselbe: Die Firmware des Speichers gleicht ihren Ladestand selbst ab (`socStatus` = 1). Der Controller nimmt das Gerät solange aus der Verteilung |
