<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](termux.md) · [:gb: English](termux_EN.md) · :fr: **Français**

# Faire tourner le proxy en permanence sur un vieux téléphone Android (Termux)

[← retour au tableau de bord](dashboard_FR.md)

> **Source et remerciements :** Ce guide a été écrit par **[@romualdcz](https://github.com/romualdcz)**. Il l'a publié dans la discussion GitHub **[#170 « Proxy auf Pixel 3a 24/7 als Server »](https://github.com/surfer1264/Zendure-Stuff/discussions/170)** (03/12/2026) et l'utilise lui-même avec trois SolarFlow 2400 AC+. Merci !
>
> Le contenu a été repris sans modification. Ce que la suite a ajouté est marqué **Complément**. L'auteur l'a testé sur un Google Pixel 3a sous LineageOS (Android 15) avec une Fritz!Box. D'autres téléphones et routeurs fonctionnent de façon similaire, mais leurs menus portent d'autres noms.

Un téléphone retiré du service, sans carte SIM, consomme peu et peut faire tourner le proxy du tableau de bord jour et nuit – sans PC, Home Assistant ni NAS.

## Vue d'ensemble

- **Shelly contrôleur et tableau de bord** pilotent les batteries en local, sans cloud, et fournissent les données.
- **Téléphone Android** (ici Pixel 3a sous LineageOS, sans SIM) sert de mini-serveur économe sur le réseau domestique. Il fait tourner le proxy (`zendure_proxy.py`) avec le tableau de bord.
- **Fritz!Box** donne au téléphone une adresse fixe sur le réseau domestique et permet l'accès chiffré depuis l'extérieur via VPN WireGuard.

## 1. Préparer le téléphone pour un fonctionnement permanent

**Installer les applications depuis F-Droid :**

- **Termux** – terminal avec paquets de programmes
- **Termux:Boot** – exécute des scripts au démarrage. Le toucher une fois après l'installation.

**Réglages Android / LineageOS :**

- **Protection de la batterie :** Paramètres → Batterie → limiter la charge à **80 %**.
- **Gestion de l'énergie :** Paramètres → Applications → Termux et Termux:Boot → batterie **Sans restriction**.
- **Démarrage automatique :** Paramètres → Applications → Termux et Termux:Boot → « Superposer aux autres applis » sur **Autoriser**.
- **Verrouillage de l'écran :** Paramètres → Sécurité → verrouillage **Aucun**, pour que le téléphone soit déverrouillé dès le redémarrage.

## 2. Installer le proxy et le tableau de bord dans Termux

Dans Termux, saisir :

```bash
pkg update && pkg upgrade -y
pkg install python unzip curl -y
curl -L https://github.com/surfer1264/Zendure-Stuff/archive/refs/heads/main.zip -o zendure.zip
unzip zendure.zip -d ~/zendure
```

Le proxy se trouve ensuite dans `~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK`. Il n'a besoin que de Python, d'aucun autre paquet.

> **Complément :** Crée un dossier à part pour la configuration et le planning :
>
> ```bash
> mkdir -p ~/zendure-daten
> ```
>
> Sans lui, le proxy enregistre l'adresse du Shelly, les clés cloud, le planning et l'état du calibrage à côté du script – donc dans `~/zendure`. La mise à jour de l'étape 5 supprime ce dossier et tout serait perdu. Le script de démarrage ci-dessous indique le dossier à part au proxy avec `ZENDURE_DATA_DIR`.

## 3. Démarrage automatique après un redémarrage (Termux:Boot)

Créer un script de démarrage avec wake-lock. Le wake-lock garde le processeur et le Wi-Fi actifs :

```bash
mkdir -p ~/.termux/boot
cat << 'EOF' > ~/.termux/boot/start-zendure.sh
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
sleep 15
export ZENDURE_DATA_DIR=~/zendure-daten
cd ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK
python zendure_proxy.py -q --no-browser > ~/zendure.log 2>&1 &
EOF
chmod +x ~/.termux/boot/start-zendure.sh
```

> **Complément :** La ligne `export ZENDURE_DATA_DIR=…` et les options `-q --no-browser` sont nouvelles par rapport à l'original. `-q` supprime le journal d'accès pour que `~/zendure.log` ne grossisse pas. Le message de démarrage, les erreurs et le planning y restent. `--no-browser` n'essaie pas d'ouvrir un navigateur sur le téléphone. Plus de détails sous [Options de démarrage](dashboard_FR.md#options-de-démarrage).

**Commandes utiles :**

- Afficher le journal : `cat ~/zendure.log`
- Démarrer à la main : `sh ~/.termux/boot/start-zendure.sh`
- Arrêter : `pkill -f zendure_proxy.py`

## 4. Fritz!Box et accès depuis l'extérieur

1. **Adresse fixe :** Sur `http://fritz.box`, sous Réseau domestique → Réseau → le téléphone, activer **« Toujours attribuer la même adresse IPv4 à cet appareil »**.
2. **Appareils Wi-Fi entre eux :** Sous Wi-Fi → Sécurité → Autres paramètres de sécurité, cocher **« Les appareils Wi-Fi actifs affichés ci-dessous peuvent communiquer entre eux »**.
3. **VPN WireGuard :** Sous Internet → Partages → VPN (WireGuard), créer une connexion pour un appareil et scanner le code QR avec l'application WireGuard de ton propre téléphone.
4. **Ouvrir** – à la maison et via le VPN : `http://<adresse-du-téléphone>:8000/`. Dans le navigateur du téléphone, l'ajouter à l'écran d'accueil comme icône d'application. À la première visite, configurer comme sous [Lancer comme processus Python](dashboard_FR.md#lancer-comme-processus-python), étape 4.

> **Complément :** Ne pas ouvrir le port 8000 vers Internet par une redirection de port. Le proxy n'a pas d'identification. Depuis l'extérieur, y accéder uniquement par le VPN.

## 5. Mises à jour

Quand une nouvelle version paraît, ces commandes dans Termux suffisent :

```bash
pkill -f zendure_proxy.py
rm -rf ~/zendure ~/zendure.zip
curl -L https://github.com/surfer1264/Zendure-Stuff/archive/refs/heads/main.zip -o zendure.zip
unzip zendure.zip -d ~/zendure
sh ~/.termux/boot/start-zendure.sh
```

> **Complément :** La configuration, le planning et l'état du calibrage sont conservés, car ils se trouvent dans `~/zendure-daten` (étape 2).
>
> **Déjà configuré sans `~/zendure-daten` ?** Avant la première mise à jour, copier les fichiers dans le dossier à part et adapter le script de démarrage comme à l'étape 3 :
>
> ```bash
> mkdir -p ~/zendure-daten
> cp ~/zendure/Zendure-Stuff-main/shelly_script/zendash_watch_API_ZenSDK/zendure_*.json ~/zendure-daten/
> ```
>
> Ensuite, le message de démarrage dans le journal est le contrôle le plus rapide : il indique les versions, et le tableau de bord ne redemande pas l'adresse du Shelly.
