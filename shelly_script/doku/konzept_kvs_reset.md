# Konzept: KVS zurücksetzen im Configurator

Wird ein Gerät aus dem Geräteblock genommen oder ändert sich die Reihenfolge, passen die KVS-Schlüssel `zdmc_dev{i}_…` nicht mehr zu den Geräten. Der Configurator bekommt dafür eine Funktion „KVS zurücksetzen“: Sie stoppt beide Scripte, löscht alle `zdmc_*`-Schlüssel und startet die Scripte wieder. Der Controller legt die Schlüssel danach selbst neu an.

Stand: umgesetzt in Configurator 3.6.0 (26.12.2026), noch nicht committet. Ersetzt das verworfene [konzept_ignore.md](konzept_ignore.md); `dryRun` bleibt unverändert.

## Warum

Die KVS-Schlüssel hängen an der **Position** des Geräts im Geräteblock, nicht an seiner IP:

```text
zdmc_dev0_minSoc   → erstes Gerät im Block
zdmc_dev1_minSoc   → zweites Gerät im Block
```

Wird das erste von drei Geräten entfernt, liest das bisherige zweite Gerät die Werte des entfernten Geräts. Das betrifft Reserve (`minSoc`), Entladen erlaubt, Laden aus dem Netz, manuelles Laden, Offgrid, letzte Vollladung (`lastFull`) und Grund einer Entladesperre.

Hinten ein Gerät anhängen oder das letzte entfernen ist unkritisch.

## Ablauf

Der Configurator stößt die Funktion an, der Helfer führt sie aus. Der Helfer kann heute schon Scripte stoppen und starten (`script_switch` in `local_helper/zendure_local_helper.py`). Neu sind nur Lesen und Löschen der Schlüssel.

1. **zendash stoppen.** zendash zuerst, weil es selbst in die KVS schreibt.
2. **Controller stoppen.**
3. **Alle `zdmc_*`-Schlüssel löschen** auf dem Controller-Shelly (`KVS.GetMany` mit `match: "zdmc_*"`, dann `KVS.Delete` je Schlüssel). Andere Schlüssel bleiben unberührt.
4. **Controller starten.** Er legt fehlende Schlüssel beim Start selbst mit den Werten aus seiner CONFIG an.
5. **zendash starten.**
6. **Ergebnis anzeigen:** Anzahl gelöschter Schlüssel und Laufzustand beider Scripte.

Scheitert ein Schritt nach dem Stoppen, startet der Helfer trotzdem beide Scripte wieder und meldet den Fehler.

## Bedienung

### Ort

Eigene Wahl auf der Startseite des Configurators, neben „Log mitschneiden“ (`renderStart`, neuer Modus). Nicht im Ablauf „Neu einrichten“ oder „Update“. Ohne Helfer oder mit zu altem Helfer ist die Wahl gesperrt, mit demselben Hinweis wie beim Log (`helperHas('kvs_reset')`).

Im sichtbaren Text kommt „KVS“ nicht vor. Der Fachbegriff steht nur einmal klein im Hinweis, für die Fehlersuche.

### Menüpunkt (Startseite)

- **Titel:** Geräte entfernt oder umsortiert?
- **Beschreibung:** Ordnet die gespeicherten Einstellungen wieder den richtigen Speichern zu. Nötig, wenn du einen Speicher aus der Liste genommen oder die Reihenfolge geändert hast.

### Beim Öffnen: Wann brauche ich das?

Kurzer Einleitungstext oben im Panel:

> Dashboard, Zeitplan und Home Assistant speichern Einstellungen wie Reserve oder „Entladen erlaubt“ im Controller-Shelly, und zwar nach der **Position** in der Geräteliste, nicht nach dem Namen. Ändert sich die Liste, landen diese Werte beim falschen Speicher.
>
> **Nötig, wenn du**
> - einen Speicher entfernt hast, der nicht der letzte in der Liste war,
> - die Reihenfolge der Speicher geändert hast,
> - an einer Stelle einen Speicher durch einen anderen ersetzt hast,
> - im Dashboard bei einem Speicher Werte siehst, die zu einem anderen gehören.
>
> **Nicht nötig, wenn du** nur einen Speicher hinten angefügt oder den letzten entfernt hast.

