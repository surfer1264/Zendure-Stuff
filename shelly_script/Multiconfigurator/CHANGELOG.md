# Changelog Multi-Configurator und lokaler Helfer

## 3.6.2

**Ziel:** Die Empfehlung fürs Regel-Intervall berücksichtigt Bridge-Geräte anderer Anbieter.

- **Bridge-Geräte werden erkannt:** an der Adresse mit Port und Name, z. B. `192.168.178.20:8090/hyper`. Zendure-Speicher haben eine reine IP.
- **Neue Formel:** 3000 ms + 500 ms je Gerät + 500 ms je Bridge-Gerät. Beispiel: 2 Speicher + 1 Bridge-Gerät = 5000 ms. Ohne Bridge bleibt alles wie bisher.
- Hinweise und Zusammenfassung nennen die Bridges nur, wenn es welche gibt („3 Gerät(en), davon 1 Bridge“).
- Beim Update bleibt ein eigener Wert erhalten; weicht er von der neuen Empfehlung ab, erscheint wie gewohnt der Hinweis mit „Empfehlung übernehmen“ / „Beibehalten“.
- DE/EN/FR.

Keine Änderung am CONFIG-Block nötig.

## 3.6.1

**Ziel:** Der Configurator liefert nur noch Shelly-Scripte aus einem veröffentlichten Release, nie einen Zwischenstand.

- **Scripte immer aus dem letzten Release.** Bisher holte der Configurator Controller und zendash beim Erzeugen, Herunterladen und Hochladen vom aktuellen Entwicklungsstand (`main`) – nur der Update-Dialog nahm den Release-Stand. Eine Änderung, die nach GitHub hochgeladen, aber noch nicht veröffentlicht war, landete so schon auf den Shellys. Jetzt nimmt der Configurator in allen Fällen die an das Release gebundene Adresse aus `versions.json`. Ist `versions.json` nach 6 Sekunden nicht erreichbar, nimmt er wie bisher `main`.
- Angezeigte Version, heruntergeladene Datei und hochgeladenes Script stammen damit immer aus demselben Release.
- Home-Assistant-App 3.6.1.0.

Keine Änderung am CONFIG-Block nötig.

## 3.6.0

**Ziel:** Nach dem Entfernen oder Umsortieren von Speichern die Live-Einstellungen mit einem Knopf wieder den richtigen Speichern zuordnen.

- **Neu im Startdialog: „Geräte entfernt oder umsortiert?“** (nur mit Helfer). Die Live-Einstellungen (`zdmc_dev{i}_…`) hängen an der Position in der Geräteliste. Nach dem Entfernen oder Umsortieren gelten Reserve, Sperren und „zuletzt voll“ sonst für den falschen Speicher. Bisher mussten die Keys von Hand gelöscht werden.
  - Die Seite erklärt, wann das nötig ist (Speicher entfernt, der nicht der letzte war, Reihenfolge geändert, Speicher an einer Stelle ersetzt, falsche Werte im Dashboard) und wann nicht (hinten angefügt, letzter entfernt).
  - Vorher steht, was verloren geht: Werte aus Dashboard, Zeitplan und Home Assistant, das Datum der letzten Vollladung, ein laufendes manuelles Laden. Der Knopf „Einstellungen neu zuordnen“ geht erst nach dem Häkchen „beide Scripte mit der neuen Geräteliste hochgeladen“.
  - Danach eine Liste, was zu prüfen ist: Zeitplan („folgt Plan“, Auto-Kalibrierung, Kälte-Weckruf je Speicher), Dashboard, Home-Assistant-Automationen, ThingSpeak-Kanäle und ThingsBoard-Tokens je Hub.
- **Ablauf im Helfer:** zendash stoppen → Controller stoppen → alle `zdmc_*`-Keys auf dem Controller-Shelly löschen (andere Keys bleiben) → Controller starten → warten, bis er die Keys aus seinem CONFIG-Block neu angelegt hat (höchstens 2 Minuten) → zendash starten. Gestartet wird nur, was vorher lief; der Autostart bleibt unverändert. Scheitert ein Schritt, startet der Helfer trotzdem beide Scripte wieder und meldet, welches läuft. Mit `kvsEnabled: false` im Controller ändert er nichts.
- Neuer Helfer-Endpunkt `/api/kvs_reset` (Hintergrund-Job wie bei der Log-Aufzeichnung), Fähigkeit `kvs_reset`. Mit älterem Helfer zeigt die Seite einen Hinweis zum Aktualisieren.
- Getestet: 19 Prüfungen gegen nachgebildete Shellys (Reihenfolge, nur `zdmc_*` gelöscht, Fehler beim Löschen und beim Start, Controller vorher aus, ohne Dashboard-Shelly, KVS aus, Job-Ablauf). Seite in hell und dunkel angesehen.
- Texte und Doku DE/EN/FR. Home-Assistant-App 3.6.0.0.

Keine Änderung am CONFIG-Block nötig.

## 3.5.2

**Ziel:** Den Configurator als Paket auf der Synology DiskStation betreiben.

- **Neu: Synology-Paket** für DSM 7 (`zendureconfigurator-3.5.2-1-noarch.spk`, auf der Releases-Seite). Installation im Paket-Zentrum über „Manuelle Installation“, Configurator unter `http://<IP-der-DiskStation>:8787/`, Eintrag im DSM-Hauptmenü und Knopf „Öffnen“. Reines Python, läuft mit dem Python 3.8 von DSM auf ARM und Intel.
  - **Nur bei Bedarf:** Der Helfer lauscht im Heimnetz ohne Anmeldung. Deshalb im Paket-Zentrum starten, nach dem Einrichten stoppen. Er stoppt nach 2 Stunden von selbst, auch nach einem Neustart der DiskStation.
  - Aufruf über die IP-Adresse oder den Namen der DiskStation (`http://diskstation:8787`, auch `diskstation.local`). Andere Namen und QuickConnect lehnt die Herkunftsprüfung ab. „Auf diesem Rechner installieren“ ist gesperrt. Gemerkte Shelly-Adressen bleiben bei Updates erhalten.
  - Gebaut vom neuen Workflow „Synology-Paket Configurator“ bei jedem Release. Vorher läuft ein Probelauf unter Linux mit Python 3.8: Start, Seite, Herkunftsprüfung, Selbst-Stopp, Stopp. Anleitung DE/EN/FR: [Synology-Paket](Synology_zendure_configurator/INSTALLATION.md).
