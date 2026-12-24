<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](installation.md) · [:gb: English](installation_EN.md) · :fr: **Français**

# Installation

[← retour à la page d'accueil](../readme_FR.md) · [Prérequis et appareils compatibles](kompatible_geraete_FR.md) · [Téléchargements](downloads_FR.md)

Deux programmes tournent sur un appareil de ton réseau local : l'**assistant local avec configurateur** pour installer et mettre à jour les Shelly, et le **proxy du tableau de bord** pour le tableau de bord. Choisis la ligne qui correspond à ton appareil.

<img width="320" alt="Shelly Suite : les quatre voies d'installation au milieu" src="../img/shelly-suite_FR.svg" />

## Quelle voie choisir ?

| Ton appareil | Assistant local avec configurateur | Proxy du tableau de bord | Guide |
| --- | --- | --- | --- |
| PC Windows | programme (EXE) | programme (EXE) | [Windows](install_windows_FR.md) |
| Mac avec Apple Silicon (M1 ou plus récent) | programme | programme | [Mac](../Multiconfigurator/local_helper/mcos_helper.md) (allemand) |
| Mac Intel, Linux, Raspberry Pi | Python | Python | [Python](install_python_FR.md) |
| Synology avec DSM 7 | paquet, seulement si besoin | paquet, permanent | [Synology](install_synology_FR.md) |
| Home Assistant OS | app | app, permanente | [Home Assistant](install_ha_FR.md) |
| vieux téléphone Android | – | Termux, permanent | [Android](../zendash_watch_API_ZenSDK/termux_FR.md) |

Tu peux combiner les voies, p. ex. l'assistant local en EXE sur le PC et le proxy en app dans Home Assistant. Sans l'assistant local, le [configurateur web](../Multiconfigurator/readme_FR.md#8-configurateur-web) fonctionne dans le navigateur ; tu charges alors les scripts à la main.

## Ce qui doit tourner et quand

- **Assistant local :** seulement pendant l'installation et les mises à jour. Ensuite tu peux le fermer, les scripts continuent de tourner sur les Shelly.
- **Proxy du tableau de bord :** tant que tu veux utiliser le tableau de bord. Pour le **planning, le prix de l'électricité et les statistiques**, il doit tourner **24 h/24** – un PC qui dort la nuit ne suffit pas ([pourquoi](architektur_FR.md#ce-qui-doit-tourner-24-h24)).

## Ensuite

1. [Installer les scripts sur les Shelly](shellys_einrichten_FR.md) – mettre les scripts sur les Shelly avec le configurateur.
2. [Configurer le tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md#configurer) – ouvrir le proxy, saisir l'IP et le numéro de script du Shelly du tableau de bord.
