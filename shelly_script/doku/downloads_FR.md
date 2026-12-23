<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](downloads.md) · [:gb: English](downloads_EN.md) · :fr: **Français**

# Téléchargements

[← retour à la page d'accueil](../readme_FR.md)

Tous les fichiers de la suite au même endroit. Les liens fournissent toujours la **dernière version**. Les versions plus anciennes sont sur la [page des versions](https://github.com/surfer1264/Zendure-Stuff/releases).

## Programmes

Programmes prêts à l'emploi, sans Python. Il te faut seulement le fichier pour ton ordinateur.

| Quoi | Pour | Fichier | Guide |
| --- | --- | --- | --- |
| Assistant local avec configurateur | Windows 64 bits (presque tous les PC) | [Installer_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe.sha256) | [Configurateur](../Multiconfigurator/readme_FR.md#2-télécharger-lassistant-local-exe) |
| Assistant local avec configurateur | Windows 32 bits (anciens PC seulement) | [Installer_smdc-x86.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe.sha256) | [Configurateur](../Multiconfigurator/readme_FR.md#2-télécharger-lassistant-local-exe) |
| Assistant local avec configurateur | Mac avec Apple Silicon (M1 ou plus récent) | [Installer_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos.sha256) | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) (allemand) |
| Proxy du tableau de bord | Windows | [Dashboard_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe.sha256) | [Tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md#en-tant-que-programme-sous-windows-ou-macos) |
| Proxy du tableau de bord | Mac avec Apple Silicon (M1 ou plus récent) | [Dashboard_smdc-macos](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos.sha256) | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) (allemand) |
| Proxy du tableau de bord | Synology avec DSM 7 | [zendureproxy.spk](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk.sha256) | [Paquet Synology proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_FR.md) |
| Configurateur | Synology avec DSM 7, seulement si besoin | [zendureconfigurator.spk](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk.sha256) | [Paquet Synology configurateur](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_FR.md) |

**Home Assistant :** le configurateur et le proxy du tableau de bord existent comme apps dans le dépôt `https://github.com/surfer1264/ha-zendure-apps`, aucun téléchargement nécessaire. Guides (allemand) : [app configurateur](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md) · [app tableau de bord](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md).

**Sans téléchargement :** le [configurateur web](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) fonctionne directement dans le navigateur. Tu charges alors le script toi-même ([configurateur web](../Multiconfigurator/readme_FR.md#8-configurateur-web)).

## Version Python

Pour Linux, Mac Intel, Raspberry Pi ou si tu préfères Python.

- **Le plus simple :** choisir **« Installer sur cet ordinateur »** dans l'assistant local. Il récupère les fichiers lui-même et crée les fichiers de démarrage ([Configurateur → Installer sur cet ordinateur](../Multiconfigurator/readme_FR.md#5-installer-sur-cet-ordinateur)).
- **Tout en un paquet :** [zendure_suite.zip](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_suite.zip) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_suite.zip.sha256) – configurateur avec assistant local, proxy du tableau de bord, Script Poller, analyse statistique et les deux scripts Shelly.
- **Fichiers individuels** depuis le dossier sur GitHub : [Configurateur](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/Multiconfigurator) · [Proxy du tableau de bord](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/zendash_watch_API_ZenSDK) · [Analyse statistique](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/stat/auswertung). Les fichiers nécessaires sont indiqués sous [Configurateur → Python sans l'EXE](../Multiconfigurator/readme_FR.md#7-python-sans-lexe) et [Tableau de bord → Prérequis](../zendash_watch_API_ZenSDK/dashboard_FR.md#prérequis).

## Scripts Shelly

Nécessaires seulement si tu charges un script **à la main** sur le Shelly. Avec le configurateur, tu n'as pas besoin de ces fichiers.

| Fichier | Usage | Liens |
| --- | --- | --- |
| `zerooutput_multi_kvs_mini.js` | contrôleur, à charger sur le Shelly contrôleur | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/zerooutput_multi_kvs_mini.js) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Controller/zerooutput_multi_kvs_mini.js) |
| `zerooutput_multi_kvs_src.js` | contrôleur, source lisible | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/zerooutput_multi_kvs_src.js) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Controller/zerooutput_multi_kvs_src.js) |
| `zendash_watch_mini.js` | API zenDash + watchdog, à charger sur le Shelly du tableau de bord | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) |
| `zendash_watch_src.js` | API zenDash + watchdog, source lisible | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) |

**Voir** ouvre le fichier sur GitHub, **Télécharger** fournit le fichier brut. Si le navigateur n'affiche que du texte : clic droit → « Enregistrer le lien sous … ».

## Vérifier le téléchargement

Facultatif. Chaque programme a un fichier `.sha256` (liens ci-dessus). Place-le dans le même dossier que le fichier.

**Windows (PowerShell)** – résultat `True` ou `False`, adapter le nom du fichier :

```powershell
(Get-FileHash .\Installer_smdc.exe -Algorithm SHA256).Hash -eq (Get-Content .\Installer_smdc.exe.sha256).Split(' ')[0]
```

**Mac (Terminal)** et **Linux** (là `sha256sum` au lieu de `shasum -a 256`) :

```bash
shasum -a 256 -c Installer_smdc-macos.sha256
```

`True` ou `OK` = en ordre. `False` ou `FAILED` = ne **pas** exécuter le fichier, le télécharger à nouveau.

## Modifications

Ce qui a changé dans chaque version : [Configurateur](../Multiconfigurator/CHANGELOG.md) · [Contrôleur](../Controller/CHANGELOG.md) · [Shelly du tableau de bord](../zendash_watch_API_ZenSDK/CHANGELOG.md) · [Tableau de bord et proxy](../zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md).
