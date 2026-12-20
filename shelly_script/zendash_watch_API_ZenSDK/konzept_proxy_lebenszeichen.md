# Konzept: Meldung bei Proxy-Ausfall

Stand 20.12.2026. Gebaut und lokal getestet, dann zurückgestellt: Bisher ist kein Ausfall des Proxys bekannt. Bauen, wenn Ausfälle gemeldet werden oder die Preissteuerung „Schalten“ bekommt. Arbeitspapier, nicht Teil der Nutzer-Doku (auf der Doku-Seite ausgeschlossen über `konzept_*.md`).

## Warum

Der Proxy (`zendure_proxy.py`) wird nur für Dashboard, Zeitplan, Strompreis und Upload (ThingSpeak/ThingsBoard) gebraucht. Controller und zendash laufen ohne ihn. Fällt er aus, während der Zeitplan ihn braucht, bleibt der letzte Zustand in der KVS stehen (z. B. „Entladen gesperrt“, Laden aus dem Netz bis 100 %), und der Upload fehlt. Die Doku sagt das (`dashboard.md`, „Ist der Proxy aus …“), viele Nutzer überlesen es aber.

Ziel: Eine kurze Meldung von zendash, einmal, wie die anderen Warnungen. zendash schaltet dabei nichts.

## Meldungen

| Fall | Meldung |
|---|---|
| Proxy mit Zeitplan oder Upload 15 min stumm | `⚠️ Proxy seit 15 min weg: Zeitplan, Upload` (nur das Betroffene), einmal |
| Er meldet sich wieder | `✅ Proxy wieder da` |
| Proxy läuft nur fürs Dashboard und wird beendet | keine |
| Alter Proxy oder alter zendash | keine, keine Störung |

## Entscheidungen

- **Lebenszeichen nur im Arbeitsspeicher von zendash, nicht in der KVS.** Der Proxy fragt zendash ohnehin regelmäßig ab (Zeitplan mindestens alle 2 min, Upload jede Minute). Kein Schreiben in den Flash.
- **Der Proxy sagt, wofür er gebraucht wird** (Parameter `px`), damit ein Proxy nur fürs Dashboard nie eine Meldung auslöst.
- **Immer eine Kennung schicken, auch `px=0`.** Sonst meldet zendash fälschlich „weg“, wenn jemand Zeitplan und Upload abschaltet, der Proxy aber weiterläuft.
- **Nicht an `kvs_set_api` anhängen:** Dort wäre jeder Parameter ein Key.
- Text kurz, Erklärung in der Doku.
- Ein späteres automatisches Zurückschalten (Nulleinspeisung, Laden beenden, nur Zustände mit Herkunft „Zeitplan“ über `DABY`) baut auf diesem Lebenszeichen auf. Siehe `konzept_preissteuerung.md`, „Proxy fällt aus“.

## Kennung `px`

An jede Abfrage von `config_api` und `status_api`:

| Wert | Bedeutung |
|---|---|
| `z` | Zeitplan: Fenster, Monats-Reserve, Kalibrierung oder Kälte-Weckruf eingeschaltet |
| `t` | Upload: ThingSpeak oder ThingsBoard aktiv (`ts_bridge._active()`) |
| `zt` | beides |
| `0` | Proxy läuft, braucht aber nichts |

Später `p` für die Preissteuerung, wenn „Schalten“ gebaut ist.

## Einbau zendash_watch (war 4.10.0)

Neben `DABY` (Herkunft der Entladesperre):

```js
let PX_GONE_MS = 15 * 60 * 1000;
let pxAt = 0;        // letzter Aufruf mit Diensten (Date.now), 0 = keiner
let pxSet = "";      // Dienste beim letzten Aufruf
let pxGone = false;  // "weg" gemeldet

function pxSeen(req) {
  let p = getQueryParam(req.query, "px");
  if (p === undefined) return;
  if (pxGone) notify("✅ Proxy wieder da");
  pxGone = false;
  if (p === "0") { pxAt = 0; return; }
  pxAt = Date.now();
  pxSet = p;
}

function pxCheck(now) {
  if (!pxAt || pxGone) return;
  let d = now - pxAt;
  if (d > 86400000 || d < 0) { pxAt = now; return; }   // Uhr gestellt (Zeitabgleich nach dem Start)
  if (d < PX_GONE_MS) return;
  pxGone = true;
  let t = pxSet.indexOf("z") >= 0 ? "Zeitplan" : "";
  if (pxSet.indexOf("t") >= 0) t += (t ? ", " : "") + "Upload";
  notify("⚠️ Proxy seit 15 min weg: " + (t || pxSet));
}
```

