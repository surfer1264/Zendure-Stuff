<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](update.md) · [:gb: English](update_EN.md) · :fr: **Français**

# Mise à jour

[← retour à la page d'accueil](../readme_FR.md) · [Téléchargements](downloads_FR.md) · [Installer les scripts sur les Shelly](shellys_einrichten_FR.md)

Quoi mettre à jour et comment. Tes réglages sont conservés partout.

## Scripts Shelly

1. Lancer l'assistant local (EXE, configurateur installé, app Home Assistant ou paquet Synology).
2. Choisir **« Mettre à jour »** dans la boîte de dialogue de démarrage. Le configurateur compare les versions sur les Shelly avec GitHub et affiche les modifications.
3. Cocher les scripts → **« Mettre à jour »** → **« ⚡ Charger directement »**.

Détails, reprise des réglages et mise à jour sans l'assistant : [Configurateur → Mise à jour](../Multiconfigurator/readme_FR.md#4-mise-à-jour). Planifiée sans navigateur : [mise à jour automatique](../Multiconfigurator/readme_FR.md#9-mise-à-jour-automatique-auto_updatepy). Passage des anciens scripts séparés : [Shelly du tableau de bord → passage](../zendash_watch_API_ZenSDK/readme_FR.md#passer-des-anciens-scripts).

## Programmes sur ton ordinateur

| Quoi | Comment mettre à jour |
| --- | --- |
| Assistant local ou proxy du tableau de bord comme programme (Windows, Mac) | récupérer le nouveau fichier sous [Téléchargements](downloads_FR.md#programmes) et remplacer l'ancien |
| Version Python | dans l'assistant local, relancer **« Installer sur cet ordinateur »** dans le même dossier, ou [`auto_update.py --suite`](../Multiconfigurator/readme_FR.md#9-mise-à-jour-automatique-auto_updatepy) |
| Apps Home Assistant | **Mettre à jour** dans Home Assistant, **ne pas** désinstaller : [app configurateur](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md#updates) · [app tableau de bord](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md#updates) (allemand) |
| Paquets Synology | nouveau `.spk` via **Installation manuelle** : [proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_FR.md#mettre-à-jour) · [configurateur](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_FR.md#mettre-à-jour) |
| Proxy sur un téléphone Android | [script de mise à jour](../zendash_watch_API_ZenSDK/termux_FR.md#5-script-de-mise-à-jour) |

Un proxy du tableau de bord en cours d'exécution n'utilise les nouveaux fichiers qu'après un redémarrage.

## Les versions vont-elles ensemble ?

Le proxy du tableau de bord et les scripts Shelly ont **leurs propres numéros de version**. Un nouveau script peut nécessiter un proxy plus récent. Après une mise à jour du script, vérifie donc aussi le proxy :

- Le pied de page du tableau de bord affiche les deux versions. **Jaune** signifie : le script et le proxy ne vont pas ensemble.
- S'il existe une version plus récente, le tableau de bord affiche en bas **« ⬆ mise à jour … disponible »**, le configurateur une notice en haut.
