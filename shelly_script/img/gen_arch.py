#!/usr/bin/env python3
"""Erzeugt img/architektur{,_EN,_FR}.svg (Shelly Suite, Version 2 mit Zeitplan und Analyse)."""
import sys, os

T = {
 'DE': dict(
  aria='Architektur der Shelly Suite: Hardware, Betrieb, Zeitplan, Bedienung, Installation, Analyse',
  SW='SOFTWARE', HW='HARDWARE',
  l_bed='Bedienung', l_plan='Zeitplan', l_bet='Betrieb', l_ges='Gesteuert', l_inst='Installation', l_ana='Analyse',
  stat_t='Statistik', stat_s='ThingSpeak / ThingsBoard, optional',
  dash_t='Dashboard (SMDC)', dash_s='Seite kommt aus dem Proxy',
  ha_t='Home Assistant · REST', ha_s='optional, Automationen auf die KVS', tag='auch als HA-App',
  prx_t='Dashboard-Proxy', prx_s='PC, Mac, NAS, Raspi, Android',
  msg_t='Meldungen', msg_s='Signal, WhatsApp, Webhook',
  zp_t='Zeitplan im Proxy', zp_1='Lade- und Entladefenster', zp_2='minSoc-Reserve je Monat', zp_3='Auto-Kalibrierung, Kälte-Weckruf',
  note_t='Schaltet nach Uhrzeit, ohne Eingriff', note_1='– nur über die KVS des Controllers', note_2='– braucht Watchdog und einen', note_3='  dauerhaft laufenden Proxy',
  ctl_t='Controller-Script', ctl_s='regelt Netzbezug auf ≈ 0 W', ctl_c='KVS: Sollwert, Reserve, Freigaben',
  zdw_t='zendash_watch-Script', zdw_s='Daten fürs Dashboard, API', zdw_c='Watchdog für die Speicher',
  cfg_t='Configurator + Helfer', cfg_1='Erstkonfiguration und Update', cfg_2='auto_update.py: Update per cron', cfg_3='installiert Proxy und Werkzeuge',
  cfg_4='Seite und Helfer in einem',
  sp_t='Script Poller', sp_s='Speicher, CPU und Log der Scripte',
  la_t='Log-Auswertung', la_s='Regelgüte, Bericht im Proxy',
  sm_t='simplemon', sm_s='eigener Logger, liest Speicher direkt',
  sm_l='Smartmeter', sm_1='Shelly Pro 3EM oder', sm_2='anderer Zähler',
  s1_t='Shelly 1', s1_s='Controller-Shelly', s1_i='ggf. = Pro 3EM',
  s2_t='Shelly 2', s2_s='Dashboard-Shelly',
  bat_t='Zendure-Speicher 1 … n', bat_s='lokal per zenSDK, Internetzugang darf gesperrt sein',
  runs='läuft auf', a_stat='Messwerte 1×/min', a_ha='REST · KVS', a_kvs='KVS.Set', a_zp='kvs_set_api', a_net='Netzleistung',
  a_ctl='Vorgaben + Report', a_zdw='Report lesen', a_inst='spielt Scripte auf beide Shellys',
  g1='HW, die gesteuert wird', g2='HW für den Betrieb', g3='SW für den Betrieb', g4='SW für den Zeitplan',
  g5='SW zur Bedienung', g6='SW zur Installation', g7='SW zur Analyse',
  k1='Daten im laufenden Betrieb', k2='nur bei Einrichtung / Update', k3='Analyse, bei Bedarf', k4='Script läuft auf Gerät', k5='ein Programm',
  foot='Regelung und Watchdog laufen allein auf den Shellys. Fällt der Proxy aus, bleibt der letzte Zeitplan-Zustand stehen. Internet nur für Statistik, Meldungen und Updates.',
 ),
 'EN': dict(
  aria='Shelly Suite architecture: hardware, operation, schedule, user interface, installation, analysis',
  SW='SOFTWARE', HW='HARDWARE',
  l_bed='User interface', l_plan='Schedule', l_bet='Operation', l_ges='Controlled', l_inst='Installation', l_ana='Analysis',
  stat_t='Statistics', stat_s='ThingSpeak / ThingsBoard, optional',
  dash_t='Dashboard (SMDC)', dash_s='page served by the proxy',
  ha_t='Home Assistant · REST', ha_s='optional, automations on the KVS', tag='also as HA app',
  prx_t='Dashboard proxy', prx_s='PC, Mac, NAS, Raspi, Android',
  msg_t='Notifications', msg_s='Signal, WhatsApp, webhook',
  zp_t='Schedule in the proxy', zp_1='charge and discharge windows', zp_2='minSoc reserve per month', zp_3='auto calibration, cold wake-up',
  note_t='Switches by time of day, unattended', note_1='– only via the Controller’s KVS', note_2='– needs the watchdog and a', note_3='  permanently running proxy',
  ctl_t='Controller script', ctl_s='keeps grid power at ≈ 0 W', ctl_c='KVS: setpoint, reserve, releases',
  zdw_t='zendash_watch script', zdw_s='dashboard data, API', zdw_c='watchdog for the batteries',
  cfg_t='Configurator + helper', cfg_1='initial setup and updates', cfg_2='auto_update.py: updates via cron', cfg_3='installs proxy and tools',
  cfg_4='page and helper in one',
  sp_t='Script Poller', sp_s='memory, CPU and log of the scripts',
  la_t='Log analysis', la_s='control quality, report in the proxy',
  sm_t='simplemon', sm_s='own logger, reads batteries directly',
  sm_l='Smart meter', sm_1='Shelly Pro 3EM or', sm_2='other meter',
  s1_t='Shelly 1', s1_s='controller Shelly', s1_i='may be the Pro 3EM',
  s2_t='Shelly 2', s2_s='dashboard Shelly',
  bat_t='Zendure batteries 1 … n', bat_s='local via zenSDK, internet access may be blocked',
  runs='runs on', a_stat='readings 1×/min', a_ha='REST · KVS', a_kvs='KVS.Set', a_zp='kvs_set_api', a_net='grid power',
  a_ctl='commands + report', a_zdw='reads report', a_inst='uploads scripts to both Shellys',
  g1='HW being controlled', g2='HW for operation', g3='SW for operation', g4='SW for the schedule',
  g5='SW for user interface', g6='SW for installation', g7='SW for analysis',
  k1='data during operation', k2='setup / update only', k3='analysis, on demand', k4='script runs on device', k5='one program',
  foot='Regulation and watchdog run on the Shellys alone. If the proxy fails, the last schedule state stays. Internet only for statistics, notifications and updates.',
 ),
 'FR': dict(
  aria='Architecture de la Shelly Suite : matériel, fonctionnement, planning, pilotage, installation, analyse',
  SW='LOGICIEL', HW='MATÉRIEL',
  l_bed='Pilotage', l_plan='Planning', l_bet='Fonctionnement', l_ges='Piloté', l_inst='Installation', l_ana='Analyse',
  stat_t='Statistiques', stat_s='ThingSpeak / ThingsBoard, option',
  dash_t='Dashboard (SMDC)', dash_s='page servie par le proxy',
  ha_t='Home Assistant · REST', ha_s='option, automatisations sur le KVS', tag='aussi en appli HA',
  prx_t='Proxy du tableau de bord', prx_s='PC, Mac, NAS, Raspi, Android',
  msg_t='Notifications', msg_s='Signal, WhatsApp, webhook',
  zp_t='Planning dans le proxy', zp_1='fenêtres de charge/décharge', zp_2='réserve minSoc par mois', zp_3='calibrage auto, réveil froid',
  note_t='Commute selon l’heure, sans intervention', note_1='– uniquement via le KVS du Controller', note_2='– nécessite le watchdog et un', note_3='  proxy qui tourne en permanence',
  ctl_t='Script Controller', ctl_s='maintient le réseau à ≈ 0 W', ctl_c='KVS : consigne, réserve …',
  zdw_t='Script zendash_watch', zdw_s='données du tableau de bord, API', zdw_c='watchdog des batteries',
  cfg_t='Configurator + assistant', cfg_1='configuration et mises à jour', cfg_2='auto_update.py : mise à jour cron', cfg_3='installe le proxy et les outils',
  cfg_4='page et assistant en un',
  sp_t='Script Poller', sp_s='mémoire, CPU et log des scripts',
  la_t='Analyse des logs', la_s='qualité de régulation, rapport',
  sm_t='simplemon', sm_s='logger autonome, lit les batteries',
  sm_l='Compteur', sm_1='Shelly Pro 3EM ou', sm_2='autre compteur',
  s1_t='Shelly 1', s1_s='Shelly contrôleur', s1_i='év. = Pro 3EM',
  s2_t='Shelly 2', s2_s='Shelly tableau de bord',
  bat_t='Batteries Zendure 1 … n', bat_s='en local via zenSDK, accès Internet bloquable',
  runs='tourne sur', a_stat='mesures 1×/min', a_ha='REST · KVS', a_kvs='KVS.Set', a_zp='kvs_set_api', a_net='puissance réseau',
  a_ctl='consignes + report', a_zdw='lit le report', a_inst='installe les scripts sur les Shelly',
  g1='Matériel piloté', g2='Matériel de fonctionnement', g3='Logiciel de fonctionnement', g4='Logiciel de planning',
  g5='Logiciel de pilotage', g6='Logiciel d’installation', g7='Logiciel d’analyse',
  k1='données en fonctionnement', k2='installation / mise à jour', k3='analyse, à la demande', k4='script tourne sur l’appareil', k5='un seul programme',
  foot='Régulation et watchdog tournent seuls sur les Shelly. Si le proxy tombe, le dernier état du planning reste. Internet seulement pour statistiques, notifications et mises à jour.',
 ),
}

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def build(L):
    t = {k: esc(v) for k, v in L.items()}
    W, H = 1200, 830
    s = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{t['aria']}">
  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#5F5E5A"/></marker>
    <marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#888780"/></marker>
    <marker id="av" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#639922"/></marker>
    <style>
      text{{font-family:Inter,"Segoe UI",Helvetica,Arial,sans-serif}}
      .t{{font-size:14px;font-weight:600;text-anchor:middle}}
      .t2{{font-size:13px;font-weight:600}}
      .s{{font-size:12px;text-anchor:middle}}
      .s2{{font-size:11.5px}}
      .l{{font-size:11px;fill:#5F5E5A}}
      .lc{{font-size:11px;fill:#5F5E5A;text-anchor:middle}}
      .ln{{font-size:13px;font-weight:700}}
      .lk{{font-size:11px;letter-spacing:.06em}}
      .f{{stroke:#5F5E5A;stroke-width:1.4;fill:none}}
      .d{{stroke:#888780;stroke-width:1.4;fill:none;stroke-dasharray:6 4}}
      .v{{stroke:#639922;stroke-width:1.4;fill:none;stroke-dasharray:8 3 2 3}}
      .o{{stroke:#888780;stroke-width:1.4;fill:none;stroke-dasharray:1.5 3.5;stroke-linecap:round}}
    </style>
  </defs>
  <rect x="0" y="0" width="{W}" height="{H}" rx="14" fill="#FCFCFA"/>
'''
    def lane(x, y, w, h, bg, bd, bar, c1, c2, n, k, dashed=False, center=None):
        nonlocal s
        da = ' stroke-dasharray="6 4"' if dashed else ''
        s += f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{bg}" stroke="{bd}"{da}/>\n'
        if center is None:
            s += f'  <rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{bar}"/>\n'
            my = y + h / 2
            s += f'  <text x="{x+18}" y="{my-4:.0f}" class="ln" fill="{c1}">{n}</text>\n'
            s += f'  <text x="{x+18}" y="{my+14:.0f}" class="lk" fill="{c2}">{k}</text>\n'
        else:
            s += f'  <text x="{center}" y="{y+24}" class="ln" fill="{c1}" text-anchor="middle">{n}</text>\n'
            s += f'  <text x="{center}" y="{y+40}" class="lk" fill="{c2}" text-anchor="middle">{k}</text>\n'

    def box(x, y, w, h, fill, stroke, c1, c2, title, lines=(), dashed=False, italic_last=False):
        nonlocal s
        da = ' stroke-dasharray="6 4"' if dashed else ''
        s += f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}"{da}/>\n'
        cx = x + w / 2
        n = 1 + len(lines)
        top = y + h / 2 - (n - 1) * 8.5
        s += f'  <text x="{cx:.0f}" y="{top+5:.0f}" class="t" fill="{c1}">{title}</text>\n'
        for i, ln in enumerate(lines):
            it = ' font-style="italic"' if (italic_last and i == len(lines) - 1) else ''
            s += f'  <text x="{cx:.0f}" y="{top+5+(i+1)*17:.0f}" class="s" fill="{c2}"{it}>{ln}</text>\n'

    def pill(x, y, txt):
        nonlocal s
        w = tw(L['tag']) + 18
        s += f'  <rect x="{x}" y="{y}" width="{w}" height="17" rx="8.5" fill="#FFFFFF" stroke="#18A0D8"/>\n'
        s += f'  <text x="{x+w/2:.0f}" y="{y+12.5}" class="lc" fill="#0B6E99" style="fill:#0B6E99">{txt}</text>\n'

    P = ('#EEEDFE', '#7F77DD', '#3C3489', '#534AB7')   # Bedienung
    R = ('#FBEAF0', '#D4537E', '#72243E', '#993556')   # Zeitplan
    G = ('#E1F5EE', '#1D9E75', '#085041', '#0F6E56')   # Betrieb SW
    B = ('#E6F1FB', '#378ADD', '#0C447C', '#185FA5')   # Betrieb HW
    A = ('#FAEEDA', '#BA7517', '#633806', '#854F0B')   # gesteuert
    Y = ('#F1EFE8', '#888780', '#444441', '#5F5E5A')   # Installation
    V = ('#EAF3DE', '#639922', '#27500A', '#3B6D11')   # Analyse

    # Spuren
    lane(14, 20, 1172, 192, '#F6F5FE', '#D8D5F7', '#7F77DD', P[2], P[3], t['l_bed'], t['SW'])
    lane(14, 226, 884, 104, '#FDF3F7', '#F2C9D8', '#D4537E', R[2], R[3], t['l_plan'], t['SW'])
    lane(14, 344, 884, 126, '#F0FAF6', '#C4E9DA', '#1D9E75', G[2], G[3], t['l_bet'], t['SW'])
    lane(14, 484, 884, 100, '#F2F7FD', '#C9DEF4', '#378ADD', B[2], B[3], t['l_bet'], t['HW'])
    lane(14, 598, 884, 104, '#FDF7EC', '#F0DDB8', '#BA7517', A[2], A[3], t['l_ges'], t['HW'])
    lane(912, 226, 274, 244, '#F7F6F2', '#B4B2A9', None, Y[2], Y[3], t['l_inst'], t['SW'], dashed=True, center=1049)
    lane(912, 484, 274, 218, '#F5F9EE', '#D3E6BA', None, V[2], V[3], t['l_ana'], t['SW'], center=1049)

    # Bedienung
    box(350, 40, 230, 52, *P, t['stat_t'], [t['stat_s']])
    box(640, 40, 240, 52, *P, t['dash_t'], [t['dash_s']])
    box(350, 140, 230, 52, *P, t['ha_t'], [t['ha_s']])
    box(926, 140, 246, 52, *P, t['msg_t'], [t['msg_s']])
    # Proxy-Rahmen (ein Programm)
    s += '  <rect x="628" y="30" width="264" height="294" rx="10" fill="none" stroke="#993556" stroke-width="1.2" stroke-dasharray="2 3"/>\n'
    box(640, 140, 240, 52, *P, t['prx_t'], [t['prx_s']])

    # Zeitplan
    box(640, 238, 216, 80, *R, t['zp_t'], [t['zp_1'], t['zp_2'], t['zp_3']])
    s += f'  <text x="150" y="258" class="t2" fill="{R[2]}">{t["note_t"]}</text>\n'
    s += f'  <text x="150" y="277" class="s2" fill="{R[3]}">{t["note_1"]}</text>\n'
    s += f'  <text x="150" y="294" class="s2" fill="{R[3]}">{t["note_2"]}</text>\n'
    s += f'  <text x="150" y="311" class="s2" fill="{R[3]}">{t["note_3"].replace(" ", "&#160;", 2)}</text>\n'

    # Betrieb SW
    for (x, tt, ss, cc) in ((350, 'ctl_t', 'ctl_s', 'ctl_c'), (640, 'zdw_t', 'zdw_s', 'zdw_c')):
        w = 230 if x == 350 else 240
        s += f'  <rect x="{x}" y="362" width="{w}" height="92" rx="8" fill="{G[0]}" stroke="{G[1]}"/>\n'
        s += f'  <text x="{x+w/2:.0f}" y="386" class="t" fill="{G[2]}">{t[tt]}</text>\n'
        s += f'  <text x="{x+w/2:.0f}" y="404" class="s" fill="{G[3]}">{t[ss]}</text>\n'
        s += f'  <rect x="{x+14}" y="418" width="{w-28}" height="24" rx="5" fill="#FFFFFF" stroke="#5DCAA5"/>\n'
        s += f'  <text x="{x+w/2:.0f}" y="434" class="s" fill="{G[3]}">{t[cc]}</text>\n'

    # Installation
    box(926, 286, 246, 114, *Y, t['cfg_t'], [t['cfg_1'], t['cfg_2'], t['cfg_3'], t['cfg_4']], dashed=True, italic_last=True)

    pill(640, 22, t['tag'])
    pill(940, 277, t['tag'])

    # Analyse
    box(926, 534, 246, 44, *V, t['sp_t'], [t['sp_s']])
    box(926, 588, 246, 44, *V, t['la_t'], [t['la_s']])
    box(926, 642, 246, 44, *V, t['sm_t'], [t['sm_s']])

    # Betrieb HW
    box(150, 502, 170, 70, *B, t['sm_l'], [t['sm_1'], t['sm_2']])
    box(390, 502, 150, 70, *B, t['s1_t'], [t['s1_s'], t['s1_i']], italic_last=True)
    box(685, 502, 150, 70, *B, t['s2_t'], [t['s2_s']])

    # Speicher
    s += f'  <rect x="362" y="614" width="518" height="62" rx="8" fill="{A[0]}" stroke="#EF9F27" opacity=".55"/>\n'
    s += f'  <rect x="356" y="618" width="518" height="62" rx="8" fill="{A[0]}" stroke="#EF9F27" opacity=".8"/>\n'
    s += f'  <rect x="350" y="622" width="518" height="62" rx="8" fill="{A[0]}" stroke="{A[1]}"/>\n'
    s += f'  <text x="609" y="647" class="t" fill="{A[2]}">{t["bat_t"]}</text>\n'
    s += f'  <text x="609" y="666" class="s" fill="{A[3]}">{t["bat_s"]}</text>\n'

    # läuft auf
    s += f'''  <path class="o" d="M465,454 V502"/>
  <text x="473" y="482" class="l" font-style="italic">{t['runs']}</text>
  <path class="o" d="M760,454 V502"/>
  <text x="768" y="482" class="l" font-style="italic">{t['runs']}</text>
'''
    # Datenflüsse
    s += f'''  <path class="f" d="M760,94 V138" marker-start="url(#a)" marker-end="url(#a)"/>
  <path class="f" d="M670,140 V116 H465 V94" marker-end="url(#a)"/>
  <text x="567" y="110" class="lc">{t['a_stat']}</text>
  <path class="f" d="M465,194 V360" marker-start="url(#a)" marker-end="url(#a)"/>
  <text x="473" y="226" class="l" dy="-4">{t['a_ha']}</text>
  <path class="f" d="M868,194 V360" marker-start="url(#a)" marker-end="url(#a)"/>
  <path class="f" d="M748,318 V360" marker-end="url(#a)"/>
  <text x="756" y="344" class="l">{t['a_zp']}</text>
  <path class="f" d="M640,408 H582" marker-end="url(#a)"/>
  <text x="611" y="400" class="lc">{t['a_kvs']}</text>
  <path class="f" d="M880,372 H900 V166 H924" marker-end="url(#a)"/>
  <path class="f" d="M235,502 V408 H348" marker-end="url(#a)"/>
  <text x="243" y="400" class="l">{t['a_net']}</text>
  <path class="f" d="M370,454 V620" marker-start="url(#a)" marker-end="url(#a)"/>
  <text x="362" y="612" class="l" text-anchor="end">{t['a_ctl']}</text>
  <path class="f" d="M660,614 V456" marker-end="url(#a)"/>
  <text x="668" y="610" class="l">{t['a_zdw']}</text>
  <path class="d" d="M926,388 H906 V537 H837" marker-end="url(#ag)"/>
  <path class="d" d="M926,396 H896 V591 H465 V574" marker-end="url(#ag)"/>
  <text x="1049" y="428" class="lc">{t['a_inst']}</text>
  <path class="v" d="M926,664 H886" marker-end="url(#av)"/>
'''
    # Legende
    g = [(A, t['g1']), (B, t['g2']), (G, t['g3']), (R, t['g4']), (P, t['g5']), (Y, t['g6']), (V, t['g7'])]
    s += '  <g transform="translate(24,722)">\n'
    x = 0
    for c, lab in g:
        da = ' stroke-dasharray="3 2"' if c is Y else ''
        s += f'    <rect x="{x}" y="0" width="14" height="14" rx="3" fill="{c[0]}" stroke="{c[1]}"{da}/>\n'
        s += f'    <text x="{x+20}" y="12" class="l">{esc_l(lab)}</text>\n'
        x += 20 + tw(lab) + 22
    s += f'''    <path class="f" d="M0,42 H36" marker-end="url(#a)"/>
    <text x="44" y="46" class="l">{t['k1']}</text>
'''
    x = 44 + tw(L['k1']) + 28
    s += f'    <path class="d" d="M{x},42 H{x+36}" marker-end="url(#ag)"/>\n    <text x="{x+44}" y="46" class="l">{t["k2"]}</text>\n'
    x = x + 44 + tw(L['k2']) + 28
    s += f'    <path class="v" d="M{x},42 H{x+36}" marker-end="url(#av)"/>\n    <text x="{x+44}" y="46" class="l">{t["k3"]}</text>\n'
    x = x + 44 + tw(L['k3']) + 28
    s += f'    <path class="o" d="M{x},42 H{x+36}"/>\n    <text x="{x+44}" y="46" class="l">{t["k4"]}</text>\n'
    x = x + 44 + tw(L['k4']) + 28
    s += f'    <rect x="{x}" y="34" width="36" height="16" rx="4" fill="none" stroke="#993556" stroke-width="1.2" stroke-dasharray="2 3"/>\n    <text x="{x+44}" y="46" class="l">{t["k5"]}</text>\n'
    s += f'    <text x="0" y="84" class="l">{t["foot"]}</text>\n  </g>\n</svg>\n'
    return s

def tw(txt):
    # grobe Textbreite für 11px Inter
    return int(len(txt) * 5.9)

def esc_l(x):
    return esc(x)

if __name__ == '__main__':
    # Aufruf: python gen_xxx.py [Zielordner]  – ohne Argument: Ordner dieses Scripts (shelly_script/img)
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    for k, suf in (('DE', ''), ('EN', '_EN'), ('FR', '_FR')):
        with open(os.path.join(out, f'architektur{suf}.svg'), 'w', encoding='utf-8') as f:
            f.write(build(T[k]))