- `pxSeen(req)` in den Handlern von `config_api` und `status_api` (vor der Auswertung von `bg`).
- `if (API_ON) pxCheck(now);` am Anfang von `tick()`, vor dem frühen `return`. Kein neuer Timer.
- Mini-Script +543 Byte. Keine Änderung am CONFIG-Block, nutzt `notify`.
- Nach einem Neustart des Shelly erst, wenn sich der Proxy einmal gemeldet hat.

## Einbau Proxy (war 8.7.4)

`zeitplan.py`:

```python
def proxy_noetig():
    p = PLAN
    return (plan_active(p) or bool((p.get("minSoc") or {}).get("enabled"))
            or bool((p.get("calib") or {}).get("enabled"))
            or bool((p.get("coldKick") or {}).get("enabled")))
```

`ts_bridge.py`: `def upload_aktiv(): return _active()`

`zendure_proxy.py`, nach `shelly_base()`:

```python
def px_dienste():
    s = ""
    try:
        if zeitplan is not None and zeitplan.proxy_noetig():
            s += "z"
    except Exception:
        pass
    try:
        if ts_bridge is not None and ts_bridge.upload_aktiv():
            s += "t"
    except Exception:
        pass
    return s or "0"


def mit_px(endpoint, query):
    if endpoint not in ("config_api", "status_api"):
        return query
    return (query + "&" if query else "") + "px=" + px_dienste()
```

Anwenden an allen vier Stellen, die zendash aufrufen: `proxy_to_shelly` (nur die URL; die Prüfung `"bg=" not in query` für `zeitplan.feed` bleibt auf der ursprünglichen Query), `fetch_status_for_bridge`, `fetch_config_for_bridge`, `shelly_get`.

## Rund herum

- Versionen: zendash Minor, Dashboard/Proxy Patch, HA-App mitziehen, Kopien in `HA_zendure_proxy/`.
- Beide Richtungen kompatibel: Alter zendash ignoriert `px`, neuer zendash mit altem Proxy meldet nie.
- Doku: Meldungstabelle in `readme*.md` (zwei Zeilen), Hinweis in `dashboard*.md` (Abschnitt Proxy aus und Zeitplan), Parameter `px` in `API.md`, drei Changelogs.

## Tests (alle grün am 20.12.)

- Zeitplan-Testsatz `run_all.py`: unverändert 20/20.
- zendash-Logik, Node-Test mit den Funktionen aus der Quelle und verstellbarer Uhr (13 Fälle): ohne `px` und mit `px=0` nie; nach 14 min still, nach 15 min genau eine Meldung; Rückkehr gemeldet; zweiter Ausfall; Texte für Zeitplan, Upload, beides; abgeschaltete Dienste setzen zurück; Uhrsprung vor und zurück ohne Meldung; `px` mitten in der Query.
- Proxy-Kennung (9 Fälle): nichts aktiv → `0`; nur Kälte-Weckruf → `z`; Zeitplan + ThingsBoard → `zt`; ThingsBoard ohne Token → `0`; `kvs_set_api` unverändert.
- Über HTTP gegen einen Mock-Shelly: `status_api?bg=read&px=z`, `config_api?px=z`, `status_api?bg=wake&px=z`.

## Offen vor dem Einbau

- Speicher auf dem Shelly messen (`Script_poller`).
- Test auf dem Gerät: zendash hochladen, neuen Proxy starten (Zeitplan oder Upload aktiv), Proxy beenden, 15 min warten, Meldung prüfen, Proxy starten, „wieder da“ prüfen. Nur zendash allein zeigt nichts, weil der alte Proxy kein `px` schickt.
