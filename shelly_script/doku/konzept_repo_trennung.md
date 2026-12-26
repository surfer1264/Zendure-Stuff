# Konzept: Entwicklung privat, Veröffentlichung öffentlich

Stand: Entwurf, 26.12.2026 – noch nicht umgesetzt.

Bisher ist `surfer1264/Zendure-Stuff` zugleich Arbeits- und Veröffentlichungsort. Alles, was in `main` landet, ist sofort öffentlich und wird teilweise sofort ausgeliefert. Ziel: Entwickelt wird in einem privaten Repository, öffentlich erscheint nur, was mit einem Release freigegeben ist – nach dem Muster der HA-Apps (`mirror-ha-apps.yml` → `surfer1264/ha-zendure-apps`).

## Warum

- **Unfertiges wird ausgeliefert.** Der Configurator lädt die Shelly-Scripte zur Laufzeit von `main` (`SOURCE_URLS` in `zendure-multi-configurator_multilang.html`, Zeile 3643 f.), nicht aus dem Release. Ein Push auf `main` landet damit beim nächsten Upload auf den Shellys der Nutzer – auch zwischen zwei Releases.
- **Fremde Programme holen `main`.** Das MQTT-Add-on eines Dritten klont `main` und kopiert den ganzen Ordner `shelly_script/` (mit `testController`, Konzepten, CLAUDE.md) auf den Rechner des Nutzers, ohne Prüfsumme und ohne Version.
- **Arbeitsstände sind sichtbar:** Konzepte, Messordner, Testharness, CLAUDE.md, Zwischenstände und die ganze Historie.
- **Das „Source code (zip)“ eines Release** enthält alles, was nicht per `export-ignore` ausgeschlossen ist. Jeder neue Ordner muss daran gedacht werden.

## Was es nicht leistet

- Der Code bleibt lesbar: Das Suite-Paket enthält die Python-Quellen und die `*_mini.js`. Lizenz ist MIT – das ist gewollt.
- Was bisher öffentlich war, bleibt in Forks und lokalen Kopien anderer erhalten.
- Issues, Diskussionen und Wiki bleiben öffentlich (sie gehören zum öffentlichen Repository).

## Entscheidung: Das öffentliche Repository behält den Namen

Zwei Wege sind denkbar. Gewählt wird B.

| | A: `Zendure-Stuff` wird privat, neues öffentliches Repository | **B: `Zendure-Stuff` bleibt öffentlich, neues privates Repository zum Entwickeln** |
| --- | --- | --- |
| Feste Adressen im Code (~85 Dateien, ~340 Links) | alle ändern | bleiben |
| Update-Prüfung bestehender Installationen (`manifest/versions.json`, `auto_update.py` Zeile 62) | bricht ab – alte Helfer finden keine Updates mehr | läuft weiter |
| Doku-Seite `surfer1264.github.io/Zendure-Stuff/` (38 Links, auch im Configurator) | neue Adresse; Pages aus privatem Repository nur mit bezahltem Konto | bleibt |
| Issues, Sterne, Release-Historie | zurückgelassen | bleiben |

## Aufbau

| | Privat: `surfer1264/zendure-stuff-dev` | Öffentlich: `surfer1264/Zendure-Stuff` |
| --- | --- | --- |
| Inhalt | alles wie heute, mit ganzer Historie | nur die Liste „Öffentlich“ (unten), Stand des letzten Release |
| Wer schreibt | Entwicklung, Claude-Sitzungen | nur der Spiegel-Workflow |
| Builds | alle Build-Workflows laufen hier | keine |
| Releases | Entwurf/Tag hier (Auslöser) | veröffentlichtes Release mit allen Dateien |
| Zweig `manifest` | – | `versions.json` (wie heute) |
| Doku-Seite | – | GitHub Pages wie heute |
| Issues, Diskussionen, Wiki | aus | wie heute |

## Öffentlich – was hinüber geht

Grundsatz: eine Positivliste, kein Ausschluss. Neues ist erst öffentlich, wenn es in der Liste steht.

