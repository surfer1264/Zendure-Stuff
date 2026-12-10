"""MkDocs-Hooks für shelly_script (GitHub Pages).

- kleingeschriebene readme.md wie README.md als Ordner-Startseite behandeln
- Seiten aus doku/ ohne "doku/" in der Adresse veröffentlichen (doku/szscs.md -> /szscs/),
  damit bestehende Links (Configurator, Foren) weiter gelten
- Seitentitel aus der ersten '# '-Überschrift nehmen, auch wenn davor Badges stehen
- Skripte/Konfig-Dateien (siehe extra.skip_extensions) nicht veröffentlichen
- Links auf nicht veröffentlichte Dateien/Ordner auf GitHub umbiegen
- Startseite jedes Ordners in der Navigation nach oben sortieren
- eigenes Stylesheet (.mkdocs/extra.css) einbinden, ohne es in shelly_script abzulegen
- mehrsprachige Seiten (es gibt x_EN.md / x_FR.md) in der Seitenleiste kennzeichnen
- relative <img src> in rohem HTML auf die Seitenadresse umrechnen (MkDocs passt
  nur Markdown-Bilder an; z. B. der Ko-fi-Button am Seitenanfang)
- Suche gewichten: Kernseiten nach oben, Übersetzungen und Changelogs nach unten,
  interne Dateien (CLAUDE.md) gar nicht in den Suchindex
"""
import os
import posixpath
import re
from urllib.parse import urljoin

from mkdocs.structure.files import File
from mkdocs.structure.nav import Section
from mkdocs.structure.pages import Page

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = "assets/zendure.css"
FLAT_DIR = "doku/"   # Ordner, der in der Seitenadresse entfällt

_H1 = re.compile(r"^#\s+(.+?)\s*#*\s*$", re.MULTILINE)
_LINK = re.compile(r"(\]\()([^)\s]+)(\))")
_FENCE = re.compile(r"(```.*?```)", re.DOTALL)
_NAVLINK = re.compile(r'<a href="([^"#]*)" class="md-nav__link')
_IMGSRC = re.compile(r'(<img\s[^>]*?\bsrc=")([^"]+)(")', re.I)

# Sprachfassungen neben der deutschen Seite: Suffix -> Kürzel in der Seitenleiste
LANG_SUFFIXES = (("_EN", "EN"), ("_FR", "FR"))
_multilang = {}  # URL der deutschen Seite -> "DE EN FR"

# Suche (Material: page.meta["search"]). Ein Eintrag im Front Matter einer
# Seite hat Vorrang. Werte < 1 schieben Treffer nach unten, > 1 nach oben.
SEARCH_EXCLUDE = ("CLAUDE.md",)                     # Dateiname, in jedem Ordner
SEARCH_BOOST_TOP = {                                # wichtigste Einstiegsseiten
    "readme.md": 2,
    "doku/szscs.md": 2,
    "Controller/benutzerdoku.md": 2,
    "Multiconfigurator/readme.md": 2,
    "zendash_watch_API_ZenSDK/dashboard.md": 2,
}
SEARCH_BOOST_LANG = 0.5                             # x_EN.md / x_FR.md
SEARCH_BOOST_CHANGELOG = 0.3                        # CHANGELOG*.md


def _search_meta(src_uri):
    name = posixpath.basename(src_uri)
    stem = posixpath.splitext(name)[0]
    if name in SEARCH_EXCLUDE:
        return {"exclude": True}
    if src_uri in SEARCH_BOOST_TOP:
        return {"boost": SEARCH_BOOST_TOP[src_uri]}
    if stem.upper().startswith("CHANGELOG"):
        return {"boost": SEARCH_BOOST_CHANGELOG}
    if any(stem.endswith(sfx) for sfx, _ in LANG_SUFFIXES):
        return {"boost": SEARCH_BOOST_LANG}
    return None


def on_config(config):
    config.extra_css.append(CSS)
    return config


def on_files(files, config):
    docs = os.path.abspath(config["docs_dir"])
    skip = {e.lower() for e in config.extra.get("skip_extensions", [])}

    for f in list(files):
        # nur Dateien aus shelly_script betreffen, niemals Theme-Dateien
        if not f.abs_src_path or not os.path.abspath(f.abs_src_path).startswith(docs + os.sep):
            continue
        ext = os.path.splitext(f.src_uri)[1].lower()
        if ext in skip:
            files.remove(f)
            continue
        folder, name = posixpath.split(f.src_uri)
        if name.lower() == "readme.md" and name != "README.md":
            if files.get_file_from_path(posixpath.join(folder, "index.md")):
                continue
            f.dest_uri = posixpath.join(folder, "index.html")
            f.url = (folder + "/") if folder else "./"
        elif f.src_uri.startswith(FLAT_DIR) and ext == ".md":
            f.dest_uri = f.dest_uri[len(FLAT_DIR):]  # f.url folgt daraus

    files.append(File.generated(config, CSS, abs_src_path=os.path.join(HERE, "extra.css")))
    return files


