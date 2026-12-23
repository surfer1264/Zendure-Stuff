<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](install_windows.md) · [:gb: English](install_windows_EN.md) · :fr: **Français**

# Windows

[← retour à l'installation](installation_FR.md) · [Téléchargements](downloads_FR.md)

Pour Windows, l'assistant local et le proxy du tableau de bord existent en programmes prêts à l'emploi (EXE), sans Python et sans installation.

## Assistant local avec configurateur

1. Télécharger le fichier : [Installer_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc.exe) (64 bits, convient à presque tous les PC) ou [Installer_smdc-x86.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Installer_smdc-x86.exe) (seulement les anciens Windows 32 bits).
2. Lancer par **double-clic**. Le fichier n'est pas signé, Windows avertit avec « Windows a protégé votre ordinateur » : **« Informations complémentaires » → « Exécuter quand même »**.
3. Le navigateur ouvre le configurateur sous `http://127.0.0.1:8787`. Continuer avec [Installer les scripts sur les Shelly](shellys_einrichten_FR.md).

Bon à savoir :

- La fenêtre de l'assistant reste ouverte pendant l'installation ou la mise à jour. Pour arrêter : fermer la fenêtre ou `Ctrl+C`.
- L'assistant n'est joignable que depuis cet ordinateur, pas depuis le réseau.
- Après un chargement, il ne retient que les **adresses IP** des deux Shelly. Les mots de passe des Shelly restent seulement en mémoire jusqu'à sa fermeture.

## Proxy du tableau de bord

1. Télécharger le fichier : [Dashboard_smdc.exe](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe).
2. Le placer dans un **dossier à lui avec droit d'écriture**, p. ex. `C:\Users\<nom>\zendure\` – pas sous `C:\Program Files`.
3. Lancer par **double-clic**, SmartScreen comme ci-dessus. Garder la fenêtre de console ouverte.
4. Pare-feu Windows au premier lancement : **« Autoriser l'accès »** (réseau privé). Le tableau de bord est alors joignable aussi depuis le téléphone.
5. Le navigateur ouvre la page de configuration : continuer avec [Configurer le tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md#configurer).

Pour arrêter : fermer la fenêtre de console ou `Ctrl+C`. Les options de démarrage comme `-q` (silencieux) fonctionnent quand tu lances le programme depuis une console : [Options de démarrage](../zendash_watch_API_ZenSDK/dashboard_FR.md#options-de-démarrage).

Pour le planning, le prix de l'électricité et les statistiques, le proxy doit tourner 24 h/24. Si le PC n'est pas toujours allumé, utilise un autre appareil : [Installation → Ce qui doit tourner et quand](installation_FR.md#ce-qui-doit-tourner-et-quand).

## Sans l'EXE

Si tu préfères Python ou les mises à jour automatiques : choisir **« Installer sur cet ordinateur »** dans l'assistant local, voir [Python](install_python_FR.md). Vérifier le téléchargement : [Téléchargements](downloads_FR.md#vérifier-le-téléchargement).
