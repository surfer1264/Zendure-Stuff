<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

:de: **Deutsch** · [:gb: English](fehlersuche_EN.md) · [:fr: Français](fehlersuche_FR.md)

# Wenn etwas nicht klappt

[← zurück zur Startseite](../readme.md)

Erst die allgemeinen Schritte und häufigsten Ursachen, danach der Weg zur Fehlersuche des jeweiligen Teils.

## Erste Schritte

1. **Selbstcheck im Dashboard:** Fußzeile → **Diagnose**. Prüft Versionen, Erreichbarkeit, Geräte, Zeitplan und mehr und zeigt Fehler rot, Warnungen gelb ([Dashboard → Wenn es nicht klappt](../zendash_watch_API_ZenSDK/dashboard.md#wenn-es-nicht-klappt)).
2. **Log ansehen:** Weboberfläche des Shelly → **Scripts** → Script öffnen. Über längere Zeit mitschneiden: [Log aufzeichnen](../Multiconfigurator/readme.md#10-log-aufzeichnen) im Configurator.
3. **Mehr Einzelheiten:** Debug-Ausgaben kurz einschalten (Häkchen im [Ergebnis-Schritt](../Multiconfigurator/readme.md#ergebnis-schritt) des Configurators), danach wieder aus.

## Häufige Ursachen

| Was passiert | Ursache und Abhilfe |
| --- | --- |
| Ein Speicher macht nicht, was er soll | Ist er in der Zendure-App noch im **HEMS**? Dort entfernen, sonst steuert die Cloud dazwischen. |
| Ein Speicher oder Shelly ist „nicht erreichbar“ | IP-Adresse noch richtig? Am besten im Router fest vergeben. Gerät im selben Netz, nicht im Gast-WLAN? |
| Ein Script startet nicht oder stürzt ab | Auf jedem Shelly darf nur **ein** Script liegen, auch gestoppte stören. Freien Speicher mit [Speicher prüfen](../Multiconfigurator/readme.md#speicher-eines-shelly-prüfen) ansehen. |
| Einstellungen aus dem Dashboard wirken nicht | Im Controller `kvsEnabled: true`, kein Passwortschutz am Controller-Shelly. |
| Einstellungen nach Neustart des Controllers weg | Im Controller `kvsForceReseed: false`. |
| Ein Speicher zeigt Reserve oder Sperren eines anderen | Speicher entfernt oder umsortiert? Im Configurator [Geräte entfernt oder umsortiert?](../Multiconfigurator/readme.md#geräte-entfernt-oder-umsortiert) |
| Dashboard vom Handy nicht erreichbar | `http://` statt `https://`, Adresse aus „Im Netz“ der Proxy-Startübersicht, Firewall-Freigabe am Proxy-Rechner. |
| Versionshinweis im Dashboard gelb | Script und Proxy passen nicht zusammen: [Update](update.md#passen-die-versionen-zusammen). |

## Nach Teil

| Teil | Fehlersuche |
| --- | --- |
| Controller | [Controller im Alltag → Wenn etwas nicht klappt](../Controller/benutzerdoku.md#5-wenn-etwas-nicht-klappt) · Log-Meldungen: [Gesamtdokumentation 12.6](../Controller/gesamtdoku.md#126-fehlermeldungen) |
| Dashboard-Shelly (zenDash-API + Watchdog) | [Fehlersuche](../zendash_watch_API_ZenSDK/readme.md#fehlersuche) |
| Dashboard und Proxy | [Wenn es nicht klappt](../zendash_watch_API_ZenSDK/dashboard.md#wenn-es-nicht-klappt) |
| Configurator und Helfer | [Fehlermeldungen](../Multiconfigurator/readme.md#12-fehlermeldungen) · Mac: [Mac-Anleitung](../Multiconfigurator/local_helper/mcos_helper.md) |
| Home-Assistant-Apps | [Configurator-App](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md#troubleshooting) · [Dashboard-App](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md) |
| Synology-Pakete | [Proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION.md#gut-zu-wissen) · [Configurator](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION.md#gut-zu-wissen) |
| ThingSpeak, ThingsBoard | [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md#fehlersuche) · [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md#fehlersuche) |

## Hilfe holen

- **Diagnose für den Support:** Dashboard → **Diagnose** fasst Versionen, Befunde und Protokoll in einer Textdatei zusammen. Adressen, Seriennummern und Schlüssel werden ersetzt. Vor dem Weitergeben lesen.
- **Fragen:** [GitHub-Diskussionen](https://github.com/surfer1264/Zendure-Stuff/discussions), Diagnosedatei oder Log anhängen.
- **Fehler melden:** [GitHub Issues](https://github.com/surfer1264/Zendure-Stuff/issues).
