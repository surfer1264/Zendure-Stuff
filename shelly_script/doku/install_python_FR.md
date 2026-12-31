<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_python.md) · [:gb: English](install_python_EN.md) · :fr: **Français**

# Python (Windows, Linux, Mac, Raspberry Pi)

[← retour à l'installation](installation_FR.md) · [Téléchargements](downloads_FR.md)

L'assistant local et le proxy du tableau de bord en scripts Python. Pour les ordinateurs sur lesquels les programmes prêts à l'emploi ne tournent pas (Linux, Mac Intel, Raspberry Pi), et pour tous ceux qui veulent des mises à jour automatiques.

**Prérequis :** Python 3.8 ou plus récent ([python.org](https://www.python.org/downloads/)). Aucun autre paquet n'est nécessaire. Sous Windows, la commande s'appelle souvent `python` ou `py` au lieu de `python3`.

## Le plus simple : « Installer sur cet ordinateur »

Si l'assistant local tourne déjà (en EXE, programme Mac ou script Python comme ci-dessous), il récupère lui-même toutes les parties Python : boîte de dialogue de démarrage → **« Installer sur cet ordinateur »**, cocher les parties, choisir le dossier cible. Il crée des fichiers de démarrage (`start_configurator`, `start_dashboard`, `start_auto_update`) et met à jour plus tard avec [`auto_update.py --suite`](../Multiconfigurator/readme_FR.md#9-mise-à-jour-automatique-auto_updatepy). Détails : [Configurateur → Installer sur cet ordinateur](../Multiconfigurator/readme_FR.md#5-installer-sur-cet-ordinateur).

## Lancer l'assistant local à la main

Placer `zendure_local_helper.py` et `zendure-multi-configurator_multilang.html` ([Téléchargements → Version Python](downloads_FR.md#version-python)) dans un dossier et y ouvrir un terminal :

```bash
python3 zendure_local_helper.py
```

Garder la fenêtre ouverte, arrêter avec `Ctrl+C`. Sur un ordinateur avec écran, le navigateur s'ouvre automatiquement, continuer avec [Installer les scripts sur les Shelly](shellys_einrichten_FR.md).

**Sans écran** (Raspberry Pi, serveur) : l'assistant local n'accepte que les requêtes du même appareil. Se connecter depuis le PC par un tunnel SSH puis ouvrir `http://127.0.0.1:8787` dans le navigateur du PC :

```bash
ssh -L 8787:127.0.0.1:8787 utilisateur@<IP-de-l-appareil>
ZENDURE_HELPER_NO_BROWSER=1 python3 zendure_local_helper.py
```

## Lancer le proxy du tableau de bord à la main

Placer ces fichiers du [dossier sur GitHub](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/zendash_watch_API_ZenSDK) dans un dossier :

- `zendure_proxy.py` – proxy
- `zendure-dashboard-neu.html` – page du tableau de bord, dans le même dossier ou un niveau au-dessus
- en option `zeitplan.py` ([planning](../zendash_watch_API_ZenSDK/dashboard_zeitplan_FR.md)), `preise.py` ([prix de l'électricité](../zendash_watch_API_ZenSDK/dashboard_strompreis_FR.md)), `ts_bridge.py` (ThingSpeak/ThingsBoard), `statistik.py` ([statistiques du rapport](../zendash_watch_API_ZenSDK/dashboard_FR.md#statistiques-du-rapport), plus le dossier `stat/auswertung`), `konsole.py` ([console des batteries](../zendash_watch_API_ZenSDK/dashboard_FR.md#console-des-batteries), plus `zen_konsole/zen_konsole.py`)

C'est plus simple avec le paquet [zendure_suite.zip](downloads_FR.md#version-python) ou « Installer sur cet ordinateur », qui contiennent tout.

Ouvrir un terminal dans le dossier :

```bash
python3 zendure_proxy.py
```

La fenêtre reste ouverte, arrêter avec `Ctrl+C`. Le résumé de démarrage (en allemand) indique la page du tableau de bord trouvée, l'emplacement de la configuration et sous **Im Netz** l'adresse pour les autres appareils, p. ex. `http://<IP-du-proxy>:8000/`. Continuer avec [Configurer le tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md#configurer). Options comme `-q` (silencieux) : [Options de démarrage](../zendash_watch_API_ZenSDK/dashboard_FR.md#options-de-démarrage).

## Fonctionnement permanent et mises à jour

- Pour le planning, le prix de l'électricité et les statistiques, le proxy doit tourner 24 h/24, p. ex. sur un Raspberry Pi. Configure le démarrage au boot avec les outils de ton système (planificateur de tâches, cron `@reboot`, systemd).
- Mises à jour sans navigateur, p. ex. chaque semaine : [mise à jour automatique](../Multiconfigurator/readme_FR.md#9-mise-à-jour-automatique-auto_updatepy).
- Synology sans paquet (DSM 6) : [Synology → Sans paquet](install_synology_FR.md#sans-paquet-dsm-6).