- **Suite:** alle Dateien aus `TEILE` in `.github/scripts/build_suite.py` (Configurator mit Helfer, Dashboard-Proxy, Script Poller, Statistik-Auswertung, `*_mini.js`, zen_konsole).
- **Für die Links im Configurator:** `Controller/zerooutput_multi_kvs_mini.js`, `zendash_watch_API_ZenSDK/zendash_watch_mini.js` (dieselben Pfade wie heute).
- **Doku:** alle `*.md` ohne `konzept_*.md` und ohne CLAUDE.md, dazu `img/`, `mkdocs.yml`, `.mkdocs/`, `readme.md` der Wurzel, LICENSE.
- **Werkzeuge mit eigener Doku-Seite:** `simplemon/` (ohne `config_local.py`, `*.db`, `*.csv`), `Script_poller/`.
- **Workflows:** nur `docs.yml` (baut die Doku-Seite im öffentlichen Repository).
- **Shelly-Scripte nur als `*_mini.js`.** Die lesbaren Quellen `*_src.js` bleiben privat (entschieden). Wer von Hand konfiguriert, füllt den CONFIG-Block der `*_mini.js` – er bleibt beim Minifizieren byte-gleich und lesbar.

  Vor der Umstellung anzupassen, sonst führen Links ins Leere (DE/EN/FR jeweils):
  - `Controller/readme*.md`: Zeile „lesbare Quellfassung“ in der Dateitabelle streichen.
  - `doku/downloads*.md`: Zeilen `zerooutput_multi_kvs_src.js` und `zendash_watch_src.js` streichen.
  - `doku/shellys_einrichten*.md`, `Controller/Damping_Kompromiss.md`: Erwähnungen prüfen und auf `*_mini.js` umstellen oder streichen.
  - CHANGELOGs nennen `*_src.js` nur als Dateinamen – bleibt.

Nicht öffentlich: alle `*_src.js`, `testController/`, `ladekurve/`, `reaktionszeit/`, `videos/`, `thingsboard/`, `archiv/`, alle `konzept_*.md`, CLAUDE.md, `Deploy/`, HA- und Synology-Bauordner, `zeitplan_tests/`, `preis_simulation/`, übrige Workflows und `.github/scripts/`.

Die Liste steht als Datei im privaten Repository (z. B. `.github/public_files.txt`, Muster je Zeile). Der Spiegel-Workflow bricht ab, wenn ein Muster nichts findet (wie `build_suite.py` bei fehlenden Dateien).

## Ablauf bei einem Release

1. Im privaten Repository wird das Release veröffentlicht (wie heute).
2. Build-Workflows bauen EXE, `zendure_suite.zip`, `.spk` – wie heute, aber Upload ins öffentliche Repository (`gh release upload --repo surfer1264/Zendure-Stuff`, Token mit Schreibrecht nur dort).
3. **Neuer Workflow `publish.yml`** (Vorbild `mirror-ha-apps.yml`):
   - Stand des Tags auschecken, Dateien laut Positivliste in einen Arbeitsordner kopieren.
   - Prüfen: keine echten IPs außer Beispiel-/Platzhalteradressen, keine Schlüssel (Prüfung wie in `build_suite.py`), keine `konzept_*.md`, keine `*_src.js`, keine `config_local.py`; jeder relative Link in den übertragenen `*.md` zeigt auf eine übertragene Datei.
   - Öffentliches Repository per Deploy-Key auschecken, Inhalt ersetzen (`rsync --delete`, Zweige `manifest` und Pages unberührt), ein Commit „Release `<TAG>`“, Tag setzen, pushen.
   - Release im öffentlichen Repository anlegen (Titel und Text aus dem privaten Release).
4. `versions-manifest.yml` schreibt `versions.json` in den Zweig `manifest` des öffentlichen Repositorys.
5. `mirror-ha-apps.yml` bleibt, liest aber aus dem privaten Repository.
6. Der Push löst im öffentlichen Repository `docs.yml` aus – die Doku-Seite zeigt damit immer den Release-Stand.

Die Reihenfolge ist wichtig: erst Release-Dateien hochladen, dann `versions.json`, damit kein Helfer ein Update ankündigt, dessen Dateien noch fehlen (heute schon so).

## Folgen

- **Doku-Korrekturen jederzeit (entschieden):** `publish.yml` lässt sich jederzeit von Hand starten (`workflow_dispatch`) mit der Auswahl **„nur Doku“**. Dieser Lauf
  - nimmt den aktuellen Stand von `main` im privaten Repository, nicht einen Tag;
  - überträgt nur die Doku-Dateien der Positivliste (`*.md` ohne Konzepte und CLAUDE.md, `img/`, `mkdocs.yml`, `.mkdocs/`) – Code, `*_mini.js` und Release-Dateien bleiben auf dem Stand des letzten Release;
  - prüft wie ein Release-Lauf (Geheimnisse, IPs, Konzepte, Links) und legt kein Release und keinen Tag an, nur einen Commit „Doku `<Datum>`“;
  - löst `docs.yml` aus, die Doku-Seite ist danach aktuell.

  Zu beachten: Beschreibt die Doku in `main` schon etwas, das erst mit dem nächsten Release kommt, ist es nach diesem Lauf öffentlich, bevor es ausgeliefert wird. Vor dem Hand-Start also prüfen, ob die Doku noch zum letzten Release passt. Der Lauf listet dazu die geänderten Seiten im Protokoll auf.
