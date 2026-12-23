<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](begriffe.md) · [:gb: English](begriffe_EN.md) · :fr: **Français**

# Termes

[← retour à la page d'accueil](../readme_FR.md) · [Ce que fait la suite](szscs_FR.md)

Les mots qui veulent dire la même chose dans toute la documentation.

## Appareils et programmes

| Terme | Signification |
|---|---|
| **Batterie** | ton appareil Zendure (SolarFlow 800, SolarFlow 2400 Pro …), piloté via **zenSDK**, l'interface locale des appareils |
| **Pack de batterie** | une batterie sur l'appareil ; un appareil peut en avoir plusieurs |
| **Shelly contrôleur** | le Shelly sur lequel tourne le Controller, idéalement un Shelly Pro 3EM |
| **Shelly du tableau de bord** | le deuxième Shelly, sur lequel tourne l'API zenDash + watchdog |
| **Controller** | le script de régulation `zerooutput_multi_kvs` |
| **API zenDash + watchdog** | le script `zendash_watch` sur le Shelly du tableau de bord : fournit les données du tableau de bord et signale batterie pleine, surchauffe, sous-tension ou pannes |
| **Compteur intelligent** | mesure la puissance réseau, p. ex. un Shelly Pro 3EM |
| **Assistant local** | petit programme pour ton ordinateur qui lance le configurateur et charge les scripts sur les Shelly |
| **Configurateur** | la page dans le navigateur qui demande tous les réglages et crée les scripts |
| **Proxy du tableau de bord** | programme sur PC, NAS ou Home Assistant qui fournit le tableau de bord ; le planning, le prix de l'électricité et les statistiques y tournent aussi |
| **KVS** | stockage dans le Shelly pour les réglages que tu modifies en cours de fonctionnement (p. ex. depuis le tableau de bord). Agit en quelques secondes, sans redémarrage |

## Régulation et réglages

| Terme | Signification |
|---|---|
| **Injection zéro** | le Controller maintient la puissance réseau proche de 0 W : ne rien prendre au réseau, ne rien injecter inutilement |
| **Consigne** (`setpoint`) | la valeur réseau visée, en général 0 W |
| **Réserve** (`minSoc`) | la décharge s'arrête au plus tard à ce niveau de charge |
| **Limite de charge** (`maxSoc`) | la charge s'arrête au plus tard à ce niveau de charge |
| **SoC** | niveau de charge en pour cent |
| **HEMS** | gestion de l'énergie dans l'application Zendure. Les batteries doivent en être **retirées**, sinon le cloud interfère |

## Protection et automatisme

| Terme | Signification |
|---|---|
| **Blocage de décharge en sous-tension** | le watchdog bloque la décharge quand une cellule passe sous le seuil d'alerte et la libère après récupération ([plus](../zendash_watch_API_ZenSDK/readme_FR.md#blocage-de-la-décharge-en-cas-de-sous-tension)) |
| **Protection contre le froid** | état de protection par temps froid : dès le gel, l'appareil signale une erreur (`is_error`) et y reste jusqu'à ce que les packs soient de nouveau chauds. La suite la reconnaît à l'erreur associée à un pack sous 10 °C. Certains appareils n'acceptent alors pas l'énergie solaire |
| **Réveil par grand froid** | le planning charge brièvement depuis le réseau un appareil en protection contre le froid, pour qu'il se remette à chauffer ([plus](../zendash_watch_API_ZenSDK/dashboard_FR.md#planning)) |
| **Calibrage auto** | le planning charge une batterie à 100 % si elle n'a pas été pleine depuis trop longtemps ([plus](../zendash_watch_API_ZenSDK/dashboard_FR.md#planning)) |
| **Calibrage du SoC** | pas la même chose : le firmware de la batterie recale lui-même son niveau de charge (`socStatus` = 1). Pendant ce temps, le Controller retire l'appareil de la répartition |