- **Helfer: eigene Gerätenamen zulassen.** Lauscht der Helfer im Netz, nimmt er Anfragen seiner eigenen Seite bisher nur an, wenn sie über eine IP-Adresse geöffnet ist. Neu: Die Umgebungsvariable `ZENDURE_HELPER_HOSTS` nennt zusätzliche Namen des Geräts. Das Synology-Paket setzt dort den Namen der DiskStation ein. Behebt „origin not allowed“ beim Hochladen über `http://diskstation:8787`. Fremde Namen bleiben gesperrt (Schutz vor DNS-Rebinding). EXE, Installation und Home-Assistant-App verhalten sich unverändert.
- Home-Assistant-App 3.5.2.0 (nur Version, gleicher Code).

Keine Änderung am CONFIG-Block nötig.

## 3.5.1

**Ziel:** Die Statistik-Auswertung braucht ab 2.0.0 kein `pandas` mehr, also fragt der Configurator auch nicht mehr danach.

- **Keine pandas-Prüfung mehr:** Der Helfer startet beim Prüfen von Python keinen zusätzlichen Prozess für `pandas` (spart etwa 1 s). Das Feld `pandas` fällt aus der Antwort weg.
- **Keine pandas-Hinweise mehr:** Die Zeile „pandas gefunden/fehlt“ und der Befehl zum Nachinstallieren entfallen. Geblieben ist der Hinweis, wenn das gefundene Python für die Auswertung zu alt ist (nötig 3.8).
- Texte und Doku DE/EN/FR, Termux-Anleitung ohne `pandas`/`numpy` und ohne zusätzliche Paketquelle. Home-Assistant-App 3.5.1.0.

Keine Änderung am CONFIG-Block nötig.

## 3.5.0

**Ziel:** Speicher und ihre Werte nicht mehr von Hand suchen und abtippen müssen.

- **Neuer Knopf „Speicher suchen und Werte holen“** im Schritt „Geräte“ (nur mit Helfer). Ein Knopf für beides: Der Helfer sucht die Speicher im Heimnetz und liest aus ihrem Report Typ, SoC, Einspeisegrenze (`inverseMaxPower` → max. Leistung), höchste Ladeleistung (`chargeMaxLimit` → max. Ladeleistung), Reserve (`minSoc`) und Ladegrenze (`maxSoc` aus `socSet`).
- **Erkennung am Inhalt:** Gefragt wird jede Adresse im eigenen /24-Netz, zuerst nur Port 80 (0,4 s), dann `/properties/report`. Als Speicher zählt nur eine Antwort mit `product`, `properties` und `packData`. Zähler (D0, 3CT) und fremde Geräte fallen heraus. Im Heimnetz mit 254 Adressen rund 2 s.
- **Welche Netze:** aus den Shelly-Adressen der Seite, den gemerkten Einstellungen und der eigenen Adresse, höchstens vier /24-Netze, nur private Adressbereiche. Schon eingetragene Speicher-Adressen mit Port und Name (Bridge, 3.4.7) werden direkt gefragt.
- **Nur auf Klick:** Die Liste zeigt je Speicher „neu“ oder „eingetragen als …“ mit den Abweichungen. „Hinzufügen“ füllt zuerst ein leeres Gerät, „Werte übernehmen“ ändert nur die Werte, nicht den Namen. „Alle übernehmen“ für alle auf einmal. Steht die Ladegrenze am Gerät unter 100 %, warnt die Liste (Kalibrierung und „voll“ gehen dann nicht).
- **Datenschutz:** Seriennummern verlassen den Helfer nicht. Gesucht wird nur auf Knopfdruck.
- Neuer Helfer-Endpunkt `/api/scan`, Fähigkeit `device_scan`. Mit älterem Helfer zeigt die Seite einen Hinweis zum Aktualisieren.
- Texte und Doku DE/EN/FR. Home-Assistant-App 3.5.0.0.
- Getestet: 13 Prüfungen der Suche mit nachgebildeten Geräten (SF800, 2400 Pro Report-Version 4 über Bridge-Pfad, D0-Zähler, 404, öffentliche Adressen), echtes Heimnetz (2 Speicher in 1,7 s) und Browser DE/EN/FR ohne Fehler.

Keine Änderung am CONFIG-Block nötig.

## 3.4.7

**Ziel:** Speicher hinter der Bridge eines anderen Anbieters lassen sich eintragen, ohne das Script von Hand zu ändern.