- **Links auf `blob/main`, `tree/main`, `raw/.../main`** (~120) zeigen weiter auf das öffentliche `main` – dort steht jetzt der Release-Stand. Keine Änderung nötig.
- **Claude-Sitzungen in der Cloud** brauchen Zugriff auf das private Repository. CLAUDE.md, Abschnitt „Wenn der Rechner offline ist“, auf den neuen Namen umstellen.
- **Lokaler Checkout:** `origin` auf das private Repository umstellen. Das öffentliche wird nie direkt bearbeitet.
- **Nutzer-Beiträge (Pull Requests)** kommen im öffentlichen Repository an und würden beim nächsten Release überschrieben. Sie werden von Hand ins private Repository übernommen.
- **Geheimnisse:** Deploy-Key mit Schreibrecht nur auf das öffentliche Repository, als Secret im privaten. Der vorhandene Schlüssel für die HA-Apps bleibt getrennt.

## Lizenz und Kosten

- **MIT-Lizenz:** Als Rechteinhaber darf der Autor neue Stände privat halten; MIT verlangt keine Veröffentlichung des Quellcodes. Bereits veröffentlichte Stände bleiben für immer unter MIT nutzbar (nicht widerrufbar). LICENSE geht mit ins öffentliche Repository.
- **Fremde Beiträge:** Laut Historie gibt es neben dem Hauptautor wenige Commits weiterer Absender. Sie stehen unter MIT und dürfen auch im privaten Repository weiterverwendet werden – vor der Umstellung prüfen, ob es wirklich fremde Personen sind.
- **Schrift IBM Plex** (eingebettet in Dashboard, Configurator, Berichte): SIL Open Font License 1.1, Einbetten und Weitergeben erlaubt, wenn der Lizenzhinweis mitgeht. Steht als Kommentar in `zendure_fonts.css`, im Configurator und im Dashboard – beim Minifizieren und Spiegeln nicht entfernen.
- **Keine weiteren fremden Bibliotheken** in den ausgelieferten Dateien gefunden (Stand 26.12.2026).
- **GitHub Pages:** bleibt im öffentlichen Repository und damit kostenlos. Pages aus einem privaten Repository bräuchte ein bezahltes Konto. Der Ko-fi-Knopf ist als Spendenlink unkritisch; Pages ist nur nicht für Shops und Bezahlvorgänge gedacht.
- **GitHub Actions:** In öffentlichen Repositorys kostenlos, in privaten (kostenloses Konto) 2000 Minuten im Monat, Windows zählt doppelt, macOS zehnfach. Ein Release kostet nach den Laufzeiten von 11.41 rund 33 Minuten (Linux ~5, Windows 3 Jobs ~8, macOS 2 Jobs ~20) – reicht für etwa 60 Releases im Monat. Die Doku-Seite baut weiter im öffentlichen Repository und zählt nicht.
- **Deploy-Key/Token:** Schreibrecht nur auf das öffentliche Repository, als Secret im privaten.

## Historie

Entscheidung: Die ganze Historie zieht ins private Repository um. Im öffentlichen Repository beginnt `main` mit dem ersten Spiegel-Commit neu (verwaister Zweig, ohne Vorgänger).

Damit die alte Historie dort wirklich verschwindet, reicht ein neues `main` nicht:

- **Tags halten alte Commits fest.** Jedes bisherige Release hängt an einem Tag; über ihn bleiben der alte Stand, seine Vorgänger und das „Source code (zip)“ des Release abrufbar.
- **Zweig `manifest`** hat eine eigene Historie (nur `versions.json`) – unkritisch, bleibt.
- **Alte Commits per Kennung:** GitHub liefert nicht mehr verbundene Commits noch eine Zeit lang aus, wenn man ihre Kennung kennt. Endgültig entfernt sie nur der GitHub-Support. Forks und lokale Kopien anderer behalten sie ohnehin.

