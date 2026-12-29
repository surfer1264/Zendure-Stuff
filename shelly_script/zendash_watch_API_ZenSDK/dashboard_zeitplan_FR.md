<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](dashboard_zeitplan.md) · [:gb: English](dashboard_zeitplan_EN.md) · :fr: **Français**

# Planning

[← retour au tableau de bord](dashboard_FR.md)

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
- **Batterie pleine** (`socLimit` 1) pendant un blocage : la libération n'a lieu que lorsque **tous** les appareils sont pleins (à partir de 9.2.2). Le régulateur interdit alors l'injection (`gridReverse` 2), et sans libération le solaire n'arriverait pas dans la maison. Si un seul appareil est plein, il reste bloqué : le firmware laisse passer son solaire, et l'export charge les autres appareils. Chaque appareil est rebloqué séparément dès qu'il n'est plus signalé plein et que sa batterie fournit plus de 30 W.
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