def _is_index(item):
    if not isinstance(item, Page):
        return False
    name = posixpath.basename(item.file.src_uri).lower()
    return name in ("readme.md", "index.md")


def _sort(items):
    items.sort(key=lambda i: 0 if _is_index(i) else 1)
    for i in items:
        if isinstance(i, Section):
            _sort(i.children)


def on_nav(nav, config, files):
    _sort(nav.items)
    _multilang.clear()
    for page in nav.pages:
        stem, ext = posixpath.splitext(page.file.src_uri)
        langs = [code for suf, code in LANG_SUFFIXES
                 if files.get_file_from_path(stem + suf + ext)]
        if langs:
            _multilang[urljoin("/", page.file.url)] = " ".join(["DE"] + langs)
    return nav


def on_post_page(output, page, config):
    # Links der Seitenleiste auf mehrsprachige Seiten markieren (Anzeige per CSS)
    base = urljoin("/", page.file.url)

    def mark(m):
        langs = _multilang.get(urljoin(base, m.group(1) or "./"))
        return m.group(0) if not langs else m.group(0).replace(
            "<a ", f'<a data-langs="{langs}" ', 1)

    return _NAVLINK.sub(mark, output)


def _rewrite_links(markdown, page, config, files):
    repo = (config.get("repo_url") or "").rstrip("/")
    if not repo:
        return markdown
    root = os.path.dirname(config["config_file_path"])
    docs_rel = os.path.relpath(config["docs_dir"], root).replace(os.sep, "/")
    page_dir = posixpath.dirname(page.file.src_uri)

    def fix(m):
        target = m.group(2)
        if re.match(r"^([a-z]+:|#|/)", target, re.I):
            return m.group(0)
        path, _, anchor = target.partition("#")
        rel = posixpath.normpath(posixpath.join(page_dir, path)).lstrip("./") if path else ""
        if not rel or rel.startswith(".."):
            return m.group(0)
        f = files.get_file_from_path(rel)
        if f is not None and f.inclusion.is_included():
            return m.group(0)  # wird veröffentlicht -> Link bleibt
        local = os.path.join(config["docs_dir"], rel)
        if os.path.isdir(local):
            kind = "tree"
        elif os.path.isfile(local):
            kind = "blob"
        else:
            return m.group(0)  # existiert nicht -> MkDocs warnt
        url = f"{repo}/{kind}/main/{docs_rel}/{rel}" + (f"#{anchor}" if anchor else "")
        return m.group(1) + url + m.group(3)

    parts = _FENCE.split(markdown)
    for i in range(0, len(parts), 2):  # nur außerhalb von Code-Blöcken
        parts[i] = _LINK.sub(fix, parts[i])
    return "".join(parts)


def on_page_markdown(markdown, page, config, files):
    if "title" not in page.meta:
        m = _H1.search(_FENCE.sub("", markdown))
        if m:
            page.meta["title"] = m.group(1).strip()
    if "search" not in page.meta:
        meta = _search_meta(page.file.src_uri)
        if meta:
            page.meta["search"] = meta
    return _fix_img_src(_rewrite_links(markdown, page, config, files), page)


def _fix_img_src(markdown, page):
    """Relativen Bildpfad (bezogen auf die .md-Datei) auf die Seiten-URL umrechnen.
    Mit Verzeichnis-URLs liegt Controller/benutzerdoku.md unter Controller/benutzerdoku/,
    ../img/x.png muss dort ../../img/x.png heissen."""
    src_dir = posixpath.dirname(page.file.src_uri)
    url_dir = page.file.url.rstrip("/") if page.file.url.endswith("/") else posixpath.dirname(page.file.url)

    def fix(m):
        target = m.group(2)
        if re.match(r"^([a-z]+:|#|/)", target, re.I):
            return m.group(0)
        rel = posixpath.normpath(posixpath.join(src_dir, target))
        if rel.startswith(".."):
            return m.group(0)
        return m.group(1) + posixpath.relpath(rel, url_dir or ".") + m.group(3)

    parts = _FENCE.split(markdown)
    for i in range(0, len(parts), 2):  # nur ausserhalb von Code-Bloecken
        parts[i] = _IMGSRC.sub(fix, parts[i])
    return "".join(parts)
