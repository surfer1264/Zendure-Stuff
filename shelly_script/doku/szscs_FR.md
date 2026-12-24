<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](szscs.md) · [:gb: English](szscs_EN.md) · :fr: **Français**

# Simple Zendure Shelly Cloudless System

<img width="1000" alt="image" src="https://github.com/user-attachments/assets/0267db3d-7941-472e-87de-e134ada66dea" />

* Tu as **un** ou **plusieurs** SolarFlow (SF800 ou plus récent, compatible zenSDK) ?
* Tu as un Shelly Pro 3EM ou un autre compteur intelligent avec une interface locale ?
* Tu veux une régulation locale – sans cloud ?
* Tu veux peu d'effort et quelque chose qui fonctionne tout simplement ?
* Home Assistant & co. ne sont pas (encore) une option pour toi ?

_Principe_ : **Installer** – **Lancer** – **Oublier**

🎉 TU Y ES 🎉

<img width="400" alt="Shelly Suite : fonctions, plateformes, Shelly et batteries en un coup d'œil" src="../img/shelly-suite_FR.svg" />

## Trois fonctions sur deux Shelly – sans cloud

Le **Shelly Controller** assure la régulation, le **Shelly Dashboard** l'API zenDash et le watchdog – chaque fonction pouvant y être désactivée séparément. Quel script va où et comment les éléments interagissent : [Comment les éléments fonctionnent ensemble](architektur_FR.md).

### 1. Le Controller – la régulation

* régule sur une **consigne** (par ex. 0 W de soutirage réseau)
* avec **hystérésis** et **amortissement**, pour éviter les oscillations
* **charge & décharge**, réparties sur tous les SolarFlow
* réglages modifiables en fonctionnement (KVS) – depuis le tableau de bord ou par ex. depuis Home Assistant

📖 [Premiers pas](../Controller/readme_FR.md) · [Au quotidien](../Controller/benutzerdoku.md) (en allemand) · [Tous les détails](../Controller/gesamtdoku.md) (en allemand)

### 2. Le tableau de bord – la vue d'ensemble

* **affichage en direct** de la puissance réseau, du niveau de charge et de la puissance de chaque SolarFlow
* **intervenir :** consigne, réserve (minSoc), autoriser décharge/charge, puissance de décharge fixe
* **charge manuelle avec arrêt automatique** – dès que la batterie est pleine, le SolarFlow repasse de lui-même en régulation (même quand le tableau de bord est fermé)
* **« 100 % : il y a N jours »** – indique quand chaque batterie a été pleine pour la dernière fois
* en allemand, anglais et français, sur PC, tablette ou téléphone

Le tableau de bord est une page web qui passe par un petit **proxy** – sous forme de programme prêt à l'emploi pour Windows et Mac (voir [Téléchargements](#téléchargements)), de script Python, sur un Synology ou comme application dans Home Assistant.

📖 [Installer et utiliser le tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md)

### 3. Le watchdog – les notifications

* **résumé du matin et du soir** avec niveau de charge, température et tension des cellules
* notification quand une **batterie est pleine**
* **alerte** quand une tension de cellule est trop basse ou la température trop élevée
* notification quand un SolarFlow est **injoignable** – et fin d'alerte dès qu'il est de retour
* avertissement quand une batterie **n'a pas été pleine depuis 20 jours**
* envoi par **Signal**, **WhatsApp** ou **webhook** ; réglable pour chaque SolarFlow s'il doit être surveillé

📖 [API zenDash + watchdog](../zendash_watch_API_ZenSDK/readme_FR.md)

## En plus dans le proxy du tableau de bord – automatisme et analyse

Ces parties tournent dans le proxy du tableau de bord, pas sur les Shelly. Pour qu'elles commutent et enregistrent sans toi, le proxy doit tourner **24 h/24**, p. ex. comme app Home Assistant ou sur un Synology ([ce qui doit tourner 24 h/24](architektur_FR.md#ce-qui-doit-tourner-24-h24)).

### 4. Le planning – l'automatisme

* **Fenêtres de charge et de décharge** selon l'heure, aussi liées au lever et au coucher du soleil
* **Réserve (minSoc) par mois** – p. ex. plus en hiver qu'en été
* **Calibrage auto** – charge une batterie à 100 % si elle n'a pas été pleine depuis trop longtemps
* **Réveil par grand froid** – charge brièvement depuis le réseau une batterie en protection contre le froid, pour qu'elle se remette à chauffer

📖 [Planning](../zendash_watch_API_ZenSDK/dashboard_zeitplan_FR.md)

### 5. Le prix de l'électricité – quand ça vaut le coup

* récupère les **prix de bourse** (day-ahead) et montre quand charger, décharger ou attendre est rentable
* **Essai** à suivre ; il ne commute lui-même qu'avec « Commuter » (désactivé par défaut, expérimental)

📖 [Prix de l'électricité](../zendash_watch_API_ZenSDK/dashboard_strompreis_FR.md)

### 6. Les statistiques – la qualité de régulation

* **Statistiques du rapport :** enregistre le journal du Controller et crée chaque nuit un rapport sur la qualité de régulation
* **Historique** sur demande dans [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md) ou [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md) (allemand)

📖 [Statistiques du rapport](../zendash_watch_API_ZenSDK/dashboard_FR.md#statistiques-du-rapport)

## 👉 Pour commencer

Télécharger l'assistant, répondre aux questions, charger – en 10 minutes ta régulation tourne. Les trois étapes sont sur la **[page d'accueil](../readme_FR.md#-commencer-ici)**, les instructions détaillées dans le **[configurateur](../Multiconfigurator/readme_FR.md)**.

## Ce qu'il te faut

Deux Shelly (idéalement l'un d'eux est un **Shelly Pro 3EM**, qui mesure aussi la puissance réseau), un compteur intelligent et des SolarFlow compatibles zenSDK dans le même réseau. Les SolarFlow doivent être retirés du **HEMS** dans l'application Zendure. Tous les détails : **[Prérequis et appareils compatibles](kompatible_geraete_FR.md)**.

## Téléchargements

Tous les programmes avec leur guide, aussi pour Synology, Home Assistant et Python : **[Téléchargements](downloads_FR.md)**.

## Mise à jour

Lance l'assistant local, choisis **« Mettre à jour »** – tes réglages sont conservés. Ce qu'il faut mettre à jour d'autre et si les versions vont ensemble : **[Mise à jour](update_FR.md)**.

---

**Attention :** le configurateur ne remplace pas la lecture de la documentation – surtout pour les paramètres de régulation.

## Conclusion

* Tout en local
* aucun cloud
* plus d'excuses : « Mon système ne marche pas, le cloud est encore en panne »
* pour tous les hubs avec zenSDK
