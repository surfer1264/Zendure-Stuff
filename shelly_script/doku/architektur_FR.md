<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](architektur.md) · [:gb: English](architektur_EN.md) · :fr: **Français**

# Comment les éléments fonctionnent ensemble

La suite distingue sept domaines – chacun a sa propre couleur dans le schéma :

| Couleur | Domaine | Ce qui en fait partie |
|---|---|---|
| Ambre | **Matériel piloté** | vos batteries Zendure |
| Bleu | **Matériel de fonctionnement** | Shelly 1, Shelly 2, compteur |
| Turquoise | **Logiciel de fonctionnement** | script Controller, script zendash_watch |
| Rose | **Logiciel de planning** | planning dans le proxy : fenêtres de charge et décharge, réserve minSoc, calibrage auto, réveil par grand froid ; prix de l'électricité avec plan de prix (commutation désactivée par défaut) |
| Violet | **Logiciel de pilotage** | tableau de bord, proxy |
| Blanc, cadre gris | **Systèmes tiers** (en option, hors de la suite) | Home Assistant, statistiques (ThingSpeak, ThingsBoard), notifications (Signal, WhatsApp, webhook) |
| Gris | **Logiciel d'installation** | Configurator avec assistant local, `auto_update.py` |
| Vert | **Logiciel d'analyse** | Script Poller, analyse des logs, statistiques du rapport dans le proxy, simplemon |

La régulation n'a besoin que de l'ambre, du bleu et du turquoise. Le violet relève du confort et peut tomber en panne. Le rose commute selon l'heure et le prix sans vous – pour cela, le proxy doit tourner **24 h/24**, voir [Ce qui doit tourner 24 h/24](#ce-qui-doit-tourner-24-h24). Le gris ne sert qu'à l'installation et aux mises à jour, le vert seulement au dépannage. Tout tourne dans votre réseau local – aucun cloud n'est nécessaire.

