<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](readme.md) · [:gb: English](readme_EN.md) · :fr: **Français**

# Controller – Premiers pas

Le Controller (`zerooutput_multi_kvs`) est le script de régulation sur ton **Shelly contrôleur**. Il mesure ta consommation réseau et répartit la charge et la décharge entre tes batteries Zendure de sorte que le moins possible vienne du réseau et que rien ne parte inutilisé dans le réseau.

Cette page t'amène jusqu'au **premier fonctionnement**. Comment le contrôler et le modifier ensuite au quotidien est décrit dans [Le Controller au quotidien](benutzerdoku.md) (en allemand), tous les détails sont dans la [documentation complète](gesamtdoku.md) (en allemand). Les dernières modifications figurent dans le [changelog](CHANGELOG.md).

> 🤖 Cette version française a été traduite de l'[original allemand](readme.md) par Claude (l'IA d'Anthropic). En cas de doute ou de contradiction, la version allemande fait foi. Les messages du journal du script sont en allemand et sont cités ici tels quels.

## Liste de contrôle avant de commencer

- [ ] Tout ce qui figure dans **[Prérequis et appareils compatibles](../doku/kompatible_geraete_FR.md)** est en place : deux Shelly, un compteur intelligent et des batteries avec zenSDK dans le même réseau. Le Controller tourne toujours **seul** sur son Shelly.
- [ ] **Important :** les batteries sont retirées du **HEMS** dans l'application Zendure – sinon le cloud envoie en parallèle ses propres commandes.

## Installation

Comment le script arrive sur le Shelly contrôleur, avec le configurateur (recommandé) ou à la main : **[Installer les scripts sur les Shelly](../doku/shellys_einrichten_FR.md)**. Avec le configurateur, tu réponds seulement aux questions. À la main, tu adaptes d'abord le bloc CONFIG comme décrit dans la section suivante.

## Adapter le bloc CONFIG

En haut du script se trouve le bloc `let CONFIG = { ... };`. Tu dois adapter au moins ces parties :

**Batteries** – une entrée par appareil Zendure dans `devices`, séparées par des virgules :

```js
devices: [
  {
    ip: "192.168.178.143",   // adresse IP de la batterie
    label: "SF2400",         // nom court pour le journal et les messages
    minSoc: 15,              // réserve en %
    maxSoc: 100,             // objectif de charge en %
    dischargeAllowed: true,  // peut décharger
    reverse: true,           // peut absorber le surplus du réseau
    maxInputPower: 1000,     // puissance de charge max. en W
    maxOutput: 800,          // puissance de décharge max. en W
    dryRun: false            // true = calculer seulement, ne rien écrire (test)
  },
  // ... autres batteries
],
```

Pour le premier fonctionnement, il suffit en général de régler `ip`, `label`, `maxInputPower` et `maxOutput` selon ton appareil. Plus d'infos : [chapitre 4b](gesamtdoku.md#4b-mehrere-solarflow-geräte-einpflegen) (en allemand).

**Compteur intelligent** – `gridSource` :

- `"local"` (par défaut) : le script tourne directement sur un **Shelly Pro 3EM**. Rien d'autre à faire.
- `"remote"` : un **autre** Shelly Pro 3EM dans le réseau, régler en plus `gridSourceIp`.
- `"http_json"` : un compteur avec interface JSON (par ex. Zendure Smart Meter 3CT ou D0, everHome EcoTracker, Tasmota, Shelly 3EM sans Pro), régler en plus `gridSourceUrl` et `gridSourceField`. Champs imbriqués sous forme de tableau, par ex. `["StatusSNS","DVS7420","power"]`. Le configurateur propose des modèles prêts à l'emploi.
- **Shelly Pro 3EM monophasé (profil `monophase`) : fonctionne uniquement via `http_json`,** pas via `local` ni `remote`, même si le Controller tourne directement dessus. `gridSourceUrl: "http://<IP>/rpc/EM1.GetStatus?id=0"` (`id` = pince du raccordement au réseau : 0, 1 ou 2) et `gridSourceField: "act_power"`.

