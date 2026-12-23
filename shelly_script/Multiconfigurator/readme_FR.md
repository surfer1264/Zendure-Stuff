<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](readme.md) · [:gb: English](readme_EN.md) · :fr: **Français**

# Le configurateur

Configuration, mise à jour et chargement des scripts pour le pilotage local de tes batteries Zendure.

> 🤖 Cette version française a été traduite de l'[original allemand](readme.md) par Claude (l'IA d'Anthropic). En cas de doute ou de contradiction, la version allemande fait foi. Les captures d'écran montrent l'interface en allemand.

Modifications par version : [Changelog](CHANGELOG.md) (en allemand).

**Comment procéder :**

| Étape | Quoi | Chapitre |
| --- | --- | --- |
| 1 | Télécharger l'assistant local (Windows, Mac) | [2](#2-télécharger-lassistant-local-exe) |
| 2 | Configurer les Shelly | [3](#3-nouvelle-configuration-première-configuration) |
| ensuite | Mises à jour avec l'EXE, installer le configurateur sur ton ordinateur ou l'app Home Assistant | [4](#4-mise-à-jour), [5](#5-installer-sur-cet-ordinateur), [6](#6-app-home-assistant) |
| ensuite | mises à jour automatiques sans navigateur (nécessite l'installation du point 5) | [9](#9-mise-à-jour-automatique-auto_updatepy) |
| au lieu de 1 | sans l'EXE, directement avec Python, p. ex. sur Raspberry Pi ou Synology | [7](#7-python-sans-lexe) |
| sans confort | configurateur web : produit seulement la configuration, chargement manuel | [8](#8-configurateur-web) |

Le chargement direct, la mise à jour, la vérification de la mémoire, l'interrupteur marche/arrêt et l'enregistrement du journal ne sont disponibles qu'avec l'**assistant local** (`zendure_local_helper.py`). Il fait partie de l'EXE, de l'installation, de l'app Home Assistant et du script Python, et fonctionne partout de la même façon.

## 1. Fonctionnalités

Le configurateur est un assistant : il demande tes appareils, génère les scripts configurés et les charge sur les Shelly.

| Shelly | Script | Rôle |
| --- | --- | --- |
| **Shelly Controller** | Controller (`zerooutput_multi_kvs`) | pilote la charge et la décharge des batteries, conserve les réglages modifiables en direct (KVS) |
| **Shelly Dashboard** | zenDash-API + Watchdog (`zendash_watch`) | un script, les deux fonctions désactivables séparément |

- **Controller** – régule l'import/export réseau via les batteries
- **zenDash-API** – fournit les données du tableau de bord ; permet de modifier les réglages du Controller
- **Watchdog** – signale batterie pleine, température, tension des cellules et panne d'appareil ; récapitulatif matin et soir

Les fonctions se combinent librement et peuvent être ajoutées plus tard. Les informations communes (liste des appareils, source réseau, notifications) sont demandées une seule fois et reportées dans les deux scripts.

<img width="800" alt="Page d’accueil du configurateur" src="../img/start_fr.png" />

Langues : allemand, anglais, français.

## 2. Télécharger l'assistant local (EXE)

Programme sans installation et sans Python. Ouvre le configurateur dans le navigateur et le relie aux Shelly.

👉 **[Version actuelle (latest release)](https://github.com/surfer1264/Zendure-Stuff/releases/latest)**

- [Windows (64 bits)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe)
- [Windows (32 bits)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe)
- [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) – uniquement Apple Silicon (M1 ou plus récent)

Le fichier n'est pas signé ; le système d'exploitation avertit au premier lancement :

- **Windows :** SmartScreen « Windows a protégé votre ordinateur » → « Informations complémentaires » → « Exécuter quand même ».
- **macOS :** clic droit → « Ouvrir » → à nouveau « Ouvrir ». En cas d'échec (fréquent à partir de macOS Sequoia) : [guide macOS](local_helper/mcos_helper.md) (allemand).

[Vérifier](#vérifier-lintégrité-du-téléchargement) le téléchargement (facultatif).

- La fenêtre de l'assistant local doit rester ouverte pendant la configuration ou la mise à jour. Quitter : fermer la fenêtre ou `Ctrl+C`.
- L'assistant local écoute uniquement sur `http://127.0.0.1:8787` et n'est pas accessible depuis le réseau.
- Après un chargement, il mémorise seulement les **adresses IP** des deux Shelly. Les mots de passe des Shelly restent uniquement en mémoire jusqu'à sa fermeture.

La boîte de dialogue de démarrage contient les entrées de menu de cette page : « Nouvelle configuration ou mise à jour manuelle » ([3](#3-nouvelle-configuration-première-configuration)), « Mettre à jour » ([4](#4-mise-à-jour)), « Installer sur cet ordinateur » ([5](#5-installer-sur-cet-ordinateur)), « Enregistrer le journal » ([10](#10-enregistrer-le-journal)) et « Téléchargements » ([14](#14-téléchargement)).

## 3. Nouvelle configuration (première configuration)

Lancer l'assistant local, choisir **« Nouvelle configuration ou mise à jour manuelle »** dans la boîte de dialogue de démarrage. Les étapes inutiles sont sautées.

| Étape | Contenu |
| --- | --- |
| **Fonctions** | choisir Controller, zenDash-API et/ou Watchdog, saisir les **adresses IP des deux Shelly**. [Importer](#importer-une-configuration) ici une configuration existante. |
| **Appareils** | batteries avec IP, puissance maximale, réserve (`minSoc`), limite de charge (`maxSoc`) et surveillance par le Watchdog. « Tester » ouvre le rapport de la batterie. Pour un pont d’un autre fournisseur aussi avec port et nom, p. ex. `192.168.178.20:8090/hyper` (à partir de 3.4.7, qualité de régulation non garantie). **« Chercher les batteries et lire les valeurs »** (à partir de 3.5.0, seulement avec l’assistant) trouve les batteries du réseau domestique et lit la limite d’injection, la puissance de charge maximale, la réserve (`minSoc`) et la limite de charge (`maxSoc`) de l’appareil. Les valeurs ne sont reprises qu’au clic. |
| **Source réseau** | Controller sur un Shelly Pro 3EM, un autre Pro 3EM du réseau ou un compteur avec interface JSON (modèles : Zendure Smart Meter 3CT, Zendure D0, everHome EcoTracker, Shelly 3EM sans Pro, Shelly Pro 3EM monophasé, Tasmota). « Tester » ouvre l'URL, « Comment trouver le nom du champ » aide à trouver le champ. |
| **Charge depuis le réseau** | appareils qui absorbent le surplus d'autres installations. |
| **Notifications** | webhook, Signal ou WhatsApp, communes au Controller et au Watchdog. |
| **Seuils du Watchdog** | valeurs d'alerte et de réarmement pour batterie pleine, tension des cellules, température. Par défaut 99/90 %, 2,9/3,1 V, 45/30 °C. |
| **Batterie pleine / KVS** | gestion de l'export réseau avec batteries pleines ; réglages en direct (KVS) oui/non. Sans KVS, le tableau de bord ne fait qu'afficher. |
| **Paramètres de régulation** | consigne, hystérésis, seuils de répartition de la puissance, préremplis à partir de la liste des appareils ou de la configuration importée. Ils ne sont **pas** ajustés si les appareils changent plus tard, voir la [documentation du Controller](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/readme_FR.md). |
| **Résultat** | scripts terminés, chargement, voir ci-dessous. |

Remarques sur la source réseau : activer une fois Zendure D0 via HEMS dans l'app Zendure (concerne uniquement le compteur ; les batteries restent retirées du HEMS). EcoTracker : activer « Serveur HTTP local » dans l'app everHome. **Shelly Pro 3EM monophasé (profil `monophase`) : fonctionne uniquement via `http_json`,** pas via `local` ni `remote`, même si le Controller tourne directement dessus. Sélectionner le modèle, choisir à la fin de l'URL la pince du raccordement au réseau (`id=0`, `1` ou `2`) et saisir la vraie IP, pas `127.0.0.1`. Tasmota : remplacer `<Gerät>` dans le nom du champ. Champs imbriqués avec des points, par ex. `StatusSNS.DVS7420.power`.

### Étape Résultat

1. **Vue d'ensemble** – script par Shelly avec version (pour une mise à jour « installée → nouvelle »), « Tes choix » dépliables.
2. **Avant le chargement** – intervalle de régulation, **🐞 sorties de débogage** par script (uniquement pour le diagnostic, à désactiver ensuite), pour une mise à jour « Sauvegarder la version actuelle ».
3. **⚡ Charger directement** *(uniquement avec l'assistant local)* – charge le script sur le Shelly, le démarre et active le démarrage automatique. S'il y a d'autres scripts sur le Shelly, une confirmation suit ([Plusieurs scripts](#plusieurs-scripts-sur-un-shelly)). **« ⚡ Charger les deux »** charge d'abord le Controller, puis zenDash-API + Watchdog. Ensuite, l'assistant local mémorise les IP.
4. **Proxy du tableau de bord** – liens vers le proxy adapté (uniquement avec tableau de bord).
5. **Enregistrer le script ou la configuration** – **🔗 Enregistrer le script complet depuis GitHub** (fichier p. ex. `zerooutput_multi_kvs_mini_v5.4.0.js`, pour le [chargement manuel](#charger-un-script-manuellement)) ou **📋 Copier / 💾 Enregistrer seulement le bloc CONFIG** (bloc `let CONFIG = { ... };` comme sauvegarde). Les deux peuvent être [réimportés](#importer-une-configuration).
6. **Comment charger le script sur ton Shelly** – instructions pour le chargement manuel, dépliées sans assistant local.

## 4. Mise à jour

Met les scripts à la dernière version ; les réglages sont conservés. Prérequis : les Shelly ont été [configurés](#3-nouvelle-configuration-première-configuration) une fois.

L'entrée **« Mettre à jour »** est la même partout ; tu peux l'utiliser avec :

- l'**EXE** ([2](#2-télécharger-lassistant-local-exe)),
- le **configurateur installé** sur ton ordinateur (`start_configurator`, [5](#5-installer-sur-cet-ordinateur)),
- l'**app Home Assistant** ([6](#6-app-home-assistant)).

Sans navigateur et de façon planifiée : [`auto_update.py`](#9-mise-à-jour-automatique-auto_updatepy).

### Déroulement de la mise à jour

1. Lancer l'assistant local, choisir **« Mettre à jour »** dans la boîte de dialogue de démarrage.
2. Vérifier les IP des Shelly (mémorisées lors du dernier chargement), au moins une.
3. Le configurateur compare les versions installées avec GitHub :

    | Statut | Signification |
    | --- | --- |
    | **Mise à jour disponible** | version plus récente, modifications listées en dessous, cochée automatiquement |
    | **à jour** | rien à faire |
    | **plus récent que GitHub** | version de test ou préliminaire, rien à faire |
    | **non installé** / **pas de script unique** | mise à jour impossible, [« Nouvelle configuration ou mise à jour manuelle »](#3-nouvelle-configuration-première-configuration) |
    | **Shelly injoignable** | voir [Messages d'erreur](#12-messages-derreur) |

    En dessous figure l'existence d'un nouveau configurateur/assistant local (lien de téléchargement, ou dans l'app Home Assistant le chemin de mise à jour). Cette remarque apparaît aussi en haut à l'ouverture de la page (Internet nécessaire).

4. Cocher les scripts → **« Mettre à jour »**. La configuration est lue sur le Shelly, le configurateur passe au résultat.
5. **« ⚡ Charger directement »**. Le nouveau script remplace l'ancien sous le même numéro de script et est démarré.
6. Pour « zenDash-API + Watchdog » : vérifier le **proxy du tableau de bord**. Proxy et script ont des numéros de version distincts ; un nouveau script peut exiger un proxy plus récent. Le tableau de mise à jour et la remarque après le chargement donnent les liens de téléchargement ou le chemin dans Home Assistant.

### Reprise des réglages

- Toutes les valeurs sont reprises, y compris celles que le configurateur ne demande pas (par ex. `dampingFactor`, `interval`, seuils du Watchdog). Les nouveaux réglages reçoivent leur valeur par défaut.
- **Sauvegarder la version actuelle :** case « Sauvegarder la version actuelle avant le chargement » (cochée par défaut, uniquement avec l'assistant local). Enregistre le script précédent dans un fichier, par ex. `zerooutput_multi_kvs_v5.3.12_backup_261113-0915.js`. Le fichier contient des identifiants (jetons, mots de passe, numéros de téléphone) – ne pas le partager. Retour à l'ancienne version : [charger le fichier manuellement](#charger-un-script-manuellement).
- **Intervalle de régulation (`interval`) :** recommandé 3000 ms + 500 ms par appareil (1 appareil 3500 ms, 2 appareils 4000 ms, 3 appareils 4500 ms), appliqué lors d'une nouvelle configuration. La page Résultat affiche la valeur et la recommandation ; modifiable vers la recommandation ou une valeur propre d'au moins 3000 ms. Si une valeur reprise diffère, « Conserver » est aussi proposé ; sans choix, l'ancienne valeur reste.
- **Activer/désactiver les sorties de débogage :** choisir « Mettre à jour », cocher ou décocher la case, charger.

### Mise à jour sans assistant local

**« Nouvelle configuration ou mise à jour manuelle »** → [importer](#importer-une-configuration) la configuration → parcourir les étapes → enregistrer le script → [le charger manuellement](#charger-un-script-manuellement).

## 5. Installer sur cet ordinateur

Récupère le configurateur, le proxy du tableau de bord, Script Poller et l’analyse statistique en version Python depuis la dernière version, dans un dossier, avec des fichiers de démarrage pour Windows, Mac et Linux. Ensuite, l'EXE n'est plus nécessaire. Uniquement avec l'assistant local sur cet ordinateur, en [EXE](#2-télécharger-lassistant-local-exe) ou en [script Python](#7-python-sans-lexe) ; pas dans le configurateur web ni dans l'application Home Assistant. Les parties installées ont besoin de Python, même si l'assistant tourne en EXE – c'est p. ex. le moyen de passer de l'EXE à Script Poller.

1. Dialogue de démarrage → **« Installer sur cet ordinateur »**.
2. Python est vérifié (3.7 ou plus récent). S'il manque, le configurateur affiche un lien vers python.org ; l'installation fonctionne quand même, le démarrage nécessite Python.
3. Cocher les parties : **Configurateur avec assistant local**, **Proxy du tableau de bord**, **Script Poller**, **Analyse statistique**.
4. Saisir le dossier cible. Suggestion : le dossier de la dernière installation (à partir de 3.4.4, l'assistant local le retient dans le dossier utilisateur) ; si l'assistant tourne lui-même depuis une installation, ce dossier ; sinon `Zendure` dans le dossier utilisateur. Les lecteurs, dossiers système et dossiers étrangers non vides sont refusés.
5. **« Installer »**.

Ensuite, le configurateur affiche les fichiers de démarrage `start_configurator`, `start_dashboard` et (à partir de 3.4.3, avec le configurateur) `start_auto_update` (Windows `.cmd`, Mac `.command`, Linux `.sh`) avec un bouton de copie. `start_auto_update` lance [`auto_update.py --suite`](#9-mise-à-jour-automatique-auto_updatepy) ; d'autres options sont ajoutées à la suite. `start_configurator` lance l'assistant local de l'installation, pour les mises à jour comme au point [4](#4-mise-à-jour). Le proxy du tableau de bord démarre en mode discret (`-q`) : message de démarrage oui, aucune ligne par accès. Totalement silencieux, erreurs seulement : `start_dashboard -s`.

- **Ajouter des parties et mettre à jour :** réinstaller simplement dans le même dossier. Les parties déjà installées sont présélectionnées. Automatiquement : [`auto_update.py --suite`](#9-mise-à-jour-automatique-auto_updatepy).
- **Vos réglages restent :** les fichiers `.json` existants (configuration de l'assistant, du proxy et du poller) ne sont pas écrasés.
- **Scripts Shelly :** chaque installation inclut `Controller/zerooutput_multi_kvs_mini.js` et `zendash_watch_API_ZenSDK/zendash_watch_mini.js`, sans sélection. Ce sont des modèles sans vos propres réglages : pour les adapter à la main, remplir le bloc CONFIG, puis [charger manuellement](#charger-un-script-manuellement). Le configurateur crée et téléverse des scripts entièrement configurés.
- **Analyse statistique :** nécessite seulement Python 3.8 ou plus récent, aucun autre paquet. Si le Python trouvé est plus ancien, le configurateur l’indique à côté de la ligne Python. Placer les journaux dans le dossier `stat`, puis lancer `stat\auswertung\analyse.cmd`. Détails dans le [guide de l’analyse](../stat/auswertung/readme.md) (en allemand).
- **Vérification :** le paquet `zendure_suite.zip` et chaque fichier qu'il contient sont vérifiés par SHA-256. Aucun fichier `.md`.
- Si un assistant tourne déjà sur le port 8787, celui nouvellement installé ne démarre pas. Quitter l'ancien d'abord.

## 6. App Home Assistant

Configurateur et assistant local en tant qu'app sous Home Assistant OS, utilisable aussi depuis une tablette ou un téléphone. Toutes les fonctions de l'assistant local, y compris la première configuration – l'EXE n'est pas nécessaire. Non disponibles : « Installer sur cet ordinateur » et `auto_update.py`.

[![Ajouter le dépôt à Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

Ajouter le dépôt `https://github.com/surfer1264/ha-zendure-apps` dans la boutique d'apps, installer l'app « Zendure Multi-Configurator », la démarrer, « Ouvrir l'interface web ».

👉 **[Guide de l'app Home Assistant](HA_zendure_installer/INSTALLATION.md)** (allemand)

## 7. Python sans l'EXE

Pour les ordinateurs où l'EXE ne tourne pas ou qui sont allumés en permanence : Linux, Mac Intel, Raspberry Pi, Synology avec Python 3. L'assistant local est le même programme que dans l'EXE, simplement en script Python.

**Synology avec DSM 7 :** le paquet pour le Centre de paquets est plus simple, sans terminal et sans tunnel SSH. 👉 **[Guide du paquet Synology](Synology_zendure_configurator/INSTALLATION_FR.md)**

Placer les fichiers de [14. Téléchargement](#14-téléchargement) dans un dossier et y ouvrir un terminal :

```bash
python3 zendure_local_helper.py
```

Sous Windows, éventuellement `python` ou `py`. Laisser la fenêtre ouverte, quitter avec `Ctrl+C`. Sur un ordinateur avec écran, le navigateur s'ouvre automatiquement.

**Sans écran** (Raspberry Pi, Synology) : l'assistant local n'accepte que les requêtes du même appareil. Se connecter depuis le PC par un tunnel SSH, puis ouvrir `http://127.0.0.1:8787` dans le navigateur du PC :

```bash
ssh -L 8787:127.0.0.1:8787 utilisateur@<IP-de-l-appareil>
ZENDURE_HELPER_NO_BROWSER=1 python3 zendure_local_helper.py
```

Une fois l'assistant lancé, [Installer sur cet ordinateur](#5-installer-sur-cet-ordinateur) récupère les autres parties Python avec leurs fichiers de démarrage. Sur un appareil allumé en permanence, le proxy du tableau de bord et la [mise à jour automatique](#9-mise-à-jour-automatique-auto_updatepy) via cron sont tout indiqués.

## 8. Configurateur web

👉 [Ouvrir le configurateur web](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html)

Sans téléchargement ni assistant local, mais aussi sans confort : il produit seulement la configuration ou le script terminé. Le chargement se fait [manuellement](#charger-un-script-manuellement) ; mise à jour, vérification de la mémoire, interrupteur marche/arrêt et enregistrement du journal ne sont pas disponibles. Si l'assistant local tourne en arrière-plan, le configurateur web active ses fonctions.

## 9. Mise à jour automatique (`auto_update.py`)

Met à jour les scripts sur les Shelly sans navigateur, p. ex. chaque semaine via le Planificateur de tâches ou cron. Fait la même chose que « Mettre à jour » dans le configurateur.

**Prérequis :**

1. **Première configuration** ([3](#3-nouvelle-configuration-première-configuration)) : `auto_update.py` ne fait que mettre à jour, la première configuration avec le bloc CONFIG se fait dans le configurateur.
2. **Installation sur cet ordinateur** ([5](#5-installer-sur-cet-ordinateur)) avec la partie configurateur : `auto_update.py` s'y trouve dans `Multiconfigurator/local_helper/` à côté de l'assistant.
3. Python 3.7 ou plus récent et internet (sans internet, seulement `--lokal`).
4. Mot de passe du Shelly, s'il est défini : variable d'environnement `ZENDURE_SHELLY_PASSWORD`, sinon il est demandé dans le terminal.

Fonctionnement :

- **Assistant :** s'il n'y en a pas en cours, il lance `zendure_local_helper.py` depuis le même dossier sans navigateur et l'arrête ensuite. Un assistant déjà lancé (y compris l'EXE) est utilisé tel quel.
- **Nouveau script :** comme dans le configurateur, depuis le manifeste des versions sur GitHub, somme de contrôle vérifiée. Sans internet, avec `--lokal` : les scripts mini de l'installation.
- **Réglages :** le bloc CONFIG est lu sur le Shelly et repris tel quel. Les nouveaux réglages d'une nouvelle version prennent leur valeur par défaut ; tu peux les voir et les modifier dans le configurateur.
- **Sauvegarde :** l'ancien code est d'abord enregistré dans le dossier `sicherung` à côté du script (contient des identifiants, ne pas partager).
- **Contrôle :** ensuite, le script doit tourner et indiquer la nouvelle version.
- **Mettre aussi à jour l'installation (`--suite`) :** avant, les fichiers Python et HTML de l'installation sont aussi mis à jour, comme avec « Installer sur cet ordinateur » : la version installée (`install.json`) est comparée à la dernière version publiée et les mêmes parties sont réinstallées si besoin. Tes fichiers `.json` sont conservés. Un assistant lancé par le script est redémarré ensuite, pour que les Shelly soient déjà mis à jour avec le nouvel assistant. Un proxy du tableau de bord en cours d'exécution n'utilise les nouveaux fichiers qu'après son redémarrage.

```text
python3 auto_update.py                    les deux Shelly, IP du dernier envoi
python3 auto_update.py --pruefen          afficher seulement, rien envoyer
python3 auto_update.py --nur ctrl --ctrl 192.168.1.50
python3 auto_update.py --suite           d'abord l'installation, puis les deux Shelly
python3 auto_update.py --nur suite       seulement l'installation
python3 auto_update.py --nur suite --ziel ~/Zendure   installation dans un autre dossier
```

Sous Windows, `py -3` au lieu de `python3`. Les messages sont en allemand.

### Options

| Option | Valeurs | Par défaut | Effet |
| --- | --- | --- | --- |
| `--ctrl` | IP | IP mémorisée | Shelly du contrôleur |
| `--zdw` | IP | IP mémorisée | Shelly avec API zenDash + watchdog |
| `--nur` | `ctrl`, `zdw`, `suite` | les deux Shelly | seulement ce script ou seulement l'installation |
| `--suite` | – | non | mettre d'abord à jour l'installation sur cet ordinateur |
| `--ziel` | dossier | installation qui contient le script, sinon celle retenue par l'assistant local (à partir de 1.2.0) | dossier d'installation pour `--suite` |
| `--lokal` | – | non | scripts mini de l'installation au lieu du manifeste |
| `--pruefen` | – | non | afficher seulement, ne rien modifier |
| `--immer` | – | non | mettre à jour même si déjà à jour |
| `--fremde` | `behalten` (garder), `loeschen` (supprimer) | arrêt | autres scripts sur le Shelly |
| `--sicherung` | dossier | `sicherung` à côté du script | emplacement de l'ancien code |
| `--helfer` | URL | `http://127.0.0.1:8787` | adresse de l'assistant |
| `--version` | – | – | afficher la version |

Il s'arrête sans rien modifier quand une intervention est nécessaire : aucun ou plus d'un script correspondant, autres scripts sans `--fremde`, mot de passe manquant, avec `--suite` pas d'installation (`install.json` manquant), ou la nouvelle version a un autre `CONFIG_SCHEMA` (alors mettre à jour avec le configurateur). Code de sortie : 0 à jour ou mis à jour, 1 erreur, 2 intervention nécessaire.

**Mieux vaut indiquer les IP.** Les IP mémorisées sont enregistrées dans `zendure_helper_config.json` à côté de l'assistant qui a fait le dernier envoi. Si c'était l'EXE dans un autre dossier, l'assistant de l'installation ne les trouve pas (« Keine Shelly-IP bekannt »). Avec `--ctrl` et `--zdw`, ce problème n'existe pas.

### Fichier de démarrage `start_auto_update`

À partir du configurateur 3.4.3, « Installer sur cet ordinateur » crée `start_auto_update` dans le dossier cible, à côté des autres fichiers de démarrage (Windows `.cmd`, Mac `.command`, Linux `.sh`). Il lance `auto_update.py --suite` avec le Python trouvé ; d'autres options sont ajoutées à la suite, p. ex. `start_auto_update --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51`.

- **Double-clic :** affiche la sortie. Sous Windows, la fenêtre attend une touche à la fin.
- **Planificateur de tâches (Windows) :** l'appeler avec `/auto` comme premier paramètre ; il n'attend alors pas à la fin et transmet le code de sortie. Sans `/auto`, la tâche resterait bloquée sur l'appui de touche.
- **cron (Linux, Mac) :** n'attend jamais, il suffit de l'appeler.
- Les installations existantes reçoivent le fichier au prochain « Installer sur cet ordinateur » ou `auto_update.py --suite` avec un assistant local à partir de 3.4.3.

### Windows

Les exemples partent du dossier cible proposé `%USERPROFILE%\Zendure`.

À la main dans l'invite de commandes :

```bat
cd /d "%USERPROFILE%\Zendure\Multiconfigurator\local_helper"
py -3 auto_update.py --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51
py -3 auto_update.py --ctrl 192.168.1.50 --zdw 192.168.1.51
```

Automatiquement avec le Planificateur de tâches et le fichier de démarrage, ici chaque dimanche à 3 h installation et Shelly, sorties dans `auto_update.log` :

```bat
schtasks /Create /TN "Zendure Auto-Update" /SC WEEKLY /D SUN /ST 03:00 /TR "cmd /c \"\"%USERPROFILE%\Zendure\start_auto_update.cmd\" /auto --ctrl 192.168.1.50 --zdw 192.168.1.51 >> \"%USERPROFILE%\Zendure\auto_update.log\" 2>&1\""
```

- Sans fichier de démarrage (installation antérieure à 3.4.3) : `/TR "cmd /c py -3 \"%USERPROFILE%\Zendure\Multiconfigurator\local_helper\auto_update.py\" --suite --ctrl … >> \"%USERPROFILE%\Zendure\auto_update.log\" 2>&1"`.
- La tâche s'exécute quand tu es connecté et que l'ordinateur est allumé. L'assistant démarre sans fenêtre et est arrêté ensuite.
- Essai immédiat : `schtasks /Run /TN "Zendure Auto-Update"`, suppression : `schtasks /Delete /TN "Zendure Auto-Update"`.
- Mot de passe du Shelly, seulement s'il est défini : une fois `setx ZENDURE_SHELLY_PASSWORD "<MOT_DE_PASSE>"`. Vaut pour les programmes lancés ensuite et est stocké en clair dans le profil utilisateur.
- Consulter le journal : en cas de « Eingriff noetig » (intervention nécessaire, code 2), mettre à jour une fois avec le configurateur. Les sorties sont sans accents pour que la console et le journal restent lisibles.

### Linux et Mac (cron)

```bash
cd ~/Zendure/Multiconfigurator/local_helper
python3 auto_update.py --pruefen --ctrl 192.168.1.50 --zdw 192.168.1.51
```

Entrée avec `crontab -e`, chaque dimanche à 3 h, installation et Shelly (Mac : `start_auto_update.command`) :

```text
0 3 * * 0  ~/Zendure/start_auto_update.sh --ctrl 192.168.1.50 --zdw 192.168.1.51 >> ~/Zendure/auto_update.log 2>&1
```

Sans fichier de démarrage (installation antérieure à 3.4.3) : `cd ~/Zendure/Multiconfigurator/local_helper && python3 auto_update.py --suite …`.

Mot de passe du Shelly, s'il est défini, devant la commande : `ZENDURE_SHELLY_PASSWORD='<MOT_DE_PASSE>' python3 …`. Toi seul peux lire ta crontab.

## 10. Enregistrer le journal

Enregistre les messages d'un Shelly. Uniquement avec l'assistant local.

1. Boîte de dialogue de démarrage → **« Enregistrer le journal »**.
2. Saisir l'IP (ou cliquer sur Shelly Controller/Dashboard) → **« Afficher les scripts »**.
3. Choisir le script.
4. Durée : **140 s** ou **900 s** (15 min).
5. **« Démarrer l'enregistrement »**.

L'assistant local redémarre le script, enregistre et sauvegarde le journal dans un fichier, par ex. `zerooutput_multi_kvs_v5.4.0_261010-1432.log`. Le configurateur affiche les dernières lignes ainsi qu'une remarque si le script ne tourne pas ensuite.

- **Filtré (par défaut) :** « Enregistrer uniquement les sorties du script choisi » – sorties du script uniquement.
- **Sans filtre :** décocher – messages système en plus (nécessaire si le script ne démarre pas ou si la mémoire manque). Les lignes du script sont marquées `[Script 8]`.
- **Taille :** 900 s ≈ 225 cycles de régulation pour le Controller, filtré environ 150 à 450 Ko.
- **Masquage :** ID de webhook, jetons, clés d'API, mots de passe et numéros de téléphone remplacés par `***`, numéros de série sauf les 4 derniers caractères. Les adresses IP restent. Relire tout de même avant de partager.
- ⚠️ Pour le Controller, la régulation s'interrompt quelques secondes pendant le redémarrage. Laisser la page et l'assistant local ouverts. Un journal de débogage désactivé n'est activé par l'assistant local que pendant l'enregistrement.
- Plus de détails : activer auparavant les [sorties de débogage](#étape-résultat). Enregistrements sur plusieurs heures : [WebSocket Log Grabber](https://github.com/surfer1264/Zendure-Stuff/tree/main/shelly_script/Script_poller) (allemand).

## 11. Remplacer un Shelly ou une batterie

Pour un nouveau Shelly ou une nouvelle adresse IP :

1. **Sauvegarder la configuration :** utiliser un bloc CONFIG enregistré ou copier le bloc `let CONFIG = { ... };` dans l'interface web de l'ancien Shelly, sous « Scripts ».
2. Lancer l'assistant local, **« Nouvelle configuration ou mise à jour manuelle »** (la mise à jour ne fonctionne pas, le nouveau Shelly n'a pas encore de script).
3. À l'étape « Fonctions », **importer** la configuration, Controller puis zenDash-API + Watchdog.
4. **Ensuite** saisir l'IP du nouveau Shelly – l'import écrase les IP.
5. Parcourir les étapes, **charger directement**. L'assistant local mémorise la nouvelle IP.
6. Sur l'**ancien** Shelly, arrêter le script et désactiver le démarrage automatique, ou supprimer le script, s'il reste sur le réseau.

À noter également :

- **Le Shelly Controller est le Pro 3EM :** la mesure réseau change aussi d'appareil ; vérifier l'étape « Source réseau ».
- **Nouvelle IP du Shelly Controller :** recharger aussi le script du Shelly Dashboard ; la zenDash-API lit sur le Shelly Controller.
- **Nouvelle IP d'une batterie :** « Nouvelle configuration ou mise à jour manuelle », importer la configuration, modifier l'IP à l'étape « Appareils », recharger les deux scripts.
- Des adresses IP fixes dans le routeur pour les Shelly et les batteries évitent le problème.

| ⚠️ **Attention : supprimer les réglages en direct (KVS)** |
|---|
| **Controller déplacé sur un autre Shelly :** les réglages en direct restent sur l'ancien Shelly. Sur le nouveau, les valeurs du bloc CONFIG s'appliquent d'abord. Supprimer les clés `zdmc_*` sur l'ancien Shelly. |
| **Batteries réordonnées, remplacées par un autre appareil ou retirées :** les réglages en direct dépendent de la **position dans la liste des appareils, pas de l'appareil**. Supprimer les clés de ces positions, **sinon la réserve, les blocages et « dernière charge complète » s'appliquent à la mauvaise batterie**. |
| Comment faire : [Quand supprimer les clés KVS](../Controller/gesamtdoku.md#138-wann-kvs-keys-gelöscht-werden-müssen) (en allemand) |

## 12. Messages d'erreur

### Plusieurs scripts sur un Shelly

⚠️ **Un seul script par Shelly.** D'autres scripts – même arrêtés – peuvent empêcher le démarrage ou le fonctionnement. Pour le Controller, la régulation s'arrête alors.

Avant chaque chargement direct, le configurateur liste les scripts présents avec leur statut (« en marche »/« arrêté ») et demande :

- **« Oui, supprimer les autres et installer »** – recommandé.
- **« Non, garder les autres et installer »** – uniquement avec suffisamment de mémoire ; [vérifier la mémoire](#vérifier-la-mémoire-dun-shelly) avant.
- **« Annuler »** – aucune modification.

Avec plusieurs scripts **du même type** (par ex. deux Controller), « garder » n'est pas possible. Le Controller et zenDash-API + Watchdog ne tournent **jamais** sur le même Shelly ; le configurateur exige deux IP différentes.

### Messages

| Message | Cause | Solution |
| --- | --- | --- |
| « Mettre à jour » grisé : *Possible uniquement avec l'assistant local* | assistant local non lancé | lancer l'[assistant local](#2-télécharger-lassistant-local-exe) |
| *Ton assistant local est plus ancien que cette page …* | ancienne version de l'assistant local | fermer l'assistant local, lancer la version actuelle |
| *Shelly injoignable* | le Shelly ne répond pas | vérifier IP, alimentation et réseau (pas le Wi-Fi invité) |
| Fenêtre *Mot de passe du Shelly …* | protection par mot de passe active | saisir le mot de passe, utilisateur `admin`. Sans assistant local : désactiver brièvement la protection, charger manuellement, réactiver |
| *Mot de passe incorrect* | le mot de passe ne correspond pas | saisir le mot de passe de l'appli Shelly ou de l'interface web |
| *non installé – choisis « Nouvelle configuration ou mise à jour manuelle »* | aucun script correspondant | [« Nouvelle configuration ou mise à jour manuelle »](#3-nouvelle-configuration-première-configuration) |
| *pas de script unique – choisis « Nouvelle configuration ou mise à jour manuelle »* | plusieurs scripts du même type | « Nouvelle configuration ou mise à jour manuelle », supprimer les autres lors du chargement |
| *Impossible de lire la config depuis le Shelly* | bloc CONFIG introuvable | « Nouvelle configuration ou mise à jour manuelle », importer la sauvegarde |
| *Impossible de charger les versions depuis GitHub* / *version GitHub inconnue* | pas de connexion à GitHub | vérifier Internet, relancer « Vérifier les versions » |
| *Le script « … » est déjà installé sur … – … Les adresses IP sont-elles inversées ?* | IP Controller et Dashboard inversées | **Annuler**, vérifier les IP |
| *Il y a n scripts sur …* / *Un autre script est installé sur …* | autres scripts | voir [Plusieurs scripts](#plusieurs-scripts-sur-un-shelly) |
| *Transfert interrompu – le script sur le Shelly est incomplet* | connexion coupée, **le script ne tourne pas** | relancer immédiatement « Charger directement » |
| *Chargé sur …, mais le script ne tourne pas* | le script ne démarre pas | consulter le journal sous « Scripts » ; souvent mémoire insuffisante ou IP d'appareils erronées |
| *⚠️ Seulement … octets libres* | mémoire juste | supprimer les autres scripts |
| *Il s'agit d'une configuration dans l'ancien format …* | config de zenDash-API 2.x / Watchdog 1.x, non prise en charge | importer la config du Controller, compléter le reste ; laisser supprimer les anciens scripts lors du chargement, ou les arrêter et désactiver le démarrage automatique |
| *Impossible de déterminer à quel produit appartient cette configuration* | copie incomplète | coller le bloc entier de `let CONFIG = {` jusqu'à `};` |
| *Le Shelly Controller et le Shelly Dashboard doivent être deux appareils différents* | même IP deux fois | utiliser deux Shelly |
| *Erreur : … vérifie ta connexion internet …* lors du téléchargement du script | GitHub injoignable | vérifier Internet |

### Problèmes avec l'assistant local

| Situation | Solution |
| --- | --- |
| La fenêtre se ferme aussitôt ou *Auf Port 8787 laeuft schon ein Helfer* (à partir de 3.4.5, ouvre sa page) ou *n'a pas pu écouter sur 127.0.0.1:8787* | l'assistant local tourne déjà – utiliser la fenêtre existante ou la fermer et relancer. Avant 3.4.5, un deuxième assistant pouvait tourner sans qu'on le remarque sous Windows |
| Le navigateur ne s'ouvre pas | ouvrir `http://127.0.0.1:8787` |
| Windows/macOS bloque le lancement | voir [Télécharger l'assistant local](#2-télécharger-lassistant-local-exe) |
| Mauvaises IP de Shelly proposées | écraser l'IP ou [réinitialiser](#réinitialiser-les-ip-mémorisées) |

## 13. Guides pratiques

### Importer une configuration

Étape « Fonctions » → **« Importer une configuration existante pour la mettre à jour »** :

- coller un bloc `let CONFIG = { ... };` **ou** charger un fichier CONFIG ou un script complet via **« 📂 Charger un fichier… »**,
- avec l'assistant local : **« 📡 Lire depuis le Shelly Controller »** / **« 📡 Lire depuis le Shelly Dashboard »** (IP saisie plus haut),
- puis **« Importer & appliquer »**.

Le configurateur reconnaît lui-même le script. Importer les deux scripts l'un après l'autre, dans n'importe quel ordre. Les IP des Shelly sont reprises en même temps.

### Charger un script manuellement

1. Dans le résultat, « 🔗 Enregistrer le script complet depuis GitHub ».
2. Ouvrir l'IP du Shelly dans le navigateur (par ex. `http://192.168.1.50`), « Scripts ».
3. Arrêter et supprimer l'ancien script, **ainsi que les autres scripts** (voir [Plusieurs scripts](#plusieurs-scripts-sur-un-shelly)).
4. « Create script », donner un nom, enregistrer.
5. Ouvrir le fichier dans un éditeur de texte, copier le contenu dans l'éditeur de code.
6. « Save », « Start », activer **« Run on startup »**.
7. Vérifier le journal.

### Vérifier la mémoire d'un Shelly

Page d'accueil → déplier **« Vérifier la mémoire »** → saisir l'IP → **« 🔍 Vérifier la mémoire »** (uniquement avec l'assistant local). Affiche la mémoire totale (libre + occupée), l'occupation et le pic d'un script en cours. Suffisant : **à partir de 25 000 octets de mémoire totale**. Fonctionne aussi sans script.

### Activer et désactiver un script

Page d'accueil → **« Tes Shelly »** : un **interrupteur** avec l'état (« en marche »/« arrêté ») par Shelly, uniquement avec l'assistant local. Seul le script de la suite est commuté.

- Chaque commutation demande une **confirmation** (« Démarrer » ou « Arrêter »).
- **Marche** = démarrer le script + démarrage auto activé, **Arrêt** = arrêter le script + démarrage auto désactivé ; valable aussi après redémarrage.
- **Controller arrêté :** pas de régulation. **Shelly Dashboard arrêté :** plus de données pour le tableau de bord, la régulation continue.
- Un démarrage automatique différent est affiché, par ex. « en marche · démarrage auto désactivé ».
- Aucun ou plusieurs scripts correspondants : « aucun script correspondant », pas d'interrupteur.
- IP du dernier chargement (voir [Réinitialiser les IP mémorisées](#réinitialiser-les-ip-mémorisées)).

### Sauvegarder la configuration

Après chaque modification, « 💾 Enregistrer seulement le bloc CONFIG » ou « 🔗 Enregistrer le script complet depuis GitHub » et conserver le fichier (script complet avec la version dans le nom). Restaurer via « 📂 Charger un fichier… », voir [importer](#importer-une-configuration).

### Réinitialiser les IP mémorisées

Les IP sont enregistrées dans `zendure_helper_config.json` à côté du fichier de l'assistant local ou, sans droit d'écriture à cet endroit, dans :

- **Windows :** `%APPDATA%\ZendureHelper\`
- **macOS :** `~/Library/Application Support/ZendureHelper/`

Supprimer le fichier ; le configurateur redemande au prochain démarrage.

### Vérifier l'intégrité du téléchargement

Pour chaque fichier, la [page des releases](https://github.com/surfer1264/Zendure-Stuff/releases/latest) contient un fichier `.sha256`.

**Windows (PowerShell)** – affiche `True` ou `False` :

```powershell
(Get-FileHash .\Installer_smdc.exe -Algorithm SHA256).Hash -eq (Get-Content .\Installer_smdc.exe.sha256).Split(' ')[0]
```

32 bits : utiliser `Installer_smdc-x86.exe`.

**macOS (Terminal) :**

```bash
shasum -a 256 -c Installer_smdc-macos.sha256
```

`OK` = en ordre. `FAILED` = ne **pas** exécuter le fichier, le télécharger à nouveau.

## 14. Téléchargement

Dans le configurateur : boîte de dialogue de démarrage → **« Téléchargements »** (assistant local, proxy du tableau de bord, apps Home Assistant ; ton système d'exploitation mis en évidence).

| Quoi | Liens |
| --- | --- |
| Assistant local Windows (64 bits) | [Téléchargement](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe.sha256) |
| Assistant local Windows (32 bits) | [Téléchargement](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe.sha256) |
| Assistant local macOS (Apple Silicon) | [Téléchargement](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-macos.sha256) |
| Proxy du tableau de bord Windows | [Téléchargement](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe.sha256) |
| Proxy du tableau de bord macOS | [Téléchargement](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) · [SHA-256](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos.sha256) |
| Toutes les versions | [Page des releases](https://github.com/surfer1264/Zendure-Stuff/releases/latest) |
| Configurateur web | [ouvrir dans le navigateur](https://raw.githack.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |

Fichiers sources – **Afficher** sur GitHub, **Téléchargement** en fichier brut (si affiché comme texte : clic droit → « Enregistrer le lien sous … »).

| Fichier | Usage | Liens |
| --- | --- | --- |
| `zendure-multi-configurator_multilang.html` | configurateur en fichier HTML | [Afficher](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) · [Téléchargement](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/zendure-multi-configurator_multilang.html) |
| `zendure_local_helper.py` | assistant local en script Python | [Afficher](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) · [Téléchargement](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/zendure_local_helper.py) |
| `proxy_start.cmd` | lancer l'assistant local via Python (Windows) | [Afficher](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) · [Téléchargement](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/local_helper/proxy_start.cmd) |
| `CHANGELOG.md` | modifications par version (en allemand) | [Afficher](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md) · [Téléchargement](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/Multiconfigurator/CHANGELOG.md) |