Darunter:

1. Zwei IP-Felder, Controller-Shelly und Dashboard-Shelly, mit Kurzwahl-Knöpfen wie im Log-Panel.
2. Hinweiskasten „Das geht dabei verloren“:
   - Werte, die du im Dashboard, im Zeitplan oder über Home Assistant eingestellt hast. Danach gelten wieder die Werte aus der Konfiguration.
   - Das Datum der letzten Vollladung je Speicher.
   - Ein laufendes manuelles Laden wird beendet.
   - Klein darunter: „Technisch: Alle Schlüssel `zdmc_*` im KVS des Controller-Shellys werden gelöscht und neu angelegt.“
3. Häkchen „Ich habe beide Scripte mit der neuen Geräteliste hochgeladen.“ Ohne Häkchen bleibt der Knopf gesperrt, denn ein alter Controller würde die alte Belegung sofort wieder anlegen.
4. Knopf **„Einstellungen neu zuordnen“** als Hauptaktion des Panels.
5. Fortschritt in Schritten mit Haken, wie beim Update: zendash gestoppt → Controller gestoppt → N Einstellungen gelöscht → Controller gestartet → zendash gestartet.

### Danach: Was du jetzt prüfen solltest

Erscheint nach erfolgreichem Lauf als Liste. Der Zeitplan steht oben, weil er sich Speicher nach Position merkt und nichts davon selbst bemerkt.

> **Fertig. Bitte jetzt prüfen:**
> 1. **Zeitplan:** Ausnahmen („Gerät folgt dem Plan nicht“), Kalibrierung und Kälte-Weckruf sind je Speicher gewählt. Nach einer geänderten Reihenfolge gelten sie für andere Speicher. Zeitplan öffnen, die Auswahl prüfen und speichern.
> 2. **Dashboard:** Je Speicher Reserve, „Entladen erlaubt“ und „Laden aus dem Netz“ ansehen. Sie stehen jetzt auf den Werten aus der Konfiguration. Abweichende Werte bitte neu einstellen.
> 3. **Home Assistant** (falls genutzt): Automationen, die Werte je Speicher schreiben (`zdmc_dev0_…`, `zdmc_dev1_…`), auf die neue Reihenfolge anpassen.
> 4. **ThingSpeak/ThingsBoard** (falls genutzt): Kanäle und Tokens sind je Position eingetragen (Hub 0, Hub 1 …). Auf der Proxy-Seite neu zuordnen, sonst schreibt ein Speicher in den Kanal eines anderen.

Ist ein Schritt gescheitert, steht statt der Liste der Fehler. Dazu der Hinweis, dass beide Scripte wieder gestartet wurden, oder welches nicht.

Texte in DE, EN und FR.

## Teile

| Teil | Änderung |
|---|---|
| Helfer (`local_helper/`, Kopie in `HA_zendure_installer/`, Synology, Mac) | neuer Endpunkt `POST /api/kvs_reset`; `manifest_meta.json` `helperMin` anheben |
| Configurator (Seite und Kopie im HA-Installer) | Knopf, Bestätigung, Ergebnis; Texte DE/EN/FR |
| Controller, zendash_watch, Proxy | keine Änderung |

## Tests

- Helfer gegen einen Mock-Shelly (`localhost`): Nur `zdmc_*` wird gelöscht; bei einem Fehler starten trotzdem beide Scripte. Testkonfiguration über `ZENDURE_HELPER_DATA_DIR`, keine Test-IPs in der echten Config lassen.
- Am Gerät nur mit Freigabe: zwei Speicher tauschen, beide Scripte hochladen, KVS zurücksetzen, `config_api` und Controller-Log prüfen.

## Doku

- `Multiconfigurator/readme*.md` (DE/EN/FR): Abschnitt „KVS zurücksetzen“ – wann nötig, was verloren geht.
- `doku/update.md`: Hinweis beim Entfernen oder Umsortieren von Geräten.
- `doku/fehlersuche.md`: „Werte gehören zum falschen Gerät“ → KVS zurücksetzen.
