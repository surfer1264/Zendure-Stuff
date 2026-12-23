<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

# Helfer und Dashboard-Proxy unter macOS starten

[← zurück zur Configurator-Anleitung](../readme.md) · [← zurück zu Dashboard einrichten](../../zendash_watch_API_ZenSDK/dashboard.md)

**Voraussetzung:** Die macOS-Datei ist ein reines arm64-Programm. Sie läuft nur auf Macs mit **Apple Silicon** (M1 oder neuer), nicht auf älteren Macs mit Intel-Prozessor. Dort läuft der Helfer als [Python-Script](../readme.md#7-python-ohne-exe), ohne Komfort geht der [Web-Configurator](../readme.md#8-web-configurator).

## Herunterladen

| Programm | Datei (immer die neueste Version) |
| --- | --- |
| Helfer mit Configurator | [Installer_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) |
| Dashboard-Proxy | [Dashboard_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) |

Beide Dateien haben keine Dateiendung und werden vom Browser meist ohne Ausführungsrecht gespeichert. Ein Doppelklick allein reicht deshalb oft nicht. Die Schritte unten zeigen den Helfer, für den Proxy siehe [Dashboard-Proxy](#dashboard-proxy).

## Mit dem Terminal (am zuverlässigsten)

1. **Terminal öffnen** (Programme → Dienstprogramme → Terminal).
2. **In den Download-Ordner wechseln:**

    ```bash
    cd ~/Downloads
    ```

3. **Ausführbar machen:**

    ```bash
    chmod +x Installer_smdc-macos
    ```

4. **Quarantäne-Markierung entfernen** (sonst blockiert Gatekeeper die unsignierte Datei):

    ```bash
    xattr -d com.apple.quarantine Installer_smdc-macos
    ```

5. **Starten:**

    ```bash
    ./Installer_smdc-macos
    ```

Der Helfer öffnet dann den Configurator im Browser (`http://127.0.0.1:8787`). Das Terminal-Fenster muss offen bleiben, solange du einrichtest oder aktualisierst. Beenden kannst du ihn mit `Ctrl+C`.

## Ohne Terminal

Der Weg „Rechtsklick → Öffnen → erneut Öffnen“ funktioniert ab macOS Sequoia oft nicht mehr. Dann versuchst du die Datei einmal zu öffnen und gehst anschließend zu **Systemeinstellungen → Datenschutz & Sicherheit**. Dort klickst du ganz unten bei der blockierten Datei auf **„Dennoch öffnen“**.

Erkennt macOS die Datei gar nicht als Programm, brauchst du trotzdem das Ausführungsrecht aus Schritt 3 oben.

## Dashboard-Proxy

Für den Dashboard-Proxy gelten dieselben Schritte. Setze dort statt `Installer_smdc-macos` den Dateinamen **`Dashboard_smdc-macos`** ein. Wie der Helfer läuft auch der Proxy nur auf Macs mit **Apple Silicon** (M1 oder neuer).

Nach dem Start öffnet der Proxy das Dashboard bzw. beim ersten Mal die Einrichtungsseite unter `http://localhost:8000/`. Das Terminal-Fenster muss offen bleiben, solange das Dashboard genutzt wird.

## Download prüfen (optional)

Vor dem ersten Start kannst du die Datei prüfen:

```bash
shasum -a 256 -c Installer_smdc-macos.sha256
```

Für den Proxy `Dashboard_smdc-macos.sha256` einsetzen. Die `.sha256`-Datei von der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) muss dafür im selben Ordner liegen. `OK` = alles in Ordnung, `FAILED` = Datei **nicht** ausführen, neu herunterladen.
