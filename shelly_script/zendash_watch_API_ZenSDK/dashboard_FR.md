<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](dashboard.md) · [:gb: English](dashboard_EN.md) · :fr: **Français**

# Installer et utiliser le tableau de bord

[← retour à zenDash API + Watchdog](readme_FR.md)

Le tableau de bord affiche en direct le soutirage réseau, l'état de charge et la puissance des batteries. Il permet aussi de modifier les réglages du Controller et de charger une batterie manuellement depuis le réseau.

<img width="800" alt="image" src="https://github.com/user-attachments/assets/b6a8b3ed-5828-4f12-9628-eee2a1e03df8" />

🎬 **Vidéo :** [Le tableau de bord en action](../videos/suite_dashboard.mp4) (1¼ min, en allemand) · [toutes les vidéos](../doku/videos.md)

## Comment tout cela s'articule

Le firmware du Shelly refuse les requêtes venant d'une page web étrangère. Un **proxy** tourne donc dans le réseau domestique : il fournit la page du tableau de bord et interroge le Shelly à sa place.

```text
Navigateur  ──►  Proxy (PC/NAS/HA/Raspi)  ──►  Shelly tableau de bord (zenDash API)  ──►  Shelly Controller (KVS)
```

!!! danger "❗ Pour le planning et ThingSpeak/ThingsBoard, le proxy doit TOUJOURS tourner"
    Le **planning** (plages de charge et de décharge, calibrage automatique, réserve minSoc, réveil par grand froid) et l'envoi vers **ThingSpeak/ThingsBoard** tournent dans le proxy, pas sur les Shelly.

    **Si le proxy est arrêté, le planning ne commute plus.** Le dernier état écrit reste simplement en place – p. ex. « décharge bloquée » ou une charge sur le réseau qui ne s'arrête alors qu'à 100 %. Rien n'est envoyé pendant ce temps.

    Pour cela, faire tourner le proxy en permanence : comme [app Home Assistant](#en-tant-quapp-dans-home-assistant), sur un [Synology](#fonctionnement-permanent-sur-un-synology), un Raspberry Pi ou un [vieux téléphone Android](termux_FR.md). Pour le tableau de bord seul, il suffit de le lancer au besoin – la régulation (Controller) et les notifications (watchdog) tournent sur les Shelly sans le proxy.

## Utilisation

Le tableau de bord se trouve à l'adresse `http://<adresse-du-proxy>:8000/`.

### Organisation de la page

| Zone | Contenu |
| --- | --- |
| **En-tête** | point d'état avec l'heure et la date, à côté lever et coucher du soleil. **Cadenas**, menu **⚙ Affichage** |
| **Vue d'ensemble – Maintenant** | soutirage/injection réseau et puissance Solarflow (somme de toutes les batteries), chacun avec une courbe |
| **Vue d'ensemble – Régulation** | consigne, blocage de décharge et décharge fixe pour toutes les batteries |
| **Appareils / Flux d'énergie** | bascule entre les [cartes d'appareil](#carte-dappareil) et le [flux d'énergie](#flux-dénergie), à côté le bouton **Détails** |
| **Pied de page** | version, avis de mise à jour, erreurs de requête, **Aide**. **Plus ▾** affiche la configuration (IP/ID du script, ThingSpeak, ThingsBoard, rapport des journaux), l'historique et la dernière mise à jour |

**Point d'état :** vert = dernière requête (toutes les 4 s) réussie. Rouge avec « Problème de connexion » = au moins deux requêtes de suite ont échoué. Sur écran étroit, seul le point devient rouge ; un appui affiche l'explication.

**« ▾ Vue d'ensemble »** replie la vue d'ensemble. Repliée, elle affiche un résumé, p. ex. `Consigne 0 W · Réseau 12 W · Stockage 340 W`.

**Heures du soleil :** une fois par jour, le proxy lit la position dans la configuration du Shelly tableau de bord (`Sys.GetConfig`). Sans position sur le Shelly, l'affichage est masqué ; la saisir dans l'interface web du Shelly sous position/fuseau horaire. Masqué sur écran étroit.

### Verrouiller et déverrouiller

<img width="800" alt="image" src="https://github.com/user-attachments/assets/86987a45-4b82-4e8b-be50-9265ecce5c3d" />

La page démarre **verrouillée** et ne fait qu'afficher (« Affichage seul »). Le **cadenas** déverrouille les commandes. Après 60 s sans saisie et après chaque rechargement, elle se reverrouille.

### Menu « Affichage »

| Entrée | Effet |
| --- | --- |
| **Taille d'affichage** (A1–A3) | texte et commandes : Normale, Grande (par défaut), Très grande |
| **Mode jour/nuit** | passe entre **Automatique**, **Clair** et **Sombre** (à partir de 8.3.0). Automatique est la valeur par défaut : le tableau de bord suit le réglage de l'appareil, même page ouverte. Le moment du changement se règle sur l'appareil (iPhone, iPad et Mac : apparence « Automatique », Android : programmation du thème sombre). Le choix vaut par appareil et navigateur, aussi pour le planning, le prix de l'électricité et le diagnostic |
| **Langue** | DE → EN → FR. Par défaut : langue du navigateur |
| **Plein écran** | masque les barres du navigateur, seulement si le navigateur le permet |
| **Réinitialiser l'affichage** ↺ | taille, jour/nuit, détails, vue d'ensemble et arrière-plan par défaut. La langue est conservée |
| **Planning** | ouvre le [planning](#planning), seulement si le proxy le fournit |
| **Prix de l'électricité** | ouvre le [prix de l'électricité](#prix-de-lélectricité), seulement si le proxy le fournit |
| **Statistiques du rapport** | ouvre les [statistiques du rapport](#statistiques-du-rapport), seulement si le proxy les fournit (à partir de 8.10.0) |
| **Injection** | injection supplémentaire dans le flux d'énergie, voir [Injection dans le flux d'énergie](#injection-dans-le-flux-dénergie) |

Tous les réglages sauf **Injection** valent **par navigateur** et sont conservés après un rechargement. Le verrouillage n'est pas mémorisé.

### Raccourcis clavier

Pas pendant la saisie dans un champ, ni avec Ctrl, Alt ou Cmd.

| Touche | Effet |
| --- | --- |
| **Z** | ouvre le [planning](#planning) |
| **P** | ouvre le [prix de l’électricité](#prix-de-lélectricité), où **P** ramène au tableau de bord |
| **B** | ouvre le rapport de l’analyse des journaux (s’il existe), où **B** ramène au tableau de bord |
| **S** | ouvre les [statistiques du rapport](#statistiques-du-rapport) (si le proxy les propose), où **S** ramène au tableau de bord |
| **T** | **Détails** activés/désactivés |
| **O** | déplier/replier la **vue d'ensemble** |
| **H** | ouvre ce guide (aide) |
| **?** | affiche brièvement les raccourcis |
| **Échap** | ferme le menu « Affichage » |

### Carte d'appareil

La bascule **Appareils | Flux d'énergie** change de vue. Le bouton rond **Détails** (`</>`) à côté affiche les clés KVS (p. ex. `zdmc_setpoint`), les adresses IP et les codes bruts (`acMode`, `socLimit`, `gridReverse`). Les deux réglages valent par navigateur.

| Zone | Contenu |
| --- | --- |
| **En-tête** | nom, point en ligne, flamme quand le chauffage est actif (`heatState` = 1), flocon de neige tant que l'appareil est en protection contre le froid parce qu'une batterie est passée sous 0 °C (`is_error` = 1 et pack le plus froid sous 10 °C, à partir de zendash 4.8.0). État au raccordement AC : « injecte », « charge depuis le réseau », « hors réseau » (seulement sortie hors réseau ≥ 5 W), « veille » (le PV peut charger pendant ce temps). En cas de panne « injoignable » ou « obsolète » |
| **Puissance** | puissance au raccordement AC |
| **Barre de charge** | état de charge (SOC). Hachuré : sous la réserve (`minSoc`) et au-dessus de la limite de charge. En dessous la plage de travail, p. ex. `Plage 15–100 %`, et la part utilisable. À droite « 100 % : il y a N jours », un appui affiche la date ([Dernière charge complète](readme_FR.md#dernière-charge-complète)) |
| **Valeurs** | PV, batterie (+ charge, − décharge) et hors réseau. En dessous température et cellule la plus faible |
| **Remarques** | seulement les écarts : pleine ou vide bloquée, `socSet`/`minSoc` différents, export interdit, décharge bloquée, charge manuelle active, intégré à HEMS (dès 8.11.0, voir [HEMS](#hems)). Sinon « Aucune remarque ». À partir de 6.8.0 avec zendash 4.7.0, la raison s'affiche : « décharge désactivée · blocage tension / planning / à la main / externe (p. ex. Home Assistant) ». Si la cellule la plus faible passe sous le seuil d'alerte du watchdog (`minVoltWarn`), « cellule sous le seuil d'alerte » s'affiche en rouge, même si la décharge est autorisée |
| **Planning** | seulement avec un [planning](#planning) actif : état et prochain changement, p. ex. « Planning · bloqué jusqu'à 17:00 », en dessous une barre pour aujourd'hui (turquoise = injection zéro, orange = décharge fixe, bleu = charge, trait rouge = maintenant). Un appui ouvre le planning |
| **Réglages** | onglets **Régulation · Hors réseau · Charge**, seulement déverrouillé. « Hors réseau » seulement pour les appareils avec sortie hors réseau. Après le chargement de la page et après le déverrouillage, chaque carte est sur « Régulation » ; les brouillons non appliqués sont abandonnés |
| **Détails techniques** | valeurs brutes, seulement avec **Détails**. À partir de zendash_watch 4.9.0, aussi par pack « Batterie 1 », « Batterie 2 » … : valeur la plus chaude et cellule la plus faible. `outputHomePower` est la puissance vers la maison indiquée par l’appareil (à partir de 8.0.3). La puissance affichée sur la carte est en revanche calculée à partir du PV, de la batterie et du hors réseau. À partir de 8.2.0, cette valeur figure en dessous (« calculé ») : si les deux diffèrent durablement, la valeur est bloquée dans l’appareil |

### HEMS

À partir de 8.11.0, la carte d'appareil affiche la remarque **« Dans HEMS – Zendure régule aussi »** quand une batterie fait partie de HEMS dans l'app Zendure. HEMS régule alors en plus du contrôleur. Pour une régulation par le contrôleur, désactiver HEMS pour cette batterie dans l'app Zendure.

- Le proxy interroge pour cela la console locale de la batterie (firmware récent) : `POST http://<IP-batterie>/rpc` avec `{"method":"HEMS.GetLcnStatus"}`. Seul compte `sysState` : 0 = pas dans HEMS, toute autre valeur = dans HEMS.
- Il n'interroge que lorsque le tableau de bord est ouvert, au plus toutes les 5 minutes par batterie. La réponse fait environ 600 octets. Les Shelly ne sont pas concernés.
- Si une batterie ne répond pas ou si son firmware n'a pas encore de console, aucune remarque ne s'affiche.
- **Détails** montre toujours la ligne HEMS (à partir de 8.11.1) : la valeur brute, p. ex. `3 · HEMS_MASTER_LCN_METER_CTRL_SURPLUS · ID …`, « non interrogeable (firmware sans console locale) » ou `–` tant qu'il n'y a pas de données.
- Le **diagnostic** pour le support interroge chaque batterie à nouveau lors de sa création et écrit le résultat dans la section « HEMS » : dans HEMS ou non, firmware sans console, injoignable (à partir de 8.11.1). HEMS n'apparaît pas dans l'autocontrôle.

### Flux d'énergie

Affiche PV, appareil, batterie, maison, réseau et hors réseau. Les points suivent le sens du flux, plus rapides et plus épais avec plus de puissance. Réseau et maison couvrent toujours tous les appareils (maison = solde réseau + somme des sorties + [injection](#injection-dans-le-flux-dénergie)). Le hors réseau n'apparaît que si un appareil de la sélection a une prise hors réseau ; si elle est coupée, il est indiqué « prise désactivée ».

| Commande | Effet |
| --- | --- |
| **Choix de l'appareil** (en haut à gauche) | Total ou un seul appareil. S'il ne tient pas sur une ligne, il défile horizontalement. Mémorisé |
| **Arrière-plan** (bouton rond, en haut à droite) | passe de **Désactivé → Image → Animé**, l'icône montre l'état. Par défaut : Désactivé. Masqué sans position sur le Shelly |
| **Plein écran** (bouton à quatre coins) | téléphone et tablette en paysage uniquement : flux d'énergie sur tout l'écran. Quitter avec le même bouton, le geste retour ou en tournant en portrait |

**Arrière-plan :** soleil, lune et ciel suivent l'heure, la saison et la phase de la lune, calculés à partir du lever et du coucher du soleil. Si le PV produit nettement moins que les meilleurs jours des deux dernières semaines à la même heure, le ciel se voile. Selon le mois : neige (décembre–février), floraison (avril/mai), champ de blé (fin d'été), feuillage d'automne ; décalé d'une demi-année dans l'hémisphère sud. « Animé » fait passer les nuages et scintiller les étoiles, avec des étoiles filantes en plein été. En mode clair, le flux d'énergie prend les couleurs du mode sombre quand le ciel est sombre. Avec « réduire les animations » sur l'appareil, tout reste immobile.

**Plein écran :** l'écran reste allumé si le navigateur le permet (https uniquement, p. ex. Home Assistant). Sur iPhone, Safari garde ses barres ; en app sur l'écran d'accueil, non.

Sur écran étroit, le flux d'énergie défile latéralement.

#### Injection dans le flux d'énergie

Pour une autre injection dans le foyer (p. ex. centrale de balcon) mesurée par un Shelly. Sans elle, le flux d'énergie affiche une consommation de la maison trop basse de cette puissance. La régulation n'est pas concernée.

Configuration sous **Affichage → Injection** :

| Champ | Effet |
| --- | --- |
| **Interrupteur** | activé/désactivé, enregistre immédiatement |
| **Nom** | libellé du nœud, 24 caractères au plus |
| **Adresse IP Shelly 1 / 2** | jusqu'à deux Shelly, les valeurs s'additionnent |
| **Enregistrer** | interroge chaque adresse à titre de test. En cas d'erreur rien n'est enregistré et le message indique l'adresse. En cas de succès, la confirmation indique la puissance actuelle |

- Enregistré sur le proxy (`zendure_einspeisung_config.json`), valable pour tous les navigateurs.
- Le proxy n'interroge les Shelly que tant que quelqu'un regarde le flux d'énergie. Pris en charge : Plug/1PM/2PM (`Switch`, canal 0), PM Mini (`PM1`), EM (`EM1`, canal 0), Pro 3EM (`EM`, total), Gen1 (`/status`, 3EM en total). Pas de protection par mot de passe sur le Shelly.
- C'est la valeur absolue de la puissance qui compte ; sous 5 W, elle vaut 0.
- Le nœud n'apparaît que pour **Total**. Si un Shelly est hors ligne, il est indiqué « 1 sur 2 hors ligne » ; si tous le sont, le nœud devient gris et n'entre pas dans le calcul de la maison.

### Planning

Le proxy autorise et bloque la décharge selon l'heure et charge sur le réseau à heures fixes. On planifie des **plages de décharge** et des **plages de charge**. Ce qui s'applique en dehors des plages se choisit sous la liste des plages (**En dehors des plages**, à partir de 6.6.0) : **Bloqué** (par défaut, comme avant) ou **Injection zéro**. Un planning vaut pour tous les appareils. Les plages ne doivent pas se chevaucher, mais peuvent se suivre directement. Si charge et décharge se suivent directement (y compris l'injection zéro en dehors des plages), la première minute reste bloquée : à l'heure prévue, l'ancienne plage est terminée, une minute plus tard la nouvelle commence. Ainsi le proxy n'écrit jamais la fin et le début en même temps dans le KVS, et l'appareil change de sens en passant par la veille.

Mode par plage :

- **Injection zéro** – le régulateur suit le compteur.
- **Décharge fixe** – puissance fixe (`zdmc_dischargeFixed`), de `dischargeStartupPower` jusqu'à la somme des `maxOutput` de tous les appareils.
- **Charge** – sur le réseau, en option avec une **puissance** par appareil (à partir de 6.5.0, de 50 W au max) et **jusqu'à %** (1–99). Puissance vide = pleine puissance (`maxInputPower` par appareil) ; un appareil au `maxInputPower` plus bas charge à son maximum. « jusqu'à % » vide = jusqu'à la fin de la plage ou batterie pleine. Puissance et « jusqu'à % » sont côte à côte, l'explication en dessous.
- **Bloqué** (à partir de 6.6.0) – pas de décharge. Utile avec « En dehors des plages : injection zéro » pour définir des périodes bloquées.

**Heure solaire** (à partir de 8.0.0) : en haut du bloc **Plages**, tu choisis **Heures fixes** ou **Heure solaire**. Avec l'heure solaire, il y a exactement **une** plage qui commence ou se termine au lever ou au coucher du soleil, avec un **décalage** facultatif jusqu'à ±60 min (p. ex. « Coucher du soleil +30 min – Lever du soleil »). La plage suit le soleil au fil de l'année ; en dehors, le réglage **En dehors des plages** s'applique. Comme il n'y a que cette plage, rien ne peut se chevaucher.

- **Lendemain ou même jour :** la plage ne se termine le lendemain que si elle va du coucher (ou de 12:00) jusqu'au lever (ou jusqu'à 12:00), p. ex. « Coucher du soleil – Lever du soleil » ou « Coucher du soleil – 06:00 ». Tout le reste se termine le même jour, p. ex. « Coucher du soleil – 22:00 » ou « Lever du soleil – 08:00 » (à partir de 8.0.0).
- **Jours sans plage** (à partir de 8.0.0) : si, pour une plage du même jour, le début n'est pas avant la fin – par exemple parce que le soleil se couche après 22:00 en plein été –, il n'y a pas de plage ce jour-là. La liste des plages affiche alors « pas de plage aujourd'hui » et, pour la plage enregistrée, combien de jours par an et sur quelles périodes cela arrive, p. ex. « supprimée 37 jours par an : 07.06.–13.07. ».
- **Basculer** entre heures fixes et heure solaire supprime les plages existantes après confirmation.
- **Position :** les heures du soleil viennent de la position du Shelly (comme pour l'ajustement quotidien de la réserve). Sans position, l'heure solaire ne peut être ni choisie ni enregistrée. Si la position n'est pas lisible un moment, la dernière connue est utilisée. Si elle manque complètement (p. ex. après un redémarrage du proxy sans position dans le Shelly), 06:00 vaut pour le lever et 18:00 pour le coucher, chacun avec le décalage ; c'est indiqué une fois par jour dans le journal du proxy et sur `/zeitplan`.
- La liste des plages affiche les heures du jour, p. ex. « aujourd'hui 16:43–08:15 » ; le journal du proxy les indique une fois par jour (`[zeitplan] Sonnenfenster heute …`).

Ouverture via **Affichage → Planning**, la touche **Z** ou `http://<adresse-du-proxy>:8000/zeitplan`. Retour au tableau de bord avec **←** ou de nouveau **Z**.

**Prérequis :** watchdog actif dans le script zendash (`watchdog.enabled: true`). Seuls les appareils surveillés (`watch: true`) sont commutés.

| Zone | Contenu |
| --- | --- |
| **Planning actif** | planning activé/désactivé, les plages sont conservées |
| **Frise** | **une seule** pour tous les appareils (à partir de 8.1.0) : en haut ce que le planning prévoit en ce moment, puis les jours **lun à dim** (aujourd'hui souligné) et la frise (turquoise = injection zéro, orange = décharge fixe, bleu = charge, gris = bloqué, trait rouge = maintenant). Un appui sur un jour affiche son planning. Les mêmes horaires figurent en texte en dessous. La frise montre les modifications avant même l'enregistrement. Elle reste visible pendant le défilement tant que le bloc « Plages » est ouvert (à partir de 8.2.0, toujours en 8.1.0) |
| **Appareils** | par appareil l'état et l'interrupteur **suit le planning**. Les appareils qui ne suivent pas ne sont jamais commutés par le proxy (p. ex. pour alimenter une prise hors réseau) |
| **Blocs repliables** | à partir de 8.1.0 : plages, réserve minSoc, calibrage automatique, réveil par grand froid et « Fonctionnement du planning ». Repliés, ils affichent un bref état ; un seul au plus est ouvert. Les explications se trouvent en bas de chaque bloc sous **Aide** |
| **Sur quoi se basent les plages ?** | dans le bloc « Plages », à partir de 8.0.0 : **Heures fixes** (plusieurs plages) ou **Heure solaire** (une plage, voir ci-dessus) |
| **Plages** | liste des plages. Un appui ouvre : de/à, mode (puissance pour « décharge fixe », puissance et objectif « jusqu'à % » pour « charge »), jours, raccourcis « tous les jours · lun–ven · sam, dim ». Les plages après minuit comptent pour le jour de début |
| **En dehors des plages** | à partir de 6.6.0 : **Bloqué** (par défaut) ou **Injection zéro**. Avec injection zéro, la frise montre les intervalles en turquoise |
| **Enregistrer le planning** | apparaît après une modification, s'applique immédiatement |

**Règles de commutation :**

- La commutation se fait **uniquement aux heures prévues**. Les modifications à la main valent jusqu'au prochain changement ; la carte affiche « modifié à la main · jusqu'à … ». Remettre l'interrupteur sur l'état prévu rend l'appareil au planning.
- **Bloquer** fonctionne toujours. **Libérer** seulement si la cellule la plus faible dépasse `minVoltReset` (3,1 V par défaut) ; sinon nouvel essai toutes les 2 min (« attend la tension de cellule »).
- La **charge manuelle** suspend le planning pour cet appareil.
- **Batterie pleine** (`socLimit` 1) pendant un blocage : l'appareil est libéré pour laisser passer le solaire.
- **Appareil hors ligne :** le blocage fonctionne quand même, la libération seulement après son retour. Affichage « Planning · appareil hors ligne ».

**Plages de charge :**

- **Démarrage** au début de la plage comme **Démarrer la charge manuelle** : décharge et charge réseau désactivées, puissance de charge celle de la plage ou `maxInputPower` (« Max »). La carte de l'appareil affiche « charge manuelle active » et p. ex. « Planning · charge jusqu'à 06:00 » ou « Planning · charge à 400 W jusqu'à 80 %, au plus jusqu'à 06:00 ».
- **Modifier la puissance pendant une plage en cours :** après l'enregistrement, le proxy n'écrit que le nouveau `zdmc_devN_inputLimit` par appareil ; la charge continue.
- **Pas de démarrage** si l'appareil a déjà atteint l'objectif, est plein (`socLimit` 1) ou charge déjà manuellement. S'il est hors ligne, la charge démarre dès qu'il est de nouveau joignable pendant la plage.
- **Fin** à l'objectif, batterie pleine (`socLimit` 1, indépendamment de `socSet`) ou en fin de plage. Ensuite, l'état d'avant la charge revient, ou ce qui est réglé pour l'extérieur des plages. Batterie pleine ou charge arrêtée dans le tableau de bord sont reconnues aussitôt. Sans un tel signal, à partir de 6.6.1 le planning ne considère la charge comme arrêtée qu'après trois contrôles de suite (environ 2 minutes). Une courte panne réseau ne lui retire donc plus la charge ; le journal du proxy la signale (`[zeitplan] … pruefe erneut`, avec zendash 4.6.2 ou plus récent `zendash kann die KVS nicht lesen`).
- **Annuler :** **Arrêter la charge manuelle** sur la carte de l'appareil. Le planning ne la relance pas dans la même plage.
- **Redémarrage du proxy** pendant la plage : une charge en cours est terminée comme prévu, une nouvelle ne démarre qu'à la prochaine plage de charge.

**Bon à savoir :**

- Le planning tourne dans le proxy et suit son horloge. Si elle diffère de plus de 3 min de celle du téléphone, une remarque s'affiche. Si le proxy est arrêté, le dernier état reste.
- Seuls `zdmc_devN_dischargeAllowed` et `zdmc_dischargeFixed` sont écrits, dans une plage de charge aussi `zdmc_devN_reverse` et `zdmc_devN_inputLimit`, avec la réserve minSoc `zdmc_devN_minSoc`. Entre les heures prévues, le proxy contrôle toutes les 2 min, pendant une plage de charge chaque minute, avec les valeurs déjà relevées.
- La puissance fixe vaut pour tous les appareils autorisés à décharger, y compris ceux qui ne suivent pas le planning. Si un appareil charge un surplus, la puissance fixe se répartit sur les autres.
- Emplacement : `zendure_schedule_config.json` à côté de la configuration du proxy (Home Assistant : `/data`), plus `zendure_minsoc_state.json` (dernier mois appliqué par la réserve minSoc) et `zendure_calib_state.json` (calibrage automatique en cours) et `zendure_coldkick_state.json` (réveil par grand froid).

**Réserve minSoc** (à partir de 6.4.0) :

- Section à part sur `/zeitplan` : un interrupteur et une valeur de réserve (`minSoc`) par mois, p. ex. plus haute en hiver qu'en été. Une valeur vaut pour tous les appareils. Le mois en cours est mis en évidence. À partir de 8.1.0, douze barres au-dessus des champs montrent l'évolution sur l'année ; un appui mène au champ du mois. Les barres vont jusqu'à 50 %, ou jusqu'à 100 % dès qu'une valeur dépasse 50 %.
- Elle est réglée au changement de mois, à l'activation, après l'enregistrement de valeurs modifiées et après un démarrage du proxy si un changement de mois a été manqué.
- **Vérification quotidienne au coucher du soleil :** le proxy compare la réserve de tous les appareils à la valeur du mois et n'écrit qu'en cas d'écart. Une réserve modifiée à la main dans le tableau de bord vaut donc jusqu'au prochain coucher du soleil. L'heure est calculée à partir de la position du Shelly (comme l'affichage du tableau de bord) ; sans position, le proxy vérifie à 18:00. La page affiche l'heure.
- Un appareil après l'autre, à une minute d'intervalle, et jamais dans une minute où le planning écrit. Si une plage de charge commence à 00:00 le premier du mois, la réserve suit une minute plus tard.
- Autorisé : de 10 % à `maxSoc` − 5 (l'appareil au plus petit `maxSoc` décide). Si un appareil n'accepte pas la valeur, il est sauté jusqu'au prochain changement ; la page l'indique.
- Chaque étape figure dans le journal du proxy sous `[zeitplan] minSoc-Reserve …`.

**Calibrage automatique** (à partir de 6.7.0) :

- Section dédiée sur `/zeitplan` : interrupteur, **début à partir de** (heure, à partir de 7.7.0 au choix **au coucher du soleil**), avec plusieurs appareils à calibrer **en même temps** ou **l'un après l'autre**, et par appareil un interrupteur et l'intervalle **5 à 29 jours**.
- Un appareil est **à calibrer** s'il n'a pas vraiment atteint 100 % depuis cet intervalle (`lastFull` de zendash ; une charge complète solaire compte aussi). Sans charge complète enregistrée, le proxy compte depuis l'activation. La page affiche « plein le » et « prévu le » par appareil.
- Le jour prévu, à partir de l'heure de début, le proxy charge l'appareil sur le réseau à pleine puissance (`maxInputPower`) jusqu'à ce que zendash s'arrête à 100 %. Si le proxy ne tourne pas à l'heure de début, il démarre plus tard le même jour.
- **Au coucher du soleil** (case à cocher sous « début à partir de », à partir de 7.7.0) : début à partir du coucher du soleil à la position du Shelly, comme la vérification quotidienne de la réserve (minSoc). Si le Shelly n'a pas de position, l'heure réglée sert de remplacement ; `/zeitplan` affiche l'heure valable aujourd'hui. Avantage : après une journée ensoleillée, la batterie est en général la plus pleine le soir et demande le moins d'électricité du réseau. Inconvénient : tant que le calibrage dure, l'appareil ne se décharge pas le soir.
- **Priorité :** pendant le calibrage, l'appareil n'existe pas pour le planning, les plages de charge et le plan de décharge – comme un appareil exclu. Si une plage de charge est en cours, le calibrage reprend sans interruption et charge à pleine puissance jusqu'à 100 %. Ensuite, ce que le planning prévoit pour ce moment s'applique aussitôt. Le calibrage fonctionne aussi planning arrêté.
- **Tableau de bord :** la carte de l'appareil affiche clairement « Calibrage en cours – charge jusqu'à 100 % (depuis …) », `/zeitplan` « Calibrage en cours – plannings en pause ».
- **Annuler :** arrêter la « Charge manuelle » dans le tableau de bord. Nouvel essai le lendemain à partir de l'heure de début. Après 12 heures sans 100 %, le proxy annule de lui-même.
- **Pas de démarrage** si la limite de charge de l'appareil (`socSet`) est inférieure à 100 %, sans watchdog ou `watch: true`, ou batterie déjà pleine. Si une charge manuelle est en cours, le calibrage attend qu'elle se termine.
- L'état est conservé dans `zendure_calib_state.json`. Après un redémarrage du proxy, un calibrage en cours continue (ou redémarre si l'appareil a cessé de charger entre-temps).
- Chaque étape figure dans le journal du proxy, p. ex. `[zeitplan] SF800: Kalibrierung faellig (zuletzt voll vor 14 Tagen) - aus dem Plan genommen, Laden mit 800 W` et `… Kalibrierung fertig (Akku voll nach 5 h 12 min) - zurueck im Plan`.
- **Enregistrement du SoC** (à partir de 7.8.0) : une fois par jour au coucher du soleil + 10 min, le proxy note le SoC de chaque appareil et les jours depuis la dernière charge complète, toujours pour les 30 derniers jours – pour tous les appareils, même sans calibrage activé. Sans position dans le Shelly, 18:10 s'applique. Les valeurs sont dans `zendure_calib_state.json` et figurent dans le diagnostic. Elles ne commandent rien ; elles servent à évaluer plus tard quand un calibrage demande peu d'électricité du réseau.

**Réveil par grand froid** (à partir de 7.4.0, nécessite zendash 4.8.0) :

- **Utilité :** certains appareils, observé sur le SolarFlow 2400 Pro, n'acceptent pas de solaire en protection contre le froid et ne chauffent donc pas non plus. Une courte charge sur le réseau réveille le chauffage et le solaire. Les appareils qui chauffent d'eux-mêmes dès le premier soleil n'en ont pas besoin.
- Section dédiée sur `/zeitplan`, **arrêtée par défaut** : interrupteur, puissance de charge (50 W par défaut), durée maximale (4 h par défaut), kickstart après le lever du soleil (0 à 60 min, 60 par défaut, à partir de 7.5.0) et un interrupteur par appareil. Fonctionne aussi planning arrêté.
- **Début :** quand l'appareil est en protection contre le froid (`is_error` = 1 et pack le plus froid sous 10 °C, comme pour le flocon), au plus tôt après le délai réglé suivant le lever du soleil et seulement jusqu'au coucher. Sans position dans le Shelly, le délai compte à partir de 08:00 (donc 09:00 par défaut), fin à 18:00.
- **Fin :** quand l'erreur et le chauffage sont absents depuis 2 min sans interruption, au plus tard après la durée maximale. Si la protection est encore active, un deuxième réveil suit après 30 min. Jamais plus de deux par appareil et par jour.
- **Priorité :** pendant ce temps, aucun planning ne commute l'appareil et il n'injecte rien dans la maison, pas même le solaire. Ensuite, le planning s'applique à nouveau aussitôt.
- **Courant du réseau :** si le soleil ne suffit pas, le courant vient du réseau ou d'une autre batterie, jusqu'à la puissance réglée.
- **Pas de démarrage** si la batterie est pleine, pendant une charge ou un calibrage, et sans watchdog ou `watch: true`.
- **Annuler :** arrêter la « Charge manuelle » dans le tableau de bord. Aucun autre réveil ne démarre ce jour-là.
- Chaque étape figure dans le journal du proxy, p. ex. `[zeitplan] Kaelte-Weckruf SF2400: gestartet (1/2 heute), Laden mit 50 W, kuehlstes Pack 0 Grad - aus dem Plan genommen`.

### Ce que vous pouvez régler

<img width="800" alt="image" src="https://github.com/user-attachments/assets/37cd6a69-93e6-4e93-bd67-9ba32e7488b6" />

Tous les réglages vont au Controller et s'appliquent à son prochain cycle de régulation. Une confirmation apparaît après l'enregistrement. La commande est ensuite bloquée 4 s.

**Vue d'ensemble → Régulation** (toutes les batteries) :

| Commande | Effet | Plage |
| --- | --- | --- |
| **Consigne** | valeur cible du soutirage réseau. Négatif = légère injection, positif = léger soutirage. En dessous la tolérance (hystérésis) | −40 à +40 W, pas de 5 W |
| **Blocage de décharge** | après une décharge jusqu'à la réserve (`minSoc`), une batterie ne restitue de l'énergie qu'à partir de réserve + cette valeur. Après un redémarrage du Controller, actif seulement quand la réserve est de nouveau atteinte. Valider avec ↵ ou « OK ». Bloqué (valeur 3) si pour une batterie limite de charge (`maxSoc`) − réserve (`minSoc`) < 14 points. À partir du Controller 5.2.4 | 3 à (plus petit `maxSoc` − `minSoc`) − 11 % |
| **Décharge fixe** | puissance de décharge fixe au lieu de la régulation. Valider avec ↵ ou « OK ». Active : la tuile de consigne affiche une remarque | `0` = arrêt, sinon à partir de `dischargeStartupPower` (40 W par défaut) |

**Carte d'appareil → Régulation :**

| Commande | Effet | Plage |
| --- | --- | --- |
| **Décharge autorisée** | la batterie peut alimenter la maison. Après un [blocage de la décharge en cas de sous-tension](readme_FR.md#blocage-de-la-décharge-en-cas-de-sous-tension), la réactiver à la main | activé/désactivé |
| **Charge depuis le réseau autorisée** | la batterie peut absorber un surplus du réseau | activé/désactivé |
| **Réserve (`minSoc`)** | pas de décharge sous cet état de charge ; réglé aussi sur l'appareil. −/+ par pas de 1 % (maintenir = rapide), puis **Appliquer** ou **Annuler**. Changer d'onglet ou verrouiller abandonne. Une hausse est refusée si le blocage de décharge ne convient plus (`minSoc` ≤ `maxSoc` − 11 − blocage de décharge) | 10 % à 5 points sous la limite de charge effective (la plus petite de `maxSoc` et `socSet`) |

**Carte d'appareil → Charge :**

| Commande | Effet | Plage |
| --- | --- | --- |
| **Puissance de charge réseau** | choisit la puissance, sans effet pour l'instant | paliers selon `maxInputPower`, p. ex. pour 800 W : Arrêt · 200 · 400 · 600 · Max |
| **Démarrer / Arrêter la charge manuelle** | démarre ou arrête la charge | – |

Au démarrage, le tableau de bord désactive « Décharge autorisée » et « Charge depuis le réseau autorisée » pour cette batterie, qui est ainsi retirée de la régulation (« Actif à … W »). À l'arrêt, l'état précédent est rétabli. Quand la batterie est pleine, le script arrête lui-même la charge, même tableau de bord fermé ([arrêt automatique](readme_FR.md#charge-manuelle-et-arrêt-automatique)). Si l'opération est interrompue, un avertissement apparaît ; vérifier alors interrupteurs et puissance de charge.

**Carte d'appareil → Hors réseau** (seulement appareils avec prise hors réseau) :

| Commande | Effet | Plage |
| --- | --- | --- |
| **Mode hors réseau (`gridOffMode`)** | commute la prise hors réseau, enregistre immédiatement dans `zdmc_devN_gridOffMode`. Marqué = mode enregistré. « Sur l'appareil : … » indique la valeur réelle, en orange si différente | Arrêt (`2`) · Marche (`0`) · Éco (`1`, se coupe à vide – pas toujours fiable) |

Le Controller ne transmet le mode que lorsqu'il change dans le KVS, ni au démarrage ni après une modification dans l'app. Sans mode enregistré, la prise reste inchangée (« pas encore dans le KVS »). Pour rétablir un mode modifié dans l'app, choisir brièvement un autre mode puis celui voulu. Nécessite Controller 5.3.8 et script du tableau de bord 4.1.0.

**Non modifiables dans le tableau de bord :** hystérésis et limite de charge (`maxSoc`) – dans le Configurator ou le bloc CONFIG.

### Ce qu'affiche l'écran

| Affichage | Signification |
| --- | --- |
| **Soutirage / injection réseau** | solde réseau avec sens et comparaison à la consigne, courbe des 2 dernières minutes |
| **Puissance Solarflow** | somme de toutes les batteries (+ restitue, − charge), état de charge moyen, courbe. Les courbes repartent à zéro après un rechargement |
| **Cellule la plus faible** | significative seulement en charge. Pour les batteries surveillées avec seuil de blocage (« blocage < 2,90 V ») : jaune sous `minVoltReset`, rouge sous `minVoltWarn`. Sinon jaune sous 3,0 V, rouge sous 2,8 V |
| **État** | en clair, p. ex. « pleine, charge bloquée », « vide, décharge bloquée », « export interdit ». Avec **Détails** aussi le code brut (`socLimit 1`, `gridReverse 2`) |
| **Écarts** | l'appareil diffère de la configuration, p. ex. « Limite de charge 90 % · différent, configuration 100 % », « Réserve sur l'appareil 15 % · différent, KVS 20 % ». Réserve et hors réseau seulement après environ 1 min. Cause habituelle : app ou Home Assistant |
| **Résumé** | « Décharge : autorisée · Charge réseau : bloquée » |
| **Pied de page** | versions (jaune si le script ne correspond pas), dernière mise à jour, **Aide**, liens vers [ThingSpeak](thingspeak.md) et [ThingsBoard](thingsboard.md). `config_api` et `status_api` seulement avec **Détails** |

**Explications :** les termes soulignés en pointillé affichent une courte explication au toucher ou au survol.

**Actualisation :** mesures toutes les 4 s, réglages modifiés ailleurs (p. ex. Home Assistant) après 30 s environ au plus. Dans un onglet en arrière-plan, les requêtes sont suspendues.

**Problèmes de connexion :** une coupure isolée reste invisible. Après deux requêtes échouées de suite, la raison (p. ex. « HTTP 502 pour status_api (délai dépassé) ») et « Problème de connexion » apparaissent ; les cartes pâlissent (« obsolète »), les animations s'arrêtent. Le proxy compte les erreurs par jour (délai dépassé après 5 s, 10 s pour `config_api` ; « injoignable » ; erreurs du Shelly). S'il y a eu des erreurs aujourd'hui, le pied de page affiche **« Erreurs de requête aujourd'hui : … »**. Données brutes : `/proxy_fehler`.

Cadence des requêtes, interface et plages de valeurs : [description de l'API](API.md).

### Prix de l'électricité

À partir de 8.2.0, le proxy affiche sur `/preise` le prix de bourse de l'électricité (day-ahead, quarts d'heure) pour aujourd'hui et demain. Il en calcule quand charger, décharger ou attendre est rentable. Par défaut, ce n'est qu'un aperçu ; la commutation commence avec « Commuter » (à partir de 8.8.0).

**Uniquement pour les chargeurs AC purs :** le calcul (« Piloter selon le prix ») suppose que la batterie est chargée uniquement depuis le réseau, donc au prix de bourse. Il ne convient pas aux batteries qui absorbent le surplus d’une installation sur le toit ou qui se chargent avec leurs propres panneaux. Leur énergie dans la batterie ne coûte pratiquement rien, et le calcul aurait besoin d’une prévision solaire. Elle n’est pas encore intégrée.

**Est-ce rentable ?** La [simulation des prix 2026](https://surfer1264.github.io/Zendure-Stuff/zendash_watch_API_ZenSDK/preis_simulation/preis_simulation.html) (page en allemand) calcule, avec les vrais prix de bourse du 1er janvier au 20 décembre 2026, ce que le pilotage selon le prix aurait rapporté. Batterie, supplément, consommation et prix fixe sont réglables, et chaque jour peut être affiché séparément. La consommation et la batterie sont supposées, le résultat donne donc un ordre de grandeur.

- **Désactivé par défaut.** Tant qu'il est désactivé, le proxy n'interroge rien sur Internet. L'activer sur `/preise` sous « Réglages ».
- **Source :** Energy-Charts (Fraunhofer ISE), sans inscription. Les prix proviennent de Bundesnetzagentur | SMARD.de sous CC BY 4.0 ; la mention figure en bas de la page. Si Energy-Charts est en panne, le proxy récupère les prix DE-LU et AT directement chez SMARD (à partir de 8.3.1), sans réglage. La ligne du bas indique alors « via smard.de ».
- **Zone de dépôt des offres :** DE-LU, AT, CH, NL, BE, FR, CZ, PL, DK1, DK2, HU, SI, IT-NORTH, NO2 ou SE4. Energy-Charts fournit toutes les zones en euros.
- **Récupération :** une fois pour aujourd'hui et demain. Les prix de demain arrivent après l'enchère ; le proxy interroge à partir de 13:30 toutes les 15 min, dès 20:00 toutes les heures (à partir de 8.3.0), jusqu'à ce que les prix soient là. En cas d'erreur, nouvel essai après 15 min, en cas de « trop de requêtes » après le délai indiqué par le serveur. Enregistré dans `zendure_prices.json` (hier, aujourd'hui, demain), les réglages dans `zendure_preise_config.json`.
- **Prix final :** (prix de bourse + supplément) × (1 + TVA). Le supplément est tout ce que le tarif ajoute au prix de bourse (réseau, taxes, marge), HT en ct/kWh. Sans supplément, la page n'affiche que le prix de bourse. Avec un supplément, le prix final est présélectionné et le navigateur retient le dernier choix « Bourse | Final » (à partir de 8.7.4).
- **Affichage :** prix actuel, une barre par quart d'heure pour aujourd'hui et demain (bon marché, moyen, cher, négatif), min, max, moyenne et nombre de quarts d'heure négatifs. Un appui sur une barre affiche l'heure et les prix. Des lignes horizontales sont tracées tous les 10 ct (à partir de 8.3.0), tous les 5 ou 2 ct pour un petit écart, tous les 50 ct au-delà de 100 ct d'écart.
- **Aide pour chaque réglage :** un « ? » figure à côté de chaque réglage. Passe la souris dessus, touche-le ou atteins-le au clavier pour voir son effet.
- **Décisions :** interrupteur « Piloter selon le prix » avec charge depuis le réseau (charger jusqu'à, puissance, charger si prix ≤) et garder la batterie pour les heures chères (décharger si prix ≥, puissance moyenne de décharge). Pour la charge depuis le réseau, les quarts d'heure négatifs sont simplement très bon marché ; il n'y a alors pas de décharge. Le proxy enregistre les valeurs. Le proxy en calcule l'aperçu (à partir de 8.5.0, avant la page ; `POST /prices/plan` calcule avec des valeurs non enregistrées) : une bande de couleur sous chaque jour (charger, décharger, attendre), les horaires et si la charge est rentable. Le prix du soir est donné ; il fixe le prix de charge maximal sensé : prix de décharge × rendement − usure. Si la période la moins chère coûte moins, la charge est rentable (expliqué ainsi à partir de 8.5.0). L'aperçu suppose une batterie à moitié pleine à minuit.
- **Valeurs des appareils** (à partir de 8.3.0) : la puissance de charge (`maxInputPower`), la réserve (`minSoc`) et la limite de charge (`maxSoc`) viennent de `config_api`. « Puissance de charge » vide = somme des appareils, une valeur la limite. Les appareils ne donnent pas la capacité, elle se saisit sous « Réglages → Batterie », en capacité totale de toutes les batteries de 0 à 100 % (le calcul déduit lui-même la réserve de chaque appareil) ; à partir de 8.7.3, le rendement et l'usure s'y trouvent aussi (ils valent pour la charge et la décharge). Le proxy lit ce qui est récupéré de toute façon et n'interroge lui-même que page ouverte, au plus toutes les 5 min.
- **Quand la charge a-t-elle lieu ?** (aide à déplier, à partir de 8.3.0) La page cherche la période continue la moins chère et vérifie si la charge est rentable avec le rendement et l'usure. Si la quantité complète n'est pas rentable, elle charge la partie au gain le plus élevé (à partir de 8.7.1). Rendement recommandé : 81 % (90 % charge × 90 % décharge), champ vide = 81 % (à partir de 8.7.0). Cela vaut tant que « Charger si prix ≤ » (`lade_max_ct`) est vide.
- **Limites de prix fixes** (à partir de 8.5.0) : « Charger si prix ≤ » (`lade_max_ct`) et « Décharger si prix ≥ » (`entlade_min_ct`) agissent chacune de leur côté. Vide = le calcul décide. Avec une valeur = limite fixe pour chaque quart d'heure : charge à chaque quart d'heure qui coûte au plus ce prix, jusqu'à « Charger jusqu'à » ou la limite de charge (maxSoc). Décharge à chaque quart d'heure qui coûte au moins ce prix, jusqu'à la réserve (minSoc). Entre les deux, la batterie attend. Le calcul « rentable » n'est alors affiché qu'à titre d'information. Si les deux limites ne vont pas ensemble, la page indique le prix de charge maximal sensé (limite de décharge × rendement − usure), sinon cela coûte plus cher. Jusqu'à 8.4, les champs ne faisaient que restreindre le calcul.
- **Expliquer la décision** (bouton sous les barres, à partir de 8.4.0) : explique pas à pas, pour aujourd'hui et demain, pourquoi la batterie charge, décharge ou attend, avec les réglages et les chiffres utilisés. **Copier** place le texte dans le presse-papiers, p. ex. pour une issue GitHub. Il ne contient ni adresses ni noms d'appareils.
- **Essai à blanc** (à partir de 8.6.0) : avec « Piloter selon le prix » activé, le proxy vérifie toutes les 30 s ce qu'il ferait pendant le quart d'heure en cours : charger, décharger ou attendre (à partir de 8.7.3, le mode prix ne connaît que ces trois ; sans règle de prix, décharger signifie injection zéro comme d'habitude). La page l'affiche avec la raison sous « Essai à blanc ». Chaque changement est noté avec sa raison dans le journal du proxy (`[preise] Probelauf …`) et dans `zendure_preise_probelauf.json` (14 jours) ; les changements des dernières 24 h figurent aussi sur la page, dans « Expliquer la décision » et dans le diagnostic. Le lien « Télécharger le journal des décisions » enregistre les 14 jours dans un fichier (à partir de 8.7.5). **Priorité** (à partir de 8.7.3) : prix ou planning, jamais les deux. Avec « Piloter selon le prix » et « Commuter », toutes les fenêtres du planning sont suspendues (pendant l'essai à blanc, le planning continue de commuter), seuls le calibrage et le réveil par grand froid passent avant. Avec « Commuter », la page ne mentionne plus le planning (à partir de 8.10.1), seul le prix compte alors. En simulation sans « Commuter », il est écrit « Le prix aurait décidé autrement » quand une fenêtre fait autre chose, car c’est la fenêtre qui commande (à partir de 8.8.0). Sans supplément ou sans prix pour maintenant, c'est attendre qui s'applique, car aucune décision économique n'est possible. Sans données des appareils (réserve, limite de charge), il ne décide pas et les demande lui-même au Shelly (à partir de 8.6.1). **Niveau de charge réel** (à partir de 8.7.0) : l'essai et l'aperçu d'aujourd'hui calculent à partir du quart d'heure en cours avec le niveau de charge des appareils (`status_api`, lecture seule). Dès que les prix de demain sont là, le calcul passe minuit jusqu'à demain 24:00. Sans niveau de charge actuel, l'essai attend et l'aperçu calcule toute la journée comme avant. **Avant une charge** (à partir de 8.7.2), la décharge n'a lieu que si le prix dépasse prix de charge ÷ rendement + usure, sinon l'énergie devrait ensuite être rechargée plus cher. Une décision vaut pour tout le quart d'heure, sauf si les réglages, les prix ou les données des appareils changent, si la batterie est vide ou si l'objectif de charge est atteint. Un changement n'est journalisé que si l'action change (à partir de 8.7.3). La charge d'aujourd'hui peut se poursuivre après minuit dès que les prix de demain sont là ; si la charge de demain commence à 00:00, elle avance dans les quarts d'heure moins chers avant minuit. Le calcul ne connaît pas le solaire. L'essai à blanc ne commute rien. Si le niveau de charge n'arrive pas au milieu d'un quart d'heure, la dernière décision vaut jusqu'au suivant (à partir de 8.8.0).
- **Commuter** (à partir de 8.8.0, sans fonction avant) : **mode test, expérimental.** Vérifié jusqu'ici uniquement avec des appareils simulés, surveillez vos batteries au début. Interrupteur sous « Piloter selon le prix », désactivé par défaut. Activé, le proxy applique les décisions. Un « activé » enregistré jusqu'à 8.7.5 est désactivé lors de la mise à jour, à réactiver si besoin.
  - **Condition :** watchdog du script zendash activé (`watchdog.enabled: true`). Tous les appareils avec `watch: true` sont commutés. La liste « suit le planning » ne s'applique pas ici.
  - **Charger** (`charge`) : depuis le réseau jusqu'à « Charger jusqu'à ». La puissance de charge est répartie en proportion des puissances maximales, p. ex. 3000 W sur 800 W et 2400 W : 750 W et 2250 W. Vide = chaque appareil à son maximum.
  - **Décharger** (`zero`) : zéro injection. **Attendre** (`locked`) : décharge bloquée, l'électricité vient du réseau. Une batterie pleine attend aussi.
  - Les appareils sont commutés l'un après l'autre. Une minute de veille sépare charge et décharge.
  - **Planning :** toutes les fenêtres sont suspendues, le prix vaut aussi en dehors des fenêtres. Le calibrage et le réveil par grand froid sont prioritaires sur leur appareil, les autres suivent le prix. La réserve minSoc continue.
  - **Une modification à la main met le plan de prix en pause pour tous les appareils.** Cela comprend bloquer ou autoriser la décharge, démarrer ou arrêter la charge manuelle et la puissance fixe, dans le tableau de bord ou dans Home Assistant. L'appareil modifié reste tel quel. Pour les autres, la charge s'arrête et la décharge est autorisée. Si la charge a été arrêtée, cet appareil est libéré aussi. Le proxy le détecte en une minute au plus depuis le tableau de bord, en trois à quatre minutes depuis ailleurs. Batterie pleine, blocage tension, réserve modifiée ou appareil hors ligne ne comptent pas.
  - **Reprise :** la pause se termine d'elle-même dès que le plan de prix passe à une autre action, ou plus tôt avec le bouton « Reprendre le plan de prix » sur `/preise`. Une attente due seulement à des données manquantes ne la termine pas. À la reprise, le prix reprend tous les appareils, même une charge manuelle en cours. D'ici là, l'avis figure sur `/preise`, `/zeitplan` et chaque carte d'appareil. La pause survit à un redémarrage du proxy.
  - **Carte d'appareil :** « Prix · charge », « · zéro injection » ou « · attente, décharge bloquée », avec « jusqu'à env. » pour le prochain changement prévu. Le plan de prix recalcule chaque quart d'heure, l'heure peut donc se décaler.
  - **Désactivation :** la charge s'arrête, la décharge est autorisée (en cas de blocage tension, seulement après rétablissement), puis le planning s'applique de nouveau.
  - **Redémarrage du proxy :** la décision actuelle s'applique aussitôt. Si le proxy reste arrêté, le dernier état demeure : la charge s'arrête batterie pleine, la décharge à la réserve, un blocage reste jusqu'au prochain démarrage.
  - État dans `zendure_preis_schalten.json` à côté de la configuration du proxy.
- Le menu « Affichage » contient l'entrée **Prix de l'électricité** si le proxy dispose de `preise.py`.

### Statistiques du rapport

À partir de 8.10.0, le proxy crée lui-même le [rapport de l'analyse des journaux](../stat/auswertung/readme.md). Le log grabber, `analyse.cmd` et un ordinateur allumé la nuit ne sont plus nécessaires. Cela vaut pour toutes les façons de faire tourner le proxy : Python, programme sous Windows ou macOS et app dans Home Assistant.

- **Désactivé par défaut.** À activer dans le menu « Affichage » sous **Statistiques du rapport** (page `/statistik`). Tant que c'est désactivé, le proxy ne se connecte pas au contrôleur et ne crée aucun fichier.
- **Enregistrement :** le proxy enregistre le journal du Shelly contrôleur, un fichier par jour. Il connaît l'adresse du contrôleur grâce à zendash (4.7.1 ou plus récent). Les numéros de série et les clés sont remplacés avant l'écriture.
- **Condition :** « WebSocket debug » doit être activé sur le Shelly contrôleur (page web du Shelly → Settings → Debug). S'il est désactivé, la page l'indique et l'active d'un clic. Un Shelly contrôleur avec mot de passe n'est pas encore pris en charge.
- **Analyse chaque nuit à 00:20**, plus le bouton **Analyser maintenant**. Le rapport apparaît comme avant sous **« Analyse : rapport des journaux »** dans le pied de page, touche **B**.
- **Stockage :** dossier `statistik` à côté de la configuration du proxy (Home Assistant : `/data/statistik`). Les journaux sont conservés 60 jours. L'écriture a lieu toutes les 10 minutes, déjà compressée, un peu plus de 300 Ko par jour (ménage les cartes SD).
- Les réglages de l'analyse (période, appareils, seuils) sont ceux du modèle `analyse_config.json`. Pour les modifier, placer `analyse_config_local.json` dans le dossier `statistik`.

## Installation

Il n'existe **qu'un** proxy (`zendure_proxy.py`). Seule la façon de le lancer diffère :

| Variante | Pour | Lancement | Le navigateur s'ouvre |
| --- | --- | --- | --- |
| **Programme prêt à l'emploi** | Windows ou Mac avec Apple Silicon, sans Python | double-clic | oui |
| **Script Python** | PC, portable, Raspberry Pi | `python3 zendure_proxy.py` | oui (avec écran) |
| **Synology** | fonctionnement permanent sur le NAS | en paquet (dès 8.10.2) ou planificateur de tâches | non |
| **Home Assistant** | Home Assistant OS | en tant qu'app | non |

La configuration est partout la même : lancer le proxy, l'ouvrir dans le navigateur, saisir l'IP et le numéro de script du Shelly tableau de bord. Pour un fonctionnement permanent, utiliser un appareil toujours allumé (NAS, Home Assistant, Raspberry Pi, mini-PC).

### Prérequis

- Script [zenDash API + Watchdog](readme_FR.md) sur le Shelly tableau de bord avec **`api.enabled: true`**.
- Pour **modifier les réglages** : `kvsEnabled: true` et `kvsForceReseed: false` dans le Controller. Sans KVS, le tableau de bord ne fait qu'afficher.
- Pour le script Python et le Synology : **Python 3.7 ou plus récent** ([python.org](https://www.python.org/downloads/)), sans paquet supplémentaire.
- Sauf pour le programme prêt à l'emploi, les fichiers de [ce dossier](.) :
  - [`zendure_proxy.py`](zendure_proxy.py) – proxy
  - [`zendure-dashboard-neu.html`](zendure-dashboard-neu.html) – page du tableau de bord, dans le même dossier ou un niveau au-dessus
  - [`zeitplan.py`](zeitplan.py) – [planning](#planning), facultatif
  - [`preise.py`](preise.py) – [prix de l'électricité](#prix-de-lélectricité), facultatif
  - [`ts_bridge.py`](ts_bridge.py) – envoi vers le cloud, facultatif

> **Versions :** tableau de bord/proxy et script ont leurs propres numéros ; le pied de page affiche les deux (p. ex. « v6.0.2 · Script v4.6.0 »). Jaune = script trop ancien. Une version plus récente sur GitHub affiche « ⬆ Mise à jour … disponible » (désactivable avec `--no-update-check`).

### Lancer comme processus Python

1. **Trouver le numéro de script :** interface web du Shelly tableau de bord → **Scripts**, p. ex. `id: 1`. Envoyé par le Configurator, le script s'appelle `zd`.
2. **Test :** ouvrir `http://<IP-du-Shelly-tableau-de-bord>/script/<numéro-du-script>/status_api` dans le navigateur. Une ligne de données doit apparaître.
3. **Lancer :** ouvrir un terminal dans le dossier des fichiers :

    ```bash
    python3 zendure_proxy.py
    ```

    Sous Windows souvent `python` ou `py`. Garder la fenêtre ouverte, arrêter avec `Ctrl+C`. Le résumé de démarrage (en allemand) indique le fichier HTML trouvé, l'emplacement de la configuration et sous **Im Netz** (« sur le réseau ») l'adresse pour les autres appareils, p. ex. `http://<IP-du-proxy>:8000/`.

4. **Configurer :** à la première visite, la page de configuration s'affiche. Saisir **Shelly-IP** (du **Shelly tableau de bord**, pas du Controller) et **Script-ID**, puis **« Speichern & testen »** (enregistrer et tester). En cas d'erreur, rien n'est enregistré. Les réglages sont dans `zendure_proxy_config.json` ; les modifier sous `http://<adresse-du-proxy>:8000/setup`.

Remarques : toujours `http://`, pas `https://`. Pare-feu Windows au premier lancement : **« Autoriser l'accès »** (réseau privé).

### En tant que programme sous Windows ou macOS

Programme prêt à l'emploi avec la page du tableau de bord intégrée :

- [Windows](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc.exe)
- [macOS](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/Dashboard_smdc-macos) – Apple Silicon uniquement (M1 ou plus récent)

1. Le placer dans **son propre dossier avec droit d'écriture**, p. ex. `C:\Users\<nom>\zendure\` – pas sous `C:\Program Files`.
2. Lancer par **double-clic**. Garder la fenêtre de console ouverte ; le navigateur ouvre la page de configuration.
3. Windows SmartScreen : **« Informations complémentaires » → « Exécuter quand même »**. macOS : comme pour l'assistant, voir le [guide macOS](../Multiconfigurator/local_helper/mcos_helper.md) (nom de fichier `Dashboard_smdc-macos`).
4. Pare-feu Windows : **« Autoriser l'accès »** (réseau privé).
5. Configurer comme dans [Lancer comme processus Python](#lancer-comme-processus-python), étape 4.

Arrêt : fermer la fenêtre de console ou `Ctrl+C`. Sommes de contrôle (`.sha256`) sur la [page des releases](https://github.com/surfer1264/Zendure-Stuff/releases/latest), voir [Vérifier l'intégrité du téléchargement](../Multiconfigurator/readme_FR.md#vérifier-lintégrité-du-téléchargement).

### Fonctionnement permanent sur un Synology

Dès 8.10.2, le proxy existe en **paquet pour DSM 7** : installation dans le Centre de paquets, démarrage avec le NAS, marche/arrêt par bouton, avec planning, prix de l’électricité et statistiques du rapport.

👉 **[Guide du paquet Synology](Synology_zendure_proxy/INSTALLATION_FR.md)**

Sans paquet (p. ex. DSM 6) via le planificateur de tâches :

1. **Vérifier Python :** `which python3 && python3 --version` (3.7 ou plus). S'il manque, installer **Python 3** depuis le Centre de paquets (chemin `/var/packages/Python3*/target/bin/python3`).
2. **Déposer les fichiers :** `zendure_proxy.py`, `zeitplan.py` et `zendure-dashboard-neu.html` dans un dossier dédié, p. ex. `/volume1/homes/<utilisateur>/zendure` – pas dans le dossier `web`.
3. **Créer une tâche :** Panneau de configuration → Planificateur de tâches → Créer → **Tâche déclenchée** → Script défini par l'utilisateur. Événement **Démarrage**, utilisateur **root** :

    ```bash
    /bin/python3 /volume1/homes/<utilisateur>/zendure/zendure_proxy.py -q
    ```

4. **Lancer :** sélectionner la tâche → **Exécuter**. Elle reste affichée comme « en cours ».
5. **Pare-feu :** s'il est actif, ajouter une règle pour TCP **8000**.
6. **Configurer :** ouvrir `http://<IP-du-Synology>:8000/`, continuer comme à l'[étape 4](#lancer-comme-processus-python).

Le fichier de configuration appartient à `root`. Après un plantage, le Planificateur de tâches ne relance pas le proxy ; pour cela, utiliser plutôt un conteneur dans Container Manager (`python:3-slim`, dossier en volume, port 8000, politique de redémarrage « toujours »).

### En tant qu'app dans Home Assistant

Sous Home Assistant OS, le proxy tourne en tant qu'app, démarre avec Home Assistant et redémarre après un plantage.

👉 **[Guide de l'app Home Assistant](HA_zendure_proxy/INSTALLATION.md)**

[![Ajouter le dépôt à Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsurfer1264%2Fha-zendure-apps)

En bref : ajouter le dépôt `https://github.com/surfer1264/ha-zendure-apps` dans l'App Store, installer et démarrer « Zendure Dashboard Proxy », ouvrir `http://<IP-de-Home-Assistant>:8000/` et configurer. Home Assistant propose lui-même les mises à jour.

> **Attention :** installer les mises à jour toujours via **Mettre à jour**. Après désinstallation et réinstallation, la configuration est à refaire.

### Fonctionnement permanent sur un téléphone Android

Un téléphone retiré du service, sans carte SIM, peut faire tourner le proxy jour et nuit avec **Termux**, avec accès depuis l'extérieur via le VPN de la Fritz!Box.

👉 **[Guide : proxy sur un vieux téléphone Android (Termux)](termux_FR.md)** – par [@romualdcz](https://github.com/romualdcz), tiré de la [discussion GitHub #170](https://github.com/surfer1264/Zendure-Stuff/discussions/170)

### Options de démarrage

Pour le script Python et le programme (lancé depuis une console) :

| Option | Effet |
| --- | --- |
| *(aucune)* | tout comme avec `-q`, plus une ligne par requête (journal d'accès) |
| `-q`, `--quiet` | sans journal d'accès : résumé de démarrage avec les versions, erreurs d'accès au Shelly, planning (`[zeitplan]`) et à partir de 6.3.0 chaque action dans le tableau de bord (`[dashboard]`, p. ex. `SF800: Manuelles Laden gestartet (800 W)`). L'app Home Assistant fonctionne ainsi |
| `-s`, `--silent` | silencieux : seulement les erreurs de démarrage (port occupé, fichier du tableau de bord absent, option inconnue) et les erreurs d'envoi vers le cloud |
| `--browser` / `--no-browser` | toujours / jamais ouvrir le navigateur au démarrage. Par défaut : ouverture sous Windows, macOS et bureau Linux |
| `--bericht=CHEMIN` | emplacement de `bericht.html` pour `/bericht_zendure` |
| `--no-update-check` | pas de vérification de nouvelles versions |
| `-h`, `--help` | aide |

Le port (`PORT`, 8000 par défaut) et l'interface (`BIND_ADDRESS`) se règlent en haut du script Python.

**Fichier journal** (à partir de 8.9.0) : le proxy écrit aussi son journal dans `zendure_proxy.log`, à côté de la configuration du proxy (Home Assistant : `/data`), et le relit au démarrage. Il survit ainsi aux redémarrages et aux mises à jour. Sont conservées les 1000 à 1200 dernières lignes, 14 jours au plus, soit environ 100 Ko. L'écriture se fait toutes les 10 minutes et à l'arrêt. Si l'ordinateur est coupé brutalement ou la fenêtre de console fermée, il manque au plus les 10 dernières minutes. Les requêtes et envois individuels (seulement sans `-q`) n'y figurent pas. Téléchargement : page « Diagnostic » (`/diagnose`).

### Rapport de l'analyse des journaux

À l'adresse `http://<adresse-du-proxy>:8000/bericht_zendure`, le proxy affiche le rapport de l'[analyse des journaux](../stat/auswertung/readme.md) (`bericht.html` produit par `analyse.py`). Il cherche :

1. à l'emplacement donné par `--bericht=CHEMIN` ou la variable d'environnement `ZENDURE_BERICHT`,
2. sinon à côté de `zendure-dashboard-neu.html`, de la configuration, du script ou du programme, et dans `stat/auswertung`.

App Home Assistant : `/share/zendure/bericht.html`. Avec un rapport, le pied de page affiche le lien **« Analyse : rapport des journaux »**.
Si les [statistiques du rapport](#statistiques-du-rapport) sont activées et ont déjà un rapport, le proxy affiche celui-ci en premier.

## Adresses du proxy

Toutes les adresses sont relatives à `http://<adresse-du-proxy>:8000/`, dans Home Assistant à l'adresse de l'app.

| Adresse | Contenu |
| --- | --- |
| `/` | tableau de bord (`/klassisch` et `/neu` y redirigent) |
| `/setup` | configuration : IP et numéro de script |
| `/zeitplan` | [planning](#planning), nécessite `zeitplan.py` |
| `/preise` | [prix de l'électricité](#prix-de-lélectricité), nécessite `preise.py` (à partir de 8.2.0) |
| `/diagnose` | [diagnostic](#en-cas-de-problème) : autocontrôle et diagnostic pour le support (à partir de 7.0.0) |
| `/diag_api` | autocontrôle et diagnostic en JSON (`?namen=1` : garder les noms des appareils) |
| `/thingspeak`, `/thingsboard` | configurer l'envoi vers le cloud ([ThingSpeak](thingspeak.md), [ThingsBoard](thingsboard.md)), nécessite `ts_bridge.py` |
| `/bericht_zendure` | [rapport de l'analyse des journaux](#rapport-de-lanalyse-des-journaux) |
| `/statistik` | [statistiques du rapport](#statistiques-du-rapport), nécessite `statistik.py` (à partir de 8.10.0) |
| `/statistik_status` | état des statistiques du rapport en JSON ; POST `/statistik` active et désactive |
| `/proxy_fehler` | compteur d'erreurs en JSON |
| `status_api`, `config_api`, `kvs_set_api?data={…}` | mesures, lecture et écriture des réglages, transmises depuis le Shelly ([référence API](API.md)) |
| `/schedule` | lire (GET) et enregistrer (POST) le planning |
| `/prices`, `/prices/config` | lire les prix et les réglages (GET), enregistrer les réglages (POST) |
| `/prices/weiter` | Reprendre un plan de prix en pause (POST, à partir de 8.8.0) |
| `/prices/probelauf` | journal des décisions des 14 derniers jours dans un fichier (GET, à partir de 8.7.5) |
| `/einspeisung` | lire (GET, `?mess=1` avec la puissance actuelle) et enregistrer (POST) l'[injection](#injection-dans-le-flux-dénergie) |
| `/versions` | versions et manifeste des versions |
| `/hems` | [état HEMS](#hems) par batterie en JSON (dès 8.11.0) |
| `/standort` | position du Shelly tableau de bord pour les heures du soleil |

## Bon à savoir

- **Pas de mot de passe :** toute personne du réseau domestique peut ouvrir le tableau de bord et modifier les réglages, y compris sous `/setup`. **Ne jamais** exposer le proxy à Internet par redirection de port.
- **Numéro de script :** il reste le même lors d'une mise à jour via le Configurator. Si le script est recréé, il change – le saisir alors sous `/setup`, sans redémarrage.
- **Nouvelle version du tableau de bord :** script Python et Synology avec planificateur de tâches : remplacer `zendure-dashboard-neu.html` et recharger la page. Programme : télécharger à nouveau. Paquet Synology : installer le nouveau `.spk` via « Installation manuelle ». Home Assistant : mettre l'app à jour.

## En cas de problème

**Première étape : diagnostic** (à partir de 7.0.0) – dans le pied de page du tableau de bord à côté de « Aide », ou directement `http://<proxy>:8000/diagnose`.

- **Autocontrôle :** vérifie les versions (à partir de 7.1.0 avec zendash 4.7.1 aussi celle du Controller et si son script tourne), l'accès au Shelly et au KVS, les appareils hors ligne, le watchdog, le planning, la décharge désactivée avec sa raison, les cellules sous le seuil d'alerte et sous le seuil de libération, les appareils et packs de batterie sous 5 °C, les erreurs d'accès et (à partir de 7.7.1) l'absence de position dans le Shelly quand la réserve, le calibrage au coucher du soleil ou le réveil par grand froid en a besoin. Rouge = erreur, orange = avertissement, bleu = remarque.
- **Diagnostic pour le support :** rassemble versions, constats, valeurs des appareils, planning (à partir de 7.7.1 avec « position présente/absente » et les heures du soleil du jour, sans coordonnées ; à partir de 7.8.0 avec le SoC au coucher du soleil des 30 derniers jours), `config_api`, `status_api`, (à partir de 7.2.0) mémoire, erreurs et durée de fonctionnement des scripts zendash et Controller et les 300 dernières lignes du journal du proxy dans un fichier texte. Adresses, numéros de série, clés, adresses e-mail et noms d'utilisateur dans les chemins sont remplacés, les noms des appareils au choix aussi. À lire avant de le transmettre – la page affiche le texte complet. **Journal complet (14 jours)** (à partir de 8.9.0) télécharge en plus toutes les lignes conservées, avec les mêmes remplacements.
- **Poser une question :** ouvre une nouvelle question dans les [discussions GitHub](https://github.com/surfer1264/Zendure-Stuff/discussions) avec un modèle. Y joindre le fichier de diagnostic.

| Symptôme | Solution |
| --- | --- |
| Page vide, « Failed to fetch » | fichier HTML ouvert par double-clic. L'ouvrir via `http://localhost:8000/` |
| Page de configuration au lieu du tableau de bord | proxy pas configuré, ou `zendure_proxy_config.json` absent ou endommagé. Reconfigurer |
| « Speichern & testen » signale une erreur | IP ou numéro de script incorrect – vérifier avec le test de l'[étape 2](#lancer-comme-processus-python). Utiliser l'IP du **Shelly tableau de bord** |
| « Erreur au chargement de la configuration » | Shelly injoignable ou numéro de script modifié – vérifier `/setup` |
| Mention de version jaune dans le pied de page | script trop ancien – mettre le script à jour |
| 404 sous `http://localhost:8000/` | `zendure-dashboard-neu.html` absent à côté du proxy et un niveau au-dessus. Le résumé de démarrage liste les emplacements cherchés |
| La configuration ne s'enregistre pas | pas de droit d'écriture dans le dossier (p. ex. `C:\Program Files`) |
| Les réglages n'ont pas d'effet | mettre `kvsEnabled: true` dans le Controller |
| Réglages perdus après redémarrage du Controller | mettre `kvsForceReseed: false` dans le Controller |
| Pas d'entrée « Planning » dans le menu | `zeitplan.py` absent à côté du proxy |
| Pas d'entrée « Prix de l'électricité » dans le menu | `preise.py` absent à côté du proxy |
| Pas de ligne de planning sur la carte d'appareil | planning arrêté, aucune plage, l'appareil ne suit pas le planning ou n'est pas surveillé par le watchdog (`watch: true`) |
| Le planning commute à la mauvaise heure | vérifier l'heure ou le fuseau horaire de l'ordinateur du proxy ; `/zeitplan` affiche l'heure du proxy |
| Inaccessible depuis le téléphone | `http://` au lieu de `https://`, IP de la ligne « Im Netz », autorisation du pare-feu |
| Aucune commande ne réagit | page verrouillée – toucher le cadenas |
| Clés KVS, adresses IP, codes bruts absents | bouton **Détails** (`</>`) ou touche **T** |
| « Konnte Port 8000 nicht oeffnen » | proxy déjà lancé ou port occupé |
