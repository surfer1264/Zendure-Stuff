<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](fehlersuche.md) · [:gb: English](fehlersuche_EN.md) · :fr: **Français**

# En cas de problème

[← retour à la page d'accueil](../readme_FR.md)

D'abord les étapes générales et les causes les plus fréquentes, ensuite le chemin vers le dépannage de chaque partie.

## Premières étapes

1. **Autodiagnostic dans le tableau de bord :** pied de page → **Diagnostic**. Vérifie les versions, l'accessibilité, les appareils, le planning et plus, et affiche les erreurs en rouge, les avertissements en jaune ([Tableau de bord → En cas de problème](../zendash_watch_API_ZenSDK/dashboard_FR.md#en-cas-de-problème)).
2. **Regarder le journal :** interface web du Shelly → **Scripts** → ouvrir le script. Pour enregistrer sur une longue durée : [Enregistrer le journal](../Multiconfigurator/readme_FR.md#10-enregistrer-le-journal) dans le configurateur.
3. **Plus de détails :** activer brièvement les sorties de débogage (case à cocher à l'[étape Résultat](../Multiconfigurator/readme_FR.md#étape-résultat) du configurateur), puis les désactiver.

## Causes fréquentes

| Ce qui se passe | Cause et solution |
| --- | --- |
| Une batterie ne fait pas ce qu'elle devrait | Est-elle encore dans le **HEMS** de l'application Zendure ? L'y retirer, sinon le cloud interfère. |
| Une batterie ou un Shelly est « injoignable » | L'adresse IP est-elle toujours correcte ? Le mieux est de la fixer dans le routeur. L'appareil est-il dans le même réseau, pas dans le Wi-Fi invité ? |
| Un script ne démarre pas ou plante | Un **seul** script par Shelly, même les scripts arrêtés gênent. Vérifier la mémoire libre avec [Vérifier la mémoire d'un Shelly](../Multiconfigurator/readme_FR.md#vérifier-la-mémoire-dun-shelly). |
| Les réglages du tableau de bord n'ont pas d'effet | Dans le Controller `kvsEnabled: true`, pas de protection par mot de passe sur le Shelly contrôleur. |
| Réglages perdus après redémarrage du Controller | Dans le Controller `kvsForceReseed: false`. |
| Une batterie affiche la réserve ou les blocages d'une autre | Batteries retirées ou réordonnées ? Dans le configurateur [Appareils retirés ou réordonnés ?](../Multiconfigurator/readme_FR.md#appareils-retirés-ou-réordonnés) |
| Tableau de bord inaccessible depuis le téléphone | `http://` au lieu de `https://`, adresse de la ligne « Im Netz » de l'aperçu de démarrage du proxy, autorisation du pare-feu sur l'ordinateur du proxy. |
| Mention de version jaune dans le tableau de bord | Le script et le proxy ne vont pas ensemble : [Mise à jour](update_FR.md#les-versions-vont-elles-ensemble-). |

## Par partie

| Partie | Dépannage |
| --- | --- |
| Controller | [Le Controller au quotidien](../Controller/benutzerdoku.md#5-wenn-etwas-nicht-klappt) · messages du journal : [documentation complète 12.6](../Controller/gesamtdoku.md#126-fehlermeldungen) (allemand) |
| Shelly du tableau de bord (API zenDash + watchdog) | [Dépannage](../zendash_watch_API_ZenSDK/readme_FR.md#dépannage) |
| Tableau de bord et proxy | [En cas de problème](../zendash_watch_API_ZenSDK/dashboard_FR.md#en-cas-de-problème) |
| Configurateur et assistant local | [Messages d'erreur](../Multiconfigurator/readme_FR.md#12-messages-derreur) · Mac : [guide macOS](../Multiconfigurator/local_helper/mcos_helper.md) (allemand) |
| Apps Home Assistant | [app configurateur](../Multiconfigurator/HA_zendure_installer/INSTALLATION.md#troubleshooting) · [app tableau de bord](../zendash_watch_API_ZenSDK/HA_zendure_proxy/INSTALLATION.md) (allemand) |
| Paquets Synology | [proxy](../zendash_watch_API_ZenSDK/Synology_zendure_proxy/INSTALLATION_FR.md) · [configurateur](../Multiconfigurator/Synology_zendure_configurator/INSTALLATION_FR.md) |
| ThingSpeak, ThingsBoard | [ThingSpeak](../zendash_watch_API_ZenSDK/thingspeak.md#fehlersuche) · [ThingsBoard](../zendash_watch_API_ZenSDK/thingsboard.md#fehlersuche) (allemand) |

## Obtenir de l'aide

- **Diagnostic pour le support :** tableau de bord → **Diagnostic** regroupe versions, constats et journal dans un fichier texte. Adresses, numéros de série et clés sont remplacés. Le lire avant de le transmettre.
- **Questions :** [discussions GitHub](https://github.com/surfer1264/Zendure-Stuff/discussions), joindre le fichier de diagnostic ou le journal.
- **Signaler un bug :** [GitHub Issues](https://github.com/surfer1264/Zendure-Stuff/issues).
