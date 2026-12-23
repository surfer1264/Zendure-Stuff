<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](shellys_einrichten.md) · [:gb: English](shellys_einrichten_EN.md) · :fr: **Français**

# Installer les scripts sur les Shelly

[← retour à la page d'accueil](../readme_FR.md) · [Prérequis et appareils compatibles](kompatible_geraete_FR.md) · [Téléchargements](downloads_FR.md)

Comment les deux scripts arrivent sur leurs Shelly : le [Controller](../Controller/readme_FR.md) sur le Shelly contrôleur, [l'API zenDash + watchdog](../zendash_watch_API_ZenSDK/readme_FR.md) sur le Shelly du tableau de bord. La marche à suivre est la même pour les deux.

| Shelly | Script | Fichier | Nom sur le Shelly |
| --- | --- | --- | --- |
| Shelly contrôleur | Controller | `zerooutput_multi_kvs_mini.js` | `ctrl` |
| Shelly du tableau de bord | API zenDash + watchdog | `zendash_watch_mini.js` | `zd` |

Chaque Shelly exécute **un seul script**. Arrêter et supprimer d'abord les autres scripts sur l'appareil.

## Avec le configurateur (recommandé)

1. **Récupérer et lancer l'assistant local** – le fichier pour ton ordinateur se trouve sous [Téléchargements](downloads_FR.md#programmes). Le configurateur s'ouvre dans le navigateur.
2. Choisir **« Nouvelle configuration ou mise à jour manuelle »** et répondre aux questions : batteries, source réseau, notifications, paramètres de régulation. Les étapes sont expliquées sous [Configurateur → Nouvelle configuration](../Multiconfigurator/readme_FR.md#3-nouvelle-configuration-première-configuration).
3. À l'étape Résultat, **« ⚡ Charger les deux »** (ou « ⚡ Charger directement » par script). L'assistant charge les scripts, les démarre et active le démarrage automatique.
4. **Vérifier** que tout fonctionne : [Controller → Démarrer & vérifier](../Controller/readme_FR.md#démarrer--vérifier) et [Shelly du tableau de bord → Après le démarrage](../zendash_watch_API_ZenSDK/readme_FR.md#après-le-démarrage).

Sans l'assistant, le [configurateur web](../Multiconfigurator/readme_FR.md#8-configurateur-web) crée les scripts prêts à l'emploi. Tu les charges alors à la main (section suivante).

## Charger à la main

1. **Récupérer le script :**
    - depuis le configurateur : à l'étape Résultat « 🔗 Enregistrer le script complet depuis GitHub » – le fichier contient déjà tes réglages, **ou**
    - la version minifiée (`…_mini.js`) depuis [Téléchargements → Scripts Shelly](downloads_FR.md#scripts-shelly), puis adapter toi-même le bloc `let CONFIG = { … };` en haut du script : [Controller](../Controller/readme_FR.md#adapter-le-bloc-config) · [Shelly du tableau de bord](../zendash_watch_API_ZenSDK/readme_FR.md#configuration).

    Seule la version minifiée tient dans le Shelly. La version source (`…_src.js`) sert à la lecture.

2. Ouvrir l'interface web du Shelly dans le navigateur (`http://<IP-du-Shelly>`) → **Scripts**.
3. Arrêter et supprimer l'ancien script et **tous les autres scripts**.
4. Créer un nouveau script (« Create script », sur un firmware plus ancien « Add script »), nom `ctrl` ou `zd`.
5. Ouvrir le fichier dans un éditeur de texte, copier tout le contenu dans l'éditeur de code, **Save**.
6. Activer **Start** et **« Run on startup »**.
7. Vérifier le journal et continuer comme sous **Vérifier** plus haut.

Avec images : [Install and Run Shelly Script](https://github.com/surfer1264/Zendure-Stuff/wiki/Install-and-Run-Shelly-Script) (wiki).

## Pour utilisateurs avancés : avec `deploy.cmd`

Chaque script a un dossier `Deploy` avec des outils pour Windows (Python 3 nécessaire) qui insèrent ta propre configuration, minifient le script et le chargent : [Controller/Deploy](../Controller/Deploy) · [zendash_watch_API_ZenSDK/Deploy](../zendash_watch_API_ZenSDK/Deploy).

1. Dans le dossier `Deploy` (à côté de `deploy.cmd`), **créer toi-même le fichier `myconfig.js`**. Il contient seulement ton bloc `let CONFIG = { ... };`. Le plus simple : « 💾 Enregistrer seulement le bloc CONFIG » dans le [configurateur](../Multiconfigurator/readme_FR.md#étape-résultat), sinon copier le bloc depuis le `…_src.js` et l'adapter. Des lignes de commentaire avant ou après ne gênent pas.
2. Dans `deploy.cmd`, renseigner `SHELLY_IP` et `SKRIPTNAME` (par défaut `ctrl` ou `zd`). `MEINE_CONFIG` pointe déjà sur `myconfig.js`.
3. Lancer `deploy.cmd`. Déroulement : insérer la CONFIG (`swap_config.py`) → minifier (`minify_keep_config.py`) → charger et démarrer (`upload_shelly.py`).

> **Important :** `deploy.cmd` prend toujours le bloc CONFIG de **ton** `myconfig.js`, les réglages dans le `…_src.js` sont écrasés. Le résultat avec ta configuration se trouve dans `Deploy\upload_mini.js`. `myconfig.js` et `upload_mini.js` sont dans le `.gitignore`, tes IP et accès ne finissent donc pas dans un commit. `minify.cmd` crée seulement la version minifiée sans ta propre configuration.

## Ensuite

- Mise à jour vers une nouvelle version : [Configurateur → Mise à jour](../Multiconfigurator/readme_FR.md#4-mise-à-jour)
- Déplacer un script sur un autre Shelly ou remplacer une batterie : [Configurateur → Remplacement](../Multiconfigurator/readme_FR.md#11-remplacer-un-shelly-ou-une-batterie)
- Tableau de bord dans le navigateur : [Tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md)
