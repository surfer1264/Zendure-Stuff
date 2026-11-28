<a href="https://ko-fi.com/surfer1264"><img width="143" alt="Buy me a coffee at ko-fi.com" src="../img/kofi2.png" /></a>

[:de: Deutsch](readme.md) · [:gb: English](readme_EN.md) · :fr: **Français**

# Shelly tableau de bord - API + Watchdog

Script Shelly pour le **Shelly tableau de bord** avec deux fonctions, activables séparément :

| Fonction | Rôle |
| --- | --- |
| **API** | fournit au [tableau de bord](dashboard_FR.md) le soutirage réseau, l'état de charge et la puissance des batteries, écrit les réglages du Controller, pilote la charge manuelle |
| **Watchdog** | prévient par Signal, WhatsApp ou webhook : batterie pleine, trop chaude, cellule sous la tension minimale, batterie injoignable. Un récapitulatif le matin et le soir. Bloque la décharge en cas de sous-tension |

Un seul script interroge les batteries et partage les données entre les deux fonctions. Cela économise la mémoire du Shelly et les requêtes vers les appareils Zendure.

Versions et modifications : [changelog du script Shelly](CHANGELOG.md) · [changelog tableau de bord et proxy](CHANGELOG_dashboard.md) (en allemand)

---

## Sommaire

