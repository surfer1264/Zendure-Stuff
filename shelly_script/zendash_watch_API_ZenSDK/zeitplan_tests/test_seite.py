"""Seite /zeitplan (ab 8.1.0): Texte und Elemente vollstaendig?

Prueft den Quelltext von _PAGE, ohne Browser: gleiche Texte und Platzhalter in
DE/EN/FR, jeder verwendete Text und jedes verwendete Element ist vorhanden,
keine doppelten IDs, alle Klappbloecke mit Kopf, Kurzstand und Inhalt.
"""
import re
import sys
from html.parser import HTMLParser

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import zeitplan as z  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
bad = [0]


def check(name, cond, info=""):
    if not cond:
        bad[0] += 1
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)))


page = z.page_html()
script = max(re.findall(r"<script>(.*?)</script>", page, re.S), key=len)

# ---- Texte -----------------------------------------------------------------
STR = r"'(?:[^'\\]|\\.)*'"
texte = {"de": {}, "en": {}, "fr": {}}
bloecke = re.findall(r"^  var T[A-Z]? = \{\n(.*?)^  \};", script, re.S | re.M)
check("Textbloecke gefunden", len(bloecke) >= 6, len(bloecke))
for b in bloecke:
    teile = re.split(r"^    (de|en|fr): \{", b, flags=re.M)
    for lang, inhalt in zip(teile[1::2], teile[2::2]):
        # Strings am Stueck lesen, damit "wort:" in einem Satz kein Schluessel ist
        key = None
        for m in re.finditer(STR + r"|(\w+):", inhalt):
            if m.group(1):
                key = m.group(1)
                texte[lang][key] = ""
            elif key:
                texte[lang][key] += m.group(0)
de = texte["de"]
check("mehr als 150 Texte", len(de) > 150, len(de))
for lang in ("en", "fr"):
    check(lang + ": keine fehlenden Texte", not set(de) - set(texte[lang]), sorted(set(de) - set(texte[lang])))
    check(lang + ": keine ueberzaehligen Texte", not set(texte[lang]) - set(de), sorted(set(texte[lang]) - set(de)))

    def plh(s):
        return set(re.findall(r"\{(\w+)\}", s))
    diff = [k for k in de if k in texte[lang] and plh(de[k]) != plh(texte[lang][k])]
    check(lang + ": gleiche Platzhalter", not diff, diff)
leer = [(l, k) for l in texte for k, v in texte[l].items() if not v]
check("keine leeren Eintraege", not leer, leer)
genutzt = set(re.findall(r"(?<![\w$.])t\('(\w+)'\s*[,)]", script)) | set(re.findall(r'data-t="(\w+)"', page))
check("jeder verwendete Text ist vorhanden", not genutzt - set(de), sorted(genutzt - set(de)))


# ---- Elemente --------------------------------------------------------------
class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.secs, self.raus = [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for n in ("for", "aria-labelledby", "aria-describedby", "aria-controls"):
            self.refs += (a.get(n) or "").split()
        if tag == "button" and "data-sec" in a:
            self.secs.append((a["data-sec"], a.get("aria-expanded")))
        for n in ("src", "href"):
            if re.match(r"(https?:)?//", a.get(n) or ""):
                self.raus.append(a[n])


html = P()
fest = re.sub(r"<script>.*?</script>", "", page, flags=re.S)
html.feed(fest)
doppelt = sorted({i for i in html.ids if html.ids.count(i) > 1})
check("keine doppelten IDs", not doppelt, doppelt)
fehlt = sorted(set(html.refs) - set(html.ids))
check("Beschriftungen zeigen auf vorhandene Elemente", not fehlt, fehlt)
dyn = set(re.findall(r'id="(\w[\w-]*)"', script))     # vom Script erzeugt (Editor)
dyn |= {"fFrom", "fFromK"}                            # Zeitfelder: ID aus Variable
soll = set(re.findall(r"(?<![\w$])\$\('([\w-]+)'\)", script))
fehlt = sorted(soll - set(html.ids) - dyn)
check("jedes verwendete Element ist vorhanden", len(soll) > 30 and not fehlt, fehlt)

check("Klappbloecke in der vereinbarten Reihenfolge, alle zu",
      html.secs == [(s, "false") for s in ("win", "ms", "cb", "ck", "how")], html.secs)
for s, _ in html.secs:
    check("Block {}: Abschnitt und Kurzstand".format(s), "sec-" + s in html.ids and "sum-" + s in html.ids)
check("Inhalte der Bloecke sind anfangs versteckt",
      len(re.findall(r"data-body[^>]*\bhidden\b", fest)) == len(html.secs))
check("nichts wird aus dem Internet geladen", not html.raus, html.raus)

# ---- Ueberschrift in drei Sprachen (ab 8.2.0) --------------------------------
for lang, soll in (("de", "Zeit|plan"), ("en", "Sche|dule"), ("fr", "Plan|ning")):
    check(lang + ": Ueberschrift", texte[lang].get("ttl") == "'" + soll + "'", texte[lang].get("ttl"))
check("Zeitleiste steht nur bei offenem Bereich Fenster fest", "frei = openSec !== 'win' ||" in script)

sys.exit(1 if bad[0] else 0)
