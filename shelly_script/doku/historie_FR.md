<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](historie.md) · [:gb: English](historie_EN.md) · :fr: **Français**

# Historique

[← retour à la page d'accueil](../readme_FR.md) · [Téléchargements](downloads_FR.md)

D'un script pour une seule batterie à la suite complète, dans l'ordre du développement. Les dates proviennent de l'historique GitHub, état au 30.12.2026.

## En un coup d'œil

| Étape | Début | Nouveauté |
|---|---|---|
| 1. Watchdog | 01.05.2026 | surveiller les batteries et envoyer des messages |
| 2. Controller, une batterie | 10.07.2026 | injection zéro sur le Shelly, sans cloud |
| 3. Controller, plusieurs batteries (chargeurs AC) | 19.07.2026 | plusieurs batteries agissent comme une seule grande |
| 4. KVS | 23.07.2026 | modifier les réglages en cours de fonctionnement |
| 5. Tableau de bord | 25.07.2026 | tout voir et commander dans le navigateur |
| 6. Controller, plusieurs batteries avec PV | 03.08.2026 | bien gérer le surplus solaire et les batteries pleines |
| 7. Configurateur et assistant local | 20.08.2026 | configurer et charger sans programmer |
| 8. Application Home Assistant | 19.09.2026 | tableau de bord et configurateur directement dans Home Assistant |
| 9. EXE et programme Mac | 20.09.2026 | démarrer sans Python |
| 10. La suite | 23.09.2026 | première version commune |
| 11. Statistiques de fonctionnement | 07.10.2026 | mesurer et évaluer la qualité de régulation |
| 12. Rapports | 24.10.2026 | l'évaluation sous forme de page prête à lire |
| 13. Planning | 11.11.2026 | charger et décharger selon l'heure |
| 14. Planning selon le prix | 17.12.2026 | charger et décharger selon le prix de l'électricité |
| 15. Application Synology | 23.12.2026 | tableau de bord et configurateur sur le DiskStation |
| 16. Tout dans une seule version | 23.12.2026 | tous les composants réunis, statistiques de fonctionnement comprises |

## 1. Watchdog

Le plus ancien élément de la suite actuelle.

- **01.05.2026 :** première version pour une batterie. Elle signale une batterie pleine et une tension de cellule trop basse, ainsi que l'état au lever et au coucher du soleil.
- **28.07.2026 :** watchdog multiple pour plusieurs batteries.
- **23.09.2026 :** le watchdog et l'interface du tableau de bord deviennent un seul script (`zendash_watch`).
- **03.10.2026 :** blocage en sous-tension : si une cellule descend trop bas, le watchdog bloque la décharge.
- **06.11.2026 :** message lorsque le chauffage d'une batterie s'allume.

## 2. Controller : une batterie (Single Device)

- **10.07.2026 :** première injection zéro sous forme de script Shelly (`zerooutput.js`), entièrement locale et sans cloud.
- **11.07.2026 :** amortissement, pour éviter les sauts de puissance.
- **15.07.2026 :** la charge depuis le réseau devient possible.
- **06.09.2026 :** l'ancien script pour une seule batterie est supprimé. Le Controller multi-appareils gère aussi une batterie seule.

## 3. Controller : plusieurs batteries, d'abord les chargeurs AC

- **19.07.2026 :** `zerooutput_multi.js` traite toutes les batteries comme une seule grande. La plus pleine fournit davantage, la plus vide charge davantage.
- **22.07.2026 :** les compteurs avec tête de lecture Tasmota sont également utilisables.
- **26.07.2026 :** version 2.0 avec protection contre un passage trop rapide entre charge et décharge.

Dans cette phase, la régulation convenait surtout aux batteries qui se chargent par la prise. Les panneaux solaires raccordés à la batterie elle-même n'étaient pas encore entièrement pris en compte.

## 4. KVS : réglages en cours de fonctionnement

Le KVS est la petite mémoire de données du Shelly. Le tableau de bord, Home Assistant et le planning l'utilisent pour communiquer avec le Controller.

- **23.07.2026 :** première version KVS (1.2.0), la consigne se modifie sans nouveau chargement du script.
- **24.07.2026 :** autoriser ou bloquer la décharge et la charge pour chaque batterie.
- **29.07.2026 :** version 2.2.0 : le Controller remarque immédiatement les modifications dans le KVS.
- **Septembre 2026 :** ajout de la puissance de charge et d'une puissance de décharge fixe.
- **02.11.2026 :** le mode hors réseau se commande aussi par le KVS.

## 5. Tableau de bord

- **25.07.2026 :** premier tableau de bord avec proxy en Python.
- **05.09.2026 :** version 2 avec son propre script pour l'interface.
- **31.10.2026 :** version 4.0 : nouveau design avec le flux d'énergie en page d'accueil.
- **18.11.2026 :** une injection supplémentaire, par exemple une centrale de balcon, apparaît dans le flux d'énergie.
- **05.12.2026 :** version 7.0 avec une page de diagnostic pour la recherche d'erreurs.
- **27.12.2026 :** fenêtre « Toutes les valeurs » avec toutes les données d'une batterie et de ses packs.
- **28.12.2026 :** configurer tous les Shelly sur une seule page, avec recherche sur le réseau.

## 6. Controller : plusieurs batteries avec PV

Une batterie qui a ses propres panneaux solaires continue de fournir du courant lorsqu'elle est pleine (bypass). Cela ne se commande pas et doit entrer dans le calcul.

- **03.08.2026 :** version 2.3.1 : une batterie se charge avec le surplus pendant qu'une autre, avec PV, continue d'alimenter la maison.
- **06.08.2026 :** version 2.3.2 : plusieurs batteries avec leur propre PV. Une batterie pleine n'empêche plus les autres de se charger.
- **09.08.2026 :** version 2.4.0 : le Controller décide si une batterie pleine peut injecter dans le réseau (`gridReverse`).
- **22.08.2026 :** version 4.0.0 : un minificateur réduit le script pour laisser plus de place sur le Shelly.
- **26.08.2026 :** version 4.2.2 : bypass réparti correctement, même avec plus de deux batteries.
- **17.10.2026 :** version 5.2.0 : plus calme à charge constante, rapide lors des sauts de charge.
- **26.10.2026 :** version 5.3.0 : moins de mémoire nécessaire à chaque interrogation.
- **25.12.2026 :** version 5.4.2 : également les batteries derrière un pont, par exemple le Hyper.

Depuis le **18.08.2026**, un simulateur permet en outre de tester la régulation sans appareils réels.

## 7. Configurateur et assistant local

- **20.08.2026 :** premier configurateur sous forme de page web.
- **13.09.2026 :** multi-configurateur, multilingue à partir du 19.09.
- **20.09.2026 :** assistant local : charger un script sur le Shelly en un clic.
- **25.09.2026 :** la version 2.0 met aussi à jour les installations existantes.
- **11.12.2026 :** la suite s'installe en quelques clics sur votre propre ordinateur.
- **22.12.2026 :** il n'est plus nécessaire de chercher les batteries et de les saisir à la main.

## 8. Application Home Assistant

- **19.09.2026 :** le tableau de bord avec proxy fonctionne comme application dans Home Assistant.
- **20.10.2026 :** le configurateur fonctionne aussi comme application, avec assistant intégré.
- **23.10.2026 :** dépôt d'applications séparé et léger [ha-zendure-apps](https://github.com/surfer1264/ha-zendure-apps). Il est rempli automatiquement depuis le dépôt principal.
- **20.12.2026 :** Home Assistant ne signale une mise à jour que lorsqu'une version est publiée.
- **22.12.2026 :** les statistiques de fonctionnement sont incluses dans l'application.

## 9. EXE et programme Mac

- **20.09.2026 :** l'assistant du configurateur sous forme de programme prêt à l'emploi pour Windows et Mac, sans installer Python.
- **23.09.2026 :** en plus, une version 32 bits pour les anciens ordinateurs Windows et des sommes de contrôle pour chaque fichier.
- **24.09.2026 :** le tableau de bord avec proxy existe aussi comme programme.
- **12.12.2026 :** nouveaux noms plus clairs : `Installer_smdc` pour le configurateur, `Dashboard_smdc` pour le tableau de bord.
- **22.12.2026 :** les statistiques de fonctionnement tournent aussi dans l'EXE, sans programme supplémentaire.

## 10. Des éléments séparés à la suite

- **23.09.2026 :** version 7.0, la première sous le nom « Zendure Multi-Device Suite ».
- **28./29.09.2026 :** connexion à ThingSpeak et ThingsBoard.
- **16.10.2026 :** site de documentation dédié sur GitHub Pages.
- **30.12.2026 :** page de licence dédiée, mention de licence dans les fichiers source.

## 11. Statistiques de fonctionnement

- **07.10.2026 :** qualité de régulation dans ThingsBoard, en continu et en valeur journalière.
- **24.10.2026 :** évaluation séparée des journaux du Controller sur l'ordinateur (`analyse.py`).
- **22.12.2026 :** statistiques de fonctionnement dans le proxy, la page du tableau de bord s'appelle « Statistiques du rapport ». Le proxy enregistre lui-même le journal et l'évalue chaque nuit. Un seul interrupteur suffit.
- **29.12.2026 :** version 9.3.0 : les valeurs journalières sont conservées durablement. La qualité de régulation se base sur les batteries configurées.

## 12. Rapports

- **24.10.2026 :** premier rapport sous forme de page HTML unique (`bericht.py`).
- **22.12.2026 :** le rapport est créé automatiquement et s'ouvre directement depuis le tableau de bord.
- **24.12.2026 :** rapport à télécharger et à transmettre, aussi sur téléphone dans l'application Home Assistant.
- **29.12.2026 :** le profil journalier s'adapte à la période choisie.

## 13. Planning

- **11.11.2026 :** décharge uniquement dans des plages horaires définies (tableau de bord 5.5, version 11.0).
- **15.11.2026 :** injection zéro ou puissance fixe pour chaque plage.
- **29.11.2026 :** charge depuis le réseau à heures fixes, plus une réserve par mois.
- **02.12.2026 :** calibrage auto : charger régulièrement à 100 %.
- **10.12.2026 :** réveil par grand froid pour les batteries en protection contre le froid.
- **14.12.2026 :** version 8.0 : plages selon le lever et le coucher du soleil.

## 14. Planning selon le prix de l'électricité

- **17.12.2026 :** prix de bourse et prix final pour aujourd'hui et demain, d'abord à titre d'information.
- **20.12.2026 :** essai : le proxy décide en direct, mais ne commute encore rien.
- **21.12.2026 :** version 8.8.0 : charge et décharge selon le prix, en fonction de test et désactivée par défaut.
- **24.12.2026 :** version 9.0 : une charge commencée se poursuit d'un seul tenant.

## 15. Application Synology

- **23.12.2026 :** paquet pour le tableau de bord (DSM 7), avec une entrée dans le menu principal du DiskStation (version 11.36).
- **23.12.2026 :** le paquet pour le configurateur suit le même jour (version 11.37).

Les deux paquets s'installent dans le Centre de paquets via « Installation manuelle » et sont reconstruits à chaque version.

## 16. Tout dans une seule version

La dernière grande étape : tous les composants sont réunis dans une seule version, statistiques de fonctionnement comprises.

- **11.12.2026 :** le paquet `zendure_suite.zip` fait partie de la version. L'assistant s'en sert pour installer les éléments choisis sur votre propre ordinateur.
- **22.12.2026 :** les statistiques de fonctionnement font partie intégrante du tableau de bord et sont donc présentes partout (version 11.35).
- **23.12.2026 :** la version 11.38 est la première à tout contenir :

| Composant | Comment il arrive chez l'utilisateur |
|---|---|
| Controller et watchdog | par le configurateur, sur le Shelly |
| Tableau de bord avec planning, planning selon le prix, statistiques de fonctionnement et rapports | EXE, programme Mac, application Home Assistant ou application Synology |
| Configurateur avec assistant local | EXE, programme Mac, application Home Assistant ou application Synology |
| Installation sur votre propre ordinateur | `zendure_suite.zip`, mis en place par l'assistant |

## Plus de détails

- [Toutes les versions](https://github.com/surfer1264/Zendure-Stuff/releases)
- [Changelog du Controller](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Controller/CHANGELOG.md)
- [Changelog de zendash_watch](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md)
- [Changelog du tableau de bord et du proxy](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md)
- [Changelog du configurateur et de l'assistant](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/Multiconfigurator/CHANGELOG.md)

*Les dates proviennent des commits, des versions et des changelogs. Une fonction peut se trouver dans le dépôt quelques jours avant la version correspondante.*
