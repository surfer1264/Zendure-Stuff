<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](readme_EN.md) · [:fr: Français](readme_FR.md)

# Der Configurator

Mit wenigen Klicks zur lokalen Steuerung deiner Zendure-Flotte – einrichten, aktualisieren, fertig.

🎬 **Video:** [Die Installation Schritt für Schritt](../videos/suite_installation.mp4) (1¼ Min.) · [alle Videos](../videos.md)

**Inhalt**

- [Der Configurator](#der-configurator)
  - [1. Was richtet der Configurator ein?](#1-was-richtet-der-configurator-ein)
  - [2. Wie richte ich den Configurator ein?](#2-wie-richte-ich-den-configurator-ein)
    - [Empfohlen: der lokale Helfer (Exe-Installer)](#empfohlen-der-lokale-helfer-exe-installer)
    - [Alternative: als Home-Assistant-App](#alternative-als-home-assistant-app)
    - [Alternative: nur der Web-Configurator](#alternative-nur-der-web-configurator)
    - [Alternative: Aufruf als Python Prozess](#alternative-aufruf-als-python-prozess)
  - [3. Ersteinrichtung](#3-ersteinrichtung)
    - [Der Ablauf](#der-ablauf)
    - [Die Funktionen im Ergebnis-Schritt](#die-funktionen-im-ergebnis-schritt)
  - [4. Update](#4-update)
    - [So geht's](#so-gehts)
    - [Was beim Update mit deinen Einstellungen passiert](#was-beim-update-mit-deinen-einstellungen-passiert)
    - [Update ohne Helfer](#update-ohne-helfer)
    - [Umstieg von den alten Einzelscripten](#umstieg-von-den-alten-einzelscripten)
  - [5. Wechsel eines Shelly](#5-wechsel-eines-shelly)
  - [6. Fehlermeldungen und Problemsituationen](#6-fehlermeldungen-und-problemsituationen)
    - [Mehrere Scripte auf einem Shelly](#mehrere-scripte-auf-einem-shelly)
    - [Meldungen im Überblick](#meldungen-im-überblick)
    - [Probleme mit dem Helfer](#probleme-mit-dem-helfer)
  - [7. How-Tos](#7-how-tos)
    - [Bestehende Konfiguration einlesen](#bestehende-konfiguration-einlesen)
    - [Script von Hand hochladen](#script-von-hand-hochladen)
    - [Speicher eines Shelly prüfen](#speicher-eines-shelly-prüfen)
    - [Konfiguration sichern](#konfiguration-sichern)
    - [Log aufzeichnen](#log-aufzeichnen)
    - [Gemerkte IPs zurücksetzen](#gemerkte-ips-zurücksetzen)
    - [Integrität des Downloads prüfen](#integrität-des-downloads-prüfen)
  - [8. Download](#8-download)

Was sich zuletzt geändert hat, steht im [Changelog](CHANGELOG.md).

---

## 1. Was richtet der Configurator ein?

Der Configurator ist ein Assistent, der dich Schritt für Schritt durch die Einrichtung deiner Zendure-Steuerung führt. Du beantwortest ein paar Fragen zu deinen Geräten – am Ende laufen die passenden Scripte fertig konfiguriert auf deinen Shellys.

Dein System besteht immer aus **zwei Shellys**:

| Shelly | Script | Aufgabe |
|---|---|---|
| **Controller-Shelly** | Controller (`zerooutput_multi_kvs`) | die Regelmaschine – steuert Laden und Entladen deiner Speicher und hält die live änderbaren Einstellungen (KVS) |
| **Dashboard-Shelly** | zenDash-API + Watchdog (`zendash_watch`) | ein gemeinsames Script mit zwei einzeln abschaltbaren Funktionen |

Darauf laufen drei Funktionen:

* **Controller** – regelt deinen Netzbezug bzw. -export über deine Zendure-Speicher
* **zenDash-API** – liefert die Daten für das Dashboard mit Live-Überblick; darüber kannst du auch das Verhalten des Controllers ändern
* **Watchdog** – meldet sich bei Ausnahmesituationen (Akku voll, Temperatur, Zellspannung, Gerät nicht erreichbar) und schickt morgens und abends eine Übersicht

Die Funktionen sind frei kombinierbar – zenDash-API und Watchdog lassen sich zum Beispiel auch nachträglich einrichten, wenn der Controller schon läuft. Angaben, die mehrere Funktionen brauchen (Geräteliste, Netzquelle, Benachrichtigungen), fragt der Configurator nur **einmal** ab und trägt sie passend in beide Scripte ein.

<img width="886" height="1010" alt="image" src="https://github.com/user-attachments/assets/31852329-c7b9-41fd-9217-4a42eca938d9" />

Der Configurator ist auf **Deutsch, Englisch und Französisch** verfügbar.

---

## 2. Wie richte ich den Configurator ein?

Es gibt drei Wege. Empfohlen ist der **lokale Helfer** (=EXE-Datei), denn nur damit funktionieren Direkt-Upload, Update, Speicherprüfung und Log-Aufzeichnung.

Es gibt **einen** Proxy (`zendure_local_helper.py`), der überall gleich funktioniert. Nur die Art, wie du ihn startest, unterscheidet sich:

| Variante | Geeignet für | Start | Browser öffnet sich von selbst |
|---|---|---|---|
| **Fertiges Programm** | Windows oder Mac mit Apple Silicon, ohne Python | Doppelklick | ja |
| **Home Assistant** | wer ohnehin Home Assistant OS betreibt | als eigene App | nein |
| **Python-Script** | PC, Laptop, Raspberry Pi | `python3 zendure_local_helper.py` | ja (nur mit Bildschirm) |


### Empfohlen: der lokale Helfer (Exe-Installer)

Ein kleines Programm für deinen Rechner. Es startet den Configurator automatisch im Browser und übernimmt die Verbindung zu deinen Shellys. Es muss nichts installiert werden, auch kein Python – herunterladen, starten, fertig.

👉 **[Aktuelle Version (latest release)](https://github.com/surfer1264/Zendure-Stuff/releases/latest)**

Direkt-Downloads:

* [Windows (64 Bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows.exe)
* [Windows (32 Bit)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows-x86.exe)
* [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-macos) – nur Macs mit Apple Silicon (M1 oder neuer)

Beim ersten Start warnt dein Betriebssystem, weil die Datei nicht signiert ist:

* **Windows:** Bei „Windows hat den Computer geschützt“ (SmartScreen) auf „Weitere Informationen“ → „Trotzdem ausführen“ klicken.
* **macOS:** Rechtsklick auf die Datei → „Öffnen“ → im Dialog erneut „Öffnen“ bestätigen. Klappt das nicht (häufig ab macOS Sequoia), hilft die [ausführliche macOS-Anleitung](local_helper/mcos_helper.md).

Wer sichergehen will, dass die Datei unverändert ist, kann sie [prüfen](#integrität-des-downloads-prüfen).

**Wichtig:** Das Fenster des Helfers muss offen bleiben, solange du einrichtest oder aktualisierst. Danach kannst du es schließen (oder `Strg+C`).

**Was der Helfer macht – und was nicht:** Er läuft nur auf deinem eigenen Rechner (`http://127.0.0.1:8787`) und ist aus deinem Netzwerk nicht erreichbar. Er merkt sich nach einem erfolgreichen Upload nur die **IP-Adressen** deiner beiden Shellys – keine Konfiguration, keine Passwörter. Ist ein Shelly passwortgeschützt, fragt der Configurator nach dem Passwort; der Helfer behält es nur im Arbeitsspeicher, bis du ihn beendest.

### Alternative: als Home-Assistant-App

Wer Home Assistant OS nutzt, kann den Configurator samt Helfer auch als App installieren – ohne EXE auf dem PC, auch vom Tablet oder Handy aus. Alle Funktionen des Helfers stehen zur Verfügung.

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Kurz gesagt: das Repository `https://github.com/surfer1264/ha-zendure-apps` im App Store hinzufügen (Knopf oben), die App „Zendure Multi-Configurator“ installieren, starten und „Web-UI öffnen“ wählen.

👉 **[Anleitung für die Home-Assistant-App](HA_zendure_installer/INSTALLATION.md)**

### Alternative: nur der Web-Configurator

Läuft direkt im Browser, ohne Download:

👉 [Web-Configurator öffnen](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html)

Damit kannst du alles konfigurieren und das fertige Script herunterladen – **hochladen musst du es dann aber selbst** über die Weboberfläche des Shelly ([Anleitung](#script-von-hand-hochladen)). Update und Speicherprüfung stehen ohne Helfer nicht zur Verfügung.

> Tipp: Läuft der Helfer im Hintergrund, erkennt ihn auch der Web-Configurator und schaltet die zusätzlichen Funktionen frei.

### Alternative: Aufruf als Python Prozess

Python ist auf jeder Plattform (Windows, Mac, Linux) verfügbar oder nachinstallierbar.

Schritt 1: Download der nötigen Dateien in einen Ordner, siehe [8. Download](#8-download)

Beim Python-Script: im Ordner mit den Dateien ein Terminal (Windows: Eingabeaufforderung) öffnen und starten:

```bash
python3 zendure_local_helper.py
```

Unter Windows heißt der Befehl oft `python` oder `py` statt `python3`. Das Fenster muss offen bleiben, solange das Dashboard genutzt wird; beenden mit `Strg+C`.

Beim Start zeigt der Proxy eine kurze Übersicht:

```text
Zendure Multi-Configurator 3.1.1 - lokaler Helfer laeuft auf http://127.0.0.1:8787/
Oeffne den Configurator automatisch im Browser...
Dieses Fenster offen lassen, solange hochgeladen wird.
Nach Konfiguration bzw. Update bitte dieses Fenster schliessen (Strg+C).
```

Auf einem Rechner mit Bildschirm öffnet sich der Browser automatisch.

---

## 3. Ersteinrichtung

Starte den Helfer. Im Startdialog wählst du **„Neu konfigurieren oder manuell updaten“**.

### Der Ablauf

<img width="800" alt="image" src="https://github.com/user-attachments/assets/342a4c15-b6f3-4cdc-8656-769a4402ec4d" />

1. **Start** – „Neu konfigurieren oder manuell updaten“ wählen
2. **Funktionen** – Controller, zenDash-API und/oder Watchdog auswählen und die **IP-Adressen deiner beiden Shellys** eintragen. Hast du schon eine Konfiguration, kannst du sie hier [einlesen](#bestehende-konfiguration-einlesen), statt alles neu einzugeben.
3. **Geräte** – deine Zendure-Speicher mit IP, maximaler Leistung und minSoc/maxSoc; je Gerät, ob der Watchdog es überwachen soll. **„Testen“** neben der IP öffnet den Report des Speichers (`/properties/report`) in einem neuen Tab – so siehst du sofort, ob die IP stimmt
4. **Netzquelle** – woher die Netzleistung kommt: Controller läuft direkt auf einem Shelly Pro 3EM, ein anderer Pro 3EM im Netzwerk oder ein Messgerät mit JSON-Schnittstelle (z. B. Zendure Smart Meter 3CT oder D0, everHome EcoTracker, Tasmota, Shelly 3EM ohne Pro). Für ein JSON-Messgerät gibt es Vorlagen (Zendure 3CT, Zendure D0, everHome EcoTracker, Shelly 3EM ohne Pro, Tasmota); zu D0 und EcoTracker zeigt die Vorlage einen Einrichtungshinweis (D0: lokale Schnittstelle einmalig über HEMS in der Zendure-App freischalten; EcoTracker: „Lokaler HTTP-Server“ in der everHome-App einschalten – das Freischalten über HEMS betrifft nur den Zähler, deine Speicher bleiben trotzdem aus dem HEMS entfernt); die IP-Adresse des Messgeräts trägst du in ein eigenes Feld ein, sie wird automatisch in die URL übernommen; bei Tasmota zusätzlich `<Gerät>` im Feldnamen ersetzen. Verschachtelte Felder trägst du mit Punkten ein, z. B. `StatusSNS.DVS7420.power`. „Testen“ öffnet die URL; die aufklappbare Hilfe „So findest du den Feldnamen“ erklärt, wonach du in der Antwort suchst.
5. **Laden vom Netz** – welche Geräte Überschuss aus anderen Anlagen aufnehmen dürfen
6. **Benachrichtigungen** – Webhook, Signal oder WhatsApp; gilt für Controller und Watchdog gemeinsam
7. **Watchdog-Schwellen** – nur mit Watchdog: ab wann „Akku voll“, zu niedrige Zellspannung und zu hohe Temperatur gemeldet werden und ab welchem Wert die Meldung wieder scharf ist. Vorbelegt mit deiner eingelesenen Config bzw. den Standardwerten (99/90 %, 2,9/3,1 V, 45/30 °C).
8. **Bei vollem Akku / KVS** – wie mit Netzexport umgegangen wird, wenn die Akkus voll sind, und ob du Einstellungen später live (z. B. aus dem Dashboard oder Home Assistant) ändern möchtest
9. **Regelparameter** – Sollwert, Hysterese und die Schwellen fürs Verteilen der Leistung, bereits sinnvoll vorausgefüllt
10. **Ergebnis** – Zusammenfassung deiner Angaben mit den Versionsnummern und die fertigen Scripte

Schritte, die für deine Auswahl nicht nötig sind, werden übersprungen.

**Zu den Regelparametern:** Die Werte werden aus deiner eingelesenen Konfiguration übernommen bzw. per Faustformel aus deiner Geräteliste berechnet. Änderst du später Geräte oder Leistungen, werden sie **nicht** automatisch angepasst – bitte selbst prüfen. Bedeutung und Empfehlungen stehen in der [Controller-Dokumentation](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/readme.md).

**Ohne KVS:** Schaltest du die Live-Einstellungen (KVS) aus, kann das Dashboard nur noch anzeigen – Änderungen aus dem Dashboard wirken dann nicht auf den Controller.

### Die Funktionen im Ergebnis-Schritt

Die Seite ist von oben nach unten aufgebaut:

1. **Übersicht** – welches Script auf welchen Shelly geht, mit Version (beim Update „installiert → neu“). Darunter lassen sich „Deine Entscheidungen“ aufklappen, beim Update sind sie eingeklappt.
2. **Vor dem Hochladen** – alle Einstellungen an einer Stelle: Regel-Intervall, Debug-Ausgaben und beim Update „Alten Stand sichern“.
3. **Hochladen** *(nur mit Helfer)* – „⚡ Direkt hochladen“ je Script, bei zwei Scripten zusätzlich „⚡ Beide hochladen“.
4. **Dashboard-Proxy** – Links zum passenden Proxy (nur wenn das Dashboard dabei ist).
5. **Script oder Konfiguration sichern** – je Script das komplette Script oder nur den CONFIG-Block speichern bzw. kopieren. Ohne Helfer ist das der Hauptweg.
6. **So lädst du das Script auf den Shelly hoch** – die Anleitung für das Hochladen von Hand, ohne Helfer aufgeklappt.

Die Möglichkeiten im Einzelnen:

**⚡ Direkt hochladen** *(nur mit Helfer)*

Der bequemste Weg: ein Klick, fertig. Das Script geht automatisch auf den richtigen Shelly (Controller-Script auf den Controller-Shelly, zenDash-API + Watchdog auf den Dashboard-Shelly), wird gestartet und für den Autostart eingerichtet. Liegen auf dem Shelly schon andere Scripte, fragt der Configurator vorher nach – siehe [Mehrere Scripte auf einem Shelly](#mehrere-scripte-auf-einem-shelly).

Mit **„⚡ Beide hochladen“** spielt der Configurator erst den Controller und dann zenDash-API + Watchdog ein. Braucht der erste Upload eine Rückfrage oder schlägt er fehl, hält er an.

Nach dem ersten erfolgreichen Upload merkt sich der Helfer die IPs und trägt sie beim nächsten Start automatisch ein.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/5082cdf4-1a6c-43a1-825c-8fc51bf18173" />

**🔗 Komplettes Script von GitHub speichern**

Lädt das aktuelle Original-Script von GitHub, trägt deine Konfiguration ein und bietet dir das fertige Script als Datei an. Das musst du dann nur noch [von Hand hochladen](#script-von-hand-hochladen). Braucht kurz eine Internetverbindung.

Der Dateiname enthält die Script-Version, z. B. `zerooutput_multi_kvs_mini_v5.1.7.js` oder `zendash_watch_mini_v3.5.4.js`. So kannst du deine Stände einfach nebeneinander aufbewahren und jederzeit wieder [einlesen](#bestehende-konfiguration-einlesen).

<img width="800" alt="image" src="https://github.com/user-attachments/assets/d839f5b2-7433-4941-977c-a7c173ab7af2" />

**📋 Kopieren / 💾 Nur CONFIG-Block speichern**

Nur die Konfiguration – für alle, die ihr Script selbst angepasst haben oder lieber von Hand arbeiten. Damit ersetzt du den Block `let CONFIG = { ... };` in deinem Script. Außerdem ist das deine **Sicherungskopie**: Speichere sie ab, dann kannst du sie jederzeit wieder einlesen.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/1ccd9b90-9d83-42b8-892b-932ad12df4db" />

**🐞 Debug-Ausgaben**

Im Abschnitt „Vor dem Hochladen“ kannst du je Script per Häkchen die ausführlichen Debug-Ausgaben ein- oder ausschalten – vor dem Hochladen oder Speichern. Das geht auch über [Update](#4-update): Update wählen, Häkchen setzen, direkt hochladen. Debug ist nur für die Fehlersuche gedacht (z. B. zusammen mit [Log aufzeichnen](#log-aufzeichnen)) und sollte danach wieder aus.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/49d74a5d-cfd2-4541-932f-54c40b60ff5b" />

---

## 4. Update

Gibt es eine neue Version eines Scripts, bringst du deine Shellys mit wenigen Klicks auf den neuesten Stand – **deine Einstellungen bleiben dabei erhalten**. Das Update funktioniert nur mit dem [lokalen Helfer](#empfohlen-der-lokale-helfer-exe-installer).

### So geht's

1. Helfer starten, im Startdialog **„Updaten“** wählen.
2. Die IPs deiner Shellys sind normalerweise schon eingetragen (vom letzten Upload gemerkt). Falls nicht, trägst du sie einmal ein – mindestens eine.
3. Der Configurator vergleicht die installierten Versionen mit GitHub und zeigt eine Tabelle:

    | Status | Bedeutung |
    |---|---|
    | **Update verfügbar** | Es gibt eine neuere Version – die Änderungen werden direkt darunter aufgelistet. Ist automatisch angehakt. |
    | **aktuell** | Nichts zu tun. |
    | **neuer als GitHub** | Du hast eine Test- oder Vorabversion – nichts zu tun. |
    | **nicht installiert** / **kein eindeutiges Script** | Update nicht möglich, bitte [„Neu konfigurieren oder manuell updaten“](#3-ersteinrichtung). |
    | **Shelly nicht erreichbar** | siehe [Fehlermeldungen](#6-fehlermeldungen-und-problemsituationen) |

    Darunter steht außerdem, ob es eine neue Version des Configurators/Helfers selbst gibt – mit Download-Link, in der Home-Assistant-App mit dem Weg zum Update in Home Assistant. Eine neue Version des Configurators zeigt er auch ohne Klick gleich beim Öffnen oben auf der Seite an (dafür braucht er Internet; ohne bleibt der Hinweis weg).

4. Gewünschte Scripte anhaken → **„Jetzt updaten“**. Der Configurator liest deine aktuelle Konfiguration direkt vom Shelly und springt zum Ergebnis.
5. Dort **„⚡ Direkt hochladen“** klicken. Das neue Script ersetzt das alte an derselben Stelle (die Script-Nummer bleibt gleich – wichtig z. B. für den Dashboard-Proxy) und wird wieder gestartet.
6. Beim Script „zenDash-API + Watchdog“ danach auch prüfen, ob der **Dashboard-Proxy** aktuell ist: Dashboard/Proxy haben ab 5.0.0 eine eigene Versionsnummer, ein neues Script kann aber eine neuere Dashboard-Version voraussetzen bzw. bringt neue Anzeigen erst mit einem neuen Dashboard. Der Configurator weist in der Update-Tabelle und nach dem Hochladen darauf hin, mit den Download-Links (bzw. dem Weg in Home Assistant).

<img width="800" alt="image" src="https://github.com/user-attachments/assets/fb19b123-4555-4be9-bc5d-39c16310bf12" />

### Was beim Update mit deinen Einstellungen passiert

Übernommen wird alles – auch Werte, die der Assistent gar nicht abfragt (z. B. `dampingFactor`, `interval` oder die Warnschwellen des Watchdog). Neue Einstellungen, die es in deiner alten Version noch nicht gab, bekommen ihren Standardwert.

**Alten Stand sichern:** Mit dem Helfer steht im Ergebnis im Abschnitt „Vor dem Hochladen“ je Script das Häkchen **„Vor dem Hochladen alten Stand sichern“**, standardmäßig an. Dann speichert der Browser vor dem Hochladen das Script, das bisher auf dem Shelly lief, als Datei, z. B. `zerooutput_multi_kvs_v5.3.12_backup_261113-0915.js`. Die Datei enthält deine Zugangsdaten (Tokens, Passwörter, Telefonnummern) – nicht weitergeben. Zurück auf den alten Stand kommst du, indem du sie [von Hand hochlädst](#script-von-hand-hochladen).

**Regel-Intervall (`interval`):** Empfohlen sind 3000 ms + 500 ms je Gerät, also 3500 ms bei einem, 4000 ms bei zwei und 4500 ms bei drei Geräten. Bei einer neuen Einrichtung setzt der Assistent diesen Wert. Die Ergebnisseite zeigt das Intervall immer mit der Empfehlung, und du kannst es dort jederzeit ändern: Empfehlung übernehmen oder einen eigenen Wert ab 3000 ms eintragen. Weicht ein übernommener Wert ab, steht zusätzlich ein Hinweis mit der Wahl „Beibehalten“; ohne Entscheidung bleibt der bisherige Wert.

### Update ohne Helfer

Ohne Helfer gehst du über **„Neu konfigurieren oder manuell updaten“**: Konfiguration [einlesen](#bestehende-konfiguration-einlesen), durchklicken, neues Script speichern und [von Hand hochladen](#script-von-hand-hochladen).

<img width="800" alt="image" src="https://github.com/user-attachments/assets/e23c3b85-03a4-4502-9868-81c742d8e7c5" />

### Umstieg von den alten Einzelscripten

zenDash-API und Watchdog sind inzwischen **ein** Script (`zendash_watch`). Konfigurationen der alten Einzelscripte (zenDash-API 2.x, Watchdog 1.x) lassen sich **nicht** einlesen. So steigst du um:

1. „Neu konfigurieren oder manuell updaten“ wählen und die **Controller-Konfiguration** einlesen – sie liefert Geräte, Netzquelle und Benachrichtigungen. Den Rest ergänzt du im Assistenten.
2. Beim Direkt-Upload auf den Dashboard-Shelly erkennt der Configurator die alten Scripte und fragt, ob sie gelöscht werden sollen → **„Ja, andere löschen und installieren“**.
3. Liegen alte Scripte auf einem anderen Shelly (oder lädst du von Hand hoch): dort **stoppen und den Autostart ausschalten** – sonst laufen sie parallel weiter und Meldungen kommen doppelt.

---

## 5. Wechsel eines Shelly

Du tauschst einen Shelly aus (defekt, neues Modell) oder er hat eine neue IP-Adresse bekommen? So nimmst du deine Konfiguration mit:

1. **Konfiguration sichern.** Hast du den CONFIG-Block schon gespeichert, nimm den. Sonst in der Weboberfläche des alten Shelly unter „Scripts“ das Script öffnen und den kompletten Block `let CONFIG = { ... };` kopieren.
2. Helfer starten und **„Neu konfigurieren oder manuell updaten“** wählen (das Update funktioniert hier nicht, weil auf dem neuen Shelly noch nichts installiert ist).
3. Im Schritt „Funktionen“ die Konfiguration **einlesen** – am besten Controller und zenDash-API + Watchdog nacheinander.
4. **Erst danach** die IP-Adresse des neuen Shelly eintragen. Beim Einlesen werden die IPs aus der alten Konfiguration übernommen und würden eine vorher eingegebene IP überschreiben.
5. Durch den Assistenten klicken und auf den neuen Shelly **direkt hochladen**. Der Helfer merkt sich ab jetzt die neue IP.
6. Auf dem **alten** Shelly das Script stoppen und den Autostart ausschalten (oder das Script löschen), falls er weiter im Netz bleibt.

Worauf du achten solltest:

* **Controller-Shelly ist gleichzeitig dein Pro 3EM?** Dann wandert mit dem Wechsel auch die Netzmessung mit. Im Schritt „Netzquelle“ prüfen, ob die Einstellung noch stimmt.
* **Neue IP des Controller-Shelly:** Die zenDash-API liest ihre Werte vom Controller-Shelly. Deshalb auch das Script auf dem Dashboard-Shelly neu hochladen, damit es die neue Adresse kennt.
* **Neue IP eines Zendure-Speichers:** Das ist kein Shelly-Wechsel, aber genauso schnell erledigt – „Neu konfigurieren oder manuell updaten“, Konfiguration einlesen, im Schritt „Geräte“ die IP ändern, beide Scripte neu hochladen.
* Tipp: Gib deinen Shellys und Speichern im Router eine **feste IP-Adresse**, dann passiert das gar nicht erst.

---

## 6. Fehlermeldungen und Problemsituationen

### Mehrere Scripte auf einem Shelly

⚠️ **Pro Shelly sollte genau ein Script laufen.** Shellys haben nur wenig Script-Speicher. Liegen weitere Scripte darauf – auch gestoppte, alte oder Testscripte – kann es passieren, dass das neue Script nicht startet oder im Betrieb abstürzt. Beim Controller heißt das: **deine Regelung steht**.

Der Configurator prüft das deshalb vor jedem Direkt-Upload. Findet er weitere Scripte, zeigt er dir die Liste (mit Status „läuft“/„gestoppt“) und fragt:

* **„Ja, andere löschen und installieren“** – empfohlen. Die übrigen Scripte werden entfernt.
* **„Nein, andere behalten und installieren“** – nur wenn du genau weißt, dass der Speicher reicht. Prüfe ihn vorher mit [Speicher prüfen](#speicher-eines-shelly-prüfen).
* **„Abbrechen“** – auf dem Shelly wird nichts verändert.

Liegen mehrere Scripte **desselben Typs** auf dem Shelly (z. B. zwei Controller), ist „Behalten“ nicht möglich, weil unklar wäre, welches aktualisiert werden soll.

Controller und zenDash-API + Watchdog laufen aus demselben Grund **nie** gemeinsam auf einem Shelly. Der Configurator prüft schon im ersten Schritt, dass zwei verschiedene IP-Adressen eingetragen sind.

### Meldungen im Überblick

| Meldung | Was bedeutet das? | Was tun? |
|---|---|---|
| „Updaten“ ist ausgegraut: *Nur mit dem lokalen Helfer möglich* | Der Helfer läuft nicht. | [Helfer](#empfohlen-der-lokale-helfer-exe-installer) starten – er öffnet den Configurator selbst. |
| *Dein lokaler Helfer ist älter als diese Seite …* | Es läuft noch eine alte Version des Helfers. | Helfer schließen, aktuelle Version herunterladen und neu starten. |
| *Shelly nicht erreichbar* / *Shelly … nicht erreichbar* | Der Shelly antwortet nicht. | IP prüfen (in der Shelly-App oder im Router), Shelly eingeschaltet? Rechner im selben Netz (nicht im Gast-WLAN)? |
| Fenster *Passwort für Shelly …* | Der Passwortschutz des Shelly ist aktiv. | Das Passwort eingeben (Benutzer ist immer `admin`). Der Helfer behält es nur im Arbeitsspeicher, bis du ihn beendest. Ohne Helfer: Passwortschutz vorübergehend ausschalten, von Hand hochladen, wieder einschalten. |
| *Passwort falsch* | Das eingegebene Passwort passt nicht. | Erneut eingeben – es ist das Passwort aus der Shelly-App bzw. Weboberfläche. |
| *nicht installiert – bitte „Neu konfigurieren oder manuell updaten“* | Auf dem Shelly liegt kein passendes Script. | Über [„Neu konfigurieren oder manuell updaten“](#3-ersteinrichtung) einrichten. |
| *kein eindeutiges Script – bitte „Neu konfigurieren oder manuell updaten“* | Auf dem Shelly liegen mehrere Scripte desselben Typs. | „Neu konfigurieren oder manuell updaten“ – beim Hochladen die anderen Scripte löschen lassen. |
| *Config konnte nicht vom Shelly gelesen werden* | Die Konfiguration im Script ist nicht auffindbar (z. B. von Hand verändert). | „Neu konfigurieren oder manuell updaten“ und die Konfiguration aus deiner Sicherung einlesen. |
| *Versionen auf GitHub nicht abrufbar* / *GitHub-Version unbekannt* | Keine Verbindung zu GitHub. | Internetverbindung prüfen, später erneut „Versionen prüfen“. |
| *Auf … ist bereits das Script „…“ installiert – dieses Gerät ist hier aber für „…“ eingetragen. Sind die IP-Adressen vertauscht?* | Controller- und Dashboard-IP sind wahrscheinlich vertauscht. | **Abbrechen** und die IPs prüfen. Nur löschen, wenn du den Shelly wirklich umwidmen willst. |
| *Auf … sind n Scripte vorhanden* / *ein anderes Script installiert* | Weitere Scripte auf dem Shelly. | siehe [Mehrere Scripte](#mehrere-scripte-auf-einem-shelly) |
| *Upload abgebrochen – das Script auf dem Shelly ist unvollständig* | Die Verbindung ist während des Hochladens abgerissen. **Das Script läuft jetzt nicht.** | Sofort erneut „Direkt hochladen“. |
| *Hochgeladen …, aber das Script läuft nicht* | Das Script wurde übertragen, startet aber nicht. | In der Shelly-Weboberfläche unter „Scripts“ das Log ansehen. Häufig: zu wenig Speicher (andere Scripte entfernen) oder falsche Geräte-IPs. |
| *⚠️ Nur … Bytes frei* | Der Speicher ist knapp. | Andere Scripte auf dem Shelly entfernen. |
| *Das ist eine Config im alten Format …* | Konfiguration der alten Einzelscripte. | siehe [Umstieg](#umstieg-von-den-alten-einzelscripten) |
| *Konnte nicht erkennen, zu welchem Produkt diese Config gehört* | Unvollständig kopiert. | Den kompletten Block von `let CONFIG = {` bis `};` einfügen. |
| *Controller-Shelly und Dashboard-Shelly müssen zwei verschiedene Geräte sein* | Zweimal dieselbe IP eingetragen. | Zwei verschiedene Shellys verwenden. |
| *Fehler: … Internetverbindung prüfen …* beim Script-Download | GitHub nicht erreichbar. | Internetverbindung prüfen. |

### Probleme mit dem Helfer

| Situation | Was tun? |
|---|---|
| Das Fenster des Helfers geht sofort wieder zu bzw. meldet *konnte nicht auf 127.0.0.1:8787 lauschen* | Der Helfer läuft schon (anderes Fenster, evtl. minimiert) – diesen verwenden oder schließen und neu starten. |
| Der Browser öffnet sich nicht | Im Browser `http://127.0.0.1:8787` aufrufen. |
| Windows/macOS blockiert den Start | siehe [Wo finde ich den Configurator?](#empfohlen-der-lokale-helfer-exe-installer) |
| Der Configurator schlägt falsche Shelly-IPs vor | IP einfach im Feld überschreiben – oder die gemerkten IPs [zurücksetzen](#gemerkte-ips-zurücksetzen). |

---

## 7. How-Tos

### Bestehende Konfiguration einlesen

Im Schritt „Funktionen“ unter **„Bestehende Config einlesen“** einen kompletten Block `let CONFIG = { ... };` einfügen **oder** mit **„📂 Datei laden…“** eine gespeicherte Datei auswählen und dann „Einlesen & übernehmen“ klicken. Laden kannst du sowohl die Datei aus „💾 Nur CONFIG-Block speichern“ als auch ein komplettes Script aus „🔗 Komplettes Script von GitHub speichern“ – die Datei landet zuerst im Textfeld, übernommen wird erst mit dem Klick. Mit laufendem Helfer geht es auch direkt vom Shelly: **„📡 Vom Controller-Shelly lesen“** bzw. **„📡 Vom Dashboard-Shelly lesen“** holt die Config von der oben eingetragenen IP ins Textfeld. Der Configurator erkennt selbst, ob es der Controller oder zenDash-API + Watchdog ist. Am besten beide nacheinander einlesen – die Reihenfolge ist egal. Die Shelly-IPs werden dabei gleich mit übernommen.

### Script von Hand hochladen

Ohne Helfer (die Anleitung gibt es auch aufklappbar im Configurator):

1. Im Ergebnis-Schritt „🔗 Komplettes Script von GitHub speichern“ klicken.
2. Die IP des Shelly im Browser öffnen (z. B. `http://192.168.178.151`) und zu „Scripts“ wechseln.
3. Ein altes Script gleichen Namens stoppen und löschen. **Andere Scripte ebenfalls entfernen** (siehe [Mehrere Scripte](#mehrere-scripte-auf-einem-shelly)).
4. „Create script“ (bei älterer Firmware „Add script“), Namen vergeben, speichern.
5. Die heruntergeladene Datei mit einem Texteditor öffnen, alles kopieren und in den Code-Editor einfügen.
6. „Save“, dann „Start“ und **„Run on startup“** aktivieren.
7. Im Log prüfen, ob das Script fehlerfrei läuft.

### Speicher eines Shelly prüfen

Mit laufendem Helfer auf der Startseite den Bereich **„Speicher prüfen“** aufklappen, die IP eines beliebigen Shelly eintragen und **„🔍 Speicher prüfen“** klicken. Ab **25 000 Bytes Gesamtspeicher** ist alles gut. Läuft schon ein Script, ist der freie Speicher natürlich kleiner – deshalb rechnet der Configurator dann den Gesamtspeicher aus frei + belegt und zeigt auch, wie viel das Script belegt (und seine Spitze). Das funktioniert auch bei einem neuen Shelly ohne Script.

Zur Orientierung: Das Script zenDash-API + Watchdog belegt mit zwei Speichern im Betrieb rund 13,5 kB, in der Spitze rund 17,8 kB.

### Script ein- und ausschalten

Mit laufendem Helfer (ab 3.3.0) steht oben auf der Startseite unter **„Deine Shellys“** neben jedem Shelly ein **Schalter** mit dem aktuellen Zustand („läuft“ bzw. „gestoppt“). Er schaltet nur das Script der Suite auf diesem Shelly, andere Scripte bleiben unberührt.

- Vor jedem Schalten kommt eine **Sicherheitsabfrage**, erst nach **„Starten“** bzw. **„Stoppen“** passiert etwas.
- Das Schalten gilt **dauerhaft**: **Ein** startet das Script und schaltet den Autostart ein, es läuft also auch nach einem Neustart des Shellys wieder. **Aus** stoppt das Script und schaltet den Autostart aus, es bleibt auch nach einem Neustart aus, bis du es wieder einschaltest.
- **Controller aus** heißt: Es wird nicht mehr geregelt. **Dashboard-Shelly aus** heißt: Das Dashboard bekommt keine Daten mehr, die Regelung läuft weiter.
- Wurde der Autostart am Shelly selbst anders eingestellt, steht das neben dem Zustand, z. B. „läuft · Autostart aus“.
- Liegt auf dem Shelly kein passendes Script oder mehrere davon, steht dort „kein passendes Script“ und es gibt keinen Schalter.
- Die IPs stammen aus dem letzten Upload (siehe [Gemerkte IPs zurücksetzen](#gemerkte-ips-zurücksetzen)).

### Konfiguration sichern

Nach jeder Änderung im Ergebnis-Schritt „💾 Nur CONFIG-Block speichern“ oder „🔗 Komplettes Script von GitHub speichern“ klicken und die Datei aufbewahren. Das komplette Script trägt die Version im Dateinamen – praktisch, wenn du mehrere Stände behalten willst. Beide Dateien kannst du später per „📂 Datei laden…“ wieder [einlesen](#bestehende-konfiguration-einlesen). Damit bist du bei einem Shelly-Defekt oder -Wechsel in wenigen Minuten wieder startklar.

### Log aufzeichnen

Für die Fehlersuche – etwa wenn ein Script nicht startet oder sich merkwürdig verhält – zeichnet der Configurator die Meldungen eines Shelly auf. Das geht nur mit dem [lokalen Helfer](#empfohlen-der-lokale-helfer-exe-installer).

1. Im Startdialog **„Log aufzeichnen“** wählen.
2. Die IP des Shelly eintragen (oder auf Controller-Shelly bzw. Dashboard-Shelly klicken) und **„Scripte anzeigen“**.
3. Das gewünschte Script auswählen.
4. Die Dauer wählen: **140 Sekunden** oder **900 Sekunden** (15 Minuten).
5. **„Aufzeichnung starten“** klicken.

Der Helfer stoppt das Script, startet es neu und schreibt für die gewählte Dauer mit. Danach wird das Log automatisch als Datei gespeichert, z. B. `zerooutput_multi_kvs_v5.1.7_261010-1432.log`. Die letzten Zeilen siehst du direkt im Configurator. Läuft das Script nach der Aufzeichnung nicht, weist der Configurator darauf hin – die Ursache steht dann meist im Log.

* **Gefiltert (Standard):** Häkchen bei „Nur Ausgaben des gewählten Scripts aufzeichnen“ – im Log steht nur, was das Script selbst ausgibt.
* **Ungefiltert:** Häkchen entfernen – dann kommen alle Meldungen des Shelly dazu, auch Systemmeldungen. Das brauchst du, wenn das Script nicht startet, denn Fehler beim Start oder zu wenig Speicher meldet der Shelly als Systemmeldung. Zeilen des Scripts sind dann mit `[Script 8]` markiert.

Zur Größe: 900 Sekunden sind beim Controller rund 225 Regelzyklen. Gefiltert wird das Log je nach Anzahl der Speicher etwa 150–450 KB groß, ungefiltert entsprechend mehr – für einen Texteditor kein Problem.

**Maskierung:** Webhook-IDs, Tokens, API-Keys, Passwörter und Telefonnummern werden beim Aufzeichnen durch `***` ersetzt, von Seriennummern bleiben nur die letzten 4 Zeichen. IP-Adressen bleiben stehen, weil sie für die Fehlersuche gebraucht werden. So kannst du das Log leichter in einem Issue oder Forum teilen – schau es vorher trotzdem kurz durch.

⚠️ Beim Controller pausiert die Regelung während des Neustarts für einige Sekunden. Seite und Helfer bis zum Ende offen lassen. Ist das Debug-Log auf dem Shelly ausgeschaltet, schaltet der Helfer es nur für die Aufzeichnung ein und danach wieder aus.

Tipp: Für mehr Details vorher die [Debug-Ausgaben](#die-funktionen-im-ergebnis-schritt) des Scripts einschalten.

Für Aufzeichnungen über Stunden gibt es den [Websocket-Log-Grabber](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/Script_poller).

### Gemerkte IPs zurücksetzen

Der Helfer speichert die IPs in der Datei `zendure_helper_config.json` – entweder neben der Helfer-Datei oder, falls dort nicht geschrieben werden darf, hier:

* **Windows:** `%APPDATA%\ZendureHelper\`
* **macOS:** `~/Library/Application Support/ZendureHelper/`

Datei löschen, und der Configurator fragt beim nächsten Start wieder nach den IPs.

### Integrität des Downloads prüfen

Zu jeder Datei liegt auf der [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) eine gleichnamige `.sha256`-Datei. Damit prüfst du, dass dein Download genau die Datei ist, die der Build erzeugt hat.

**Windows (PowerShell)** – gibt `True` oder `False` aus:

```powershell
(Get-FileHash .\zendure_local_helper-windows.exe -Algorithm SHA256).Hash -eq (Get-Content .\zendure_local_helper-windows.exe.sha256).Split(' ')[0]
```

Für die 32-Bit-Version `zendure_local_helper-windows-x86.exe` einsetzen.

**macOS (Terminal):**

```bash
shasum -a 256 -c zendure_local_helper-macos.sha256
```

`OK` = alles in Ordnung. `FAILED` = Datei **nicht** ausführen, neu herunterladen.

---

## 8. Download

Im Configurator selbst: Startdialog → **„Downloads“** – Helfer und Dashboard-Proxy in der neuesten Version, das eigene Betriebssystem ist hervorgehoben, dazu die Apps für Home Assistant.

| Was | Links |
|---|---|
| Helfer Windows (64 Bit) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows.exe.sha256) |
| Helfer Windows (32 Bit) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows-x86.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows-x86.exe.sha256) |
| Helfer macOS (Apple Silicon) | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-macos.sha256) |
| Dashboard-Proxy Windows | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-windows.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-windows.exe.sha256) |
| Dashboard-Proxy macOS | [Download](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-macos.sha256) |
| Alle Versionen | [Releases-Seite](https://github.com/surfer1264/Zendure-Stuff/releases/latest) |
| Web-Configurator | [im Browser öffnen](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |

Quelldateien – **Ansehen** öffnet die Datei auf GitHub, **Download** liefert die reine Datei. Öffnet der Browser sie nur als Text: Rechtsklick → „Link speichern unter …“.

| Datei | Wofür | Links |
|---|---|---|
| `zendure-multi-configurator_multilang.html` | Configurator als einzelne HTML-Datei | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |
| `zendure_local_helper.py` | Helfer als Python-Script | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) |
| `proxy_start.cmd` | Helfer per Python starten (Windows) | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) |
| `CHANGELOG.md` | Änderungen je Version | [Ansehen](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md) · [Download](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/CHANGELOG.md) |
