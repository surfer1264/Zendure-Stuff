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

    Pour cela, faire tourner le proxy en permanence : comme [app Home Assistant](../doku/install_ha_FR.md), sur un [Synology](../doku/install_synology_FR.md), un Raspberry Pi ou un [vieux téléphone Android](termux_FR.md). Pour le tableau de bord seul, il suffit de le lancer au besoin – la régulation (Controller) et les notifications (watchdog) tournent sur les Shelly sans le proxy.

## Utilisation

Le tableau de bord se trouve à l'adresse `http://<adresse-du-proxy>:8000/`.

### Organisation de la page

| Zone | Contenu |
| --- | --- |
| **En-tête** | point d'état avec l'heure et la date, à côté lever et coucher du soleil. **Cadenas**, menu **⚙ Affichage** |
| **Vue d'ensemble – Maintenant** | soutirage/injection réseau et puissance Solarflow (somme de toutes les batteries), chacun avec une courbe |
| **Vue d'ensemble – Régulation** | consigne, blocage de décharge et décharge fixe pour toutes les batteries |
| **Appareils / Flux d'énergie** | bascule entre les [cartes d'appareil](#carte-dappareil) et le [flux d'énergie](#flux-dénergie), à côté le bouton **Détails** |
| **Pied de page** | version, avis de mise à jour, erreurs de requête, **Aide**, **Diagnostic** et **Rapport** (seulement si un rapport existe, à partir de 9.0.0). **Plus ▾** affiche la configuration (IP/ID du script, ThingSpeak, ThingsBoard), l'historique et la dernière mise à jour |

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
| **Console des batteries** | ouvre la [console des batteries](#console-des-batteries), seulement si le proxy la fournit (à partir de 9.4.0) |
| **Configurer les Shelly** | ouvre la page `/setup` : Shelly du tableau de bord, injection, chercher des Shelly (à partir de 9.2.0), voir [Configuration](#configurer) |
| **Injection** | affiche ou masque l'injection supplémentaire dans le flux d'énergie, lien « configurer » vers `/setup`, voir [Injection dans le flux d'énergie](#injection-dans-le-flux-dénergie) |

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

La bascule **Appareils | Flux d'énergie** change de vue. Le bouton rond **Détails** (`</>`) à côté affiche les clés KVS (p. ex. `zdmc_setpoint`), les adresses IP et le bloc **Détails techniques** sur chaque carte. Les deux réglages valent par navigateur.

| Zone | Contenu |
| --- | --- |
| **En-tête** | nom, point en ligne, flamme quand le chauffage est actif (`heatState` = 1), flocon de neige tant que l'appareil est en protection contre le froid parce qu'une batterie est passée sous 0 °C (`is_error` = 1 et pack le plus froid sous 10 °C, à partir de zendash 4.8.0). État au raccordement AC : « injecte », « charge depuis le réseau », « hors réseau » (seulement sortie hors réseau ≥ 5 W), « veille » (le PV peut charger pendant ce temps). En cas de panne « injoignable » ou « obsolète ». À droite, l’icône [Toutes les valeurs](#toutes-les-valeurs) (seulement avec le proxy, dès 9.1.0) |
| **Puissance** | puissance au raccordement AC |
| **Barre de charge** | état de charge (SOC). Hachuré : sous la réserve (`minSoc`) et au-dessus de la limite de charge. En dessous la plage de travail, p. ex. `Plage 15–100 %`, et la part utilisable. À droite « 100 % : il y a N jours », un appui affiche la date ([Dernière charge complète](readme_FR.md#dernière-charge-complète)) |
| **Valeurs** | PV, batterie (+ charge, − décharge) et hors réseau. En dessous température et cellule la plus faible |
| **Remarques** | seulement les écarts : pleine ou vide bloquée, `socSet`/`minSoc` différents, export interdit, décharge bloquée, charge manuelle active, intégré à HEMS (dès 8.11.0, voir [HEMS](#hems)). Sinon « Aucune remarque ». À partir de 6.8.0 avec zendash 4.7.0, la raison s'affiche : « décharge désactivée · blocage tension / planning / à la main / externe (p. ex. Home Assistant) ». Si la cellule la plus faible passe sous le seuil d'alerte du watchdog (`minVoltWarn`), « cellule sous le seuil d'alerte » s'affiche en rouge, même si la décharge est autorisée |
| **Planning** | seulement avec un [planning](#planning) actif : état et prochain changement, p. ex. « Planning · bloqué jusqu'à 17:00 », en dessous une barre pour aujourd'hui (turquoise = injection zéro, orange = décharge fixe, bleu = charge, trait rouge = maintenant). Un appui ouvre le planning |
| **Réglages** | onglets **Régulation · Hors réseau · Charge**, seulement déverrouillé. « Hors réseau » seulement pour les appareils avec sortie hors réseau. Après le chargement de la page et après le déverrouillage, chaque carte est sur « Régulation » ; les brouillons non appliqués sont abandonnés |
| **Détails techniques** | seulement avec **Détails** : valeur cible et valeur sur l’appareil (`minSoc`, `maxSoc` / `socSet`, hors réseau), nombre de packs (à partir de zendash_watch 4.9.0), pack le plus frais, `minVol` la plus basse, seuil de blocage, HEMS, clés KVS et IP. **Jaune** signifie : la cible et l’appareil diffèrent (`minSoc` et hors réseau seulement après 75 s). `outputHomePower` est la puissance vers la maison indiquée par l’appareil, « calculé » en dessous celle issue du PV, de la batterie et du hors réseau. Si les deux diffèrent durablement, la valeur est bloquée dans l’appareil. Dès 9.4.1, `acMode`, `socLimit`, `gridReverse`, `heatState` et les valeurs par pack ne figurent plus que dans [Toutes les valeurs](#toutes-les-valeurs). Les mêmes lignes sont côte à côte dans toutes les cartes ; un libellé trop long est raccourci par « … » (en entier au survol) |

### HEMS

À partir de 8.11.0, la carte d'appareil affiche la remarque **« Dans HEMS – Zendure régule aussi »** quand une batterie fait partie de HEMS dans l'app Zendure. HEMS régule alors en plus du contrôleur. Pour une régulation par le contrôleur, désactiver HEMS pour cette batterie dans l'app Zendure.

- Le proxy interroge pour cela la console locale de la batterie (firmware récent) : `POST http://<IP-batterie>/rpc` avec `{"method":"HEMS.GetLcnStatus"}`. Seul compte `sysState` : 0 = pas dans HEMS, toute autre valeur = dans HEMS.
- Il n'interroge que lorsque le tableau de bord est ouvert, au plus toutes les 5 minutes par batterie. La réponse fait environ 600 octets. Les Shelly ne sont pas concernés.
- Si une batterie ne répond pas ou si son firmware n'a pas encore de console, aucune remarque ne s'affiche.
- **Détails** montre toujours la ligne HEMS : « oui », « non », « non interrogeable » (firmware sans console locale) ou `–` tant qu'il n'y a pas de données.
- Le **diagnostic** pour le support interroge chaque batterie à nouveau lors de sa création et écrit le résultat dans la section « HEMS » : dans HEMS ou non, firmware sans console, injoignable (à partir de 8.11.1). HEMS n'apparaît pas dans l'autocontrôle.

### Toutes les valeurs

Dès 9.1.0, l’icône à droite dans l’en-tête de la carte d’appareil affiche toutes les valeurs d’une batterie dans une fenêtre à part : l’appareil en haut, en dessous un module par pack avec niveau de charge, puissance (▲ décharge, ▼ charge), tension de cellule min.–max., écart et température. Toucher l’appareil ou un pack affiche toutes ses valeurs à droite (en dessous sur un téléphone).

- Seulement avec le proxy. Sans proxy, l’icône n’apparaît pas. Elle fonctionne aussi quand la commande est verrouillée, car elle ne modifie rien.
- Le proxy interroge la batterie (`GET http://<IP-batterie>/properties/report`) seulement tant que la fenêtre est ouverte : à l’ouverture, puis toutes les 32 s. Passer de l’appareil aux packs ne déclenche pas de nouvelle requête. Les Shelly ne sont pas concernés.
- Seules les valeurs de signification connue sont affichées, converties et avec unité, la valeur brute au survol. Numéros de série seulement avec les 4 derniers caractères.
- Si la batterie ne répond pas, les dernières valeurs restent affichées avec un avis et leur âge.

### Console des batteries

À partir de 9.4.0, la page `/konsole` (menu « Affichage » → **Console des batteries**) montre ce que la console locale des batteries connaît en plus du rapport : durée de fonctionnement depuis le dernier démarrage, micrologiciel par module, compteurs d'énergie et packs. **Commande seule** interroge d'autres valeurs, avec un filtre de texte.

- La batterie doit avoir le micrologiciel réseau 3.x. Sans console locale, la page affiche une remarque.
- **Lecture seule, uniquement sur demande :** ouvrir la page ou toucher une batterie charge l'aperçu une fois, **Interroger** exactement une commande. Ensuite la page n'interroge plus rien, même si elle reste ouverte. La même requête n'atteint la batterie qu'une fois par minute au plus. Les Shelly ne sont pas concernés.
- Numéros de série, clés et adresses IP apparaissent toujours sous la forme `***`. **Copier les valeurs pour l'assistance** place l'aperçu dans le presse-papiers. Jeter un œil avant de partager.
- Le début du comptage des compteurs d'énergie est inconnu.
- Le **diagnostic** contient l'état d'erreur de chaque batterie (`Device.GetError`) tel que la batterie le signale.
- La même chose existe en script pour la ligne de commande : [zen_konsole](../zen_konsole/readme.md) (en allemand).

### Flux d'énergie

Affiche PV, appareil, batterie, maison, réseau et hors réseau. Les points suivent le sens du flux, plus rapides et plus épais avec plus de puissance. Réseau et maison couvrent toujours tous les appareils (maison = solde réseau + somme des sorties + [injection](#injection-dans-le-flux-dénergie)). Le hors réseau n'apparaît que si un appareil de la sélection a une prise hors réseau ; si elle est coupée, il est indiqué « prise désactivée ».

| Commande | Effet |
| --- | --- |
| **Choix de l'appareil** (en haut à gauche) | Total ou un seul appareil. S'il ne tient pas sur une ligne, il défile horizontalement. Mémorisé |
| **Arrière-plan** (bouton rond, en haut à droite) | passe de **Désactivé → Image → Animé**, l'icône montre l'état. Par défaut : Désactivé. Masqué sans position sur le Shelly |
| **Plein écran** (bouton à quatre coins) | téléphone et tablette en paysage uniquement : flux d'énergie sur tout l'écran. Quitter avec le même bouton, le geste retour ou en tournant en portrait |

**Arrière-plan :** soleil, lune et ciel suivent l'heure, la saison et la phase de la lune, calculés à partir du lever et du coucher du soleil. Si le PV produit nettement moins que les meilleurs jours des deux dernières semaines à la même heure, le ciel se voile et jusqu'à quatre nuages s'ajoutent. Le jour, les nuages projettent leur ombre sur les collines et le toit solaire brille d'autant plus que le PV produit. Selon le mois : neige (décembre–février), floraison (avril/mai), champ de blé (fin d'été), feuillage d'automne ; décalé d'une demi-année dans l'hémisphère sud. « Animé » fait passer les nuages avec leur ombre et scintiller les étoiles, avec des étoiles filantes en plein été. En mode clair, le flux d'énergie prend les couleurs du mode sombre quand le ciel est sombre. Avec « réduire les animations » sur l'appareil, tout reste immobile.

**Plein écran :** l'écran reste allumé si le navigateur le permet (https uniquement, p. ex. Home Assistant). Sur iPhone, Safari garde ses barres ; en app sur l'écran d'accueil, non.

Sur écran étroit, le flux d'énergie défile latéralement.

#### Injection dans le flux d'énergie

Pour une autre injection dans le foyer (p. ex. centrale de balcon) mesurée par un Shelly. Sans elle, le flux d'énergie affiche une consommation de la maison trop basse de cette puissance. La régulation n'est pas concernée.

Configuration sur la page **Configurer les Shelly** (`/setup`, à partir de 9.2.0), carte **Injection dans le flux d'énergie**. Sous **Affichage → Injection** ne restent que l'interrupteur d'affichage et le lien « configurer ».

| Champ | Effet |
| --- | --- |
| **Afficher dans le flux d'énergie** | activé/désactivé, enregistre immédiatement (même interrupteur que sous **Affichage → Injection**) |
| **Nom dans le flux d'énergie** | libellé du nœud, 24 caractères au plus |
| **Shelly 1 … 4** | jusqu'à quatre Shelly, les valeurs s'additionnent, un seul nœud commun. Sous chaque adresse : type, puissance actuelle et champ lu. ✕ vide la ligne |
| **Enregistrer et tester** | interroge chaque adresse à titre de test. En cas d'erreur rien n'est enregistré et le message indique l'adresse |

Au lieu de chercher l'adresse, utiliser **Chercher des Shelly** sur la même page (voir [Configuration](#configurer)) : **Reprendre** inscrit un Shelly trouvé dans la ligne libre suivante, puis enregistrer avec **Enregistrer et tester**.

- Enregistré sur le proxy (`zendure_einspeisung_config.json`), valable pour tous les navigateurs.
- Le proxy n'interroge les Shelly que tant que quelqu'un regarde le flux d'énergie. Pris en charge : Plug/1PM/2PM (`Switch`, canal 0), PM Mini (`PM1`), EM (`EM1`, canal 0), Pro 3EM (`EM`, total), Gen1 (`/status`, 3EM en total). Pas de choix du canal : sur les appareils à plusieurs canaux, le canal 0 compte. Pas de protection par mot de passe sur le Shelly.
- C'est la valeur absolue de la puissance qui compte ; sous 5 W, elle vaut 0.
- Le nœud n'apparaît que pour **Total**. Si un Shelly est hors ligne, il est indiqué « 1 sur 2 hors ligne » ; si tous le sont, le nœud devient gris et n'entre pas dans le calcul de la maison.

### Planning

Le proxy autorise et bloque la décharge selon l'heure et charge sur le réseau à heures fixes. On planifie des **plages de décharge** et des **plages de charge**. Ce qui s'applique en dehors des plages se choisit sous la liste des plages (**En dehors des plages**, à partir de 6.6.0) : **Bloqué** (par défaut, comme avant) ou **Injection zéro**. Un planning vaut pour tous les appareils. Les plages ne doivent pas se chevaucher, mais peuvent se suivre directement. Si charge et décharge se suivent directement (y compris l'injection zéro en dehors des plages), la première minute reste bloquée : à l'heure prévue, l'ancienne plage est terminée, une minute plus tard la nouvelle commence. Ainsi le proxy n'écrit jamais la fin et le début en même temps dans le KVS, et l'appareil change de sens en passant par la veille.

👉 Tout sur le planning : **[Planning](dashboard_zeitplan_FR.md)**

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
| **Cellule la plus faible** | significative seulement en charge. Pour les batteries surveillées (seuil sous **Détails**) : jaune sous `minVoltReset`, rouge sous `minVoltWarn`. Sinon jaune sous 3,0 V, rouge sous 2,8 V |
| **État** | en clair, p. ex. « pleine, charge bloquée », « vide, décharge bloquée », « export interdit ». Les codes bruts (`socLimit`, `gridReverse`) se trouvent dans [Toutes les valeurs](#toutes-les-valeurs) |
| **Écarts** | l'appareil diffère de la configuration, p. ex. « Limite de charge 90 % · différent, configuration 100 % », « Réserve sur l'appareil 15 % · différent, KVS 20 % ». Réserve et hors réseau seulement après environ 1 min. Cause habituelle : app ou Home Assistant |
| **Résumé** | « Décharge : autorisée · Charge réseau : bloquée » |
| **Pied de page** | versions (jaune si le script ne correspond pas), dernière mise à jour, **Aide**, liens vers [ThingSpeak](thingspeak.md) et [ThingsBoard](thingsboard.md). `config_api` et `status_api` seulement avec **Détails** |

**Explications :** les termes soulignés en pointillé affichent une courte explication au toucher ou au survol.

**Actualisation :** mesures toutes les 4 s, réglages modifiés ailleurs (p. ex. Home Assistant) après 30 s environ au plus. Dans un onglet en arrière-plan, les requêtes sont suspendues.

**Problèmes de connexion :** une coupure isolée reste invisible. Après deux requêtes échouées de suite, la raison (p. ex. « HTTP 502 pour status_api (délai dépassé) ») et « Problème de connexion » apparaissent ; les cartes pâlissent (« obsolète »), les animations s'arrêtent. Le proxy compte les erreurs par jour (délai dépassé après 5 s, 10 s pour `config_api` ; « injoignable » ; erreurs du Shelly). S'il y a eu des erreurs aujourd'hui, le pied de page affiche **« Erreurs de requête aujourd'hui : … »**. Données brutes : `/proxy_fehler`.

Cadence des requêtes, interface et plages de valeurs : [description de l'API](API.md).

### Prix de l'électricité

À partir de 8.2.0, le proxy affiche sur `/preise` le prix de bourse de l'électricité (day-ahead, quarts d'heure) pour aujourd'hui et demain. Il en calcule quand charger, décharger ou attendre est rentable. Par défaut, ce n'est qu'un aperçu ; la commutation commence avec « Commuter » (à partir de 8.8.0).

👉 Tout sur le prix de l'électricité : **[Prix de l'électricité](dashboard_strompreis_FR.md)**

### Statistiques du rapport

À partir de 8.10.0, le proxy crée lui-même le [rapport de l'analyse des journaux](../stat/auswertung/readme.md). Le log grabber, `analyse.cmd` et un ordinateur allumé la nuit ne sont plus nécessaires. Cela vaut pour toutes les façons de faire tourner le proxy : Python, programme sous Windows ou macOS et app dans Home Assistant.

- **Désactivé par défaut.** À activer dans le menu « Affichage » sous **Statistiques du rapport** (page `/statistik`). Tant que c'est désactivé, le proxy ne se connecte pas au contrôleur et ne crée aucun fichier.
- **Enregistrement :** le proxy enregistre le journal du Shelly contrôleur, un fichier par jour. Il connaît l'adresse du contrôleur grâce à zendash (4.7.1 ou plus récent). Les numéros de série et les clés sont remplacés avant l'écriture.
- **Condition :** « WebSocket debug » doit être activé sur le Shelly contrôleur (page web du Shelly → Settings → Debug). S'il est désactivé, la page l'indique et l'active d'un clic. Un Shelly contrôleur avec mot de passe n'est pas encore pris en charge. Si le proxy tourne comme script Python, il faut Python 3.8 ou plus récent.
- **Analyse chaque nuit à 00:20**, plus le bouton **Analyser maintenant**. Le rapport apparaît dans le pied de page sous **Rapport**, touche **B**. La page propose aussi **Ouvrir le rapport** et **Télécharger** (enregistre `bericht_<date>.html`, à partir de 9.0.0).
- **Télécharger le journal** (à partir de 9.0.2) : le journal du contrôleur enregistré, du jour **du** au jour **au**, en un fichier `shelly_debug_<du>_<au>.log.gz`, préréglé sur hier et aujourd'hui, plus les boutons **Aujourd’hui**, **Hier** et **Hier + aujourd’hui**. Au plus 7 jours à la fois, les jours sans journal sont ignorés. Aujourd'hui est complet : les lignes pas encore écrites sur la carte sont incluses. Un morceau coupé par une panne de courant est omis, le fichier s'ouvre avec n'importe quel outil de décompression et convient à l'analyse du journal.
- **Stockage :** dossier `statistik` à côté de la configuration du proxy (Home Assistant : `/data/statistik`). Les journaux sont conservés 60 jours, les valeurs journalières durablement dans le sous-dossier `archiv` (à partir de 9.3.0, ne pas supprimer). L'écriture a lieu toutes les 10 minutes, déjà compressée, un peu plus de 300 Ko par jour (ménage les cartes SD).
- Les réglages de l'analyse (période, appareils, seuils) sont ceux du modèle `analyse_config.json`. Pour les modifier, placer `analyse_config_local.json` dans le dossier `statistik`.

## Installation

Il existe **un** proxy (`zendure_proxy.py`) : en programme pour Windows et Mac, en script Python, en paquet pour Synology, en app dans Home Assistant et sur un téléphone Android. Comment le lancer sur ton appareil : **[Installation](../doku/installation_FR.md)**.

### Prérequis

- Script [zenDash API + Watchdog](readme_FR.md) sur le Shelly tableau de bord avec **`api.enabled: true`**.
- Pour **modifier les réglages** : `kvsEnabled: true` et `kvsForceReseed: false` dans le Controller. Sans KVS, le tableau de bord ne fait qu'afficher.

> **Versions :** tableau de bord/proxy et script ont leurs propres numéros ; le pied de page affiche les deux (p. ex. « v6.0.2 · Script v4.6.0 »). Jaune = script trop ancien. Une version plus récente sur GitHub affiche « ⬆ Mise à jour … disponible » (désactivable avec `--no-update-check`).

### Configurer

1. **Trouver le numéro de script :** interface web du Shelly tableau de bord → **Scripts**, p. ex. `id: 1`. Envoyé par le Configurator, le script s'appelle `zd`.
2. **Test :** ouvrir `http://<IP-du-Shelly-tableau-de-bord>/script/<numéro-du-script>/status_api` dans le navigateur. Une ligne de données doit apparaître.
3. **Lancer le proxy** comme décrit sous [Installation](../doku/installation_FR.md) pour ton appareil, et l'ouvrir dans le navigateur.
4. **Configurer :** à la première visite, la page **Configurer les Shelly** s'affiche. Saisir l'**adresse IP** (du **Shelly tableau de bord**, pas du Controller) et l'**ID du script**, puis **« Enregistrer et tester »**. En cas d'erreur, rien n'est enregistré. Les réglages sont dans `zendure_proxy_config.json` ; les modifier plus tard via **Affichage → Configurer les Shelly** ou sous `http://<adresse-du-proxy>:8000/setup`.

**Chercher des Shelly** (à partir de 9.2.0) : sur la même page, **Chercher** interroge les 254 adresses du réseau du Shelly tableau de bord (avant la première configuration : le réseau du proxy), environ 10 secondes. La recherche ne se lance que sur appui du bouton et seulement dans les réseaux privés (`10.x`, `172.16–31.x`, `192.168.x`) ; le réseau se modifie dans le champ **Réseau**, p. ex. dans le réseau Docker de Home Assistant. Chaque résultat indique nom, type, IP, champ de puissance et puissance actuelle. Si un Shelly fait tourner le script zendash_watch, **Comme Shelly du tableau de bord** reprend l'IP et l'ID du script. Les Shelly sans mesure de puissance ou avec mot de passe sont grisés.

Remarques : toujours `http://`, pas `https://`. Pare-feu Windows au premier lancement : **« Autoriser l'accès »** (réseau privé).

## Détails techniques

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

App Home Assistant : `/share/zendure/bericht.html`. Avec un rapport, le pied de page affiche le lien **Rapport**.
Si les [statistiques du rapport](#statistiques-du-rapport) sont activées et ont déjà un rapport, le proxy affiche celui-ci en premier.

### Adresses du proxy

Toutes les adresses sont relatives à `http://<adresse-du-proxy>:8000/`, dans Home Assistant à l'adresse de l'app.

| Adresse | Contenu |
| --- | --- |
| `/` | tableau de bord (`/klassisch` et `/neu` y redirigent) |
| `/setup` | configurer les Shelly : Shelly du tableau de bord, injection, recherche (à partir de 9.2.0) |
| `/setup/suche` | chercher des Shelly dans le réseau /24 (POST, `{"netz": "192.168.178.0"}` facultatif, à partir de 9.2.0) |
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
| `/einspeisung` | lire (GET, `?mess=1` avec la puissance actuelle, `?detail=1` avec type et champ par Shelly) et enregistrer (POST) l'[injection](#injection-dans-le-flux-dénergie) |
| `/versions` | versions et manifeste des versions |
| `/hems` | [état HEMS](#hems) par batterie en JSON (dès 8.11.0) |
| `/report?dev=<id>` | [Toutes les valeurs](#toutes-les-valeurs) : rapport d’une batterie en JSON, seulement les appareils de `config_api` (dès 9.1.0) |
| `/konsole` | [console des batteries](#console-des-batteries), nécessite `konsole.py` et `zen_konsole.py` (à partir de 9.4.0) |
| `/konsole_geraete`, `/konsole_api?dev=<id>&cmd=<commande>` | batteries et commandes autorisées, une réponse masquée en JSON (à partir de 9.4.0) |
| `/standort` | position du Shelly tableau de bord pour les heures du soleil |

## Bon à savoir

- **Pas de mot de passe :** toute personne du réseau domestique peut ouvrir le tableau de bord et modifier les réglages, y compris sous `/setup`. **Ne jamais** exposer le proxy à Internet par redirection de port.
- **Numéro de script :** il reste le même lors d'une mise à jour via le Configurator. Si le script est recréé, il change – le saisir alors sous `/setup`, sans redémarrage.
- **Nouvelle version du tableau de bord :** script Python et Synology avec planificateur de tâches : remplacer `zendure-dashboard-neu.html` et recharger la page. Programme : télécharger à nouveau. Paquet Synology : installer le nouveau `.spk` via « Installation manuelle ». Home Assistant : mettre l'app à jour.

## En cas de problème

**Première étape : diagnostic** (à partir de 7.0.0) – dans le pied de page du tableau de bord à côté de « Aide », ou directement `http://<proxy>:8000/diagnose`.

- **Autocontrôle :** vérifie les versions (à partir de 7.1.0 avec zendash 4.7.1 aussi celle du Controller et si son script tourne), l'accès au Shelly et au KVS, les appareils hors ligne, le watchdog, le planning, la décharge désactivée avec sa raison, les cellules sous le seuil d'alerte et sous le seuil de libération, les appareils et packs de batterie sous 5 °C, les erreurs d'accès et (à partir de 7.7.1) l'absence de position dans le Shelly quand la réserve, le calibrage au coucher du soleil ou le réveil par grand froid en a besoin. Rouge = erreur, orange = avertissement, bleu = remarque.
- **Diagnostic pour le support :** rassemble versions, constats, valeurs des appareils, planning (à partir de 7.7.1 avec « position présente/absente » et les heures du soleil du jour, sans coordonnées ; à partir de 7.8.0 avec le SoC au coucher du soleil des 30 derniers jours), `config_api`, `status_api`, (à partir de 7.2.0) mémoire, erreurs et durée de fonctionnement des scripts zendash et Controller et les 300 dernières lignes du journal du proxy dans un fichier texte. Dès 9.1.1 sans les requêtes courantes du tableau de bord et du navigateur comme `GET /status_api … 200` (les lignes remontent ainsi des heures au lieu de minutes ; les requêtes en erreur restent) et avec tous les réglages du pilotage par le prix (ligne « Einstellungen » sous le prix de l’électricité). Adresses, numéros de série, clés, adresses e-mail et noms d'utilisateur dans les chemins sont remplacés, les noms des appareils au choix aussi. À lire avant de le transmettre – la page affiche le texte complet. **Journal complet (14 jours)** (à partir de 8.9.0) télécharge en plus toutes les lignes conservées, avec les mêmes remplacements.
- **Poser une question :** ouvre une nouvelle question dans les [discussions GitHub](https://github.com/surfer1264/Zendure-Stuff/discussions) avec un modèle. Y joindre le fichier de diagnostic.

Causes générales et dépannage des autres parties : **[En cas de problème](../doku/fehlersuche_FR.md)**. Spécifique au tableau de bord et au proxy :

| Symptôme | Solution |
| --- | --- |
| Page vide, « Failed to fetch » | fichier HTML ouvert par double-clic. L'ouvrir via `http://localhost:8000/` |
| Page de configuration au lieu du tableau de bord | proxy pas configuré, ou `zendure_proxy_config.json` absent ou endommagé. Reconfigurer |
| « Speichern & testen » signale une erreur | IP ou numéro de script incorrect – vérifier avec le test de l'[étape 2](#configurer). Utiliser l'IP du **Shelly tableau de bord** |
| « Erreur au chargement de la configuration » | Shelly injoignable ou numéro de script modifié – vérifier `/setup` |
| 404 sous `http://localhost:8000/` | `zendure-dashboard-neu.html` absent à côté du proxy et un niveau au-dessus. Le résumé de démarrage liste les emplacements cherchés |
| La configuration ne s'enregistre pas | pas de droit d'écriture dans le dossier (p. ex. `C:\Program Files`) |
| Pas d'entrée « Planning » dans le menu | `zeitplan.py` absent à côté du proxy |
| Pas d'entrée « Prix de l'électricité » dans le menu | `preise.py` absent à côté du proxy |
| Pas de ligne de planning sur la carte d'appareil | planning arrêté, aucune plage, l'appareil ne suit pas le planning ou n'est pas surveillé par le watchdog (`watch: true`) |
| Le planning commute à la mauvaise heure | vérifier l'heure ou le fuseau horaire de l'ordinateur du proxy ; `/zeitplan` affiche l'heure du proxy |
| Aucune commande ne réagit | page verrouillée – toucher le cadenas |
| Clés KVS, adresses IP absentes | bouton **Détails** (`</>`) ou touche **T**. Codes bruts comme `acMode` : [Toutes les valeurs](#toutes-les-valeurs) |
| « Konnte Port 8000 nicht oeffnen » | proxy déjà lancé ou port occupé |