Entscheidung zu den alten Releases: **b)** – im öffentlichen Repository werden alle alten Releases und Tags gelöscht, nur das neueste wird neu angelegt. Code, Historie und Tags bleiben im privaten Repository (`git push --mirror`). Releases mit Text und Dateien werden **nicht** ins private Repository übertragen (das kann `git push --mirror` nicht), sondern gelöscht – Texte und Dateien alter Releases sind danach nicht mehr vorhanden.

| | a) Alte Releases bleiben | b) Nur das letzte Release bleibt, neu angelegt |
| --- | --- | --- |
| Alte Historie über Tags erreichbar | ja | nein |
| Downloads alter Versionen (EXE, `.spk`, Suite) | bleiben | weg |
| Links auf `releases/latest/download/…` | gehen | gehen |
| Links auf einzelne alte Releases (z. B. im Changelog) | gehen | ungültig |
| Update-Prüfung der Helfer | unberührt (liest nur `versions.json`) | unberührt |

Für b): Release-Dateien des letzten Release sichern, alle Releases und Tags löschen, `main` neu beginnen, das letzte Release mit seinen Dateien auf dem neuen Stand neu anlegen.

## Configurator lädt die Scripte aus dem Release

Entscheidung: Der Configurator holt die Shelly-Scripte aus dem Release, nicht mehr von `main`. **Umgesetzt in Configurator 3.6.1** (ohne `codeHash`-Prüfung; Wartezeit auf `versions.json` höchstens 6 s, danach `main`).

- `versions.json` (Zweig `manifest`) enthält je Script schon eine `url`, die fest auf den Commit des Release zeigt, und einen Prüfwert `codeHash` (SHA-256 ohne CONFIG-Block). Der Configurator lädt die Datei ohnehin (`MANIFEST_URL`) für die Update-Hinweise.
- Neu: Beim Erzeugen eines Scripts nimmt der Configurator `scripts["zdmc-controller"].url` bzw. `scripts["zdmc-zendash-watch"].url` statt `SOURCE_URLS` und prüft nach dem Laden den `codeHash`. Stimmt er nicht, bricht er mit Meldung ab.
- Ist `versions.json` nicht erreichbar, nimmt er wie heute `SOURCE_URLS` (nach der Trennung zeigt `main` im öffentlichen Repository ohnehin auf den Release-Stand).
- **Mit der Trennung zu beachten:** Die `url` zeigt heute auf einen Commit im selben Repository. Nach der Trennung erzeugt `versions-manifest.yml` die Adresse aus dem Commit bzw. Tag des **öffentlichen** Repositorys – Commits des privaten sind öffentlich nicht abrufbar. `publish.yml` muss daher vor `versions-manifest.yml` fertig sein.
- Unabhängig von der Trennung umsetzbar und sinnvoll schon vorher: Es beendet die Auslieferung unveröffentlichter Scripte aus `main` (siehe „Warum“). Umsetzung im Configurator (beide Kopien, HA_zendure_installer), neue Configurator-Version mit Changelog.

## Umstellung

1. Privates Repository anlegen und den heutigen Stand mit ganzer Historie, allen Zweigen und Tags hineinschieben (`git push --mirror`). Vorher prüfen, dass dort alles angekommen ist (Anzahl Commits, Tags). Secrets und Deploy-Keys dort einrichten.
2. Positivliste schreiben und `publish.yml` bauen. Erst als Probe in ein Test-Repository spiegeln und den Inhalt prüfen (Dateiliste, Doku-Seite baut, Links).
3. Build-Workflows auf Upload ins öffentliche Repository umstellen, `versions-manifest.yml` und `mirror-ha-apps.yml` anpassen.
4. Im öffentlichen Repository alle Workflows außer `docs.yml` entfernen; Schutzregel für `main`: nur der Deploy-Key darf pushen.
5. Erstes Release über den neuen Weg. Danach prüfen: Helfer findet das Update, Configurator lädt die Scripte, Doku-Seite, „Source code (zip)“ enthält nur die Positivliste.
6. Lokalen Checkout umstellen, CLAUDE.md anpassen.
7. **Aufräumen – erst wenn der neue Weg komplett eingerichtet ist** (Schritte 1–6 erledigt und geprüft): im öffentlichen Repository alle alten Releases mit Text und Dateien und alle Tags löschen, `main` neu beginnen (siehe Historie), das neueste Release mit seinen Dateien auf dem neuen Stand neu anlegen. Danach noch einmal prüfen: Links auf `releases/latest/download/…`, Update-Prüfung, Doku-Seite.

## Offene Fragen

Keine. Alle Punkte sind entschieden (Stand 26.12.2026).