- [Prérequis](#prérequis) · [Cadence des requêtes](#cadence-des-requêtes) · [Installation](#installation) · [Configuration](#configuration)
- [Tableau de bord](#tableau-de-bord) · [Messages](#messages) · [Charge manuelle et arrêt automatique](#charge-manuelle-et-arrêt-automatique)
- [Blocage de la décharge en cas de sous-tension](#blocage-de-la-décharge-en-cas-de-sous-tension) · [Dernière charge complète](#dernière-charge-complète)
- [Passer des anciens scripts](#passer-des-anciens-scripts) · [Déplacer le script vers un autre Shelly](#déplacer-le-script-vers-un-autre-shelly)
- [Mémoire utilisée](#mémoire-utilisée) · [Dépannage](#dépannage) · [Téléchargement](#téléchargement)

---

## Prérequis

- **Un Shelly dédié** avec fonction script (génération 2 ou plus récente : Plus, Pro, Gen3 …). Le Controller et ce script ne tiennent pas ensemble sur un même Shelly.
- **Batteries Zendure avec zenSDK**, joignables sous `http://<IP-batterie>/properties/report`. Testé avec SolarFlow 2400 Pro et SolarFlow 800.
- **[Controller](../Controller/readme_FR.md)** sur le Shelly Controller – nécessaire seulement pour le tableau de bord, pas pour le watchdog seul.
- **Messages** (facultatif) : clé API gratuite de [CallMeBot](https://www.callmebot.com) pour Signal/WhatsApp, ou un webhook (p. ex. Home Assistant).

> **Remarque :** le Shelly Controller ne doit **pas être protégé par mot de passe**, sinon le script ne peut ni lire ni écrire ses réglages.

---

## Cadence des requêtes

| Situation | Requêtes |
| --- | --- |
| **Tableau de bord ouvert** | compteur réseau et toutes les batteries toutes les 8 s ; le watchdog contrôle ces valeurs au passage |
| **Charge manuelle en cours** | toutes les 8 s, même tableau de bord fermé (pour l'arrêt automatique) |
| **Envoi vers le cloud sans tableau de bord** | un passage par minute, déclenché par le proxy ([ThingSpeak/ThingsBoard](#historique-dans-thingspeak-ou-thingsboard)) |
| **Sinon** | seulement le watchdog, toutes les 120 s, seulement les batteries surveillées. Le compteur réseau n'est pas interrogé |

Requêtes, écritures et messages s'enchaînent toujours l'un après l'autre, jamais en parallèle.

---

## Installation

### Recommandé : avec le Configurator

Le [Configurator](../Multiconfigurator/readme_FR.md) reprend la liste des appareils, la source réseau et les notifications de la configuration du Controller et charge le script via l'assistant sur le Shelly tableau de bord (nom du script `zd`). Les mises à jour passent aussi par là.

### À la main via l'interface web du Shelly

1. Télécharger [`zendash_watch_mini.js`](zendash_watch_mini.js). Seule la version minifiée tient dans le Shelly.
2. Adapter le bloc `let CONFIG = { ... };` ([Configuration](#configuration)).
3. Interface web du Shelly tableau de bord → **Scripts**. Arrêter et supprimer les autres scripts.
4. Créer un nouveau script (« Create script » ou « Add script »), nom p. ex. `zd`, coller le code, **Save**, **Start**.
5. Activer **« Run on startup »**.

### Pour utilisateurs avancés : avec `deploy.cmd`

Dans le dossier [Deploy](Deploy) :

1. **Créer soi-même `myconfig.js`** (absent du dépôt, listé dans `.gitignore`). Contenu : uniquement le bloc `let CONFIG = { ... };`, p. ex. via « 💾 Enregistrer seulement le bloc CONFIG » dans le [Configurator](../Multiconfigurator/readme_FR.md#les-fonctions-de-létape-résultat).
2. Saisir `SHELLY_IP` et `SKRIPTNAME` (par défaut `zd`) dans `deploy.cmd`.
3. Lancer `deploy.cmd`.

> **Important :** `deploy.cmd` prend toujours le bloc CONFIG de `myconfig.js` ; les modifications dans `zendash_watch_src.js` sont écrasées. Résultat : `Deploy\upload_mini.js` (dans `.gitignore`).

### Après le démarrage

Le journal affiche un résumé (en allemand) :

```text
--------------------------------
zenDash-API + Watchdog v4.6.0 (Dashboard/Proxy ab v5.0.0)
Module     : API AN | Watchdog AN
Geraete    : SF2400[W] SF800[W]
Watchdog   : alle 120 s, Offline-Alarm nach 10 min
Nachrichten: SIGNAL -> callmebot | Debug: AUS
--------------------------------
```

`[W]` = surveillé par le watchdog. Avec les messages activés, **« ✅ zenDash/Watchdog v… gestartet »** est aussi envoyé – le canal de messages est ainsi vérifié.

---

## Configuration

Tous les réglages se trouvent dans le bloc `let CONFIG = { ... }` en haut du script. Avec le Configurator, rien n'est à modifier à la main ici.

### Appareils (`devices`)

**Les mêmes batteries que dans le Controller, dans le même ordre** – le premier appareil est « appareil 0 » dans le Controller.

```js
devices: [
  {
    ip: "<IP-batterie>",
    label: "SF2400",
    minSoc: 15,
    maxSoc: 100,
    dischargeAllowed: true,
    reverse: true,
    maxInputPower: 1000,
    maxOutput: 800,
    inputLimit: 0,
    watch: true
  },
  // ... autres appareils
],
```

| Réglage | Signification |
| --- | --- |
| `ip` | adresse IP de la batterie |
| `label` | nom pour l'affichage et les messages ; le récapitulatif du matin/soir utilise les 10 premiers caractères |
| `minSoc`, `maxSoc`, `maxInputPower`, `maxOutput`, `dischargeAllowed`, `reverse` | comme dans le Controller ; valeurs de départ et limites du tableau de bord |
| `inputLimit` | puissance de charge réseau au démarrage, normalement `0` (dans le Controller seulement via le KVS) |
| `watch` | `true` (par défaut) : surveillé par le watchdog. `false` : seulement dans le tableau de bord |

Un `dryRun` copié du Controller est ignoré.

### API (`api`)

| Réglage | Signification | Défaut |
| --- | --- | --- |
| `enabled` | interface du tableau de bord activée/désactivée | `true` |
| `kvsHost` | **IP du Shelly Controller** (où sont stockés les réglages) | – |
| `hysteresis` | affichage seulement ; **même valeur** que dans le Controller | `12` |
| `dischargeStartupPower` | plus petite valeur de la décharge fixe (sauf 0) ; **même valeur** que dans le Controller | `40` |
| `gridSource` | mesure réseau : `"remote"` (Shelly Pro 3EM sur le réseau, en général le Shelly Controller), `"http_json"` (autre compteur avec JSON), `"local"` (ce Shelly est un Pro 3EM) | `"remote"` |
| `gridSourceIp`, `gridSourceEmId` | pour `"remote"` : IP et canal ; `gridSourceEmId` aussi pour `"local"` | –, `0` |
| `gridSourceUrl`, `gridSourceField`, `gridSourceInvert` | pour `"http_json"` : adresse, champ de la puissance totale (imbriqué en tableau, p. ex. `["StatusSNS","SML","Watt_Summe"]`), inverser le signe | –, `"total_power"`, `false` |
| `pollIntervalSec` | cadence des requêtes tableau de bord ouvert, en s ; sous 4 devient 8 | `8` |

Pour **modifier les réglages** depuis le tableau de bord, le Controller a besoin de `kvsEnabled: true` et `kvsForceReseed: false`. Le **blocage de décharge** (`zdmc_dischargeResetMargin`) ne se règle pas ici mais dans le [tableau de bord](dashboard_FR.md#ce-que-vous-pouvez-régler).

### Watchdog (`watchdog`)

| Réglage | Signification | Défaut |
| --- | --- | --- |
| `enabled` | watchdog activé/désactivé | `true` |
| `intervalSec` | intervalle de contrôle sans tableau de bord ouvert, en s (au moins 60) | `120` |
| `vollSchwelle` / `entladeReset` | message « pleine » à partir de cet état de charge ; de nouveau seulement après une baisse sous `entladeReset` | `99` / `90` |
| `minVoltWarn` / `minVoltReset` | avertissement et [blocage de la décharge](#blocage-de-la-décharge-en-cas-de-sous-tension) quand une cellule passe en dessous (V) ; de nouveau seulement après une remontée au-dessus de `minVoltReset` | `2.9` / `3.1` |
| `tempWarn` / `tempReset` | avertissement quand la température de l'appareil dépasse (°C) ; de nouveau seulement après une baisse sous `tempReset` | `45` / `30` |
| `offlineAlarmMin` | message après autant de minutes sans réponse (au moins 1) | `10` |
| `sunriseOffset` / `sunsetOffset` | décalage du récapitulatif du matin/soir par rapport au lever/coucher du soleil, en min | `0` / `0` |

Si une valeur de réinitialisation est du mauvais côté, le script règle au démarrage : `entladeReset` = `vollSchwelle − 5`, `minVoltReset` = `minVoltWarn + 0,1`, `tempReset` = `tempWarn − 5`.

> Pour des heures de soleil correctes, la **position** doit être réglée sur le Shelly (Paramètres → Position ou Fuseau horaire).

### Messages (`notify`)

| Réglage | Signification | Défaut |
| --- | --- | --- |
| `enabled` | messages activés/désactivés. Tous les messages apparaissent toujours dans le journal | `false` |
| `typ` | `"SIGNAL"`, `"WHATSAPP"` ou `"WEBHOOK"` | `"WEBHOOK"` |
| `phone`, `apiKey` | Signal/WhatsApp : numéro avec indicatif du pays, clé CallMeBot | – |
| `webhookUrl` | webhook : adresse complète | – |
| `maxMessageLength` | les messages plus longs sont raccourcis ; les valeurs jusqu'à 50 deviennent 900 | `900` |
| `apiEvents` | envoyer aussi les messages sur l'arrêt automatique de la charge manuelle | `true` |

Dans le Controller, le bloc s'appelle `signal` ; `enabled`, `typ`, `phone`, `apiKey` et `webhookUrl` y ont le même sens. Sans `notify`, le script utilise un bloc `signal` existant.

**Webhook :** POST avec `{"message": "…"}`. Dans Home Assistant, le texte est disponible dans une automatisation avec déclencheur webhook sous `{{ trigger.json.message }}`.

### Général

| Réglage | Signification | Défaut |
| --- | --- | --- |
| `httpTimeout` | attente maximale d'une réponse, en s (au moins 3) | `5` |
| `debug` | journal détaillé ([Dépannage](#dépannage)) | `false` |

---

## Tableau de bord

Le tableau de bord est une page web qui reçoit ses données de ce script. Il passe par un proxy sur PC, NAS, Home Assistant ou Raspberry Pi ; pour Windows et Mac, il existe en programme prêt à l'emploi. Le proxy permet aussi de définir un [planning](dashboard_FR.md#planning) de décharge (nécessite le watchdog).

👉 **[Installer et utiliser le tableau de bord](dashboard_FR.md)** · Interface pour vos propres intégrations : [description de l'API](API.md) (en allemand)

### Historique dans ThingSpeak ou ThingsBoard

Le proxy envoie en option les mesures chaque minute vers ThingSpeak et/ou ThingsBoard (fichier supplémentaire `ts_bridge.py`). Tableau de bord ouvert, il réutilise ses requêtes. Sans tableau de bord, il déclenche un passage par minute (`status_api?bg=wake`) et récupère le résultat (`?bg=read`). Envoi désactivé, il n'interroge pas le script.

👉 **[Configurer ThingSpeak](thingspeak.md)** · **[Configurer ThingsBoard](thingsboard.md)**

---

## Messages

Le script envoie les messages en allemand.

| Message | Déclencheur |
| --- | --- |
| ✅ zenDash/Watchdog v… gestartet (2/2 ueberwacht) | démarrage du script |
| 🔋 SF2400 voll (99%) | l'état de charge atteint `vollSchwelle` |
| 🔥 SF800 Temp hoch: 46.2C | température de l'appareil au-dessus de `tempWarn` |
| ♨️ SF800: Heizung an | chauffage activé (`heatState` = 1) ; de nouveau seulement après 30 min sans interruption à l'arrêt |
| ⚠️ SF800 Zelle BO1234… nur 2.85V | cellule sous `minVoltWarn`, avec le numéro de série du pack |
| ⛔ SF800: Entladen gesperrt wegen Unterschreitung minVol (2.85V) | juste après : [blocage de la décharge](#blocage-de-la-décharge-en-cas-de-sous-tension) posé ; absent si la décharge était déjà coupée |
| ❌ SF800: nicht erreichbar seit 10 min | la batterie ne répond pas |
| ❌ SF800: Report unlesbar seit 10 min | réponse incomplète ou inutilisable |
| ✅ SF800: wieder erreichbar | après l'un des deux messages précédents |
| ⚠️ SF800 seit 20 Tagen nicht voll | vérifié une fois par jour avec le récapitulatif du matin ([Dernière charge complète](#dernière-charge-complète)) |
| 🌅 Morgen-Update / 🌇 Abend-Update | lever/coucher du soleil ; une ligne par appareil surveillé, p. ex. `SF800: 55%, Hub 15.8C, Pack 12C, 3.21V` (état de charge, température de l'appareil, pack le plus froid, tension de cellule la plus basse). `n/a` = pas de valeurs actuelles |
| ✅ SF2400: manuelles Laden beendet (voll) … | arrêt automatique réussi (`apiEvents: true`) |
| ⚠️ SF2400: Auto-Stop fehlgeschlagen … | les réglages n'ont pas pu être rétablis – vérifier dans le tableau de bord |

- Chaque avertissement n'est envoyé **qu'une fois**, et de nouveau seulement après retour à la normale.
- Envoi l'un après l'autre ; 5 au plus en attente, sinon le plus ancien est abandonné (journal : « Nachrichten-Warteschlange voll »).
- Le récapitulatif du matin/soir sert aussi de signe de vie : s'il n'arrive pas, le script ne tourne probablement plus.

---

## Charge manuelle et arrêt automatique

Dans le tableau de bord, une batterie peut être chargée manuellement depuis le réseau. Le script coupe pour cet appareil la décharge et la charge réseau dans le Controller et fixe une puissance de charge.

**Arrêt automatique :** dès que la batterie signale « pleine », le script arrête la charge et rétablit l'état précédent – même tableau de bord fermé.

- L'état précédent n'est gardé qu'en mémoire vive. Si le Shelly redémarre pendant la charge, décharge et charge réseau sont **réactivées** à l'arrêt.
- L'arrêt à la main dans le tableau de bord est possible à tout moment.

---

## Blocage de la décharge en cas de sous-tension

Si la cellule la plus faible d'une batterie surveillée (`watch: true`) passe sous `minVoltWarn`, le watchdog écrit `zdmc_dev{numéro}_dischargeAllowed = 0` dans le Controller et signale « ⛔ … Entladen gesperrt ». La charge reste possible.

- **Prérequis :** watchdog actif, `api.kvsHost` = IP du Shelly Controller, Controller avec `kvsEnabled: true`. `api.enabled` n'est pas nécessaire.
- **Déblocage uniquement à la main** avec « Décharge autorisée » dans le [tableau de bord](dashboard_FR.md#utilisation), de préférence après recharge.
- Si la décharge était déjà coupée, le watchdog n'écrit rien et signale seulement la sous-tension.
- Si une charge manuelle est en cours, la décharge reste bloquée après la fin de celle-ci.
- Pour les batteries surveillées, le tableau de bord affiche le seuil de blocage, p. ex. « min 3,31 V (blocage < 2,90 V) ».

---

## Dernière charge complète

Les batteries lithium devraient de temps en temps être chargées à fond pour que l'état de charge soit estimé correctement. Le script mémorise par batterie la date des derniers **vrais 100 %** :

- enregistrée au plus une fois par jour sur le Shelly Controller (`zdmc_dev{numéro}_lastFull`), résiste aux redémarrages
- **tableau de bord :** « 100 % : il y a N jours » – vert sous 7 jours, jaune jusqu'à 20, rouge au-delà ; un appui affiche la date
- relevée seulement lors des requêtes : batteries surveillées toujours, `watch: false` seulement tableau de bord ouvert
- **watchdog :** un seul message après 20 jours sans charge complète ; pas de message sans date enregistrée

---

## Passer des anciens scripts

Depuis zenDash API 2.x et AkkuVolt Watchdog 1.x :

1. Passer par le Configurator : [Passer des anciens scripts séparés au nouveau script](../Multiconfigurator/readme_FR.md#passer-des-anciens-scripts-séparés-au-nouveau-script).
2. **Arrêter les anciens scripts et désactiver « Run on startup »** (ou les supprimer), sinon les messages arrivent en double.
3. Tableau de bord : saisir le nouveau numéro de script dans le proxy sous `/setup`.

---

## Déplacer le script vers un autre Shelly

Le watchdog crée sur son Shelly deux planifications pour le récapitulatif du matin et du soir. Elles appartiennent au **Shelly** et restent après l'arrêt, la suppression ou le déplacement du script. Si une ancienne planification pointe vers le numéro d'un autre script (p. ex. Controller), celui-ci s'arrête avec `ReferenceError: "sendAstroStatus" is not defined`.

Sur l'**ancien** Shelly :

1. Arrêter le script et désactiver « Run on startup », ou le supprimer.
2. Ouvrir `http://<IP-ancien-Shelly>/rpc/Schedule.List`. Les entrées avec `sendAstroStatus` dans le champ `code` proviennent du watchdog.
3. Les supprimer : interface web → **Planifications** ou `http://<IP-ancien-Shelly>/rpc/Schedule.Delete?id=<id>`.
4. Si le Controller y tourne, le redémarrer.

Sur le nouveau Shelly, le script crée lui-même ses planifications.

---

## Mémoire utilisée

Un script Shelly dispose d'environ **25 kB** de mémoire vive. Mesuré avec deux batteries (version 3.1) :

| | au repos | pic |
| --- | --- | --- |
| Tableau de bord fermé | env. 13,5 kB | env. 17,8 kB |
| Tableau de bord ouvert | env. 13,5 kB | env. 17,7–18,0 kB |

Depuis la version 3.4, la charge de base est inférieure d'environ 0,9 kB ; au pic, il reste un peu plus de **7 kB** libres. Mesurer soi-même : « 🔍 Vérifier la mémoire » dans le [Configurator](../Multiconfigurator/readme_FR.md#vérifier-la-mémoire-dun-shelly).

---

## Dépannage

### Sortie de débogage

Mettre `debug: true` et redémarrer le script (ou cocher « Sorties de débogage (détaillées) » dans le Configurator lors de la mise à jour). En plus dans le journal :

- appels de l'interface du tableau de bord avec les valeurs
- écritures dans les réglages du Controller avec le résultat
- début et fin de la charge manuelle, passage entre cadence rapide et repos
- envoi de chaque message, occupation mémoire
- à chaque tour du watchdog, une ligne par batterie avec tous les packs :

    ```text
    [DEBUG] SF800: SoC 91%, 26.0C | Packs: CO1234…:91%/3.31V, BO5678…:91%/3.31V
    ```

La désactiver ensuite. Pour enregistrer : « Enregistrer le journal » dans le [Configurator](../Multiconfigurator/readme_FR.md#enregistrer-le-journal).

### Problèmes fréquents

| Problème | Cause / solution |
| --- | --- |
| Le journal affiche un autre type de message que celui configuré | les modifications ne s'appliquent qu'après un redémarrage (Stop → Start). Avec `deploy.cmd` : modifier le réglage dans `myconfig.js`. `notify:` ne doit apparaître qu'une fois |
| Aucun message | vérifier la ligne « Nachrichten » du résumé : `aus` = `notify.enabled` vaut `false` ou `typ` inconnu (un WARNUNG figure alors au-dessus). Signal/WhatsApp : vérifier le numéro avec indicatif et la clé API. Webhook : l'adresse est-elle joignable depuis le Shelly ? `debug: true` montre chaque envoi |
| Chaque message en double | l'ancien watchdog tourne encore – l'arrêter, « Run on startup » désactivé |
| Le tableau de bord affiche une erreur de connexion | script lancé ? IP **et** numéro de script dans le proxy sous `/setup` ? `api.enabled: true` ? Voir [Tableau de bord – En cas de problème](dashboard_FR.md#en-cas-de-problème) |
| Le tableau de bord n'affiche que des valeurs par défaut, les modifications sont sans effet | réglages du Controller injoignables : `api.kvsHost`, `kvsEnabled: true` dans le Controller, pas de mot de passe sur le Shelly Controller. Avec `debug: true`, le journal affiche `KVS NICHT lesbar` ou `KVS.Set … -> FEHLER` |
| « Report unlesbar » | réponse de la batterie incomplète ; disparaît en général d'elle-même. Durable : peut-être un nouveau format après une mise à jour du firmware – ouvrir une [issue](https://github.com/surfer1264/Zendure-Stuff/issues) avec la réponse de `http://<IP-batterie>/properties/report` (retirer les numéros de série) |
| Récapitulatif du matin/soir à la mauvaise heure ou absent | vérifier position et fuseau horaire sur le Shelly |
| Le Controller ou un autre script s'arrête le matin/soir avec `ReferenceError: "sendAstroStatus" is not defined` | anciennes planifications d'un précédent watchdog, voir [Déplacer le script vers un autre Shelly](#déplacer-le-script-vers-un-autre-shelly) |

---

## Téléchargement

**Voir** ouvre le fichier sur GitHub, **Télécharger** fournit le fichier. Si le navigateur n'affiche que du texte : clic droit → « Enregistrer le lien sous … ».

| Fichier | Usage | Liens |
| --- | --- | --- |
| `zendash_watch_mini.js` | à charger sur le Shelly tableau de bord | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_mini.js) |
| `zendash_watch_src.js` | source lisible | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendash_watch_src.js) |
| `zendure_proxy.py` | proxy du tableau de bord | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure_proxy.py) |
| `zendure-dashboard-neu.html` | page du tableau de bord | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zendure-dashboard-neu.html) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zendure-dashboard-neu.html) |
| `ts_bridge.py` | passerelle vers ThingSpeak/ThingsBoard | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/ts_bridge.py) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/ts_bridge.py) |
| `zeitplan.py` | planning de décharge (facultatif) | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/zeitplan.py) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/zeitplan.py) |
| `CHANGELOG.md` | modifications du script Shelly | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG.md) |
| `CHANGELOG_dashboard.md` | modifications tableau de bord et proxy | [Voir](https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md) · [Télécharger](https://raw.githubusercontent.com/surfer1264/Zendure-Stuff/main/shelly_script/zendash_watch_API_ZenSDK/CHANGELOG_dashboard.md) |

Proxy en programme : [Windows](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-windows.exe) · [macOS (Apple Silicon)](https://github.com/surfer1264/Zendure-Stuff/releases/latest/download/zendure_proxy-macos) · [Page des releases](https://github.com/surfer1264/Zendure-Stuff/releases/latest)
