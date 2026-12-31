# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""
konsole.py - Seite /konsole im Dashboard-Proxy (ab 9.4.0)

Zeigt, was die lokale Konsole der Speicher (POST /rpc, Netzwerk-Firmware 3.x)
ueber den Report hinaus weiss: Laufzeit seit dem letzten Start, Firmware je
Baugruppe, Energiezaehler, Batteriepass. Abfrage und Maskierung kommen
unveraendert aus zen_konsole.py - die gibt es nur einmal.

Regeln:
- Nur lesen, und nur Befehle aus BEFEHLE_WEB. Kein freier Befehl, keine freie
  Adresse, keine Parameter: der Browser nennt nur Geraete-ID und Befehl.
- Immer maskiert, auch IP-Adressen. Kein Schalter dagegen, denn der Proxy ist
  im ganzen Heimnetz erreichbar.
- Nur auf Aktion des Nutzers: kein Takt, nichts im Hintergrund. Je Speicher hoechstens eine Abfrage
  gleichzeitig und PAUSE_S Abstand: das Netzwerkmodul nimmt nur wenige
  Verbindungen an, und der Controller hat Vorrang.
- Nichts wird gespeichert, nichts kommt ins Protokoll.
"""
import importlib.util
import json
import os
import re
import threading
import time

VERSION = "9.4.0"

TTL_S = 60          # so lange gilt eine Antwort (mehrere Browser teilen sie)
TTL_FEHLER_S = 10   # nach einem Fehler frueher wieder fragen
PAUSE_S = 2.0       # Abstand zwischen zwei Abfragen an denselben Speicher
TIMEOUT_S = 5

# Bewusst nicht dabei: Wifi.GetConfig, MQTT.GetConfig, HA.Mqtt.GetConfig
# (Zugangsdaten), HEMS.GetConfig, HEMS.GetLcnTopology (Kennungen anderer
# Geraete), Device.GetStatus (gleich "Alle Werte"), Energy.ExportJson (gesperrt).
BEFEHLE_WEB = (
    "Sys.GetStatus", "Sys.GetMemory", "Sys.GetZenconfig",
    "Device.GetInfo", "Device.GetVer", "Device.GetPack", "Device.GetError",
    "Energy.GetLedger", "OTA.GetStatus", "HEMS.GetLcnStatus", "HA.Mqtt.GetStatus",
)

RE_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
RE_SCHLUESSEL = re.compile(r"(topic|client_?id|broker|server|host|url|hemsid|gateway|dns)", re.I)

_geraete = None     # vom Proxy: Funktion -> {id: {"ip": ..., "name": ...}}
_lock = threading.Lock()
_stand = {}         # id -> {"ip", "lock", "zuletzt", "werte": {befehl: {...}}}


def _lade_kern():
    """zen_konsole.py: neben dem Proxy (Pakete, EXE) oder im Repo-Ordner."""
    try:
        import zen_konsole
        return zen_konsole
    except ImportError:
        pass
    hier = os.path.dirname(os.path.abspath(__file__))
    pfad = os.path.join(os.path.dirname(hier), "zen_konsole", "zen_konsole.py")
    if not os.path.isfile(pfad):
        return None
    spec = importlib.util.spec_from_file_location("zen_konsole", pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


kern = _lade_kern()
if kern is not None:
    kern.TIMEOUT_S = TIMEOUT_S


def verfuegbar():
    return kern is not None


def start(geraete):
    global _geraete
    _geraete = geraete


def maske(wert):
    """Maske aus zen_konsole.py, dazu IP-Adressen und Kennungen aus Verbindungen."""
    return _maske_web(kern.maske(wert))


def _maske_web(w):
    if isinstance(w, dict):
        return {k: ("***" if RE_SCHLUESSEL.search(str(k)) and v not in (None, "", 0, False)
                    and not isinstance(v, (dict, list)) else _maske_web(v)) for k, v in w.items()}
    if isinstance(w, list):
        return [_maske_web(v) for v in w]
    if isinstance(w, str):
        return RE_IP.sub("***", w)
    return w


def liste():
    """Antwort fuer /konsole_geraete. Ohne IP-Adressen."""
    g = _geraete() if _geraete else {}
    return {"ok": True, "version": VERSION, "befehle": list(BEFEHLE_WEB),
            "geraete": [{"id": i, "name": g[i]["name"]} for i in sorted(g)]}


def _art(fehler):
    """Fehlertext aus zen_konsole.py -> Art fuer die Seite."""
    f = (fehler or "").lower()
    if "unknown method" in f or "method not found" in f:
        return "unbekannt"
    if f in ("http 404", "http 405", "http 501", "keine json-antwort"):
        return "ohne_konsole"
    if "nicht erreichbar" in f:
        return "offline"
    return "fehler"


def abfrage(gid, befehl):
    """Antwort fuer /konsole_api?dev=<id>&cmd=<Befehl> als (HTTP-Status, Dict)."""
    if befehl not in BEFEHLE_WEB or not kern.nur_lesend(befehl):
        return 400, {"ok": False, "art": "gesperrt"}
    g = (_geraete() if _geraete else {}).get(gid)
    if g is None:
        return 404, {"ok": False, "art": "geraet"}
    with _lock:
        e = _stand.get(gid)
        if e is None or e["ip"] != g["ip"]:
            e = _stand[gid] = {"ip": g["ip"], "lock": threading.Lock(), "zuletzt": 0.0, "werte": {}}
    with e["lock"]:       # wer wartet, bekommt danach das Ergebnis aus dem Speicher
        w = e["werte"].get(befehl)
        if w is None or time.monotonic() - w["zeit"] >= (TTL_S if w["art"] is None else TTL_FEHLER_S):
            warten = e["zuletzt"] + PAUSE_S - time.monotonic()
            if e["zuletzt"] and warten > 0:
                time.sleep(warten)
            try:
                d, fehler = kern.rpc(g["ip"], befehl)
            except Exception:      # z. B. abgebrochene Antwort: nie den Proxy stoeren
                d, fehler = None, "nicht erreichbar"
            e["zuletzt"] = time.monotonic()
            art = _art(fehler) if fehler else (None if isinstance(d, dict) else "fehler")
            w = e["werte"][befehl] = {"zeit": e["zuletzt"], "art": art,
                                      "daten": maske(d) if art is None else None}
        return 200, {"ok": w["art"] is None, "art": w["art"], "daten": w["daten"],
                     "alter": int(time.monotonic() - w["zeit"])}


def page_html():
    return _PAGE


_PAGE = r"""<!DOCTYPE html>
<html lang="de" data-theme="dark">
<head>
<script>(function(){var d=document.documentElement,s=null,f=null;
  try{s=localStorage.getItem('zendash_b_theme');f=localStorage.getItem('zendash_b_fontsize');}catch(e){}
  try{if(s!=='dark'&&s!=='light'){var m=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;s=m&&!m.matches?'light':'dark';
      if(m&&m.addEventListener)m.addEventListener('change',function(e){d.setAttribute('data-theme',e.matches?'dark':'light');});}
    d.setAttribute('data-theme',s);}catch(e){}
  f=f||'large';if(f!=='normal')d.setAttribute('data-fontsize',f);})();</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0B1220">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
