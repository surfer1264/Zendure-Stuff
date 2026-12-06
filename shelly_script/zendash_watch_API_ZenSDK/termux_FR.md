<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](termux.md) · [:gb: English](termux_EN.md) · :fr: **Français**

# Faire tourner le proxy en permanence sur un vieux téléphone Android (Termux)

[← retour au tableau de bord](dashboard_FR.md)

> **Source et remerciements :** Ce guide a été écrit par **[@romualdcz](https://github.com/romualdcz)**. Il l'a publié dans la discussion GitHub **[#170 « Proxy auf Pixel 3a 24/7 als Server »](https://github.com/surfer1264/Zendure-Stuff/discussions/170)** (03/12/2026) et l'utilise lui-même avec trois SolarFlow 2400 AC+. Merci !
>
> Le contenu a été repris sans modification, état : sa version 2 (12/2026) avec enregistrement du journal et statistiques quotidiennes. Ce que la suite a ajouté est marqué **Complément**. L'auteur l'a testé sur un Google Pixel 3a sous LineageOS (Android 15) avec une Fritz!Box. D'autres téléphones et routeurs fonctionnent de façon similaire, mais leurs menus portent d'autres noms.

Un téléphone retiré du service, sans carte SIM, consomme peu et peut, jour et nuit, faire tourner le proxy du tableau de bord, enregistrer le journal du Controller et calculer les statistiques chaque nuit – sans PC, Home Assistant ni NAS.

## Vue d'ensemble

| Élément | Rôle |
| --- | --- |
| **Shelly contrôleur** | régule les batteries en local sans cloud et fournit le journal pour les statistiques |
| **Shelly tableau de bord** | fournit les données au tableau de bord |
| **Téléphone Android** (ici Pixel 3a sous LineageOS, sans SIM) | mini-serveur économe dans le réseau domestique : proxy avec tableau de bord (`zendure_proxy.py`), enregistrement du journal ([log grabber](../Script_poller/readme.md)) et [analyse](../stat/auswertung/readme.md) nocturne |
| **Fritz!Box** | adresses fixes dans le réseau domestique et accès chiffré depuis l'extérieur par VPN WireGuard |

Les commandes ci-dessous contiennent des espaces réservés : remplace `<IP-Controller-Shelly>`, `<IP-Dashboard-Shelly>` et `<IP-Handy>` (téléphone) par tes propres adresses.

## 1. Préparer le téléphone et les Shelly

**Installer les applis depuis F-Droid :**

- **Termux** – terminal avec paquets logiciels
- **Termux:Boot** – exécute des scripts au démarrage. L'ouvrir une fois après l'installation.

**Réglages dans Android ou LineageOS :**

- **Protection de la batterie :** Paramètres → Batterie → contrôle de charge, limiter à **80 %**.
- **Gestion de l'énergie :** Paramètres → Applis → Termux et Termux:Boot → Batterie sur **Non restreinte**.
- **Démarrage automatique :** Paramètres → Applis → Termux et Termux:Boot → « Afficher par-dessus d'autres applis » sur **Autoriser**.
- **Verrouillage de l'écran :** Paramètres → Sécurité → Verrouillage de l'écran sur **Aucun**, pour que le téléphone reparte aussitôt après une coupure de courant.

**Activer l'enregistrement du journal sur le Shelly contrôleur :** ouvrir `http://<IP-Controller-Shelly>` dans le navigateur → Settings → Debug → activer **Enable WebSocket debug**. Ou par commande :

```bash
curl -X POST -d '{"id":1,"method":"Sys.SetConfig","params":{"config":{"debug":{"websocket":{"enable":true}}}}}' http://<IP-Controller-Shelly>/rpc
```

> **Complément :** Dans l'original, la commande contient `"ws"`. Le Shelly attend `"websocket"`.

## 2. Installer les paquets et la suite dans Termux

```bash
# 1. Ajouter la source de paquets TUR (fournit pandas tout prêt pour Android)
cat << 'EOF' > /data/data/com.termux/files/usr/etc/apt/sources.list.d/tur.sources
Components: tur tur-on-device tur-continuous
Signed-By: /data/data/com.termux/files/usr/etc/apt/trusted.gpg.d/tur.gpg
Suites: tur-packages
Types: deb
URIs: https://tur.kcubeterm.com
EOF

# 2. Installer les paquets système et Python
pkg update && pkg upgrade -y
pkg install -y python python-pandas python-numpy git cronie
pip install websocket-client

# 3. Récupérer le dépôt avec Git (simplifie les mises à jour)
cd ~
git clone https://github.com/surfer1264/Zendure-Stuff.git ~/zendure/Zendure-Stuff-main

# 4. Créer le dossier pour les journaux des statistiques
mkdir -p ~/zendure/Zendure-Stuff-main/shelly_script/stat
```

`pandas` et `numpy` ne servent qu'aux statistiques (`analyse.py`), `websocket-client` qu'au log grabber. Le proxy lui-même n'a besoin que de Python.

> **Complément :** L'original installe aussi `requests`. Aucun des programmes ne l'utilise, on peut s'en passer.

## 3. Configurer le proxy et le log grabber

Les deux fichiers de réglages figurent dans `.gitignore`. Les mises à jour avec Git (étape 5) ne les modifient pas.

**A) Proxy du tableau de bord :**