- **Speicher-Adresse mit Port und Name:** Im Schritt „Geräte“ nimmt das Feld jetzt auch `IPv4:Port/Name` an, z. B. `192.168.178.20:8090/hyper` für eine MQTT-Bridge (#202). Bisher galt nur eine reine IPv4-Adresse.
- Gilt an allen drei Stellen: Weiter-Prüfung des Schritts, Knopf „Testen“ (öffnet `http://192.168.178.20:8090/hyper/properties/report`) und Einlesen einer Konfiguration. Bisher fielen solche Geräte beim Einlesen heraus.
- Adressen der Shellys (Controller, Dashboard, Netzquelle) bleiben reine IPv4.
- Controller und zendash setzen die Adresse nur vor `/properties/report` bzw. `/properties/write` und brauchen keine Änderung. Die Bridge muss den Report wie ein Gerät mit zenSDK liefern. Für die Regelgüte über eine Bridge gibt es keine Unterstützung.
- Hinweis am Feld und Doku (DE/EN/FR). Home-Assistant-App 3.4.7.0.

Keine Änderung am CONFIG-Block nötig.

## 3.4.6

**Ziel:** Ein Shelly Pro 3EM im einphasigen Betrieb lässt sich ohne Codeänderung als Netzquelle nutzen.

- **Neue Vorlage „Shelly Pro 3EM (einphasig)“** bei der Netzquelle http_json: setzt `/rpc/EM1.GetStatus?id=0` und das Feld `act_power`. Im Profil `monophase` misst jede Zange einzeln (`em1:0` bis `em1:2`), die Summe `em:0` für „lokal“ und „remote“ fehlt dort (#197).
- Hinweis zur Vorlage (DE/EN/FR): richtige Zange über `id=0`, `1` oder `2`, echte IP statt `127.0.0.1` (Controller und zendash nutzen dieselbe URL), Vorzeichen prüfen.
- Der Hilfetext der Auswahl „JSON-über-HTTP-Schnittstelle“ nennt den Shelly Pro 3EM (einphasig, Profil „monophase“) ebenfalls.
- Home-Assistant-App 3.4.6.0.

Keine Änderung am CONFIG-Block nötig.

## 3.4.5

**Ziel:** Es läuft nie unbemerkt ein zweiter Helfer auf demselben Port.

- **Port exklusiv:** Unter Windows konnte sich ein zweiter Helfer ohne Fehler auf Port 8787 setzen (`SO_REUSEADDR`, Standard des Python-Webservers). Dann beantwortete zufällig der eine oder der andere die Anfragen – z. B. ein alter Helfer aus der Installation und einer aus dem Repo. Jetzt belegt der Helfer den Port unter Windows exklusiv (`SO_EXCLUSIVEADDRUSE`); Linux und Mac verhielten sich schon richtig.
- **Klare Meldung:** Läuft dort schon ein Helfer, meldet der neue „Auf Port 8787 laeuft schon ein Helfer (Version …)“, öffnet dessen Seite im Browser und beendet sich. Die EXE lässt das Fenster dafür 15 s offen. Ist der Port von einem anderen Programm belegt, nennt die Meldung `ZENDURE_HELPER_PORT`.
- Gilt auch gegenüber älteren Helfern: Ein neuer startet nicht neben einem alten, ein alter nicht neben einem neuen.
- Getestet unter Windows: neu+neu, alt+neu, neu+alt – jeweils beendet sich der zweite mit Exit-Code 1, der erste läuft weiter; Neustart nach dem Beenden geht sofort.
- Anleitung, Fehlermeldungen: neue Meldung (DE/EN/FR). Home-Assistant-App 3.4.5.0.

Keine Änderung am CONFIG-Block nötig.

## 3.4.4 / auto_update.py 1.2.0

**Ziel:** Der Configurator schlägt bei „Auf diesem Rechner installieren“ den Ordner vor, in dem schon installiert ist, statt jedes Mal `~/Zendure`.

- **Vorschlag für den Zielordner**, in dieser Reihenfolge: die Installation, aus der der Helfer selbst läuft (`start_configurator`), sonst der zuletzt erfolgreich installierte Ordner, sonst wie bisher `Zendure` im Benutzerordner. Der gemerkte Ordner zählt nur, wenn dort noch eine `install.json` liegt.
- **Gemerkt im Benutzerordner** (`zendure_helper_config.json`, Schlüssel `install_path`; Windows `%APPDATA%\ZendureHelper`, Mac `~/Library/Application Support/ZendureHelper`, Linux `~/.config/zendure-helper`), nicht neben der EXE. So findet jede EXE, egal wo sie liegt, und der installierte Helfer denselben Ordner. Nur der Pfad, keine Zugangsdaten.
- Gemerkte Shelly-IPs und der Pfad überschreiben sich nicht gegenseitig, wenn sie in derselben Datei liegen.
- **`auto_update.py` 1.2.0:** Liegt das Script nicht in einer Installation (z. B. im Repo) und ist kein `--ziel` angegeben, nimmt `--suite` den vom Helfer gemerkten Ordner.
- Getestet mit dem Paket von Release 11.21: Installation in einen Testordner, Vorschlag danach dieser Ordner, Rückfall ohne `install.json`, Helfer aus der Installation, IP und Pfad in derselben Datei, `auto_update.py --nur suite --pruefen` aus dem Repo findet die gemerkte Installation.
- Home-Assistant-App 3.4.4.0 (dort ist die Installation ausgeschaltet, sonst unverändert).

Keine Änderung am CONFIG-Block nötig.

## 3.4.3

**Ziel:** Für das Auto-Update gibt es nach „Auf diesem Rechner installieren“ eine eigene Start-Datei je Plattform, auch für die Aufgabenplanung und cron.

- **Neue Start-Datei `start_auto_update`** im Zielordner (Windows `.cmd`, Mac `.command`, Linux `.sh`), angelegt mit dem Teil Configurator. Sie startet `auto_update.py --suite` mit dem gefundenen Python, weitere Optionen werden angehängt (z. B. `--ctrl`, `--zdw`, `--pruefen`).
- **Windows:** Beim Doppelklick wartet das Fenster am Ende auf eine Taste. Mit `/auto` als erstem Parameter wartet es nicht und gibt den Exit-Code von `auto_update.py` weiter – für die Aufgabenplanung, die sonst am Tastendruck hängen bliebe.
- Die Ergebnisseite der Installation zeigt die Datei als „Auto-Update (Shellys und Installation)“ mit Kopierknopf und Hinweis auf `/auto` bzw. cron. DE/EN/FR.
- Anleitung Kapitel 5 und 9: Start-Datei, Beispiele für Aufgabenplanung und cron damit; die bisherigen Befehle stehen als Weg für ältere Installationen dabei. DE/EN/FR.
- Bestehende Installationen bekommen die Datei beim nächsten „Auf diesem Rechner installieren“ bzw. `auto_update.py --suite` über einen Helfer ab 3.4.3.
- Getestet: Start-Dateien für Windows, Linux und Mac erzeugt; unter Windows Doppelklick-Weg mit Warten, `/auto` ohne Warten mit Parametern, Exit-Code und Umleitung ins Log, auch als echte Aufgabe der Aufgabenplanung; Linux-Datei unter `sh`.
- Home-Assistant-App 3.4.3.0 (dort ist die Installation ausgeschaltet, sonst unverändert).

Keine Änderung am CONFIG-Block nötig.

## auto_update.py 1.1.0

**Ziel:** Ein geplanter Lauf hält auch die Installation auf dem Rechner aktuell, nicht nur die Shelly-Scripte.

- **Neu `--suite`:** aktualisiert vor den Shellys die Python- und HTML-Dateien der Installation, wie „Auf diesem Rechner installieren“. Vergleicht die Version in `install.json` mit dem neuesten Release und installiert bei Bedarf dieselben Teile neu (über `/api/install` des Helfers, Prüfsummen wie gewohnt). Eigene `.json`-Dateien bleiben.
- **`--nur suite`:** nur die Installation, keine Shellys. **`--ziel ORDNER`:** anderer Installationsordner, Standard ist die Installation, in der das Script liegt.
- Ein von `auto_update.py` gestarteter Helfer wird nach dem Suite-Update neu gestartet, die Shellys laufen dann schon über den neuen Helfer.
- Abbruch mit Exit-Code 2, wenn der Ordner keine Installation der Suite ist (`install.json` fehlt). `--pruefen` und `--immer` gelten auch für die Installation.
- Getestet gegen das echte Release 11.19: 11.18 → 11.19 mit eigener `analyse_config.json` (blieb), zweiter Lauf „aktuell“, fremder Ordner abgelehnt, Gesamtlauf aus einer Installation mit Neustart des Helfers und Shelly-Update.

Keine Änderung am CONFIG-Block nötig.

## auto_update.py 1.0.0

**Ziel:** Shelly-Scripte ohne Browser aktualisieren, z. B. aus der Aufgabenplanung oder cron.

- **Neues Script `local_helper/auto_update.py`**, nutzt die vorhandene API des Helfers (`/api/inspect`, `/api/config`, `/api/upload`, `/api/script`). Läuft kein Helfer, startet es ihn ohne Browser und beendet ihn danach.
- Neues Script aus dem Versions-Manifest (Prüfsumme wird geprüft) oder mit `--lokal` aus der Installation. Der CONFIG-Block vom Shelly bleibt unverändert, der alte Code wird vorher im Ordner `sicherung` abgelegt (nicht im Git).
- Bricht ohne Änderung ab bei anderem `CONFIG_SCHEMA`, fehlendem oder mehrdeutigem Script, weiteren Scripten ohne `--fremde`, fehlendem Passwort. Exit-Code 0/1/2 für Automatisierung.
- Im Installationspaket `zendure_suite.zip` im Teil Configurator. Doku: Abschnitt „Update ohne Browser“, DE/EN/FR.
- Getestet gegen einen nachgebauten Shelly: Update, „aktuell“, Quelle Manifest und lokal, fremde Scripte behalten/löschen, Schema, Passwort, kein Script, nicht erreichbar.

Keine Änderung am CONFIG-Block nötig.

## 3.4.2

**Ziel:** Nach „Auf diesem Rechner installieren“ liegen auch die beiden Shelly-Scripte als Vorlage auf dem Rechner, und die Seite zeigt, ob `pandas` für die Statistik-Auswertung vorhanden ist.

- **Shelly-Scripte immer dabei:** `Controller/zerooutput_multi_kvs_mini.js` und `zendash_watch_API_ZenSDK/zendash_watch_mini.js` werden bei jeder Installation mit entpackt, ohne Auswahl auf der Seite. Es sind die minifizierten Fassungen ohne eigene Einstellungen; zum Anpassen von Hand den CONFIG-Block ausfüllen. Fertig konfigurierte Scripte erzeugt und lädt weiter der Configurator.
- Bei jeder Installation werden sie durch die aktuelle Version ersetzt. Die Ergebnisseite nennt beide Dateien.
- Paket: Teile mit dem Kennzeichen „immer“ entpackt der Helfer ab 3.4.2 ohne Auswahl. Ältere Helfer lassen sie aus.
- **pandas wird geprüft:** Der Helfer prüft beim gefundenen Python, ob `pandas` vorhanden ist (etwa 1 s), und ob die Version für die Statistik-Auswertung reicht (ab 3.8). Die Seite zeigt „✓ pandas … gefunden“ oder den Befehl zum Nachinstallieren mit genau diesem Python, z. B. `py -3 -m pip install pandas`. Der Hinweis nach der Installation nennt `pandas` nur noch, wenn es fehlt.
- **Neue Dateinamen im Release** (ab 11.19): Helfer `Installer_smdc.exe` (Windows 64 Bit), `Installer_smdc-x86.exe` (32 Bit), `Installer_smdc-macos`; Dashboard-Proxy `Dashboard_smdc.exe`, `Dashboard_smdc-macos`. Bisher `zendure_local_helper-…` und `zendure_proxy-…`. Download-Links im Startdialog und in der Doku zeigen auf die neuen Namen. Alte feste Links auf `…/releases/latest/download/zendure_…` funktionieren ab 11.19 nicht mehr. Programm, Einstellungen und Datenordner sind unverändert.
- DE/EN/FR.

Keine Änderung am CONFIG-Block nötig.

## 3.4.1

**Ziel:** Auch die Statistik-Auswertung lässt sich über „Auf diesem Rechner installieren“ einrichten.

- **Neuer Teil „Statistik-Auswertung“:** `analyse.py`, `bericht.py`, `analyse.cmd` und die Schriften für den Bericht, Ordner `stat/auswertung`. Eigene Einstellungen (`analyse_config.json`) bleiben bei einer erneuten Installation erhalten.
- Nach der Installation zeigt die Seite, was noch fehlt: einmalig `pandas` installieren (Python ab 3.8), Logs in den Ordner `stat` legen, `analyse.cmd` starten.
- Das Paket `zendure_suite.zip` enthält den Teil ab Release 11.18.
- **Klare Meldung, wenn ein Teil im Paket fehlt:** Ist ein gewählter Teil neuer als das Paket des neuesten Releases, nennt die Seite Teil und Release und rät, ihn bis zum nächsten Release abzuwählen. Bisher kam nur „Unbekannte Auswahl: stat“. Es wird nichts geschrieben.
- DE/EN/FR.

Keine Änderung am CONFIG-Block nötig.

## 3.4.0

**Ziel:** Configurator, Dashboard-Proxy und Script Poller lassen sich mit wenigen Klicks auf dem eigenen Rechner installieren, ohne Dateien einzeln herunterzuladen.

- **Neue Wahl auf der Startseite „Auf diesem Rechner installieren“.** Erscheint nur, wenn die Seite vom Helfer auf diesem Rechner kommt, als EXE oder Python-Script (nicht im Web-Configurator, nicht in der Home-Assistant-App). Die installierten Teile brauchen Python, auch wenn der Helfer als EXE läuft.
- **Ablauf:** Python wird geprüft (ab 3.7), das neueste Release angezeigt, Teile gewählt (Configurator, Dashboard, Script Poller), Zielordner eingetragen (Vorschlag `Zendure` im Benutzerordner), installieren.
- **Quelle:** `zendure_suite.zip` aus dem neuesten Release. Der Helfer prüft die SHA-256 des Pakets und jeder Datei, keine `.md`-Dateien.
- **Zielordner wird geprüft:** Laufwerk, Systemordner, Datei statt Ordner und fremde Ordner mit Inhalt werden abgelehnt. Eine vorhandene Installation wird erkannt, ihre Teile sind vorgewählt.
- **Eigene Einstellungen bleiben:** Vorhandene `.json`-Dateien (z. B. Helfer- und Proxy-Config) werden nicht überschrieben.
- **Start-Befehle:** Nach der Installation zeigt die Seite die Start-Dateien für Configurator und Dashboard mit Kopierknopf (Windows `.cmd`, sonst `.command`/`.sh`). Der Dashboard-Proxy startet leise (`-q`, keine Zeile je Zugriff). Weitere Parameter werden durchgereicht, z. B. `start_dashboard -s` für ganz still.
- Helfer: neues Feature `install`, `GET /api/install/check`, `POST /api/install` (nur JSON), `GET /api/install/status`. Nur von der eigenen Seite und nur bei Bindung an 127.0.0.1.
- **Startseite neu geordnet:** „Speicher prüfen“ steht direkt unter „Deine Shellys“, der Ko-fi-Hinweis ganz unten unter den Knöpfen.
- DE/EN/FR.

Keine Änderung am CONFIG-Block nötig.

## 3.3.2

**Ziel:** „Updaten“ und die anderen Helfer-Funktionen bleiben verfügbar, auch wenn der Helfer einmal langsam antwortet.

- **Helfer gilt erst nach drei Fehlversuchen in Folge als weg.** Bisher reichte eine einzige Antwort über 800 ms, z. B. während der Helfer mit einem Shelly sprach oder auf einem langsamen Rechner. Dann war „Updaten“ ausgegraut und kam nicht wieder.
- **Längere Zeitlimits:** Die erste Suche nach dem Helfer wartet 1,5 s statt 0,8 s. Ist der Helfer schon erkannt, wartet sie 4 s. Das Laden der Helfer-Einstellungen wartet 3 s statt 0,8 s.
- **Seite fängt sich von selbst:** Fehlt der Helfer oder gab es einen Aussetzer, fragt die Seite auf Startseite, Produktauswahl und Ergebnisseite nach 1 s (Aussetzer) bzw. 5 s (Helfer weg) erneut nach. Ein später gestarteter Helfer wird so ohne Neuladen erkannt.
- **Helfer:** Bricht der Browser eine Anfrage ab, bevor die Antwort kommt, gibt die Konsole keinen Fehler-Traceback (`BrokenPipeError`/`ConnectionResetError`) mehr aus.

Keine Änderung am CONFIG-Block nötig.

## 3.3.0

**Ziel:** Die Scripte auf beiden Shellys lassen sich direkt auf der Startseite ein- und ausschalten, ohne die Weboberfläche des Shellys zu öffnen.

- **Ein/Aus-Schalter je Shelly** unter „Deine Shellys“, mit Zustand („läuft“ / „gestoppt“). Geschaltet wird nur das Script der Suite (Controller bzw. zenDash-API + Watchdog), erkannt am Script-Typ. Andere Scripte bleiben unberührt. Kein oder mehr als ein passendes Script: kein Schalter, Hinweis „kein passendes Script“.
- **Sicherheitsabfrage** vor jedem Schalten, für Ein und Aus und bei beiden Shellys. Sie nennt Shelly, IP und die Folge (Controller aus: keine Regelung mehr).
- **Dauerhaft:** Ein = Autostart an und starten, Aus = Autostart aus und stoppen. Der Zustand nach dem Schalten wird vom Shelly zurückgelesen. Weicht der Autostart vom Laufzustand ab, steht das dabei („läuft · Autostart aus“).
- Helfer: neues Feature `script_control`, `GET /api/script?ip=…&key=ctrl|zdw` (Zustand) und `POST /api/script` `{ip, key, run}` (nur JSON). `/api/inspect` liefert zusätzlich `enable`. Passwortgeschützte Shellys wie bisher über die Passwortabfrage. Ein älterer Helfer zeigt keinen Schalter.
- DE/EN/FR.

Keine Änderung am CONFIG-Block nötig.

## 3.2.0

- **Ergebnisseite neu gegliedert**, ein Fluss von oben nach unten:
    1. **Übersicht:** welches Script auf welchen Shelly geht, mit Version (beim Update „installiert → neu“). „Deine Entscheidungen“ zum Aufklappen, beim Update eingeklappt.
    2. **Vor dem Hochladen:** Regel-Intervall, Debug-Ausgaben und „Alten Stand sichern“ an einer Stelle.
    3. **Hochladen** (nur mit Helfer): ein Knopf je Script, bei zwei Scripten zusätzlich **„⚡ Beide hochladen“** – erst Controller, dann zenDash-API + Watchdog, hält bei einer Rückfrage oder einem Fehler an.
    4. **Dashboard-Proxy:** Links zum passenden Proxy als eigener Block (nur wenn das Dashboard dabei ist).
    5. **Script oder Konfiguration sichern:** komplettes Script, CONFIG-Block speichern oder kopieren, CONFIG-Block ansehen. Ohne Helfer ist das der Hauptweg.
    6. **So lädst du das Script auf den Shelly hoch:** Anleitung als eigener Block am Ende, ohne Helfer aufgeklappt.
- **Kontraste nach WCAG 2.1 AA** in heller und dunkler Darstellung geprüft und angehoben: Ränder von Eingabefeldern, Auswahlfeld und Knöpfen mind. 3:1 (vorher etwa 1,3:1), Akzentschrift in der hellen Darstellung 4,9:1 statt 4,2:1, Platzhaltertext in der Hinweisfarbe mind. 4,8:1 statt 4,1:1. Häkchen und Auswahlpunkte in der Akzentfarbe statt Browser-Blau.
- Die übrigen Texte stehen jetzt beim jeweiligen Bedienelement. Der Hinweis zum Umstieg von den alten Einzelscripten (zenDash-API 2.x, Watchdog 1.x) entfällt auf der Ergebnisseite, die Doku beschreibt den Umstieg weiter.

## 3.1.1

- **Neue Controller-Standardwerte:** Neue Konfigurationen bekommen jetzt die Standardwerte von Controller 5.4.0 (`dischargeStartupPower`/`reverseStartupPower` 40 W, `dischargeStopPower`/`reverseStopPower` 30 W, `rebalance.socMargin` 6, `idleSkip.cyclesUnchanged` 3). Bisher setzte der Configurator noch die alten Werte ein. Beim Update bleiben die eigenen Werte erhalten.
- **Dashboard-Shelly:** Standard für `api.dischargeStartupPower` 40 statt 35, passend zum Controller.

## 3.1.0

- **Alten Stand sichern:** Beim Update steht im Ergebnis über „⚡ Direkt hochladen“ das Häkchen „Vor dem Hochladen alten Stand sichern“, standardmäßig an. Vor dem ersten Upload speichert der Browser dann das Script, das bisher auf dem Shelly lief, als Datei (z. B. `zerooutput_multi_kvs_v5.3.12_backup_261113-0915.js`). Die Datei enthält die Zugangsdaten aus dem CONFIG-Block. Nur mit dem lokalen Helfer bzw. der Home-Assistant-App ab 3.1.0.
- **Log aufzeichnen:** bis 15 Minuten (900 s) statt 10 Minuten. Zur Wahl stehen 140 s und 900 s.
- **Ergebnis ohne „Speicher prüfen“:** Die Speicherprüfung gibt es nur noch auf der Startseite (eingeklappt).
- **Ergebnis:** Der CONFIG-Block ist eingeklappt, sichtbar sind die ersten Zeilen. „Ganzen CONFIG-Block anzeigen“ klappt ihn auf. Kopieren und Speichern nehmen weiter den ganzen Block.
- Helfer: `/api/config` liefert zusätzlich den kompletten installierten Code (Feature `backup_code`), die Log-Grenze liegt bei 900 s. Ein älterer Helfer bietet das Häkchen nicht an und kürzt die Aufzeichnung auf 10 Minuten.

## 3.0.0

- Abschluss der 2.x-Reihe: Diese Version fasst alle Änderungen seit 2.0 zusammen und finalisiert die Entwicklung auf diesem Stand
- Einrichtung und Update: Neu konfigurieren oder Update mit übernommenen Einstellungen, Einlesen aus Text, Datei oder direkt vom Shelly, Regel-Intervall nach Geräteanzahl
- Helfer und Home-Assistant-App: Direkt-Upload mit Fortschrittsanzeige, passwortgeschützte Shellys, Log aufzeichnen, Downloads im Startdialog
- Netzquellen: Vorlagen für Smartmeter und verschachtelte Felder bei `http_json`
- Neu in 3.0.0 – Configurator: Dashboard und Proxy haben ab 5.0.0 eine eigene Versionsnummer, unabhängig vom Script „zenDash-API + Watchdog“. Die Hinweise nach dem Script-Update und in der Update-Tabelle nennen jetzt die aktuelle Proxy-Version aus dem Manifest statt der Script-Version und verweisen auf die Fußzeile des Dashboards

## 2.9.4

- Configurator: Das Regel-Intervall (`interval`) steht im Ergebnis-Schritt immer als eigener Bereich, nicht nur bei Abweichung. Er zeigt den eingestellten Wert und die Empfehlung (3000 ms + 500 ms je Gerät); ändern geht jederzeit (Empfehlung übernehmen oder eigener Wert ab 3000 ms). Weicht ein übernommener Wert ab, steht wie bisher der Hinweis mit „Beibehalten“ dabei
- Configurator: Link „Spendier mir einen Kaffee“ ☕ (Ko-fi) im Startdialog

## 2.9.3

- Configurator: Prüft beim Öffnen still, ob es eine neue Version des Configurators/Helfers gibt, und zeigt das oben auf der Seite an. Bisher stand der Hinweis nur nach „Updates prüfen“. Ohne Internet oder ohne Antwort von GitHub bleibt er weg
- Configurator in der Home-Assistant-App: Statt des Download-Links (für die EXE) steht der Weg zum Update in Home Assistant (Einstellungen → Apps → Aktualisieren)
- Configurator: Neue Auswahl **„Downloads“** im Startdialog (auch ohne Helfer). Direkte Links auf das neueste Release für den Dashboard-Proxy (Windows, macOS) und den Helfer (Windows 64/32 Bit, macOS); das eigene Betriebssystem ist hervorgehoben. Dazu je die aktuelle Version aus dem Manifest, das App-Repository für Home Assistant, die Anleitungen und die Release-Seite mit den Prüfsummen
- Configurator: Dashboard-Proxy beim Script „zenDash-API + Watchdog“. Dashboard und Script tragen dieselbe Version, ein neues Script braucht deshalb auch einen neuen Proxy
  - Update-Tabelle: Bei „Update verfügbar“ steht der Hinweis mit den Download-Links bzw. dem Weg in Home Assistant
  - Nach erfolgreichem Direkt-Upload erscheint eine Box „Jetzt noch den Dashboard-Proxy aktualisieren“ (nur mit zenDash-API)
  - Ergebnis-Schritt: Zeile „Passender Dashboard-Proxy“ mit denselben Links, auch für das Hochladen von Hand
- Helfer: Neue Umgebungsvariable `ZENDURE_HELPER_HA_APP`. Gesetzt kennzeichnet der Helfer die ausgelieferte Seite als Home-Assistant-App; die App setzt sie in `run.sh`. Die EXE ist unverändert

## 2.9.2

- Configurator: Regel-Intervall (`interval`) richtet sich nach der Geräteanzahl – empfohlen 3000 ms + 500 ms je Gerät (1 Gerät 3500 ms, 2 Geräte 4000 ms, 3 Geräte 4500 ms). Bei einer neuen Einrichtung wird die Empfehlung gesetzt
- Configurator: Weicht beim Update oder Einlesen der übernommene Wert davon ab, zeigt die Ergebnisseite einen Hinweis: Empfehlung übernehmen, bisherigen Wert beibehalten oder eigenen Wert ab 3000 ms eintragen. Ohne Auswahl bleibt der bisherige Wert
- Configurator: Zusammenfassung zeigt das Regel-Intervall (mit Empfehlung, falls abweichend)
- Nachtrag Helfer (EXE und Home-Assistant-App 2.9.2.1): Upload robuster, gleiches Verfahren wie `upload_shelly.py`. Schlägt ein Block fehl, beginnt die ganze Übertragung neu (höchstens dreimal, 2 s Pause). Bisher wurde nur der fehlgeschlagene Block wiederholt: Brach die Verbindung erst nach dem Speichern ab, stand er doppelt im Code. Ein Verbindungsabbruch (`ConnectionResetError`) wurde außerdem gar nicht wiederholt und kam als unerwarteter Fehler im Browser an. Jetzt meldet der Configurator in diesem Fall „Upload unvollständig“, weil der alte Code dann schon überschrieben sein kann. Ein fehlendes Passwort wird nicht wiederholt
- Nachtrag Configurator und Helfer: **Fortschrittsanzeige beim Direkt-Upload.** Unter dem Knopf „Direkt hochladen“ zeigen ein Balken und ein Text die aktuelle Phase: vorhandene Scripte prüfen, Script stoppen bzw. entfernen bzw. anlegen, „Übertrage Block 23 von 46 …“, Script starten. Wird die Übertragung nach einem Verbindungsabbruch neu begonnen, springt der Balken zurück, und der Text nennt den Versuch („… neu gestartet (Versuch 2 von 3) …“)
  - Neuer Endpunkt `GET /api/upload_status?id=…` im Helfer, Feature `upload_progress` in `/api/health`. Der Browser schickt beim Upload eine eigene Kennung (`progress_id`) mit und fragt damit alle 400 ms den Stand ab
  - Mit einem älteren Helfer ohne dieses Feature erscheint wie bisher nur „Übertrage an … “

## 2.9.1

- Configurator: Aussehen wie das Dashboard – gleiche Farben, Schrift (IBM Plex, eingebettet) und Kopfzeile „ZENDURE // SHELLY MULTI DEVICE SUITE“
- Configurator: Tag-/Nachtsicht im neuen Menü „Ansicht“. Ohne eigene Wahl folgt die Seite dem System, eine eigene Wahl wird gemerkt
- Configurator: Sprache ebenfalls im Menü „Ansicht“ (DE → EN → FR) statt der drei Knöpfe

## 2.9.0

- **Neu: Home-Assistant-App** „Zendure Multi-Configurator“ (Ordner `HA_zendure_installer`): Configurator und Helfer laufen in Home Assistant, Aufruf über „Web-UI öffnen“. Anleitung: [HA_zendure_installer/INSTALLATION.md](HA_zendure_installer/INSTALLATION.md)
- Helfer: Adresse, Port, Ablageort der gemerkten IPs und das Öffnen des Browsers lassen sich über Umgebungsvariablen einstellen (`ZENDURE_HELPER_BIND`, `_PORT`, `_DATA_DIR`, `_NO_BROWSER`, `_TRUSTED_PEERS`). Ohne diese Variablen verhält sich die EXE wie bisher
- Helfer: Lauscht er im Netz, sind auch Anfragen von der eigenen Seite zugelassen (gleicher Origin, nur mit IP-Adresse)
- Configurator: Liefert der Helfer die Seite selbst aus, spricht der Configurator ihn relativ an statt über `http://127.0.0.1:8787` – nötig hinter dem Ingress von Home Assistant. Web-Configurator (githack) unverändert

## 2.8.1

- Hilfe-Links zeigen auf die neue Doku-Seite (GitHub Pages) statt auf GitHub bzw. das Wiki: Überblick über die Suite, kompatible Geräte (neue Seite), Anleitung zum Configurator, Script-Anleitungen
- Neue Fußzeile mit „Hilfe“, „Überblick über die Suite“ und Versionsnummer

## 2.8.0

- Netzquelle http_json: eigenes Feld „IP-Adresse des Smartmeters“ – die IP wird in die URL bzw. die gewählte Vorlage übernommen, kein Ersetzen von `<IP>` in der URL mehr nötig
- IP-Feld und URL-Feld bleiben synchron (Host in der URL von Hand geändert → IP-Feld zieht nach); beim Einlesen einer Config wird die IP aus der URL gelesen, die Config selbst bleibt unverändert

## 2.7.0

- Netzquelle http_json: neue Vorlagen „Zendure Smart Meter D0“ (`/properties/report`, Feld `total_power`) und „everHome EcoTracker“ (`/v1/json`, Feld `power`)
- Vorlagen mit Einrichtungshinweis: D0 – lokale Schnittstelle einmalig über HEMS in der Zendure-App freischalten; EcoTracker – „Lokaler HTTP-Server“ in der everHome-App einschalten; jeweils feste IP und Vorzeichen per „Testen“ prüfen
- Die gewählte Vorlage bleibt im Auswahlfeld sichtbar

## 2.6.0

- Nicht vom Configurator verwaltete Einträge (z. B. dischargeResetMargin) werden beim Einlesen und Updaten unverändert übernommen.
- Ungültige Werte in eingelesenen Configs werden durch den Standard ersetzt und angezeigt.

## 2.5.0

- Verbesserte Benutzerführung

## 2.4.0

- Netzquelle http_json: verschachtelte Felder (z. B. Tasmota) mit Punkten eingeben (`StatusSNS.DVS7420.power`), geschrieben wird ein Array für Controller und zenDash-API
- Fix: eingelesene Configs mit Feldpfad als Array gingen beim Einlesen/Update verloren (wurden zu einem ungültigen Text)
- Vorlagen für Zendure Smart Meter 3CT, Shelly 3EM (ohne Pro) und Tasmota; Platzhalter <IP>/<Gerät> müssen vor „Weiter“ ersetzt werden
- Aufklappbare Hilfe „So findest du den Feldnamen“ mit Beispielen
- Startdialog: „Neu konfigurieren“ heißt jetzt „Neu konfigurieren oder manuell updaten“ (Beschreibung nennt Einlesen per Einfügen, Datei oder vom Shelly)
- Link „Kompatible Shelly-Geräte“ auf die neue Wiki-Adresse angepasst
- Build-Datum unter der Überschrift entfernt – maßgeblich ist die Versionsnummer

## 2.3.0

- Passwortgeschützte Shellys: Der Configurator fragt nach dem Passwort, der Helfer meldet sich per Digest-Authentifizierung an (Upload, Update, Speicher prüfen, Log aufzeichnen); das Passwort bleibt nur im Arbeitsspeicher des Helfers
- Bestehende Config einlesen: zusätzlich direkt vom Shelly (Controller- bzw. Dashboard-Shelly, nur mit Helfer) – landet wie beim Datei-Laden zuerst im Textfeld
- Geräte: Button „Testen“ neben jeder Speicher-IP öffnet den Report (/properties/report) in einem neuen Tab
- Speicher prüfen: Läuft schon ein Script, wird der Gesamtspeicher (frei + belegt) berechnet und bewertet (✓ ab 25.000 Bytes); belegter Speicher und Spitze je Script werden angezeigt
- Update: abgebrochene Passwortabfrage wird in der Tabelle als „passwortgeschützt“ angezeigt statt „nicht erreichbar“

## 2.2.0

- Neuer Schritt „Watchdog-Schwellen“: Akku voll, Zellspannung und Temperatur mit Reset-Werten, vorbelegt aus der eingelesenen Config bzw. mit Standardwerten, inkl. Plausibilitätsprüfung
- Ergebnis: Debug-Ausgaben je Script per Häkchen ein-/ausschalten (auch über Update)
- Controller: errorThreshold-Standard auf 10
- Update: „Jetzt updaten“ zeigt den Fortschritt – Button mit Ladeanzeige, Hinweis daneben und Schrittliste (Einstellungen je Shelly lesen, übernehmen)

## 2.1.0

- Neu im Startdialog: „Log aufzeichnen“ (nur mit Helfer) – stoppt ein Script, startet es neu und zeichnet 140 oder 600 Sekunden lang seine Meldungen auf; das Log wird als Datei gespeichert
- Standard ist gefiltert (nur Ausgaben des gewählten Scripts), optional ungefiltert inkl. Systemmeldungen zum Script-Start
- Sensible Daten im Log werden maskiert (Webhook-IDs, Tokens, API-Keys, Passwörter, Telefonnummern; Seriennummern bis auf die letzten 4 Zeichen)
- Helfer: neuer Endpunkt /api/logcapture (läuft als Hintergrund-Job, der Configurator fragt den Stand ab), weiterhin ohne Zusatzmodule (eigener WebSocket-Client); das Debug-Log des Shelly wird bei Bedarf nur für die Aufzeichnung eingeschaltet

## 2.0.3

- Bestehende Config einlesen: neuer Button „📂 Datei laden…“ – lädt eine gespeicherte Datei (nur CONFIG-Block oder komplettes Script) ins Textfeld, übernommen wird wie bisher mit „Einlesen & übernehmen“
- Komplettes Script speichern: Dateiname enthält jetzt die Script-Version (z. B. `zerooutput_multi_kvs_mini_v5.0.8.js`)
- Link zur Anleitung (README) auf der Startseite, je nach Sprache auf die deutsche, englische oder französische Fassung
- Anleitung zusätzlich auf Englisch und Französisch (übersetzt mit Claude), Inhaltsverzeichnis mit allen Unterkapiteln

## 2.0.2

- Neuer Einführungstext auf der Startseite (DE/EN/FR)
- Link zur Liste kompatibler Shelly-Geräte (Wiki, Kapitel Voraussetzungen)
- Netzquelle http_json: Button „Testen“ öffnet die Smartmeter-URL in einem neuen Tab

## 2.0.1

- Update: Config mit Umlauten und Sonderzeichen wird jetzt korrekt vom Shelly gelesen
- Update: zusätzliche Scripte auf dem Shelly verhindern das Update nicht mehr
- Liegen weitere Scripte auf dem Shelly, entscheidest du vor dem Hochladen, ob sie gelöscht oder behalten werden

## 2.0

- Startdialog: Neu konfigurieren oder Updaten
- Update: installierte Versionen mit GitHub vergleichen und mit bisherigen Einstellungen aktualisieren
- Helfer merkt sich die Shelly-IPs und prüft vor dem Upload, ob nur ein Script auf dem Shelly liegt
