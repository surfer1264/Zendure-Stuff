<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../../img/kofi2.png" /></a>

[:de: Deutsch](INSTALLATION.md) · [:gb: English](INSTALLATION_EN.md) · :fr: **Français**

# Proxy du tableau de bord en paquet Synology

[← retour à Installer et utiliser le tableau de bord](../dashboard_FR.md#installation)

Sur un DiskStation avec DSM 7, le proxy tourne comme paquet à part : installation dans le Centre de paquets, démarrage avec le NAS, marche/arrêt par bouton. Tableau de bord, planning, prix de l’électricité et statistiques du rapport sont les mêmes que dans l’app Home Assistant. Nouveau dans 8.10.2.

## Prérequis

- **DSM 7.0 ou plus récent**, tout modèle. Le paquet est en Python pur et tourne sur ARM (p. ex. DS218, DS220j) et Intel.
- **Python 3 :** DSM 7 fournit Python 3.8, cela suffit. Si **Python 3.9** ou **Python 3.11** est installé depuis le Centre de paquets, le paquet l’utilise.
- Script [zenDash-API + watchdog](../readme_FR.md) sur le Shelly du tableau de bord avec **`api.enabled: true`**.

## Installer

1. **Télécharger le paquet :** le fichier `zendureproxy-<version>-noarch.spk` sur la [page des releases](https://github.com/surfer1264/Zendure-Stuff/releases/latest).
2. Ouvrir le **Centre de paquets** → **Installation manuelle** → choisir le fichier → **Suivant**.
3. DSM signale que le paquet ne vient pas de Synology. Cliquer sur **Continuer** ou **J’accepte**. Si DSM refuse : Centre de paquets → **Paramètres** → **Général** → **Niveau de confiance** → **Tout éditeur**, puis refaire l’étape 2.
4. Après l’installation, le proxy démarre tout seul.
5. **Configurer :** dans le Centre de paquets, cliquer sur **Ouvrir** au niveau du paquet, ou ouvrir `http://<IP-du-DiskStation>:8000/`. La première visite affiche la page de configuration : saisir l’**IP du Shelly** (du tableau de bord) et l’**ID du script**, puis **« Enregistrer & tester »**.

**Pare-feu :** si le pare-feu du DiskStation est actif, créer une règle pour TCP **8000** (Panneau de configuration → Sécurité → Pare-feu).

## Utiliser

- **Marche/arrêt :** au niveau du paquet dans le Centre de paquets. À l’arrêt, le proxy sauvegarde son journal et les statistiques du rapport.
- **Après un plantage**, le Centre de paquets affiche « Arrêté ». Cliquer une fois sur **Exécuter**.
- **Statistiques du rapport :** à activer dans le tableau de bord, menu **Affichage**, sous **Statistiques du rapport** ([en savoir plus](../dashboard_FR.md#statistiques-du-rapport)). Le rapport est créé chaque nuit à 00:20 sur le DiskStation, sans PC.

## Mettre à jour

Télécharger le nouveau `.spk` sur la page des releases et l’installer comme ci-dessus via **Installation manuelle**. Réglages, planning, statistiques et journal sont conservés. Le Centre de paquets n’annonce pas les mises à jour ; le tableau de bord affiche « ⬆ Mise à jour … disponible » en bas quand une nouvelle version existe.

## Où sont les données

Tout ce que le proxy enregistre se trouve dans `/var/packages/zendureproxy/var` : réglages (`zendure_*.json`), statistiques du rapport (`statistik/`), journal (`zendure_proxy.log`) et la sortie du dernier démarrage (`start.log`). Le dossier appartient à l’utilisateur du paquet `zendureproxy`.

**La désinstallation supprime ce dossier.** Pour garder les réglages, mettre à jour au lieu de réinstaller.

## Passer du planificateur de tâches au paquet

Si le proxy tournait jusqu’ici via le planificateur de tâches ([ancien guide](../dashboard_FR.md#fonctionnement-permanent-sur-un-synology)) :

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
- **Dépannage :** **Journal** au niveau du paquet dans le Centre de paquets affiche la sortie du dernier démarrage. Le journal du proxy lui-même se télécharge sur la page [diagnostic](../dashboard_FR.md#en-cas-de-probleme).
