<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

[:de: Deutsch](INSTALLATION.md) · [:gb: English](INSTALLATION_EN.md) · :fr: **Français**

# Configurateur en paquet Synology

[← retour au configurateur](../readme_FR.md#7-python-sans-lexe) · [Proxy du tableau de bord en paquet Synology](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_FR.md)

Sur un DiskStation avec DSM 7, le configurateur et son assistant local tournent comme un paquet à part. Tu le démarres dans le Centre de paquets, tu l'ouvres dans le navigateur du PC et tu configures les Shelly. Ensuite tu l'arrêtes. Il fonctionne comme l'EXE et l'app Home Assistant.

## Seulement si besoin

L'assistant local peut écrire des scripts sur n'importe quel Shelly du réseau domestique. En paquet, il est joignable sur le port **8787** depuis tout le réseau domestique, **sans identification**. Si tu as saisi un mot de passe Shelly dans le configurateur, n'importe qui dans le réseau domestique peut utiliser ce Shelly via l'assistant tant qu'il tourne.

Donc :

- **Le démarrer quand tu en as besoin, l'arrêter ensuite.** Comme l'EXE : ouvrir la fenêtre, configurer, fermer la fenêtre.
- **Il s'arrête seul après 2 heures**, même si tu l'oublies ou si le DiskStation redémarre.
- Les sites web étrangers ne peuvent pas utiliser l'assistant. Il n'accepte que les requêtes de sa propre page.
- **Ne pas** ouvrir le port 8787 vers Internet dans la box.

Pour un fonctionnement permanent sur le DiskStation, c'est le [proxy du tableau de bord](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_FR.md) qui convient, pas le configurateur.

## Prérequis

- **DSM 7.0 ou plus récent**, tout modèle. Le paquet est en Python pur et tourne sur ARM (p. ex. DS218, DS220j) et Intel.
- **Python 3 :** DSM 7 fournit Python 3.8, cela suffit. Si **Python 3.9** ou **Python 3.11** est installé depuis le Centre de paquets, le paquet utilise celui-ci.
- Les Shelly sont dans le même réseau domestique que le DiskStation.

## Installer

1. **Télécharger le paquet :** 👉 [`zendureconfigurator.spk`](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureconfigurator.spk) (toujours la dernière version). Le même fichier se trouve aussi sur la [page des versions](https://github.com/surfer1264/Zendure-Stuff/releases/latest) avec le numéro de version dans le nom (`zendureconfigurator-<version>-noarch.spk`).
2. Ouvrir le **Centre de paquets** → **Installation manuelle** → choisir le fichier → **Suivant**.
3. DSM signale que le paquet ne vient pas de Synology. **Continuer** ou **J'accepte**. Si DSM refuse : Centre de paquets → **Paramètres** → **Général** → **Niveau de confiance** → **N'importe quel éditeur**, puis refaire l'étape 2.
4. **Trouver le paquet :** s'il n'apparaît pas tout de suite sous **Installés**, recharger la page DSM dans le navigateur (F5).

**Pare-feu :** si le pare-feu du DiskStation est actif, créer une règle pour TCP **8787** (Panneau de configuration → Sécurité → Pare-feu). De préférence seulement pour le réseau domestique.

## Utiliser

1. **Démarrer :** dans le Centre de paquets, cliquer sur **Exécuter** pour le paquet.
2. **Ouvrir :** choisir **Zendure Configurator** dans le menu principal de DSM, cliquer sur **Ouvrir** pour le paquet dans le Centre de paquets ou aller sur `http://<IP-du-DiskStation>:8787/`.
3. **Configurer ou mettre à jour** comme décrit pour le [configurateur](../readme_FR.md). Les adresses Shelly mémorisées restent pour le prochain démarrage.
4. **Arrêter :** dans le Centre de paquets, cliquer sur **Arrêter** pour le paquet. Sinon il s'arrête seul après 2 heures.

**Ouvrir par l'adresse IP ou le nom du DiskStation**, p. ex. `http://192.168.1.20:8787/` ou `http://diskstation:8787/` (aussi `diskstation.local`). Le nom est celui que DSM indique comme nom de serveur sous Panneau de configuration → Réseau. Par d'autres noms, un domaine à soi ou QuickConnect, l'assistant refuse le téléversement (« origin not allowed »). Cela protège contre les sites qui glissent un nom étranger dans le réseau domestique. Saisir alors l'adresse avec l'IP à la main. Le nom du DiskStation fonctionne à partir du paquet 3.5.2.

**Ce que le paquet n'a pas :** « Installer sur cet ordinateur » n'est pas disponible. Le configurateur n'installe rien sur le DiskStation. Le proxy du tableau de bord a son [propre paquet](../../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_FR.md).

## Mettre à jour

Télécharger le nouveau `.spk` sur la page des versions et l'installer par **Installation manuelle** comme ci-dessus. Les adresses Shelly mémorisées restent. Le Centre de paquets ne signale pas les mises à jour. Le configurateur affiche un avis en haut quand une nouvelle version existe.

## Où sont les données

Le paquet utilise deux dossiers. Ce sont des liens de DSM vers le volume où le paquet est installé (en général `volume1`). Ils ne sont visibles que par SSH, pas dans File Station.

| Dossier | Pointe vers | Contenu | À la mise à jour | À la désinstallation |
| --- | --- | --- | --- | --- |
| `/var/packages/zendureconfigurator/target` | `/volume1/@appstore/zendureconfigurator` | fichiers du programme : `zendure_local_helper.py`, `zendure-multi-configurator_multilang.html` | remplacé | supprimé |
| `/var/packages/zendureconfigurator/var` | `/volume1/@appdata/zendureconfigurator` | données (tableau ci-dessous) | conservé | supprimé |

| Fichier | Contenu |
| --- | --- |
| `zendure_helper_config.json` | adresses mémorisées du Shelly contrôleur et du Shelly tableau de bord (créé au premier téléversement) |
| `start.log`, `helper.pid` | sortie depuis le dernier démarrage, numéro de processus (du script de démarrage) |

L'assistant local n'enregistre pas les mots de passe Shelly. Ils ne valent que tant qu'il tourne.

## Bon à savoir

- **Port :** fixe, 8787. Le proxy du tableau de bord utilise 8000, les deux paquets cohabitent.
- **Dépannage :** dans le Centre de paquets, **Journal** pour le paquet montre la sortie depuis le dernier démarrage, y compris les requêtes refusées.
- **Menu principal :** seuls les administrateurs voient l'entrée **Zendure Configurator**.
