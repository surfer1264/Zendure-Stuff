<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](readme_EN.md) · [:fr: Français](readme_FR.md)

# Controller – Getting Started

Der Controller (`zerooutput_multi_kvs`) ist das Regel-Script auf deinem **Controller-Shelly**. Er misst deinen Netzbezug und verteilt Laden und Entladen so auf deine Zendure-Speicher, dass möglichst nichts aus dem Netz kommt und nichts ungenutzt ins Netz geht.

Diese Seite bringt dich zum **ersten funktionierenden Lauf**. Wie du ihn danach im Alltag prüfst und änderst, steht unter [Controller im Alltag](benutzerdoku.md), alle Details in der [Gesamtdokumentation](gesamtdoku.md). Was sich zuletzt geändert hat, steht im [Changelog](CHANGELOG.md).

## Checkliste, bevor du anfängst

- [ ] Alles aus **[Voraussetzungen und kompatible Geräte](../doku/kompatible_geraete.md)** ist da: zwei Shellys, ein Smartmeter und Speicher mit zenSDK im selben Netz. Der Controller läuft immer **allein** auf seinem Shelly.
- [ ] **Wichtig:** Die Speicher sind in der Zendure-App aus dem **HEMS** entfernt – sonst schickt die Cloud parallel eigene Steuerbefehle.

## Einrichten

Wie das Script auf den Controller-Shelly kommt, mit dem Configurator (empfohlen) oder von Hand: **[Shellys einrichten](../doku/shellys_einrichten.md)**. Mit dem Configurator beantwortest du nur Fragen. Von Hand passt du vorher den CONFIG-Block an, wie im nächsten Abschnitt beschrieben.

## CONFIG-Block anpassen

Oben im Script steht der Block `let CONFIG = { ... };`. Mindestens diese Teile musst du anpassen:

**Speicher** – pro Zendure-Gerät ein Eintrag in `devices`, mit Komma getrennt:

```js
devices: [
  {
    ip: "192.168.178.143",   // IP-Adresse des Speichers
    label: "SF2400",         // kurzer Name für Log und Meldungen
    minSoc: 15,              // Reserve in %
    maxSoc: 100,             // Ladeziel in %
    dischargeAllowed: true,  // darf entladen
    reverse: true,           // darf Überschuss aus dem Netz aufnehmen
    maxInputPower: 1000,     // max. Ladeleistung in W
    maxOutput: 800,          // max. Entladeleistung in W
    dryRun: false            // true = nur rechnen, nichts schreiben (Test)
  },
  // ... weitere Speicher
],
```

