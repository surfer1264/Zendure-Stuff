<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](fehlersuche.md) · :gb: **English** · [:fr: Français](fehlersuche_FR.md)

# If something does not work

[← back to the start page](../readme_EN.md)

First the general steps and most common causes, then the way to the troubleshooting of each part.

## First steps

1. **Self-check in the dashboard:** footer → **Diagnostics**. Checks versions, reachability, devices, schedule and more, and shows errors in red, warnings in yellow ([Dashboard → If it does not work](../zendash_watch_API_ZenSDK/dashboard_EN.md#if-it-does-not-work)).
2. **Look at the log:** Shelly web interface → **Scripts** → open the script. To record over a longer time: [Recording a log](../Multiconfigurator/readme_EN.md#10-recording-a-log) in the configurator.
3. **More detail:** switch on debug output briefly (tick box in the configurator's [result step](../Multiconfigurator/readme_EN.md#result-step)), then switch it off again.

## Common causes

| What happens | Cause and fix |
| --- | --- |
| A battery does not do what it should | Is it still in **HEMS** in the Zendure app? Remove it there, otherwise the cloud interferes. |
| A battery or Shelly is "not reachable" | Is the IP address still correct? Best set a fixed one in the router. Is the device in the same network, not in the guest Wi-Fi? |
| A script does not start or crashes | Only **one** script may be on each Shelly, stopped ones interfere too. Check free memory with [Checking a Shelly's memory](../Multiconfigurator/readme_EN.md#checking-a-shellys-memory). |
| Settings from the dashboard have no effect | In the Controller `kvsEnabled: true`, no password protection on the controller Shelly. |
| Settings gone after a Controller restart | In the Controller `kvsForceReseed: false`. |
| A battery shows the reserve or locks of another one | Batteries removed or reordered? In the configurator [Devices removed or reordered?](../Multiconfigurator/readme_EN.md#devices-removed-or-reordered) |
| Dashboard not reachable from the phone | `http://` instead of `https://`, address from "Im Netz" in the proxy start overview, firewall permission on the proxy computer. |
| Version note in the dashboard is yellow | Script and proxy do not match: [Update](update_EN.md#do-the-versions-match). |

## By part

| Part | Troubleshooting |
| --- | --- |
| Controller | [Controller day to day](../Controller/benutzerdoku.md#5-wenn-etwas-nicht-klappt) · log messages: [full documentation 12.6](../Controller/gesamtdoku.md#126-fehlermeldungen) (German) |
| Dashboard Shelly (zenDash API + watchdog) | [Troubleshooting](../zendash_watch_API_ZenSDK/readme_EN.md#troubleshooting) |
| Dashboard and proxy | [If it does not work](../zendash_watch_API_ZenSDK/dashboard_EN.md#if-it-does-not-work) |
| Configurator and helper | [Error messages](../Multiconfigurator/readme_EN.md#12-error-messages) · Mac: [Mac guide](../Multiconfigurator/local_helper/mcos_helper.md) (German) |
| Home Assistant apps | [configurator app](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md#troubleshooting) · [dashboard app](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md) (German) |
| Synology packages | [proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_EN.md) · [configurator](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_EN.md) |
| ThingSpeak, ThingsBoard | [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md#fehlersuche) · [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md#fehlersuche) (German) |

## Getting help

- **Diagnostics for support:** Dashboard → **Diagnostics** collects versions, findings and the log in one text file. Addresses, serial numbers and keys are replaced. Read it before passing it on.
- **Questions:** [GitHub Discussions](https://github.com/surfer1264/Zendure-Stuff/discussions), attach the diagnostics file or log.
- **Report a bug:** [GitHub Issues](https://github.com/surfer1264/Zendure-Stuff/issues).
