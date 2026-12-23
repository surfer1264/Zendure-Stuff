<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_ha.md) · [:gb: English](install_ha_EN.md) · :fr: **Français**

# Home Assistant

[← retour à l'installation](installation_FR.md)

Sous Home Assistant OS, l'assistant local et le proxy du tableau de bord existent en apps. Les deux viennent du même dépôt, aucun téléchargement nécessaire.

[![Ajouter le dépôt à Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Ou à la main : Paramètres → Applications → Boutique d'applications → trois points → **Dépôts** → `https://github.com/surfer1264/ha-zendure-apps`.

| App | Pour | fonctionne | Guide (allemand) |
| --- | --- | --- | --- |
| **Zendure Dashboard Proxy** | tableau de bord, planning, prix de l'électricité, statistiques | en permanence, démarre avec Home Assistant et redémarre après un plantage | [Guide](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md) |
| **Zendure Multi-Configurator** | installer et mettre à jour les Shelly | seulement si besoin, l'arrêter ensuite | [Guide](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md) |

Tu ouvres les deux via **« Ouvrir l'interface web »** dans Home Assistant. Après le premier lancement du proxy : [Configurer le tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md#configurer).

> **Attention :** toujours installer les mises à jour via **Mettre à jour**, **ne pas** désinstaller. Désinstaller supprime la configuration avec les accès.

Indépendamment des apps, Home Assistant peut aussi lire et écrire lui-même les réglages du Controller via REST, p. ex. dans tes automatisations : [Architecture → Home Assistant](architektur_FR.md#home-assistant).
