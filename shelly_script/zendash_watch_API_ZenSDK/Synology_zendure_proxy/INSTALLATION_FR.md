<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

[:de: Deutsch](INSTALLATION.md) · [:gb: English](INSTALLATION_EN.md) · :fr: **Français**

# Proxy du tableau de bord en paquet Synology

[← retour à Installer et utiliser le tableau de bord](../dashboard_FR.md#installation)

Sur un DiskStation avec DSM 7, le proxy tourne comme paquet à part : installation dans le Centre de paquets, démarrage avec le NAS, marche/arrêt par bouton. Tableau de bord, planning, prix de l’électricité et statistiques du rapport sont les mêmes que dans l’app Home Assistant. Nouveau dans 8.10.2, testé sur un DS218 (ARM, DSM 7).

## Prérequis

- **DSM 7.0 ou plus récent**, tout modèle. Le paquet est en Python pur et tourne sur ARM (p. ex. DS218, DS220j) et Intel.
- **Python 3 :** DSM 7 fournit Python 3.8, cela suffit. Si **Python 3.9** ou **Python 3.11** est installé depuis le Centre de paquets, le paquet l’utilise.
- Script [zenDash-API + watchdog](../readme_FR.md) sur le Shelly du tableau de bord avec **`api.enabled: true`**.

## Installer

1. **Télécharger le paquet :** 👉 [`zendureproxy.spk`](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendureproxy.spk) (toujours la dernière version, aussi sur la [page des releases](https://github.com/surfer1264/Zendure-Stuff/releases/latest)). DSM affiche la version lors de l'installation.
2. Ouvrir le **Centre de paquets** → **Installation manuelle** → choisir le fichier → **Suivant**.
3. DSM signale que le paquet ne vient pas de Synology. Cliquer sur **Continuer** ou **J’accepte**. Si DSM refuse : Centre de paquets → **Paramètres** → **Général** → **Niveau de confiance** → **Tout éditeur**, puis refaire l’étape 2.
4. **Trouver et démarrer le paquet :** si le paquet n’apparaît pas tout de suite sous **Installé**, recharger la page DSM dans le navigateur (F5). S’il est « Arrêté », cliquer sur **Exécuter** au niveau du paquet. Ensuite il démarre tout seul à chaque démarrage du NAS.
5. **Configurer :** choisir **Zendure Dashboard** dans le menu principal de DSM, cliquer sur **Ouvrir** au niveau du paquet dans le Centre de paquets, ou ouvrir `http://<IP-du-DiskStation>:8000/`. L’entrée du menu principal et le bouton **Ouvrir** existent à partir de la version 8.10.2-2 du paquet (telle que DSM l'affiche). La première visite affiche la page de configuration : saisir l’**IP du Shelly** (du tableau de bord) et l’**ID du script**, puis **« Enregistrer & tester »**.

**Pare-feu :** si le pare-feu du DiskStation est actif, créer une règle pour TCP **8000** (Panneau de configuration → Sécurité → Pare-feu).

## Utiliser

- **Marche/arrêt :** au niveau du paquet dans le Centre de paquets. À l’arrêt, le proxy sauvegarde son journal et les statistiques du rapport.
- **Après un plantage**, le Centre de paquets affiche « Arrêté ». Cliquer une fois sur **Exécuter**.
- **Statistiques du rapport :** à activer dans le tableau de bord, menu **Affichage**, sous **Statistiques du rapport** ([en savoir plus](../dashboard_FR.md#statistiques-du-rapport)). Le rapport est créé chaque nuit à 00:20 sur le DiskStation, sans PC.

## Mettre à jour

Télécharger le nouveau `.spk` sur la page des releases et l’installer comme ci-dessus via **Installation manuelle**. Réglages, planning, statistiques et journal sont conservés. Le Centre de paquets n’annonce pas les mises à jour ; le tableau de bord affiche « ⬆ Mise à jour … disponible » en bas quand une nouvelle version existe.

## Où sont les données

Le paquet utilise deux dossiers. Ce sont des liens créés par DSM vers le volume où le paquet est installé (en général `volume1`). Ils ne sont visibles que par SSH, pas dans File Station.

| Dossier | Pointe vers | Contenu | Mise à jour | Désinstallation |
| --- | --- | --- | --- | --- |
| `/var/packages/zendureproxy/target` | `/volume1/@appstore/zendureproxy` | fichiers du programme | remplacés | supprimés |
| `/var/packages/zendureproxy/var` | `/volume1/@appdata/zendureproxy` | données (tableau ci-dessous) | conservées | supprimées |

**Fichiers du programme** dans `target` : `zendure_proxy.py`, `ts_bridge.py`, `zeitplan.py`, `preise.py`, `statistik.py`, `konsole.py`, `zen_konsole.py`, `zendure-dashboard-neu.html` et, dans le sous-dossier `auswertung/`, l’analyse des journaux (`analyse.py`, `bericht.py`, `analyse_config.json`, `zendure_fonts.css`).

**Données** dans `var` (un fichier n’apparaît que quand la fonction est utilisée) :

| Fichier / dossier | Contenu |
| --- | --- |
| `zendure_proxy_config.json` | configuration : adresse et ID du script du Shelly du tableau de bord |
| `zendure_einspeisung_config.json` | injection supplémentaire dans le flux d’énergie (jusqu’à quatre Shelly à partir de 9.2.0, p. ex. kit solaire de balcon) |
| `zendure_thingspeak_config.json`, `zendure_thingsboard_config.json` | envoi des statistiques (contiennent les clés ou jetons) |
| `zendure_schedule_config.json` | planning |
| `zendure_minsoc_state.json`, `zendure_calib_state.json`, `zendure_coldkick_state.json`, `zendure_preis_schalten.json` | état de la réserve mensuelle, du calibrage, du réveil par temps froid et de la commutation selon le prix |
| `zendure_preise_config.json` | réglages du prix de l’électricité |
| `zendure_prices.json`, `zendure_preise_probelauf.json` | prix (cache) et journal des décisions (14 jours) |
| `zendure_statistik_config.json` | interrupteur des statistiques du rapport |
| `statistik/logs/shelly_debug_AAMMJJ.log.gz` | journal du contrôleur, un fichier par jour, 60 jours |
| `statistik/bericht.html`, `statistik/*.csv`, `statistik/cache/` | rapport, valeurs journalières et cache de l’analyse |
| `zendure_versions_cache.json` | dernières versions trouvées sur GitHub (avis de mise à jour) |
| `zendure_proxy.log` | journal du proxy (environ 1000 lignes, 14 jours au plus) |
| `start.log`, `proxy.pid` | sortie du dernier démarrage, numéro de processus (du script de démarrage) |

Tous les fichiers appartiennent à l’utilisateur du paquet `zendureproxy`. Pour les voir par SSH : `sudo ls -la /var/packages/zendureproxy/var/`.

**Sauvegarde :** pour sauvegarder les réglages, copier les `zendure_*.json` par SSH, p. ex. `sudo cp /var/packages/zendureproxy/var/zendure_*.json /volume1/homes/<utilisateur>/`. Ne pas transmettre les fichiers contenant des clés ThingSpeak ou ThingsBoard.

**La désinstallation supprime le dossier des données.** Pour garder les réglages, mettre à jour au lieu de réinstaller.

## Passer du planificateur de tâches au paquet

Si le proxy tournait jusqu’ici via le planificateur de tâches ([ancien guide](../../doku/install_synology_FR.md#sans-paquet-dsm-6)) :

1. **Arrêter et désactiver** la tâche dans le planificateur. Sinon le port 8000 est occupé et le paquet ne démarre pas.
2. Installer le paquet comme ci-dessus et le reconfigurer.
3. En option, reprendre les anciens réglages (par SSH, en administrateur) :

    ```bash
    sudo cp /volume1/homes/<utilisateur>/zendure/zendure_*.json /var/packages/zendureproxy/var/
    sudo chown zendureproxy:zendureproxy /var/packages/zendureproxy/var/zendure_*.json
    ```

    Ensuite arrêter puis redémarrer le paquet dans le Centre de paquets.

Les statistiques du rapport remplacent aussi une tâche propre pour `analyse.py`. N’en faire tourner qu’une des deux.

## Bon à savoir

- **Heure :** avec le Python de DSM (3.8), le prix de l’électricité utilise l’heure du DiskStation. Régler correctement le fuseau horaire dans DSM (Panneau de configuration → Options régionales).
- **Port :** fixe, 8000.
- **Dépannage :** **Journal** au niveau du paquet dans le Centre de paquets affiche la sortie du dernier démarrage. Le journal du proxy lui-même se télécharge sur la page [diagnostic](../dashboard_FR.md#en-cas-de-problème).
