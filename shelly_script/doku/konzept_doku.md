# Konzept: Doku schlanker und klarer gliedern

Arbeitspapier, nicht Teil der Online-Doku (`exclude_docs` in `mkdocs.yml`). Stand 23.12.2026.

## Ausgangslage

Die Seitenleiste ist nach **Bauteilen** geordnet (Start, Überblick, Configurator, Dashboard, Controller, Statistik, Werkzeuge, Hintergrund). Leser kommen aber mit einer **Frage**: Was kann das? Wie installiere ich es? Wie bediene ich es? Wie funktioniert es innen? Folge: dieselbe Information steht an mehreren Stellen, und in vielen Seiten mischen sich Installation, Bedienung und Technik.

Beispiele:

- „Überblick“ enthält Bedienung (`benutzerdoku`) und tiefe Technik (`zendash_speichermodell`).
- „Dashboard → Tech Details“ enthält die Installation (HA- und Synology-Proxy).
- `dashboard.md` (534 Zeilen) und `Multiconfigurator/readme.md` (478 Zeilen) sind Bedienung und Installation in einem.

Mehrfach vorhanden (deutsche Hauptseiten):

| Thema | Seiten |
|---|---|
| Was du brauchst / Voraussetzungen | 14 |
| Fehlersuche | ~12 |
| Download-Abschnitt | 7 |
| Installationswege Configurator/Proxy (EXE, Python, HA, Synology, Android) | 9 Stellen |
| Script auf den Shelly bringen (Configurator / von Hand / `deploy.cmd`) | Controller- und zendash-Readme, je komplett |
| Überblick „was macht die Suite“ | readme, szscs, controller.md, benutzerdoku, architektur, prinzipien |

## Zielbild

Gliederung nach Lesefrage. Die Kerndoku wird in **Einstieg** und **Installation** geteilt (entschieden).

```
Start                  1 Seite: was ist das, welcher Weg passt zu mir

1 Einstieg             Was die Suite kann · Architektur · Voraussetzungen & Geräte · Begriffe
1 Installation         Welcher Weg? (Entscheidungstabelle)
                       Windows (EXE) · Mac · Synology · Python nativ (Win/Linux)
                       Home Assistant · Android
                       Shellys einrichten (Erstkonfiguration, beide Scripte)
                       Update · Downloads
2 Bedienung            Controller – Einstellungen
                       Dashboard-Shelly – Einstellungen & Meldungen
                       Dashboard (+ Zeitplan · Strompreis · Statistik-Seite)
                       Configurator (Update, Log, Wechsel, How-Tos)
                       Wenn etwas nicht klappt (zentral)
3 Technik              Controller-Gesamtdoku · Dämpfung · zendash-Speichermodell
                       API · Geräte-Report · Proxy-Startoptionen/Adressen
                       Für Entwickler: deploy.cmd, Tests
4 Mehr                 Auswertung & Simulationen · Werkzeuge · ThingSpeak/ThingsBoard
                       Hintergrund (Prinzipien, Einordnung, Videos) · Changelogs
```

- **Installation nach Plattform**, nicht nach Bauteil: eine Plattformseite behandelt Configurator *und* Dashboard-Proxy.
- **„Shellys einrichten“ nur einmal**, für beide Scripte. Bauteil-Seiten verlinken.
- **Von-Hand-Weg mit `deploy.cmd`** nach Technik/Entwickler.
- **`dashboard.md` aufteilen:** Dashboard, Zeitplan, Strompreis und Statistik-Seite als eigene Bedienseiten, Installation heraus.

## Schritt 1 – eine Quelle je Thema

Die Seitenleiste bleibt dabei unverändert. Jeder Punkt ist ein eigener kleiner Commit.

| Nr. | Thema | Eine Quelle | Alle anderen | Stand |
|---|---|---|---|---|
| 1 | Mac | `Multiconfigurator/local_helper/mcos_helper.md` (Download, Start, Prüfen für Helfer und Proxy) | Link | erledigt |
| 2 | Downloads | `doku/downloads.md` (Programme, Python-Fassung, Shelly-Scripte, Download prüfen) | Link | erledigt |
| 3 | Voraussetzungen, Geräte | `kompatible_geraete` → „Voraussetzungen und kompatible Geräte“ | 1 Satz + Link (HEMS-Warnung bleibt als Zeile) | erledigt |
| 4 | Script auf den Shelly | `doku/shellys_einrichten.md` (Configurator, von Hand, deploy.cmd für beide Scripte) | Controller-/zendash-Readme und Configurator-How-To: Link, CONFIG-Erklärung bleibt je Script | erledigt |
| 5 | Update (Configurator, Auto-Update, Pakete) | `doku/update.md` (Scripte, Programme je Plattform, passende Versionen) | Link; Configurator §4 bleibt die Detailbeschreibung | erledigt |
| 6 | Fehlersuche | `doku/fehlersuche.md` (erste Schritte, häufige Ursachen, Wegweiser je Teil, Hilfe holen) | Link oben im Fehlerabschnitt; doppelte Zeilen in Controller im Alltag und Dashboard entfernt, teilspezifische Tabellen bleiben | erledigt |
| 7 | Funktionsüberblick | `szscs` „Was die Suite kann“, ergänzt um Zeitplan, Strompreis, Statistik | architektur nur Zusammenspiel (Funktionsliste und doppelter 24/7-Hinweis raus); controller.md ist technische Kurzfassung, in der Seitenleiste unter Tech Details | erledigt |
| 8 | Kälteschutz, Unterspannung, Kalibrierung | schon je eine Quelle: Dashboard → Zeitplan, Dashboard-Shelly → Entladesperre, API-Referenz | sonst nur Stichwort; keine Änderung nötig, Begriffe klärt die zwei Bedeutungen von „Kalibrierung“ | erledigt |
| 9 | Begriffe | `doku/begriffe.md` (Geräte und Programme, Regelung, Schutz und Automatik) | Startseite: Link; CLAUDE.md verweist dorthin | erledigt |