Le cadre pointillé montre que la page du tableau de bord, le proxy, le planning et les statistiques du rapport sont **un seul programme**. Par son serveur web, il fait partie du pilotage ; par le planning, de l'automatisme ; par les statistiques du rapport, de l'analyse. L'étiquette « aussi en exécutable et appli HA » marque les deux programmes qui existent, en plus de Python, comme exécutable prêt à l'emploi (Windows, Mac) et comme application Home Assistant – voir [Home Assistant](#home-assistant).

![Architecture de la Shelly Suite](../img/architektur_FR.svg)

## Ce qui doit tourner 24 h/24

Le planning, le plan de prix et les statistiques tournent dans le **proxy du tableau de bord**, pas sur les Shelly. Ils ne fonctionnent que tant que le proxy tourne. Si vous utilisez l'un d'eux, il vous faut **du matériel qui tourne 24 h/24** : Home Assistant (application), NAS, Raspberry Pi ou un [vieux téléphone Android](../zendash_watch_API_ZenSDK/termux_FR.md). Un PC ou un portable éteint ou en veille la nuit ne suffit pas.

| Module | tourne sur | quand l'appareil est éteint |
|---|---|---|
| **Planning** (fenêtres, réserve minSoc, calibrage auto, réveil par grand froid) | proxy | ne commute plus, le dernier état écrit reste, p. ex. « décharge bloquée » |
| **Prix de l'électricité avec plan de prix** | proxy | pas de nouveaux prix, pas de décisions, trous dans l'essai à blanc. Avec « Commuter » activé : comme le planning |
| **Statistiques cloud** (ThingSpeak, ThingsBoard) | proxy | pas de mesures, trous dans l'historique |
| **Statistiques du rapport** | proxy | trous dans le journal, les jours incomplets manquent dans le rapport |
| Régulation, watchdog, notifications | Shelly | continuent, sans proxy |

Seulement consulter et utiliser le tableau de bord fonctionne aussi avec un proxy qui ne tourne que de temps en temps, p. ex. en EXE sur le PC.

## Matériel piloté : les batteries

Vos batteries Zendure disposent d'une interface locale intégrée, le **zenSDK**. Les scripts s'adressent directement à elle via son adresse IP :

- `/properties/report` renvoie l'état de charge, les puissances, la tension des cellules, la température et des limites comme `minSoc`.
- `/properties/write` reçoit les consignes, par ex. charger ou décharger et avec combien de watts. Le Controller utilise `smartMode: 1` afin que les consignes fréquentes ne soient pas écrites dans la mémoire flash de l'appareil.

Les batteries n'ont pas besoin d'Internet pour fonctionner. Vous pouvez leur bloquer l'accès dans votre routeur.

## Matériel de fonctionnement : Shelly et compteur

**Compteur** – Le Controller doit savoir combien d'énergie est prélevée sur le réseau ou injectée. Le plus simple est un **Shelly Pro 3EM** – compteur et Shelly 1 sont alors le même appareil. Sinon, un autre compteur intelligent est lu via le réseau (`http_json`), voir [Controller](../Controller/readme_FR.md).

**Shelly 1 (Shelly contrôleur)** – héberge le script Controller et ses réglages (KVS).

**Shelly 2 (Shelly tableau de bord)** – héberge le script zendash_watch.

**Un seul script** tourne sur chaque Shelly. Les Shelly disposent de peu de mémoire pour les scripts ; deux scripts sur un même appareil peuvent se faire planter mutuellement. C'est pourquoi il y a toujours deux Shelly.

Conseil : attribuez des adresses IP fixes aux batteries et aux Shelly dans votre routeur.

### Deux variantes

**Avec un Shelly Pro 3EM** – Le Pro 3EM est à la fois compteur et Shelly 1. On y ajoute le Shelly 2.

<img width="350" alt="IMG_1246" src="https://github.com/user-attachments/assets/c8821089-7e87-437f-ad29-6715f1554cfb" />

**Avec un autre compteur intelligent** – Le Shelly 1 est un Shelly quelconque qui lit le compteur via le réseau. On y ajoute le Shelly 2 – là aussi, deux Shelly donc.

<img width="600" alt="IMG_1247" src="https://github.com/user-attachments/assets/4758a842-f361-47d7-8260-c23fc1ae1bde" />

## Logiciel de fonctionnement : deux scripts

Le **script Controller** (sur le Shelly 1) régule. Toutes les quelques secondes, il lit la puissance réseau sur le compteur et répartit charge et décharge entre vos batteries, de sorte que le moins possible soit injecté ou prélevé. Il fonctionne de manière totalement autonome.

**KVS** – Les réglages que vous modifiez en fonctionnement (consigne, réserve, décharge autorisée …) sont stockés dans le KVS du Shelly 1. Le script Controller les lit à chaque cycle de régulation – les modifications prennent donc effet en quelques secondes, sans redémarrage. Le KVS est le seul point par lequel le pilotage et le planning agissent sur la régulation.

Le **script zendash_watch** (sur le Shelly 2) affiche et surveille. Il lit les reports des batteries, fournit les données du tableau de bord et écrit les modifications faites dans le tableau de bord dans le KVS du Controller (`KVS.Set`). En tant que watchdog, il surveille vos batteries et signale batterie pleine, surchauffe, sous-tension ou panne. Si la tension des cellules passe sous le seuil, il bloque en plus la décharge.

## Logiciel de planning

Le **[planning](../zendash_watch_API_ZenSDK/dashboard_FR.md#planning)** fait partie du proxy du tableau de bord (`zeitplan.py`). Il commute selon l'heure, sans que personne n'ait le tableau de bord ouvert :

- **Fenêtres de charge et de décharge** – par fenêtre : injection zéro, décharge à puissance fixe, charge depuis le réseau ou bloqué ; hors fenêtres : bloqué ou injection zéro.
- **Réserve minSoc par mois** – p. ex. plus de réserve en hiver qu'en été.
- **Calibrage auto** – charge un appareil à 100 % s'il n'a pas été plein depuis trop longtemps.
- **Réveil par grand froid** – charge brièvement depuis le réseau un appareil en protection contre le froid, pour qu'il se remette à chauffer.
- **[Prix de l'électricité avec plan de prix](../zendash_watch_API_ZenSDK/dashboard_FR.md#prix-de-lélectricité)** (`preise.py`) – récupère les prix de bourse et détermine quand charger, décharger ou attendre est rentable. Avec « Commuter » (désactivé par défaut), le planning l'applique et ses fenêtres sont suspendues.

Le planning n'écrit jamais directement sur les Shelly ou les batteries. Via le script zendash_watch (`kvs_set_api`), il règle les mêmes valeurs KVS que vous modifiez dans le tableau de bord. Il nécessite le watchdog et ne commute que les appareils surveillés (`watch: true`).

**Important :** le planning et le plan de prix tournent dans le proxy, pas sur les Shelly. Si le proxy est arrêté, le dernier état écrit reste – p. ex. « décharge bloquée » ou une charge depuis le réseau qui ne s'arrête alors qu'à 100 %. Si vous utilisez le planning ou le plan de prix, faites tourner le proxy 24 h/24 sur du matériel toujours allumé (application Home Assistant, NAS, Raspberry Pi ou [vieux téléphone Android](../zendash_watch_API_ZenSDK/termux_FR.md)).

## Logiciel de pilotage

**Proxy du tableau de bord** – un petit programme sur PC, Mac, Raspberry Pi, NAS, téléphone Android ou en tant qu'application Home Assistant. Il fournit le [tableau de bord](../zendash_watch_API_ZenSDK/dashboard_FR.md) et transmet ses requêtes au script zendash_watch. Le navigateur ne communique donc jamais directement avec les Shelly. Le planning, l'envoi des statistiques et l'affichage du rapport d'analyse tournent dans le même programme.

**Tableau de bord (SMDC)** – la page web dans le navigateur ou en application sur l'écran d'accueil du téléphone : valeurs en direct, consigne, réserve, charge manuelle.

## Systèmes tiers (en option)

La suite ne fournit pas ces services. Vous les apportez vous-même, ils ne sont pas nécessaires.

**Notifications** – Le script zendash_watch envoie les alertes par Signal, WhatsApp ou webhook.

**Statistiques cloud (option)** – Sur demande, le proxy envoie chaque minute les mesures à [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md) et/ou [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md) (allemand) – y compris auto-hébergé dans votre réseau local. Seules des mesures sont transmises, aucun nom, adresse ou numéro de série. Si aucun envoi n'est activé, le proxy n'interroge rien. Pour un historique sans trous, il doit tourner 24 h/24 (Home Assistant, NAS, Raspberry Pi).

**Home Assistant · REST (option)** – Home Assistant lui-même lit et écrit directement le KVS du Controller via REST (`KVS.GetMany`, `KVS.Set`). Vous pouvez ainsi piloter consigne, réserve, etc. depuis vos propres automatisations. Cela n'a rien à voir avec les deux applications HA, voir [Home Assistant](#home-assistant).

## Logiciel d'installation

Le **[Configurator](../Multiconfigurator/readme_FR.md)** avec l'assistant local tourne sur votre ordinateur (EXE, Python ou application Home Assistant). Il vérifie la mémoire libre des Shelly, crée les réglages, télécharge les scripts depuis GitHub et les installe sur les deux Shelly. Pour les mises à jour, il compare les versions présentes sur les Shelly avec les versions actuelles sur GitHub. Il n'est pas nécessaire au quotidien.

- **Installer sur cet ordinateur** – rassemble Configurator, proxy du tableau de bord, Script Poller et analyse des logs dans un dossier, avec des fichiers de démarrage.
- **[`auto_update.py`](../Multiconfigurator/readme_FR.md#9-mise-à-jour-automatique-auto_updatepy)** – fait la même chose que « Mettre à jour », mais sans navigateur, p. ex. chaque semaine via le planificateur de tâches ou cron. Avec `--suite`, l'installation sur l'ordinateur est aussi mise à jour.

## Logiciel d'analyse

La régulation n'a pas besoin de ces outils. Ils aident au dépannage et au réglage fin.

- **[Script Poller](../Script_poller/readme.md)** (allemand) – mesure la mémoire et le CPU des scripts Shelly et enregistre leur log pendant des heures. Les enregistrements courts jusqu'à 15 minutes se font aussi avec le Configurator.
- **[Analyse des logs](../stat/auswertung/readme.md)** (allemand) – analyse statistique des logs du Controller (qualité de régulation). Le proxy affiche le rapport sous `/bericht_zendure`.
- **[Statistiques du rapport](../zendash_watch_API_ZenSDK/dashboard_FR.md#statistiques-du-rapport)** – partie du proxy du tableau de bord (`statistik.py`), donc aussi dans l'exécutable et l'appli HA. Enregistre le journal du Controller via WebSocket et crée chaque nuit le rapport avec l'analyse des logs. Un interrupteur, aucun réglage.
- **[simplemon](../simplemon/readme.md)** (allemand) – logger autonome : lit les batteries directement via zenSDK et écrit dans une base de données, un CSV ou ThingsBoard. Ne nécessite aucun Shelly et ne pilote rien.

## Home Assistant

Home Assistant joue deux rôles distincts dans la suite.

![Home Assistant dans la Shelly Suite](../img/architektur_ha_FR.svg)

**Comme plateforme pour deux applications** – l'usage principal. Chaque application regroupe ce qui tourne sinon séparément sur le PC :

| Application | contient | fonctionne |
|---|---|---|
| **[Zendure Dashboard Proxy](../zendash_watch_API_ZenSDK/dashboard_FR.md#en-tant-quapp-dans-home-assistant)** | page du tableau de bord et proxy en un, plus planning, envoi des statistiques et statistiques du rapport | en permanence (démarrage automatique) – le planning est ainsi assuré |
| **[Zendure Multi-Configurator](../Multiconfigurator/readme_FR.md#6-app-home-assistant)** | page du Configurator et assistant en un | seulement au besoin ; l'arrêter ensuite, les scripts continuent de tourner |

Vous ouvrez les deux via **« Ouvrir l'interface web »** dans Home Assistant (Ingress) – dans le navigateur ou dans l'appli HA Companion, avec la connexion Home Assistant. Les ports 8000 et 8787 ne sont pas nécessaires pour cela. Le port 8787 du Configurator est fermé exprès : sans connexion HA, n'importe qui dans le réseau local pourrait sinon écrire des scripts sur les Shelly.

**Via REST sur le KVS** – indépendamment de cela. Home Assistant lui-même lit et écrit le KVS du Controller avec des commandes REST, p. ex. dans vos automatisations. Aucune des deux applications n'est nécessaire pour cela.

## Que se passe-t-il en cas de panne ?

| En panne … | Domaine | Conséquence |
|---|---|---|
| Proxy ou PC | pilotage, planning | Pas de tableau de bord, pas de statistiques, pas de plan de prix. Le planning ne commute plus, le dernier état reste. **La régulation continue.** |
| Internet | – | Pas de statistiques, pas de notifications Signal/WhatsApp. Régulation et tableau de bord continuent. |
| Shelly 2 (zendash_watch) | fonctionnement | Pas de tableau de bord, pas de notifications, pas de planning. **La régulation continue.** |
| Une batterie | piloté | Le Controller continue avec les autres, le watchdog signale la panne. |
| Shelly 1 (Controller) | fonctionnement | Plus de régulation. Tableau de bord et planning ne peuvent plus modifier les réglages. |

## Pour aller plus loin

- [Ce que fait la suite](szscs_FR.md)
- [Controller](../Controller/readme_FR.md)
- [zenDash API + Watchdog](../zendash_watch_API_ZenSDK/readme_FR.md) · [Référence API](../zendash_watch_API_ZenSDK/API.md) (allemand)
- [Appareils compatibles](kompatible_geraete_FR.md) · [Besoins en mémoire](zendash_speichermodell.md) (allemand)