```bash
cat << 'EOF' > ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy_config.json
{
  "shelly_ip": "<IP-Dashboard-Shelly>",
  "shelly_script_id": 1
}
EOF
```

`shelly_script_id` est le numéro du script sur le Shelly tableau de bord (dans l'interface web du Shelly, sous Scripts).

> **Complément :** On peut aussi sauter cette étape. Si le fichier manque, le tableau de bord ouvre la page de configuration à la première visite ; y saisir l'adresse et le script.

**B) Log grabber pour le Shelly contrôleur :**

```bash
cat << 'EOF' > ~/zendure/Zendure-Stuff-main/shelly_script/Script_poller/config.json
{
  "shelly_ip": "<IP-Controller-Shelly>",
  "target_script_ids": [1],
  "only_script_logs": true,
  "log_to_file": true,
  "log_file_path": "/data/data/com.termux/files/home/zendure/Zendure-Stuff-main/shelly_script/stat/shelly_debug.log",
  "separate_log_files": false,
  "daily_log_rotation": true,
  "show_script_prefix": true,
  "auto_reconnect": true,
  "reconnect_delay": 5,
  "script_fd_base": 100,
  "show_fd_debug": false
}
EOF
```

`target_script_ids` est le numéro du script du Controller. Le log grabber écrit un fichier `shelly_debug_<AAMMJJ>.log` par jour dans `shelly_script/stat`. C'est précisément là que l'analyse les cherche.

## 4. Démarrage automatique et analyse quotidienne

**A) Script de démarrage** – lance cron, le proxy et le log grabber. Le wake lock garde le processeur et le Wi-Fi éveillés :

```bash
mkdir -p ~/.termux/boot
cat << 'EOF' > ~/.termux/boot/start-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
sleep 15

# 1. Cron pour l'analyse nocturne
pgrep -x crond >/dev/null || crond

# 2. Proxy du tableau de bord
cd ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK
python zendure_proxy.py -q --no-browser > ~/zendure.log 2>&1 &

# 3. Log grabber (enregistrement jour et nuit)
cd ~/zendure/Zendure-Stuff-main/shelly_script/Script_poller
python shelly_log_grabber.py > ~/grabber.log 2>&1 &
EOF
chmod +x ~/.termux/boot/start-zendure.sh
```

> **Complément :** Les options `-q --no-browser` sont nouvelles par rapport à l'original. `-q` supprime le journal des accès pour que `~/zendure.log` ne grossisse pas. Message de démarrage, erreurs et planning y restent. `--no-browser` n'essaie pas d'ouvrir un navigateur sur le téléphone. Plus de détails sous [Options de démarrage](dashboard_FR.md#options-de-démarrage).