## Schritt 2 – einheitliche Gliederung je Seite

Seitenkopf wie in CLAUDE.md. Danach feste Reihenfolge, leere Abschnitte entfallen:

1. Worum es geht (1–3 Sätze)
2. Installation – nur Link auf Plattform-/Einrichtungsseite
3. Bedienung
4. Einstellungen / Parameter – Tabelle Schlüssel · Bedeutung · Standard
5. Technische Details – kurz oder Link in den Technik-Teil
6. Wenn etwas nicht klappt – Link
7. Download – Link auf „Downloads“

Grundregel: **Ein Abschnitt hat eigenen Inhalt oder eine einzige Linkzeile, nie eine Kopie.**

Größter Aufwand: `Multiconfigurator/readme`, `dashboard.md`, zendash-Readme, `Controller/readme`, `benutzerdoku`.

| Seite | Umbau | Stand |
|---|---|---|
| `dashboard.md` | Zeitplan und Strompreis als eigene Seiten (`dashboard_zeitplan`, `dashboard_strompreis`), im Dashboard nur Kurzabsatz + Link | erledigt |
| Installation je Plattform | `doku/installation.md` (Wegweiser) + `install_windows`, `install_python`, `install_synology` (mit DSM 6 ohne Paket), `install_ha`; Mac bleibt `mcos_helper.md`. Dashboard: Installation nur Link, „Einrichten“ als Schritte, Startoptionen/Bericht/Adressen unter „Technische Details“. Configurator §2 und §7 nur noch Links | erledigt |
| `Multiconfigurator/readme` | Kapitelnummern bleiben (viele Anker-Links). Wegweiser oben, §6 Home Assistant und Startprobleme verweisen auf die Installationsseiten; Auto-Update (§9) und Fehlermeldungen (§12) bleiben hier als einzige Quelle | erledigt |
| zendash-Readme | umgeordnet: Voraussetzungen, Installation, Bedienung (Dashboard, Nachrichten, manuelles Laden, Entladesperre, letzte Vollladung), Konfiguration, Technische Details (Abfragetakt, Speicherbedarf, Umstieg, Umzug), Fehlersuche, Download. Überschriften unverändert, Anker bleiben | erledigt |
| `Controller/readme`, `benutzerdoku` | Readme = Einrichtung, CONFIG-Block, erster Start, Technische Details (Shelly-Abfragen, Ordnerinhalt); Benutzerdoku = Bedienung. Vorzeichen-Prüfung nur im Readme (Schritt 4), „was normal ist“ nur in der Benutzerdoku | erledigt |

## Schritt 3 – Umbau

- **Dateien möglichst nicht verschieben.** Die Seitenleiste in `mkdocs.yml` ist unabhängig vom Ablageort. Neue Seiten kommen nach `doku/`.
- **Feste Adressen schützen.** Vorher in Configurator-HTML, Dashboard-HTML und Proxy nach Doku-Links suchen. Ändert sich eine Adresse doch: Weiterleitung von der alten Adresse (Stub-Seite oder Plugin `mkdocs-redirects`), Entscheidung erst dann.
- **`INSTALLATION.md`/`DOCS.md` bleiben in den Paket- und App-Ordnern** (HA-App-Store, Synology-Pakete). Die Seitenleiste zeigt darauf.
- Danach Doku-Regeln in CLAUDE.md nachziehen (Seitenvorlage, eine Quelle, Übersetzungsumfang).

**Stand:** Seitenleiste umgebaut auf Start · Einstieg · Installation · Bedienung · Technik · Mehr (Installation mit Unterpunkten Synology und Home Assistant, Changelogs unter Mehr → Änderungen). Keine Datei verschoben, keine Adresse geändert, daher keine Weiterleitung nötig. CLAUDE.md: Abschnittsreihenfolge, eine Quelle je Thema, Seitenleiste nach Lesefrage, Anker schützen. Übersetzungsumfang noch offen.

## Entscheidungen

| Frage | Entscheidung |
|---|---|
| Kerndoku teilen in Einstieg + Installation | ja |
| Übersetzungsumfang | später. Vorschlag: Einstieg, Installation, Bedienung DE/EN/FR; Technik und Mehr nur DE |
| Controller-Gesamtdoku teilen | nein, bleibt eine Seite |
| Weiterleitungen bei geänderten Adressen | erst entscheiden, wenn eine Adresse sich wirklich ändert |