<link rel="stylesheet" href="fonts.css">
<title>Zendure Grid · Konsole</title>
<style>
  /* Gestaltung wie Statistik, Strompreis und Zeitplan */
  :root{ --radius-lg:1.25rem; --radius-md:.875rem; --radius-sm:.625rem; --tap:2.75rem; }
  html[data-theme="dark"]{ color-scheme:dark; --bg:#0B1220;
    --bg-glow:radial-gradient(circle at 15% -10%, rgba(79,209,197,0.14), transparent 42%),radial-gradient(circle at 92% 6%, rgba(242,169,59,0.11), transparent 38%);
    --surface:#141E33; --surface-2:#1B2740; --border:rgba(255,255,255,0.08); --text:#EAF0F6; --text-muted:#8B9BB4;
    --shadow:0 10px 30px rgba(0,0,0,0.35), 0 2px 8px rgba(0,0,0,0.25); --amber-text:#F2A93B; --teal-text:#4FD1C5; }
  html[data-theme="light"]{ color-scheme:light; --bg:#EEF3F1;
    --bg-glow:radial-gradient(circle at 12% -10%, rgba(79,209,197,0.20), transparent 42%),radial-gradient(circle at 92% 4%, rgba(242,169,59,0.18), transparent 38%);
    --surface:#FFFFFF; --surface-2:#F3F7F6; --border:rgba(15,23,32,0.08); --text:#10192B; --text-muted:#536379;
    --shadow:0 10px 24px rgba(20,30,45,0.10), 0 2px 6px rgba(20,30,45,0.06); --amber-text:#8A5608; --teal-text:#1B6F68; }
  *{box-sizing:border-box;} html,body{margin:0;padding:0;}
  html{ font-size:100%; background:var(--bg); }
  html[data-fontsize="large"]{ font-size:115%; } html[data-fontsize="xlarge"]{ font-size:130%; } html[data-fontsize="xxlarge"]{ font-size:150%; }
  body{ font-family:'IBM Plex Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; color:var(--text); background:var(--bg); }
  .app{ min-height:100vh; background-image:var(--bg-glow); padding:calc(1.25rem + env(safe-area-inset-top, 0px)) 20px 3.75rem; }
  .shell{ max-width:40rem; margin:0 auto; }
  :focus-visible{ outline:2px solid var(--teal-text); outline-offset:3px; }
  h1,h2{ margin:0; font:inherit; }
  header{ display:flex; align-items:center; gap:.75rem; padding:.25rem .25rem 1.25rem; }
  .back{ display:inline-flex; align-items:center; justify-content:center; min-width:var(--tap); height:var(--tap); border-radius:999px;
    background:var(--surface); border:1px solid var(--border); box-shadow:var(--shadow); color:var(--text); text-decoration:none; font-size:1.1rem; }
  .title{ display:flex; flex-direction:column; gap:.15rem; min-width:0; }
  .title .word{ font-family:'IBM Plex Mono', monospace; font-feature-settings:'ss04' 1; font-weight:600; letter-spacing:.14em; text-transform:uppercase; font-size:1.1rem; }
  .title .word span{ color:var(--teal-text); }
  .title .sub{ font-size:.82rem; color:var(--text-muted); }
  .hint{ font-size:.78rem; color:var(--text-muted); line-height:1.4; }
  .section-title{ font-size:.8rem; color:var(--text-muted); letter-spacing:.08em; text-transform:uppercase; margin:1.75rem .25rem .75rem; }
  .card{ background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-lg); box-shadow:var(--shadow); padding:1rem 1.125rem; }
  dl{ display:grid; grid-template-columns:minmax(0,auto) minmax(0,1fr); gap:.45rem 1rem; margin:0; font-size:.9rem; }
  dt{ color:var(--text-muted); } dd{ margin:0; text-align:right; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
  .hint.warn{ color:var(--amber-text); font-size:.84rem; }
  .big{ font-size:1.7rem; font-weight:600; font-variant-numeric:tabular-nums; line-height:1.2; }
  .seg{ display:flex; flex-wrap:wrap; gap:.25rem; padding:.25rem; border-radius:var(--radius-md); background:var(--surface-2); border:1px solid var(--border); }
  .seg button{ flex:1 1 auto; appearance:none; border:0; background:transparent; color:var(--text-muted); font:inherit; font-size:.82rem; font-weight:600; min-height:var(--tap); padding:0 .8rem; border-radius:var(--radius-sm); cursor:pointer; }
  .seg button[aria-pressed="true"]{ background:var(--teal-text); color:var(--surface); }
  .btns{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.875rem; }
  .btn{ appearance:none; border:0; min-height:var(--tap); padding:0 1.25rem; border-radius:var(--radius-md); font:inherit; font-weight:600; cursor:pointer; background:var(--teal-text); color:var(--surface); }
  .btn.sec{ background:var(--surface); color:var(--teal-text); border:1px solid var(--border); box-shadow:var(--shadow); }
  .btn:disabled{ opacity:.5; cursor:default; }
  select,input{ width:100%; min-height:var(--tap); padding:0 .7rem; border-radius:var(--radius-sm); border:1px solid var(--border); background:var(--surface-2); color:var(--text); font:inherit; }
  label{ display:block; font-size:.82rem; color:var(--text-muted); } label + label{ margin-top:.75rem; }
  label select,label input{ display:block; margin-top:.25rem; }
  pre{ background:var(--surface-2); border:1px solid var(--border); border-radius:var(--radius-sm); padding:.6rem .75rem; font-family:'IBM Plex Mono',ui-monospace,monospace; font-size:.72rem; overflow:auto; max-height:22rem; margin:.875rem 0 0; }
  [hidden]{ display:none !important; }
  .foot{ margin:1.5rem .25rem 0; }
</style>
</head>
<body>
<div class="app"><div class="shell">
  <header><a class="back" href="./" id="back">←</a>
    <div class="title"><h1 class="word" id="ttl"></h1><div class="sub" id="sub"></div></div></header>
  <div class="seg" id="devs" role="group" hidden></div>
  <p class="hint warn" id="msg" role="status" aria-live="polite" hidden></p>
  <div id="body" hidden>
    <h2 class="section-title" id="hUp"></h2>
    <div class="card"><div class="big" id="up"></div><div class="hint" id="upHint"></div></div>
    <h2 class="section-title" id="hVer"></h2>
    <div class="card"><dl id="ver"></dl></div>
    <h2 class="section-title" id="hEn"></h2>
    <div class="card"><dl id="en"></dl><div class="hint" id="enHint" style="margin-top:.75rem"></div></div>
    <h2 class="section-title" id="hPack"></h2>
    <div class="card"><dl id="pack"></dl></div>
    <div class="btns"><button type="button" class="btn sec" id="copyAll"></button></div>
    <p class="hint" id="copyHint"></p>
    <h2 class="section-title" id="hCmd"></h2>
    <div class="card">
      <label><span id="cmdL"></span><select id="cmd"></select></label>
      <label><span id="filtL"></span><input id="filt" type="text" autocomplete="off" autocapitalize="off" spellcheck="false"></label>
      <div class="btns"><button type="button" class="btn" id="run"></button><button type="button" class="btn sec" id="copyOne" disabled></button></div>
      <pre id="out" tabindex="0" hidden></pre></div>
  </div>
  <p class="hint foot" id="foot"></p>
</div></div>
<script>
(function(){
  var T = {
    de:{ ttl:'Speicher|konsole', sub:'Was die Speicher über den Report hinaus wissen', back:'Zurück zum Dashboard', devs:'Speicher auswählen',
      hUp:'Laufzeit', since:'Letzter Start: {t}', d1:'Tag', dn:'Tage', hVer:'Firmware je Baugruppe', hEn:'Energiezähler', enHint:'Zähler des Speichers. Ab wann er zählt, ist nicht bekannt.',
      enNot:'Der Zähler ist noch nicht bereit ({g}).', hPack:'Akkupacks', pack:'Pack {n}', cyc:'{n} Ladezyklen', noPass:'Ladezyklen liefert der Speicher nicht (kein Batteriepass)',
      hCmd:'Einzelner Befehl', cmdL:'Befehl', filtL:'Nur Zeilen mit', run:'Abfragen', copyOne:'Kopieren', copyAll:'Werte für Support kopieren', copyHint:'Ohne Seriennummern, Schlüssel und Adressen. Trotzdem vor dem Teilen kurz ansehen.',
      copied:'Kopiert.', noCopy:'Kopieren ging nicht. Bitte den Text von Hand markieren.', load:'wird abgefragt …', none:'keine Angabe', empty:'Keine passende Zeile.',
      unbekannt:'Dieser Speicher kennt den Befehl nicht.', ohne_konsole:'Dieser Speicher hat keine lokale Konsole. Nötig ist Netzwerk-Firmware 3.x.', offline:'Der Speicher antwortet nicht.', fehler:'Der Speicher meldet einen Fehler.', gesperrt:'Befehl nicht erlaubt.', geraet:'Speicher unbekannt.', proxy:'Der Proxy antwortet nicht.', noDev:'Keine Speicher bekannt. Ist der Dashboard-Shelly erreichbar?',
      foot:'Nur lesend. Abgefragt wird nur, solange du hier etwas aufrufst, nacheinander und jeder Befehl höchstens einmal je Minute.', gridInput:'Netzbezug', outputHome:'Abgabe ans Haus', solar:'Solar {n}' },
    en:{ ttl:'Storage |console', sub:'What the batteries know beyond the report', back:'Back to the dashboard', devs:'Choose a battery',
      hUp:'Uptime', since:'Last start: {t}', d1:'day', dn:'days', hVer:'Firmware per module', hEn:'Energy counters', enHint:'Counted by the battery itself. When it started counting is unknown.',
      enNot:'The counter is not ready yet ({g}).', hPack:'Battery packs', pack:'Pack {n}', cyc:'{n} charge cycles', noPass:'Charge cycles are not reported (no battery passport)',
      hCmd:'Single command', cmdL:'Command', filtL:'Only lines containing', run:'Query', copyOne:'Copy', copyAll:'Copy values for support', copyHint:'Without serial numbers, keys and addresses. Still have a quick look before sharing.',
      copied:'Copied.', noCopy:'Copying failed. Please select the text by hand.', load:'querying …', none:'not reported', empty:'No matching line.',
      unbekannt:'This battery does not know the command.', ohne_konsole:'This battery has no local console. It needs network firmware 3.x.', offline:'The battery does not answer.', fehler:'The battery reports an error.', gesperrt:'Command not allowed.', geraet:'Unknown battery.', proxy:'The proxy does not answer.', noDev:'No batteries known. Is the dashboard Shelly reachable?',
      foot:'Read only. Queries run only while you use this page, one after the other and each command at most once a minute.', gridInput:'From the grid', outputHome:'To the home', solar:'Solar {n}' },
    fr:{ ttl:'Console |batteries', sub:'Ce que les batteries savent au-delà du rapport', back:'Retour au tableau de bord', devs:'Choisir une batterie',
      hUp:'Durée de fonctionnement', since:'Dernier démarrage : {t}', d1:'jour', dn:'jours', hVer:'Micrologiciel par module', hEn:'Compteurs d’énergie', enHint:'Compté par la batterie elle-même. Le début du comptage est inconnu.',
      enNot:'Le compteur n’est pas encore prêt ({g}).', hPack:'Packs de batterie', pack:'Pack {n}', cyc:'{n} cycles de charge', noPass:'Cycles non fournis par la batterie (pas de passeport batterie)',
      hCmd:'Commande seule', cmdL:'Commande', filtL:'Seulement les lignes contenant', run:'Interroger', copyOne:'Copier', copyAll:'Copier les valeurs pour l’assistance', copyHint:'Sans numéros de série, clés ni adresses. Jeter quand même un œil avant de partager.',
      copied:'Copié.', noCopy:'La copie a échoué. Sélectionner le texte à la main.', load:'interrogation …', none:'non indiqué', empty:'Aucune ligne correspondante.',
      unbekannt:'Cette batterie ne connaît pas la commande.', ohne_konsole:'Cette batterie n’a pas de console locale. Il faut le micrologiciel réseau 3.x.', offline:'La batterie ne répond pas.', fehler:'La batterie signale une erreur.', gesperrt:'Commande non autorisée.', geraet:'Batterie inconnue.', proxy:'Le proxy ne répond pas.', noDev:'Aucune batterie connue. Le Shelly du tableau de bord est-il joignable ?',
      foot:'Lecture seule. Les requêtes ne partent que lorsque la page est utilisée, l’une après l’autre et chaque commande au plus une fois par minute.', gridInput:'Depuis le réseau', outputHome:'Vers la maison', solar:'Solaire {n}' }
  };
  var lang = null;
  try { lang = localStorage.getItem('zendash_lang'); } catch (e) {}
  if (!T[lang]) { lang = 'en'; var nl = navigator.languages || [navigator.language || ''];
    for (var i = 0; i < nl.length; i++) { var b = String(nl[i]).slice(0, 2).toLowerCase(); if (T[b]) { lang = b; break; } } }
  document.documentElement.lang = lang;
  var L = T[lang], loc = lang === 'en' ? 'en-GB' : lang;
  function t(k, p){ var s = L[k] || k; if (p) Object.keys(p).forEach(function(n){ s = s.split('{' + n + '}').join(p[n]); }); return s; }
  function $(id){ return document.getElementById(id); }
  function num(v, n){ return Number(v).toLocaleString(loc, { minimumFractionDigits:n, maximumFractionDigits:n }); }
  function zeilen(el, rows){ el.textContent = ''; rows.forEach(function(r){
    var a = document.createElement('dt'), c = document.createElement('dd'); a.textContent = r[0]; c.textContent = r[1]; if (r[2]) c.className = r[2]; el.append(a, c); }); }
  ['sub','hUp','hVer','hEn','hPack','hCmd','cmdL','filtL','run','copyOne','copyAll','copyHint','foot'].forEach(function(k){ $(k).textContent = t(k); });
  var tt = t('ttl').split('|'); $('ttl').textContent = tt[0]; var sp = document.createElement('span'); sp.textContent = tt[1]; $('ttl').append(sp);
  document.title = 'Zendure Grid · ' + tt.join(''); $('back').setAttribute('aria-label', t('back')); $('back').title = t('back'); $('devs').setAttribute('aria-label', t('devs'));

  var dev = null, lauf = 0, werte = {}, namen = {}, roh = null;
  function msg(s){ $('msg').hidden = !s; $('msg').textContent = s || ''; }
  function frage(id, cmd){
    return fetch('konsole_api?dev=' + id + '&cmd=' + encodeURIComponent(cmd), { cache:'no-store' })
      .then(function(r){ return r.json(); }).catch(function(){ return { ok:false, art:'proxy' }; });
  }
  // u16 = Haupt<<12 | Unter<<8 | Patch, 65535 = Baugruppe nicht vorhanden
  function version(v){ return (v >> 12) + '.' + ((v >> 8) & 15) + '.' + (v & 255); }

  function zUp(d){
    if (typeof d.uptimeS !== 'number') { $('up').textContent = t('none'); $('upHint').textContent = ''; return; }
    var m = Math.floor(d.uptimeS / 60), g = Math.floor(m / 1440), h = Math.floor(m / 60) % 24;
    $('up').textContent = (g ? g + ' ' + t(g === 1 ? 'd1' : 'dn') + ' ' : '') + h + ' h ' + (m % 60) + ' min';
    $('upHint').textContent = t('since', { t: new Date(Date.now() - d.uptimeS * 1000).toLocaleString(loc, { dateStyle:'medium', timeStyle:'short' }) });
  }
  function zVer(d){
    var r = (d.modules || []).filter(function(m){ return typeof m.version === 'number' && m.version !== 65535; })
      .map(function(m){ return [m.module, version(m.version)]; });
    zeilen($('ver'), r.length ? r : [[t('none'), '']]);
  }
  function kanal(n){ var s = /^solar(\d+)$/.exec(n); return s ? t('solar', { n: s[1] }) : (n === 'gridInput' || n === 'outputHome') ? t(n) : n; }
  function zEn(d){
    var r = (d.channels || []).filter(function(c){ return Number(c.wattMinutes) > 0; })
      .map(function(c){ return [kanal(c.name), num(c.wattMinutes / 60000, 1) + ' kWh']; });
    zeilen($('en'), r.length ? r : [[t('none'), '']]);
    var g = d.notReadyReason; $('enHint').textContent = g && g !== 'ready' ? t('enNot', { g: g }) : t('enHint');
  }
  function zPack(d){
    var p = d.packData || [], pass = false;
    var r = p.map(function(x, i){ var a = [];
      if (typeof x.socLevel === 'number') a.push(x.socLevel + ' %');
      if (typeof x.minVol === 'number' && typeof x.maxVol === 'number') a.push(num(x.minVol / 100, 2) + '–' + num(x.maxVol / 100, 2) + ' V');
      if (typeof x.maxTemp === 'number') a.push(num((x.maxTemp - 2731) / 10, 1) + ' °C');
      if ('batCycleNbr' in x) { pass = true; a.push(t('cyc', { n: x.batCycleNbr })); }
      return [t('pack', { n: i + 1 }), a.join(' · ')]; });
    zeilen($('pack'), r.length ? r : [[t('none'), '']]);
    if (p.length && !pass) { var n = document.createElement('div'); n.className = 'hint'; n.style.gridColumn = '1 / -1'; n.textContent = t('noPass'); $('pack').append(n); }
  }
  var TEILE = [['Sys.GetStatus', zUp, 'up'], ['Device.GetVer', zVer, 'ver'], ['Energy.GetLedger', zEn, 'en'], ['Device.GetPack', zPack, 'pack']];

  function waehle(id){
    dev = id; werte = {}; roh = null; var meins = ++lauf;
    [].forEach.call($('devs').children, function(b){ b.setAttribute('aria-pressed', String(+b.dataset.id === id)); });
    msg(''); $('body').hidden = false; $('out').hidden = true; $('copyOne').disabled = true; $('copyAll').disabled = true;
    TEILE.forEach(function(x){ var el = $(x[2]); if (el.tagName === 'DL') zeilen(el, [[t('load'), '']]); else el.textContent = t('load'); });
    $('upHint').textContent = ''; $('enHint').textContent = '';
    // nacheinander, nie parallel: das Netzwerkmodul nimmt nur wenige Verbindungen an
    (function weiter(i){
      if (i >= TEILE.length || meins !== lauf) return;
      var x = TEILE[i];
      frage(id, x[0]).then(function(j){
        if (meins !== lauf) return;
        if (j.ok) { werte[x[0]] = j.daten; x[1](j.daten); $('copyAll').disabled = false; }
        else {
          if (i === 0 && j.art !== 'unbekannt' && j.art !== 'fehler') { $('body').hidden = true; msg(t(j.art)); return; }
          var el = $(x[2]); if (el.tagName === 'DL') zeilen(el, [[t(j.art), '']]); else el.textContent = t(j.art);
        }
        weiter(i + 1);
      });
    })(0);
  }
  function kopiere(text, knopf, k){
    function sag(s){ knopf.textContent = t(s); setTimeout(function(){ knopf.textContent = t(k); }, 2500); }
    // http:// im Heimnetz: navigator.clipboard fehlt dort, deshalb der alte Weg als Ersatz
    function alt(){ var a = document.createElement('textarea'); a.value = text; a.style.position = 'fixed'; a.style.opacity = '0'; document.body.append(a); a.select();
      var ok = false; try { ok = document.execCommand('copy'); } catch (e) {} a.remove(); sag(ok ? 'copied' : 'noCopy'); }
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(function(){ sag('copied'); }, alt); else alt();
  }
  function zeigeRoh(){
    if (roh === null) return;
    var f = $('filt').value.trim().toLowerCase(), z = roh;
    if (f) z = z.split('\n').filter(function(s){ return s.toLowerCase().indexOf(f) >= 0; }).join('\n');
    $('out').textContent = z || t('empty'); $('out').hidden = false; $('copyOne').disabled = !z;
  }
  $('filt').addEventListener('input', zeigeRoh);
  $('run').addEventListener('click', function(){
    var meins = lauf, c = $('cmd').value; $('run').disabled = true; roh = null; $('copyOne').disabled = true; $('out').hidden = false; $('out').textContent = t('load');
    frage(dev, c).then(function(j){
      $('run').disabled = false; if (meins !== lauf) return;
      if (!j.ok) { $('out').textContent = t(j.art); return; }
      var x = j.daten, txt = typeof x.text === 'string' ? x.text : x.config;
      roh = c === 'Sys.GetZenconfig' && typeof txt === 'string' ? txt : JSON.stringify(x, null, 2); zeigeRoh();
    });
  });
  $('copyOne').addEventListener('click', function(){ kopiere($('out').textContent, this, 'copyOne'); });
  $('copyAll').addEventListener('click', function(){ kopiere(namen[dev] + '\n' + JSON.stringify(werte, null, 2), this, 'copyAll'); });
  fetch('konsole_geraete', { cache:'no-store' }).then(function(r){ return r.json(); }).then(function(j){
    j.befehle.forEach(function(c){ var o = document.createElement('option'); o.textContent = c; $('cmd').append(o); });
    if (!j.geraete.length) { msg(t('noDev')); return; }
    j.geraete.forEach(function(g){ var b = document.createElement('button'); b.type = 'button'; b.dataset.id = g.id; b.textContent = namen[g.id] = g.name;
      b.addEventListener('click', function(){ waehle(g.id); }); $('devs').append(b); });
    $('devs').hidden = j.geraete.length < 2; waehle(j.geraete[0].id);
  }).catch(function(){ msg(t('proxy')); });
})();
</script>
</body>
</html>
"""
