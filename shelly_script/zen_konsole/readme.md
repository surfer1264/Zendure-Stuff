<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

# zen_konsole – lokale Konsole der Zendure-Speicher abfragen

Neuere Zendure-Speicher (Netzwerk-Firmware 3.x) beantworten neben dem Report `GET /properties/report` weitere Befehle über `POST /rpc`, zum Beispiel Laufzeit seit dem letzten Start, Firmware je Baugruppe oder Energiezähler. zen_konsole fragt sie ab und zeigt die Antworten lesbar an. Es ist ein einzelnes Python-Script und **liest nur**: Es schaltet und schreibt nichts auf den Speichern.

Wer den Dashboard-Proxy ab 9.4.0 nutzt, findet die wichtigsten Werte ohne Einrichtung im Browser: [Speicherkonsole](../zendash_watch_API_ZenSDK/dashboard.md#speicherkonsole).

## Voraussetzungen

- Python ab 3.8, keine Zusatzpakete.
- Speicher mit Netzwerk-Firmware 3.x und eingeschalteter lokaler Schnittstelle (zenSDK). Geprüft an SolarFlow 800 und SolarFlow 2400 Pro.

## Einrichten

1. `config.py` als `config_local.py` in denselben Ordner kopieren.
2. Dort Namen und IP-Adressen der Speicher eintragen:

    ```python
    SPEICHER = [
        {"name": "SF2400 Pro", "ip": "192.168.x.x"},
        {"name": "SF800",      "ip": "192.168.x.y"},
    ]
    ```

`config_local.py` steht in `.gitignore` und landet nie im Repo.

## Bedienung

**Windows:** `zen_konsole.cmd` doppelklicken und im Menü wählen:

| Nr. | Was | Befehl |
| --- | --- | --- |
| 1 | alle Befehle durchprobieren | – |
| 2 | Laufzeit seit dem letzten Start | `Sys.GetStatus` |
| 3 | Firmware je Baugruppe | `Device.GetVer` |
| 4 | Akkupacks | `Device.GetPack` |
| 5 | Energiezähler | `Energy.GetLedger` |
| 6 | Fehlerzustand | `Device.GetError` |
| 7 | Batteriepass eingeschaltet? | `Sys.GetZenconfig` |
| 8 | eigener Befehl | – |

![zen_konsole: Menü und Ergebnis von „Alle Befehle durchprobieren“ für zwei Speicher](../img/zen_konsole.png)

**Kommandozeile** (Windows `python`, Linux/Mac `python3`):

```
python zen_konsole.py                        alle Speicher aus config_local.py durchprobieren
python zen_konsole.py Sys.GetStatus          ein Befehl an alle Speicher
python zen_konsole.py 192.168.x.x Device.GetPack    nur dieser Speicher
python zen_konsole.py Sys.GetZenconfig --filter PASSPORT
python zen_konsole.py liste                  bekannte Befehle
```

Optionen: `--params '{"id":0}'` übergibt Parameter, `--filter TEXT` zeigt nur passende Zeilen.

## Befehle

| Gruppe | Befehle |
| --- | --- |
| System | `Sys.GetStatus` (Laufzeit `uptimeS`), `Sys.GetMemory`, `Sys.GetZenconfig` (Bau-Einstellungen der Firmware) |
| Gerät | `Device.GetInfo`, `Device.GetVer`, `Device.GetStatus` (wie der Report), `Device.GetPack`, `Device.GetError` |
| Energie | `Energy.GetLedger` (Zähler je Kanal in Wattminuten, angezeigt in kWh) |
| Update | `OTA.GetStatus` |
| HEMS | `HEMS.GetConfig`, `HEMS.GetLcnStatus`, `HEMS.GetLcnTopology`, `HEMS.GetPriceTimeList` |
| Netz | `Wifi.GetConfig`, `HA.Mqtt.GetStatus`, `HA.Mqtt.GetConfig` |

Nicht jedes Gerät kennt jeden Befehl, unbekannte meldet das Script als „unbekannt“.

## Gut zu wissen

- **Nur lesend:** Aufgerufen werden nur Befehle mit `.Get` oder `.List` im Namen. `Energy.ExportJson` ist gesperrt, weil unklar ist, ob der Aufruf Daten für die Zendure-Cloud als abgeholt markiert. `MQTT.GetConfig` ist ab 1.0.1 gesperrt, weil die Antwort Zugangsdaten und Kennungen enthalten kann.
- **Maskiert:** Seriennummern, Geräte-ID, Schlüssel, MAC-Adressen, WLAN-Name und Passwort erscheinen als `***`. `--ohne-maske` zeigt die echten Werte – so eine Ausgabe nie teilen.
- **Ladezyklen** (`batCycleNbr`) liefert `Device.GetPack` nur, wenn die Firmware den Batteriepass eingeschaltet hat (`CONFIG_BATTERY_PASSPORT_ENABLE`, Menü 7). Bei Firmware 3.0.21 ist er aus.
- **Firmware-Nummern** wie `12309` sind kodiert: Hauptversion × 4096 + Unterversion × 256 + Patch, also 3.0.21. `65535` heißt „Baugruppe nicht vorhanden“.
- Ab wann die Energiezähler zählen, ist nicht bekannt.
- Quelle der Befehlsliste: eigene Tests und das Projekt [zendure-local-pilot](https://github.com/zarzak12/zendure-local-pilot).

## Download

Im Suite-Paket immer dabei oder einzeln aus dem Ordner auf GitHub: [Downloads → Python-Fassung](../doku/downloads.md#python-fassung).