**B) Analyse chaque nuit à 01h05 :**

```bash
(crontab -l 2>/dev/null; echo "5 1 * * * python /data/data/com.termux/files/home/zendure/Zendure-Stuff-main/shelly_script/stat/auswertung/analyse.py >> ~/analyse.log 2>&1") | crontab -
```

`analyse.py` lit les journaux dans `shelly_script/stat` et produit le rapport. Une journée compte dès que 22 heures au moins sont enregistrées ; les valeurs journalières n'apparaissent donc qu'après la première journée complète. Plusieurs batteries sont analysées séparément et en total.

## 5. Script de mise à jour

Récupère la nouvelle version avec Git en quelques secondes. Réglages, planning et journaux sont conservés :

```bash
cat << 'EOF' > ~/update-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
cd ~/zendure/Zendure-Stuff-main || exit 1
pkill -f zendure_proxy.py
pkill -f shelly_log_grabber.py
git fetch origin
git reset --hard origin/main
sh ~/.termux/boot/start-zendure.sh
echo "Update abgeschlossen!"
EOF
chmod +x ~/update-zendure.sh
```

> **Complément :** `git reset --hard` n'écrase que les fichiers qui font partie du dépôt. Tes propres fichiers – réglages, planning, état de calibrage, journaux – restent en place. En revanche, tes propres modifications de fichiers de la suite sont perdues.
>
> **Passage depuis la version 1 de ce guide (installation par ZIP) :** `git clone` exige un dossier cible vide. Arrêter d'abord le proxy et renommer l'ancien dossier :
>
> ```bash
> pkill -f zendure_proxy.py
> mv ~/zendure ~/zendure-alt
> ```
>
> Puis reprendre à l'étape 2. Si tu utilises déjà `~/zendure-daten` avec `ZENDURE_DATA_DIR`, reprends la ligne `export ZENDURE_DATA_DIR=~/zendure-daten` dans le nouveau script de démarrage, avant `cd …`. Configuration et planning sont alors conservés, et l'étape 3 A devient inutile. Une fois que tout fonctionne, `~/zendure-alt` peut être supprimé.

## 6. Fritz!Box et accès depuis l'extérieur

1. **Adresses fixes :** Sur `http://fritz.box`, sous Réseau domestique → Réseau, activer **« Toujours attribuer la même adresse IPv4 à cet appareil réseau »** pour le téléphone, les deux Shelly et toutes les batteries.
2. **Appareils Wi-Fi entre eux :** Sous Wi-Fi → Sécurité → Autres paramètres de sécurité, cocher **« Les appareils Wi-Fi actifs affichés ci-dessous peuvent communiquer entre eux »**.
3. **VPN WireGuard :** Sous Internet → Partages → VPN (WireGuard), créer une connexion pour un appareil et scanner le code QR avec l'appli WireGuard sur ton propre téléphone.
4. **Ouvrir** – à la maison et via le VPN :
    - **Tableau de bord :** `http://<IP-Handy>:8000/`. Dans le navigateur du téléphone, « Ajouter à l'écran d'accueil » pour le placer comme icône d'appli.
    - **Rapport de statistiques :** en bas du tableau de bord via « Analyse : rapport des journaux » ou directement `http://<IP-Handy>:8000/bericht_zendure`.

> **Complément :** Ne pas ouvrir le port 8000 sur Internet par redirection de port. Le proxy n'a pas d'identification. Depuis l'extérieur, n'y accéder que par le VPN.

## 7. Commandes utiles

- **Installer une mise à jour :** `sh ~/update-zendure.sh`
- **Démarrer à la main :** `sh ~/.termux/boot/start-zendure.sh`
- **Arrêter :** `pkill -f zendure_proxy.py; pkill -f shelly_log_grabber.py`
- **Calculer les statistiques tout de suite :** `python ~/zendure/Zendure-Stuff-main/shelly_script/stat/auswertung/analyse.py`
- **Consulter les journaux :** `cat ~/zendure.log` · `cat ~/grabber.log` · `cat ~/analyse.log`
