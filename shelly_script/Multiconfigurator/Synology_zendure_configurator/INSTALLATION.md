<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](INSTALLATION_EN.md) · [:fr: Français](INSTALLATION_FR.md)

# Configurator als Synology-Paket

[← zurück zum Configurator](../readme.md#7-python-ohne-exe) · [Als App in Home Assistant](../HA_zendure_installer/INSTALLATION.md) · [Dashboard-Proxy als Synology-Paket](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION.md)

Auf einer DiskStation mit DSM 7 läuft der Configurator mit seinem Helfer als eigenes Paket. Du startest ihn im Paket-Zentrum, öffnest ihn im Browser des PCs und richtest die Shellys ein. Danach stoppst du ihn wieder. Er arbeitet genauso wie die EXE und die Home-Assistant-App.

## Nur bei Bedarf

Der Helfer kann Scripte auf jeden Shelly im Heimnetz schreiben. Als Paket ist er auf Port **8787** im ganzen Heimnetz erreichbar, **ohne Anmeldung**. Hast du im Configurator ein Shelly-Passwort eingegeben, kann jeder im Heimnetz diesen Shelly über den Helfer ansprechen, solange er läuft.

Deshalb gilt:

- **Starten, wenn du ihn brauchst; danach stoppen.** Wie die EXE: Fenster auf, einrichten, Fenster zu.
- **Er stoppt nach 2 Stunden von selbst**, auch wenn du es vergisst oder die DiskStation neu startet.
- Fremde Webseiten können den Helfer nicht nutzen. Er nimmt nur Anfragen von seiner eigenen Seite an.
- Port 8787 **nicht** im Router nach außen freigeben.

Für den Dauerbetrieb auf der DiskStation ist der [Dashboard-Proxy](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION.md) da, nicht der Configurator.

## Voraussetzungen

- **DSM 7.0 oder neuer**, jedes Modell. Das Paket ist reines Python und läuft auf ARM (z. B. DS218, DS220j) und Intel.
- **Python 3:** DSM 7 bringt Python 3.8 mit, das reicht. Ist im Paket-Zentrum **Python 3.9** oder **Python 3.11** installiert, nimmt das Paket dieses.
- Die Shellys sind im selben Heimnetz wie die DiskStation.

## Installieren

1. **Paket herunterladen:** 👉 [`zendureconfigurator.spk`](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk) (immer die neueste Version). Dieselbe Datei steht auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) auch mit Versionsnummer im Namen (`zendureconfigurator-<Version>-noarch.spk`).
2. **Paket-Zentrum** öffnen → **Manuelle Installation** → Datei auswählen → **Weiter**.
3. DSM meldet, dass das Paket nicht von Synology stammt. **Fortfahren** bzw. **Ich stimme zu**. Lehnt DSM ab: Paket-Zentrum → **Einstellungen** → **Allgemein** → **Vertrauensebene** → **Jeder Herausgeber**, dann Schritt 2 wiederholen.
4. **Paket finden:** Erscheint das Paket nicht gleich unter **Installiert**, die DSM-Seite im Browser neu laden (F5).

**Firewall:** Ist die Firewall der DiskStation an, eine Regel für TCP **8787** anlegen (Systemsteuerung → Sicherheit → Firewall). Am besten nur für das eigene Heimnetz.

## Bedienen

1. **Starten:** im Paket-Zentrum beim Paket auf **Ausführen** klicken.
2. **Öffnen:** im DSM-Hauptmenü **Zendure Configurator** wählen, im Paket-Zentrum beim Paket auf **Öffnen** klicken oder `http://<IP-der-DiskStation>:8787/` aufrufen.
3. **Einrichten oder aktualisieren** wie im [Configurator](../readme.md) beschrieben. Die gemerkten Shelly-Adressen bleiben beim nächsten Start erhalten.
4. **Stoppen:** im Paket-Zentrum beim Paket auf **Stoppen** klicken. Sonst stoppt er nach 2 Stunden von selbst.

**Aufruf über IP-Adresse oder Namen der DiskStation**, z. B. `http://192.168.1.20:8787/` oder `http://diskstation:8787/` (auch `diskstation.local`). Der Name ist der, den DSM unter Systemsteuerung → Netzwerk als Servername führt. Über andere Namen, eine eigene Domain oder QuickConnect lehnt der Helfer das Hochladen ab („origin not allowed“). Das schützt vor Webseiten, die sich einen fremden Namen im Heimnetz unterschieben. Dann die Adresse mit IP von Hand eingeben. Den Namen der DiskStation gibt es ab Paket 3.5.2.

**Was im Paket fehlt:** „Auf diesem Rechner installieren“ gibt es nicht. Der Configurator installiert nichts auf der DiskStation. Den Dashboard-Proxy gibt es als [eigenes Paket](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION.md).

## Aktualisieren

Neue `.spk` von der Releases-Seite laden und wie oben über **Manuelle Installation** installieren. Die gemerkten Shelly-Adressen bleiben erhalten. Das Paket-Zentrum meldet keine Updates. Der Configurator zeigt oben einen Hinweis, wenn es eine neue Version gibt.

## Wo die Daten liegen

Das Paket nutzt zwei Ordner. Beide sind Verweise von DSM auf das Volume, auf dem das Paket installiert ist (meist `volume1`). Sie sind nur per SSH sichtbar, nicht in der File Station.

| Ordner | Verweist auf | Inhalt | Bei Update | Bei Deinstallation |
| --- | --- | --- | --- | --- |
| `/var/packages/zendureconfigurator/target` | `/volume1/@appstore/zendureconfigurator` | Programmdateien: `zendure_local_helper.py`, `zendure-multi-configurator_multilang.html` | ersetzt | gelöscht |
| `/var/packages/zendureconfigurator/var` | `/volume1/@appdata/zendureconfigurator` | Daten (Tabelle unten) | bleibt | gelöscht |

| Datei | Inhalt |
| --- | --- |
| `zendure_helper_config.json` | gemerkte Adressen von Controller- und Dashboard-Shelly (entsteht beim ersten Upload) |
| `start.log`, `helper.pid` | Ausgabe seit dem letzten Start, Prozessnummer (vom Start-Skript) |

Shelly-Passwörter speichert der Helfer nicht. Sie gelten nur, solange er läuft.

## Gut zu wissen

- **Port:** fest 8787. Der Dashboard-Proxy nutzt 8000, beide Pakete vertragen sich.
- **Fehlersuche:** im Paket-Zentrum beim Paket **Protokoll** zeigt die Ausgabe seit dem letzten Start, auch abgelehnte Anfragen.
- **Hauptmenü:** Den Eintrag **Zendure Configurator** sehen nur Administratoren.
