<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="img/kofi2.png" /></a>

[:de: Deutsch](readme.md) · [:gb: English](readme_EN.md) · :fr: **Français**

# Piloter les batteries Zendure en local – avec deux Shelly

Vos batteries Zendure (appareils compatibles zenSDK à partir du SolarFlow 800) sont pilotées sans cloud : un Shelly maintient votre consommation réseau à zéro, un second fournit les données pour un tableau de bord et vous alerte en cas de problème. Ce que la suite sait faire en détail : **[Ce que fait la suite](doku/szscs_FR.md)**.

## 👉 Commencer ici

1. **Télécharger l'assistant** – un **seul** fichier, adapté à ton ordinateur – et le lancer :
    - [Windows (64 bits)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows.exe) – `zendure_local_helper-windows.exe`, convient à presque tous les PC Windows
    - [Windows (32 bits)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-windows-x86.exe) – `zendure_local_helper-windows-x86.exe`, uniquement pour les anciens Windows 32 bits
    - [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_local_helper-macos) – `zendure_local_helper-macos`, uniquement les Mac avec Apple Silicon (M1 ou plus récent) ; pour le lancer, voir le [guide macOS](Multiconfigurator/local_helper/mcos_helper.md) (allemand)

    Si Windows affiche « Windows a protégé votre ordinateur » : **« Informations complémentaires » → « Exécuter quand même »**. Les autres fichiers de la [page des versions](https://github.com/surfer1264/Zendure-Stuff/releases/latest) ne sont pas nécessaires ici : `zendure_proxy-…` est le proxy du [tableau de bord](zendash_watch_API_ZenSDK/dashboard_FR.md) (plus tard, facultatif), les fichiers `.sha256` servent à [vérifier le téléchargement](Multiconfigurator/readme_FR.md#vérifier-lintégrité-du-téléchargement).

2. Le Configurator s'ouvre dans votre navigateur. Choisissez **« Nouvelle configuration ou mise à jour manuelle »** et répondez aux questions.
3. Pour finir, cliquez sur **« ⚡ Charger directement »** – c'est terminé.

Les instructions détaillées (y compris mise à jour, remplacement d'un Shelly et messages d'erreur) se trouvent avec le **[Configurator](Multiconfigurator/readme_FR.md)** · [Deutsch](Multiconfigurator/readme.md) · [English](Multiconfigurator/readme_EN.md)

## Ce qu'il vous faut

Deux Shelly, un compteur intelligent et des batteries compatibles zenSDK – les appareils qui conviennent sont listés sous **[Appareils compatibles](doku/kompatible_geraete_FR.md)**. Le nombre de batteries que le script du tableau de bord peut gérer est indiqué dans [l’analyse des besoins en mémoire](doku/zendash_speichermodell.md) (en allemand).

## Structure du système

![Architecture de la Shelly Suite](img/architektur_FR.svg)

Expliqué en détail – domaine par domaine et ce qui se passe en cas de panne : **[Comment les éléments fonctionnent ensemble](doku/architektur_FR.md)**.

| Shelly | Script | Rôle |
|---|---|---|
| **Shelly contrôleur** | [Controller](Controller/readme_FR.md) | pilote la charge et la décharge de vos batteries |
| **Shelly tableau de bord** | [zenDash API + Watchdog](zendash_watch_API_ZenSDK/readme_FR.md) | fournit les données du tableau de bord et signale batterie pleine, surchauffe, sous-tension ou pannes |

S'y ajoute le **[Configurator](Multiconfigurator/readme_FR.md)** avec l'assistant local sur votre ordinateur : il gère la configuration initiale, les mises à jour et l'enregistrement des journaux pour les deux Shelly.

**Un seul script** tourne sur chaque Shelly. Les Shelly disposent de peu de mémoire pour les scripts – deux scripts sur un même appareil peuvent se faire planter mutuellement.

Le **[tableau de bord](zendash_watch_API_ZenSDK/dashboard_FR.md)** est lui-même une page web que vous ouvrez via un petit proxy sur un PC, un NAS ou Home Assistant. Il permet aussi de définir un [planning](zendash_watch_API_ZenSDK/dashboard_FR.md#planning) de décharge.

## Autres outils

| Dossier | Utilité |
|---|---|
| [Script_poller](Script_poller/readme.md) (allemand) | mesure à long terme de la mémoire et du CPU d'un script Shelly, enregistrement des logs sur plusieurs heures (pour le dépannage et le développement) |
| [testController](testController/README.md) (allemand) | environnement de test pour le Controller (pour les développeurs) |
| [thingsboard](thingsboard) | tableaux de bord et chaînes de règles prêts à importer dans ThingsBoard, pour l'[envoi vers ThingsBoard](zendash_watch_API_ZenSDK/thingsboard.md) (allemand) |
| [Einordnung](doku/Einordnung.md) (allemand) | comparaison avec d'autres solutions multi-appareils (ioBroker, Z-HA, EMS SolarFlow …) |

## Termes

| Terme | Signification |
|---|---|
| **Batterie** | votre appareil Zendure (SolarFlow 800, SolarFlow 2400 Pro …) |
| **Controller** | le script de régulation `zerooutput_multi_kvs` |
| **Assistant** | petit programme pour votre ordinateur qui lance le Configurator et téléverse les scripts sur les Shelly |
| **KVS** | stockage clé-valeur dans le Shelly pour les réglages modifiables en cours de fonctionnement (p. ex. depuis le tableau de bord) |

Plus d'informations dans la [vue d'ensemble du système (S-Z-S-C-S)](doku/szscs_FR.md).

## Remarques sur l'utilisation

- La suite est un projet communautaire privé, pas un produit de Zendure ou de Shelly. Elle est fournie gratuitement et sans garantie ([licence MIT](https://github.com/surfer1264/Zendure-Stuff/blob/main/LICENSE)).
- Elle pilote de vraies puissances de charge et de décharge. Vous l'utilisez sous votre propre responsabilité et vérifiez après la mise en place que votre installation se comporte comme prévu.
- Les règles de raccordement au réseau et d'injection (par ex. déclaration, limites d'injection) restent applicables. La suite ne vous en dispense pas.
- En cas de doute, voyez avec le fabricant si l'utilisation d'un logiciel tiers affecte sa garantie.
- La responsabilité des auteurs n'est engagée que dans la mesure où la loi ne permet pas de l'exclure (par ex. faute intentionnelle ou négligence grave).