Détails : [chapitre 5](gesamtdoku.md#5-smartmeter-anbindung---die-drei-grid-quellen-im-überblick) (en allemand).

**Seuils** – pour démarrer, les valeurs par défaut suffisent. Elles figurent deux fois dans le bloc CONFIG, séparément pour la décharge (`discharge: { ... }`) et la charge (`charge: { ... }`). Pour les avoir tout de suite adaptées ([chapitre 7b](gesamtdoku.md#7b-empfehlung-für-ersteinstellung), en allemand) :

- `spreadAbove` ≈ puissance nominale d'une batterie (par ex. 800 W pour un SF800, 2400 W pour un SF2400)
- `concentrateBelow` ≈ 0,6 × `spreadAbove`

## Démarrer & vérifier

1. **Démarrer** le script et activer **« Run on startup »** (avec le chargement direct, cela se fait automatiquement). Au premier démarrage, le Controller synchronise une fois `minSoc`/`maxSoc` avec les appareils, puis régule toutes les 4 secondes.
2. Ouvrir le journal et vérifier la bannière de démarrage : elle commence par `Version …` et `Multi-Device Controller gestartet` et affiche d'un coup d'œil toutes les valeurs actives ([chapitre 8.7](gesamtdoku.md#87-startprotokoll-banner), en allemand).
3. Si une ligne comme celle-ci apparaît régulièrement

    ```text
    Netzsaldo: 12 W | Ist-Summe: 340 W | Regelsignal: 352 W | Ladekorrektur: 0 W
    ```

    (solde réseau | somme réelle | signal de régulation | correction de charge)

    ✅ Terminé – le Controller régule.

4. **Vérifier le signe** une fois, surtout avec `"http_json"` : allumer un consommateur important – la valeur réseau dans le journal doit **monter**. Si elle baisse, cocher « Le signe est inversé » sous « Source réseau » dans le configurateur et charger à nouveau (à la main : `gridSourceInvert: true`).

Ce qui est normal en fonctionnement (oscillation autour de 0 W, « Sparmodus » = mode économie) : [Le Controller au quotidien](benutzerdoku.md#1-was-der-controller-macht) (allemand).

## Pour aller plus loin (optionnel)

- Réglages en direct via KVS, par ex. depuis le [tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md) ou Home Assistant – [chapitre 13](gesamtdoku.md#13-live-override-der-regelparameter-per-kvs-z-b-home-assistant) (en allemand)
- Notification Signal/WhatsApp – [chapitre 8.5](gesamtdoku.md#85-signal-benachrichtigung-callmebot--inkl-whatsapp) (en allemand)
- Mode test `dryRun` – [chapitre 4c](gesamtdoku.md#4c-testmodus-dryrun) (en allemand)
- Messages et tableau de bord : [API zenDash + Watchdog](../zendash_watch_API_ZenSDK/readme_FR.md) sur le second Shelly

## Détails techniques

### Comment va le Shelly ?

À ouvrir dans le navigateur, en remplaçant `<IP>` par l'adresse du Shelly :

| Objet | Appel |
| --- | --- |
| Lister les scripts (numéro, nom, état) | `http://<IP>/rpc/Script.List` |
| Mémoire utilisée par un script | `http://<IP>/rpc/Script.GetStatus?id=<numéro>` |
| Temps de fonctionnement, RAM du système | `http://<IP>/rpc/Sys.GetStatus` |

Plus pratique avec l'assistant local : « 🔍 Vérifier la mémoire » et « Enregistrer le journal » dans le [configurateur](../Multiconfigurator/readme_FR.md#13-guides-pratiques).

### Ce que contient encore le dossier

| Fichier / dossier | Objet |
|---|---|
| [`zerooutput_multi_kvs_src.js`](zerooutput_multi_kvs_src.js) | version source lisible du Controller |
| [`zerooutput_multi_kvs_mini.js`](zerooutput_multi_kvs_mini.js) | version minifiée à charger |
| [`CHANGELOG.md`](CHANGELOG.md) | modifications par version |
| [`Deploy`](Deploy) | pipeline de déploiement personnelle, voir [Installer les scripts sur les Shelly](../doku/shellys_einrichten_FR.md#pour-utilisateurs-avancés--avec-deploycmd) |
| [`yaml`](yaml) | Exemple pour Home Assistant : lit les valeurs KVS du Controller via REST (`rest.yaml`), les réécrit via `rest_command` (`rest_commands.yaml`) et les met à disposition sous forme de curseurs (`template/kvs.yaml`). Remplacer l'IP `192.168.178.117` par celle de ton Shelly contrôleur. `configuration.yaml` inclut dans Home Assistant le dossier `templates/` (`!include_dir_merge_list templates/`) – c'est là que va le fichier `kvs.yaml` du dossier `template` du dépôt. Contexte : [chapitre 13.6](gesamtdoku.md#136-nutzung-über-home-assistant) (en allemand) |

## Téléchargement

Tous les fichiers, y compris les scripts à charger à la main : **[Téléchargements](../doku/downloads_FR.md#scripts-shelly)**.
