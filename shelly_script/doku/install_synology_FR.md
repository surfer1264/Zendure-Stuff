<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_synology.md) · [:gb: English](install_synology_EN.md) · :fr: **Français**

# Synology

[← retour à l'installation](installation_FR.md) · [Téléchargements](downloads_FR.md)

Il existe deux paquets pour DSM 7 sur le DiskStation. Tu installes les deux dans le Centre de paquets via **Installation manuelle**, sans terminal.

| Paquet | Pour | fonctionne | Guide |
| --- | --- | --- | --- |
| **Zendure Proxy** (`zendureproxy.spk`) | tableau de bord, planning, prix de l'électricité, statistiques | en permanence, démarre avec le DiskStation | [Guide](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_FR.md) |
| **Zendure Configurator** (`zendureconfigurator.spk`) | installer et mettre à jour les Shelly | seulement si besoin, s'arrête seul après 2 heures | [Guide](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_FR.md) |

Les fichiers se trouvent sous [Téléchargements](downloads_FR.md#programmes). Le DiskStation convient bien pour faire tourner le proxy en permanence.

## Sans paquet (DSM 6)

Lancer le proxy via le planificateur de tâches :

1. **Vérifier Python :** `which python3 && python3 --version` (3.8 ou plus récent). S'il manque, installer **Python 3** dans le Centre de paquets (chemin `/var/packages/Python3*/target/bin/python3`).
2. **Placer les fichiers :** `zendure_proxy.py`, `zeitplan.py` et `zendure-dashboard-neu.html` dans un dossier à eux, p. ex. `/volume1/homes/<utilisateur>/zendure` – pas dans le dossier `web`.
3. **Créer une tâche :** Panneau de configuration → Planificateur de tâches → Créer → **Tâche déclenchée** → Script défini par l'utilisateur. Événement **Démarrage**, utilisateur **root** :

    ```bash
    /bin/python3 /volume1/homes/<utilisateur>/zendure/zendure_proxy.py -q
    ```

4. **Lancer :** sélectionner la tâche → **Exécuter**. Elle reste affichée « en cours ».
5. **Pare-feu :** si le pare-feu est actif, ajouter une règle pour TCP **8000**.
6. **Configurer :** ouvrir `http://<IP-du-Synology>:8000/`, continuer avec [Configurer le tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md#configurer).

Le fichier de configuration appartient à `root`. Après un plantage, le planificateur ne relance pas le proxy ; utiliser alors un conteneur dans Container Manager (`python:3-slim`, dossier en volume, port 8000, politique de redémarrage « toujours »).
