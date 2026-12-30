#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""Erzeugt img/architektur_ha{,_EN,_FR}.svg – Home Assistant als Plattform für die zwei Apps, REST getrennt."""
import sys, os

T = {
 'DE': dict(
  aria='Home Assistant in der Shelly Suite: zwei Apps und getrennt davon der REST-Zugriff',
  br_t='Browser oder HA-Companion-App', br_s='Anmeldung über Home Assistant (Ingress)',
  ha_t='Home Assistant', ha_s='als Plattform für zwei Apps der Suite',
  a1_t='Zendure Dashboard Proxy', a1_1='Dashboard-Seite + Proxy in einem', a1_2='mit Zeitplan und Statistik-Upload', a1_3='läuft dauerhaft (Start: automatisch)', a1_4='Port 8000 optional im Heimnetz',
  a2_t='Zendure Multi-Configurator', a2_1='Configurator-Seite + Helfer in einem', a2_2='Erstkonfiguration, Update, Log', a2_3='nur bei Bedarf starten (manuell)', a2_4='Port 8787 standardmäßig aus',
  sep='davon unabhängig – braucht keine der beiden Apps',
  rs_t='Home Assistant selbst · REST-Befehle', rs_1='eigene Automationen lesen und schreiben', rs_2='die KVS des Controllers direkt',
  s2_t='Shelly 2', s2_s='zendash_watch-Script',
  s1_t='Shelly 1', s1_s='Controller-Script', s1_c='KVS',
  f_api='HTTP · API', f_up='Scripte hochladen (RPC)', f_rest='KVS.GetMany / KVS.Set',
 ),
 'EN': dict(
  aria='Home Assistant in the Shelly Suite: two apps and, separately, REST access',
  br_t='Browser or HA Companion app', br_s='sign-in via Home Assistant (Ingress)',
  ha_t='Home Assistant', ha_s='as platform for two apps of the suite',
  a1_t='Zendure Dashboard Proxy', a1_1='dashboard page + proxy in one', a1_2='with schedule and statistics upload', a1_3='runs permanently (start: automatic)', a1_4='port 8000 optional in home network',
  a2_t='Zendure Multi-Configurator', a2_1='Configurator page + helper in one', a2_2='initial setup, update, log', a2_3='start only when needed (manual)', a2_4='port 8787 off by default',
  sep='independent of this – needs neither app',
  rs_t='Home Assistant itself · REST commands', rs_1='your own automations read and write', rs_2='the Controller’s KVS directly',
  s2_t='Shelly 2', s2_s='zendash_watch script',
  s1_t='Shelly 1', s1_s='Controller script', s1_c='KVS',
  f_api='HTTP · API', f_up='upload scripts (RPC)', f_rest='KVS.GetMany / KVS.Set',
 ),
 'FR': dict(
  aria='Home Assistant dans la Shelly Suite : deux applis et, à part, l’accès REST',
  br_t='Navigateur ou appli HA Companion', br_s='connexion via Home Assistant (Ingress)',
  ha_t='Home Assistant', ha_s='plateforme pour deux applis de la suite',
  a1_t='Zendure Dashboard Proxy', a1_1='page du tableau de bord + proxy', a1_2='avec planning et envoi statistiques', a1_3='tourne en permanence (auto)', a1_4='port 8000 optionnel en local',
  a2_t='Zendure Multi-Configurator', a2_1='page Configurator + assistant', a2_2='configuration, mise à jour, log', a2_3='démarrer au besoin (manuel)', a2_4='port 8787 fermé par défaut',
  sep='indépendant – n’a besoin d’aucune des deux applis',
  rs_t='Home Assistant lui-même · commandes REST', rs_1='vos automatisations lisent et écrivent', rs_2='directement le KVS du Controller',
  s2_t='Shelly 2', s2_s='script zendash_watch',
  s1_t='Shelly 1', s1_s='script Controller', s1_c='KVS',
  f_api='HTTP · API', f_up='envoi des scripts (RPC)', f_rest='KVS.GetMany / KVS.Set',
 ),
}

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def build(L):
    t = {k: esc(v) for k, v in L.items()}
    W, H = 1000, 470
    P = ('#EEEDFE', '#7F77DD', '#3C3489', '#534AB7')
    Y = ('#F1EFE8', '#888780', '#444441', '#5F5E5A')
    G = ('#E1F5EE', '#1D9E75', '#085041', '#0F6E56')
    B = ('#E6F1FB', '#378ADD', '#0C447C', '#185FA5')
    s = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{t['aria']}">
  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#5F5E5A"/></marker>
    <marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#888780"/></marker>
    <style>
      text{{font-family:Inter,"Segoe UI",Helvetica,Arial,sans-serif}}
      .t{{font-size:14px;font-weight:600;text-anchor:middle}}
      .s{{font-size:12px;text-anchor:middle}}
      .l{{font-size:11px;fill:#5F5E5A}}
      .h{{font-size:15px;font-weight:700;fill:#0B6E99}}
      .f{{stroke:#5F5E5A;stroke-width:1.4;fill:none}}
      .d{{stroke:#888780;stroke-width:1.4;fill:none;stroke-dasharray:6 4}}
    </style>
  </defs>
  <rect x="0" y="0" width="{W}" height="{H}" rx="14" fill="#FCFCFA"/>
'''
    def box(x, y, w, h, c, title, lines, dashed=False, italic_from=99):
        nonlocal s
        da = ' stroke-dasharray="6 4"' if dashed else ''
        s += f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{c[0]}" stroke="{c[1]}"{da}/>\n'
        cx = x + w / 2
        top = y + h / 2 - len(lines) * 8.5
        s += f'  <text x="{cx:.0f}" y="{top+5:.0f}" class="t" fill="{c[2]}">{title}</text>\n'
        for i, ln in enumerate(lines):
            it = ' font-style="italic"' if i >= italic_from else ''
            s += f'  <text x="{cx:.0f}" y="{top+5+(i+1)*17:.0f}" class="s" fill="{c[3]}"{it}>{ln}</text>\n'

    # Browser
    box(40, 18, 300, 48, P, t['br_t'], [t['br_s']])
    s += '  <path class="f" d="M190,66 V94" marker-end="url(#a)"/>\n'
    # HA-Rahmen
    s += '  <rect x="20" y="96" width="640" height="356" rx="12" fill="#F3FAFD" stroke="#18A0D8" stroke-width="1.5"/>\n'
    s += f'  <text x="40" y="122" class="h">{t["ha_t"]}</text>\n'
    s += f'  <text x="40" y="140" class="l">{t["ha_s"]}</text>\n'
    # App 2 (links), App 1 (rechts)
    box(40, 154, 290, 112, Y, t['a2_t'], [t['a2_1'], t['a2_2'], t['a2_3'], t['a2_4']], dashed=True, italic_from=2)
    box(350, 154, 290, 112, P, t['a1_t'], [t['a1_1'], t['a1_2'], t['a1_3'], t['a1_4']], italic_from=2)
    # Trenner
    s += '  <path d="M40,318 H640" stroke="#18A0D8" stroke-width="1.2" stroke-dasharray="4 4"/>\n'
    s += f'  <rect x="200" y="309" width="{len(L["sep"])*6+24}" height="18" fill="#F3FAFD"/>\n'
    s += f'  <text x="212" y="322" class="l" font-style="italic">{t["sep"]}</text>\n'
    # REST
    box(40, 340, 600, 92, P, t['rs_t'], [t['rs_1'], t['rs_2']])
    # Shellys
    box(740, 150, 240, 64, G, t['s2_t'], [t['s2_s']])
    s += f'  <rect x="740" y="300" width="240" height="96" rx="8" fill="{G[0]}" stroke="{G[1]}"/>\n'
    s += f'  <text x="860" y="326" class="t" fill="{G[2]}">{t["s1_t"]}</text>\n'
    s += f'  <text x="860" y="344" class="s" fill="{G[3]}">{t["s1_s"]}</text>\n'
    s += '  <rect x="800" y="358" width="120" height="26" rx="5" fill="#FFFFFF" stroke="#5DCAA5"/>\n'
    s += f'  <text x="860" y="375" class="s" fill="{G[3]}">{t["s1_c"]}</text>\n'
    # Flüsse
    s += f'''  <path class="f" d="M640,182 H738" marker-start="url(#a)" marker-end="url(#a)"/>
  <text x="689" y="174" class="l" text-anchor="middle">{t['f_api']}</text>
  <path class="d" d="M185,266 V288 H700 V200 H738" marker-end="url(#ag)"/>
  <path class="d" d="M700,288 V318 H738" marker-end="url(#ag)"/>
  <text x="470" y="282" class="l" text-anchor="middle">{t['f_up']}</text>
  <path class="f" d="M640,386 H738" marker-start="url(#a)" marker-end="url(#a)"/>
  <text x="689" y="378" class="l" text-anchor="middle">REST</text>
  <text x="860" y="416" class="l" text-anchor="middle">{t['f_rest']}</text>
</svg>
'''
    return s

if __name__ == '__main__':
    # Aufruf: python gen_xxx.py [Zielordner]  – ohne Argument: Ordner dieses Scripts (shelly_script/img)
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    for k, suf in (('DE', ''), ('EN', '_EN'), ('FR', '_FR')):
        with open(os.path.join(out, f'architektur_ha{suf}.svg'), 'w', encoding='utf-8') as f:
            f.write(build(T[k]))
