<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](readme.md) · :gb: **English** · [:fr: Français](readme_FR.md)

# Controller – Getting Started

The Controller (`zerooutput_multi_kvs`) is the control script on your **Controller Shelly**. It measures your grid draw and distributes charging and discharging across your Zendure batteries so that as little as possible comes from the grid and nothing goes unused into the grid.

This page gets you to the **first working run**. How to check and change it in everyday use is described in [Controller day-to-day](benutzerdoku.md) (German), all details are in the [full documentation](gesamtdoku.md) (German). What changed recently is in the [changelog](CHANGELOG.md).

> 🤖 This English version was translated from the [German original](readme.md) by Claude (Anthropic's AI). If anything is unclear or contradictory, the German version applies. Log messages of the script are in German and are quoted here as they appear.

## Checklist before you start

- [ ] Everything from **[Requirements and compatible devices](../doku/kompatible_geraete_EN.md)** is in place: two Shellys, a smart meter and batteries with zenSDK in the same network. The Controller always runs **alone** on its Shelly.
- [ ] **Important:** The batteries are removed from **HEMS** in the Zendure app – otherwise the cloud sends its own control commands in parallel.

## Setting up

How the script gets onto the controller Shelly, with the configurator (recommended) or by hand: **[Setting up the Shellys](../doku/shellys_einrichten_EN.md)**. With the configurator you only answer questions. By hand you first adjust the CONFIG block as described in the next section.

## Adjusting the CONFIG block

At the top of the script is the block `let CONFIG = { ... };`. You must adjust at least these parts:

**Batteries** – one entry per Zendure device in `devices`, separated by commas:

```js
devices: [
  {
    ip: "192.168.178.143",   // IP address of the battery
    label: "SF2400",         // short name for log and messages
    minSoc: 15,              // reserve in %
    maxSoc: 100,             // charge target in %
    dischargeAllowed: true,  // may discharge
    reverse: true,           // may absorb surplus from the grid
    maxInputPower: 1000,     // max. charging power in W
    maxOutput: 800,          // max. discharging power in W
    dryRun: false            // true = calculate only, write nothing (test)
  },
  // ... more batteries
],
```

For the first run it is usually enough to set `ip`, `label`, `maxInputPower` and `maxOutput` to match your device. More on this: [chapter 4b](gesamtdoku.md#4b-mehrere-solarflow-geräte-einpflegen) (German).

**Smart meter** – `gridSource`:

- `"local"` (default): the script runs directly on a **Shelly Pro 3EM**. Nothing else to do.
- `"remote"`: **another** Shelly Pro 3EM in the network, also set `gridSourceIp`.
- `"http_json"`: a meter with a JSON interface (e.g. Zendure Smart Meter 3CT or D0, everHome EcoTracker, Tasmota, Shelly 3EM non-Pro), also set `gridSourceUrl` and `gridSourceField`. Nested fields as an array, e.g. `["StatusSNS","DVS7420","power"]`. The Configurator has ready-made templates for this.
- **Shelly Pro 3EM single-phase (`monophase` profile): works only via `http_json`,** not via `local` or `remote`, even if the Controller runs directly on it. `gridSourceUrl: "http://<IP>/rpc/EM1.GetStatus?id=0"` (`id` = clamp on the grid connection: 0, 1 or 2) and `gridSourceField: "act_power"`.

Details: [chapter 5](gesamtdoku.md#5-smartmeter-anbindung---die-drei-grid-quellen-im-überblick) (German).

**Thresholds** – the default values are enough to start with. They appear twice in the CONFIG block, separately for discharging (`discharge: { ... }`) and charging (`charge: { ... }`). If you want them right straight away ([chapter 7b](gesamtdoku.md#7b-empfehlung-für-ersteinstellung), German):

- `spreadAbove` ≈ rated power of one battery (e.g. 800 W for an SF800, 2400 W for an SF2400)
- `concentrateBelow` ≈ 0.6 × `spreadAbove`

## Start & check

1. Click **Start** for the script and enable **"Run on startup"** (with direct upload this happens automatically). On the first start the Controller syncs `minSoc`/`maxSoc` with the devices once and then controls every 4 seconds.
2. Open the log and check the start banner: it begins with `Version …` and `Multi-Device Controller gestartet` and shows all active values at a glance ([chapter 8.7](gesamtdoku.md#87-startprotokoll-banner), German).
3. If a line like this appears regularly

    ```text
    Netzsaldo: 12 W | Ist-Summe: 340 W | Regelsignal: 352 W | Ladekorrektur: 0 W
    ```

    (grid balance | actual total | control signal | charge correction)

    ✅ Done – the Controller is regulating.

4. **Check the sign** once, especially with `"http_json"`: switch on a larger load – the grid value in the log must **rise**. If it falls, tick "Sign is inverted" under "Grid source" in the Configurator and upload again (by hand: `gridSourceInvert: true`).

What is normal in operation (hovering around 0 W, "Sparmodus" = power-saving mode): [Controller day to day](benutzerdoku.md#1-was-der-controller-macht) (German).

## Going further (optional)

- Live settings via KVS, e.g. from the [dashboard](../zendash_watch_API_ZenSDK/dashboard_EN.md) or Home Assistant – [chapter 13](gesamtdoku.md#13-live-override-der-regelparameter-per-kvs-z-b-home-assistant) (German)
- Signal/WhatsApp notification – [chapter 8.5](gesamtdoku.md#85-signal-benachrichtigung-callmebot--inkl-whatsapp) (German)
- Test mode `dryRun` – [chapter 4c](gesamtdoku.md#4c-testmodus-dryrun) (German)
- Messages and dashboard: [zenDash API + Watchdog](../zendash_watch_API_ZenSDK/readme_EN.md) on the second Shelly

## Technical details

### How is the Shelly doing?

Open in your browser, replacing `<IP>` with the Shelly's address:

| Purpose | Call |
| --- | --- |
| List scripts (number, name, status) | `http://<IP>/rpc/Script.List` |
| Memory usage of a script | `http://<IP>/rpc/Script.GetStatus?id=<number>` |
| Uptime, RAM of the whole system | `http://<IP>/rpc/Sys.GetStatus` |

More convenient with the helper: "🔍 Check memory" and "Recording a log" in the [Configurator](../Multiconfigurator/readme_EN.md#13-how-tos).

### What else is in the folder

| File / folder | Purpose |
|---|---|
| [`zerooutput_multi_kvs_src.js`](zerooutput_multi_kvs_src.js) | readable source version of the Controller |
| [`zerooutput_multi_kvs_mini.js`](zerooutput_multi_kvs_mini.js) | minified version for uploading |
| [`CHANGELOG.md`](CHANGELOG.md) | changes per version |
| [`Deploy`](Deploy) | your own deploy pipeline, see [Setting up the Shellys](../doku/shellys_einrichten_EN.md#for-advanced-users-with-deploycmd) |
| [`yaml`](yaml) | Example for Home Assistant: reads the Controller's KVS values via REST (`rest.yaml`), writes them back via `rest_command` (`rest_commands.yaml`) and provides them as sliders (`template/kvs.yaml`). Replace the IP `192.168.178.117` with that of your Controller Shelly. `configuration.yaml` includes the `templates/` folder in Home Assistant (`!include_dir_merge_list templates/`) – that's where the file `kvs.yaml` from the repository folder `template` belongs. Background: [chapter 13.6](gesamtdoku.md#136-nutzung-über-home-assistant) (German) |

## Download

All files, including the scripts for uploading by hand: **[Downloads](../doku/downloads_EN.md#shelly-scripts)**.