Für den ersten Lauf reicht es meist, `ip`, `label`, `maxInputPower` und `maxOutput` passend zu deinem Gerät zu setzen. Mehr dazu: [Kapitel 4b](gesamtdoku.md#4b-mehrere-solarflow-geräte-einpflegen).

**Smartmeter** – `gridSource`:

- `"local"` (Standard): Das Script läuft direkt auf einem **Shelly Pro 3EM**. Nichts weiter zu tun.
- `"remote"`: ein **anderer** Shelly Pro 3EM im Netz, dazu `gridSourceIp` setzen.
- `"http_json"`: ein Messgerät mit JSON-Schnittstelle (z. B. Zendure Smart Meter 3CT oder D0, everHome EcoTracker, Tasmota, Shelly 3EM ohne Pro), dazu `gridSourceUrl` und `gridSourceField`. Verschachtelte Felder als Array, z. B. `["StatusSNS","DVS7420","power"]`. Der Configurator hat dafür fertige Vorlagen.
- **Shelly Pro 3EM einphasig (Profil `monophase`): funktioniert nur über `http_json`,** nicht über `local` oder `remote`, auch wenn der Controller direkt darauf läuft. `gridSourceUrl: "http://<IP>/rpc/EM1.GetStatus?id=0"` (`id` = Zange am Netzanschluss: 0, 1 oder 2) und `gridSourceField: "act_power"`.

Details: [Kapitel 5](gesamtdoku.md#5-smartmeter-anbindung---die-drei-grid-quellen-im-überblick).

**Schwellwerte** – für den Start reichen die Standardwerte. Sie stehen zweimal im CONFIG-Block, getrennt für Entladen (`discharge: { ... }`) und Laden (`charge: { ... }`). Wer es gleich passend haben will ([Kapitel 7b](gesamtdoku.md#7b-empfehlung-für-ersteinstellung)):

- `spreadAbove` ≈ Nennleistung eines Speichers (z. B. 800 W für ein SF800, 2400 W für ein SF2400)
- `concentrateBelow` ≈ 0,6 × `spreadAbove`

## Starten & prüfen

1. Script **Start** und **„Run on startup“** aktivieren (beim Direkt-Upload passiert das automatisch). Beim ersten Start gleicht der Controller einmalig `minSoc`/`maxSoc` mit den Geräten ab und regelt danach alle 4 Sekunden.
2. Log öffnen und das Start-Banner prüfen: Es beginnt mit `Version …` und `Multi-Device Controller gestartet` und zeigt alle aktiven Werte auf einen Blick ([Kapitel 8.7](gesamtdoku.md#87-startprotokoll-banner)).
3. Erscheint regelmäßig eine Zeile wie

    ```text
    Netzsaldo: 12 W | Ist-Summe: 340 W | Regelsignal: 352 W | Ladekorrektur: 0 W
    ```

    ✅ Fertig – der Controller regelt.

4. Einmal das **Vorzeichen prüfen**, vor allem bei `"http_json"`: einen größeren Verbraucher einschalten – der Netzwert im Log muss **steigen**. Sinkt er, im Configurator unter „Netzquelle“ „Vorzeichen ist invertiert“ anhaken und neu hochladen (von Hand: `gridSourceInvert: true`).

Was im laufenden Betrieb normal ist (Pendeln um 0 W, „Sparmodus“): [Controller im Alltag](benutzerdoku.md#1-was-der-controller-macht).

## Danach optional vertiefen

- Live-Einstellungen per KVS, z. B. aus dem [Dashboard](../zendash_watch_API_ZenSDK/dashboard.md) oder Home Assistant – [Kapitel 13](gesamtdoku.md#13-live-override-der-regelparameter-per-kvs-z-b-home-assistant)
- Signal-/WhatsApp-Benachrichtigung – [Kapitel 8.5](gesamtdoku.md#85-signal-benachrichtigung-callmebot--inkl-whatsapp)
- Testmodus `dryRun` – [Kapitel 4c](gesamtdoku.md#4c-testmodus-dryrun)
- Meldungen und Dashboard: [zenDash-API + Watchdog](../zendash_watch_API_ZenSDK/readme.md) auf dem zweiten Shelly

## Technische Details

### Wie geht's dem Shelly?

Im Browser aufrufen, `<IP>` durch die Shelly-Adresse ersetzen:

| Zweck | Aufruf |
| --- | --- |
| Scripte auflisten (Nummer, Name, Status) | `http://<IP>/rpc/Script.List` |
| Speicherverbrauch eines Scripts | `http://<IP>/rpc/Script.GetStatus?id=<Nummer>` |
| Betriebszeit, RAM des Gesamtsystems | `http://<IP>/rpc/Sys.GetStatus` |

Bequemer geht es mit dem Helfer: „🔍 Speicher prüfen“ und „Log aufzeichnen“ im [Configurator](../Multiconfigurator/readme.md#13-how-tos).

### Was sonst noch im Ordner liegt

| Datei / Ordner | Wofür |
|---|---|
| [`zerooutput_multi_kvs_src.js`](zerooutput_multi_kvs_src.js) | lesbare Quellfassung des Controllers |
| [`zerooutput_multi_kvs_mini.js`](zerooutput_multi_kvs_mini.js) | verkleinerte Fassung zum Hochladen |
| [`CHANGELOG.md`](CHANGELOG.md) | Änderungen je Version |
| [`Deploy`](Deploy) | eigene Deploy-Pipeline, siehe [Shellys einrichten](../doku/shellys_einrichten.md#für-fortgeschrittene-mit-deploycmd) |
| [`yaml`](yaml) | Beispiel für Home Assistant: liest die KVS-Werte des Controllers per REST (`rest.yaml`), schreibt sie per `rest_command` zurück (`rest_commands.yaml`) und stellt sie als Regler bereit (`template/kvs.yaml`). Die IP `192.168.178.117` durch die deines Controller-Shellys ersetzen. `configuration.yaml` bindet in Home Assistant den Ordner `templates/` ein (`!include_dir_merge_list templates/`) – dorthin gehört die Datei `kvs.yaml` aus dem Repository-Ordner `template`. Hintergrund: [Kapitel 13.6](gesamtdoku.md#136-nutzung-über-home-assistant) |

## Download

Alle Dateien, auch die Scripte zum Hochladen von Hand: **[Downloads](../doku/downloads.md#shelly-scripte)**.
