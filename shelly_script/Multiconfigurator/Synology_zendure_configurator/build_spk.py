#!/usr/bin/env python3
# Copyright (c) 2025-2026 surfer1264, MIT License
# https://github.com/surfer1264/Zendure-Stuff
# Diesen Hinweis in Kopien erhalten / Keep this notice in copies
"""Baut das Synology-Paket (DSM 7) des Zendure Multi-Configurators (lokaler Helfer).

Aufruf (aus jedem Ordner, nur Standardbibliothek, Python 3.8+):
    python3 build_spk.py [--out <Ordner>] [--build <Nummer>]

Ergebnis: zendureconfigurator-<Version>-<Build>-noarch.spk im Ausgabeordner (Vorgabe:
dist/ neben diesem Script). Die Version kommt aus APP_VERSION in der Configurator-HTML
(gemeinsame Version von Helfer und Configurator).

Das Paket ist "noarch": reines Python, laeuft auf jeder DiskStation mit DSM 7
(ARM und Intel). Inhalt wie die exe und die Home-Assistant-App: Helfer und
Configurator-Seite.

Anders als der Dashboard-Proxy laeuft der Helfer nur bei Bedarf: Er lauscht im
Heimnetz ohne Anmeldung und kann Scripte auf jeden Shelly schreiben. Das
Start-Skript stoppt ihn daher nach 2 Stunden von selbst (siehe start-stop-status).

Aufbau einer .spk (ein tar-Archiv, nicht gepackt):
    INFO                  Beschreibung (Name, Version, DSM-Mindestversion ...)
    package.tgz           Programmdateien, landen in /var/packages/<paket>/target
    scripts/              start-stop-status und die Installations-Hooks
    conf/privilege        DSM 7: Paket laeuft als eigener Benutzer, nicht als root
    ui/config, ui/images  Eintrag im DSM-Hauptmenue und Knopf "Oeffnen" (oeffnet den Configurator)
    PACKAGE_ICON.PNG      64 x 64, PACKAGE_ICON_256.PNG 256 x 256
"""
import argparse
import hashlib
import io
import os
import re
import sys
import tarfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
CONF_ORDNER = os.path.dirname(HIER)                                   # Multiconfigurator
HTML = os.path.join(CONF_ORDNER, "zendure-multi-configurator_multilang.html")

PAKET = "zendureconfigurator"
PORT = 8787
APP_ID = "com.github.surfer1264.zendureconfigurator"   # Schluessel in ui/config
UI_ORDNER = os.path.join(HIER, "ui")

# Programmdateien: Quelle -> Ziel im Paket (wie Dockerfile der HA-App und die exe)
DATEIEN = [
    (os.path.join(CONF_ORDNER, "local_helper", "zendure_local_helper.py"), "zendure_local_helper.py"),
    (HTML, "zendure-multi-configurator_multilang.html"),
]

TEXTE = {
    "displayname": "Zendure Multi-Configurator",
    "description": ("Configurator and upload helper for the Zendure Shelly scripts (controller, "
                    "zenDash API + watchdog). Start only when needed, it stops by itself after 2 hours. "
                    "Open http://<NAS-IP>:%d/ after starting." % PORT),
    "description_ger": ("Configurator und Upload-Helfer fuer die Zendure-Shelly-Scripte (Controller, "
                        "zenDash-API + Watchdog). Nur bei Bedarf starten, stoppt nach 2 Stunden von selbst. "
                        "Nach dem Start http://<IP-des-NAS>:%d/ aufrufen." % PORT),
    "description_fre": ("Configurateur et assistant de televersement pour les scripts Shelly Zendure "
                        "(controleur, API zenDash + watchdog). A demarrer seulement si besoin, s'arrete "
                        "seul apres 2 heures. Apres le demarrage, ouvrir http://<IP-du-NAS>:%d/." % PORT),
}

# Installations-Hooks: DSM 7 erwartet sie, hier ist nichts zu tun (Daten liegen in var/)
LEER_SKRIPT = "#!/bin/sh\nexit 0\n"
HOOKS = ["preinst", "postinst", "preuninst", "postuninst", "preupgrade", "postupgrade"]

PRIVILEGE = '{\n  "defaults": {\n    "run-as": "package"\n  }\n}\n'


def app_version():
    text = open(HTML, encoding="utf-8").read()
    m = re.search(r'\bconst APP_VERSION = "(\d+\.\d+\.\d+)"', text)
    if not m:
        sys.exit("APP_VERSION in %s nicht gefunden" % os.path.basename(HTML))
    return m.group(1)


def lf(b):
    """Skripte und Texte mit Unix-Zeilenenden (ein Windows-Checkout liefert CRLF)."""
    return b.replace(b"\r\n", b"\n")


def tar_add(tar, name, daten, modus, zeit):
    info = tarfile.TarInfo(name)
    info.size = len(daten)
    info.mode = modus
    info.mtime = zeit
    info.uid = info.gid = 0
    info.uname = info.gname = "root"
    tar.addfile(info, io.BytesIO(daten))


def tar_ordner(tar, name, zeit):
    info = tarfile.TarInfo(name)
    info.type = tarfile.DIRTYPE
    info.mode = 0o755
    info.mtime = zeit
    tar.addfile(info)


def package_tgz(zeit):
    puffer = io.BytesIO()
    with tarfile.open(fileobj=puffer, mode="w:gz", format=tarfile.USTAR_FORMAT) as tar:
        # DSM-Oberflaeche: Hauptmenue-Eintrag mit Icons (INFO dsmuidir="ui")
        tar_ordner(tar, "ui", zeit)
        tar_ordner(tar, "ui/images", zeit)
        tar_add(tar, "ui/config", lf(open(os.path.join(UI_ORDNER, "config"), "rb").read()), 0o644, zeit)
        for name in sorted(os.listdir(os.path.join(UI_ORDNER, "images"))):
            tar_add(tar, "ui/images/" + name, open(os.path.join(UI_ORDNER, "images", name), "rb").read(),
                    0o644, zeit)
        for quelle, ziel in DATEIEN:
            if not os.path.isfile(quelle):
                sys.exit("Datei fehlt: " + quelle)
            daten = lf(open(quelle, "rb").read())
            tar_add(tar, ziel, daten, 0o644, zeit)
    return puffer.getvalue()


def info_text(version, tgz):
    zeilen = [
        ("package", PAKET),
        ("version", version),
        ("os_min_ver", "7.0-40000"),
        ("arch", "noarch"),
        ("maintainer", "surfer1264"),
        ("maintainer_url", "https://github.com/surfer1264/Zendure-Stuff"),
        ("support_url", "https://github.com/surfer1264/Zendure-Stuff/issues"),
        ("helpurl", "https://github.com/surfer1264/Zendure-Stuff/blob/main/shelly_script/"
                    "Multiconfigurator/Synology_zendure_configurator/INSTALLATION.md"),
        ("displayname", TEXTE["displayname"]),
        ("description", TEXTE["description"]),
        ("description_enu", TEXTE["description"]),
        ("description_ger", TEXTE["description_ger"]),
        ("description_fre", TEXTE["description_fre"]),
        ("thirdparty", "yes"),
        ("ctl_stop", "yes"),
        ("adminprotocol", "http"),
        ("adminport", str(PORT)),
        ("adminurl", "/"),
        ("dsmuidir", "ui"),
        ("dsmappname", APP_ID),
        ("checksum", hashlib.md5(tgz).hexdigest()),
    ]
    return "".join('%s="%s"\n' % (k, v.replace('"', "'")) for k, v in zeilen).encode("utf-8")


def bauen(out, build):
    version = "%s-%d" % (app_version(), build)
    zeit = int(os.environ.get("SOURCE_DATE_EPOCH") or time.time())
    tgz = package_tgz(zeit)
    os.makedirs(out, exist_ok=True)
    datei = os.path.join(out, "%s-%s-noarch.spk" % (PAKET, version))
    with tarfile.open(datei, mode="w", format=tarfile.USTAR_FORMAT) as spk:
        tar_add(spk, "INFO", info_text(version, tgz), 0o644, zeit)
        tar_add(spk, "package.tgz", tgz, 0o644, zeit)
        tar_ordner(spk, "scripts", zeit)
        start = lf(open(os.path.join(HIER, "start-stop-status"), "rb").read())
        tar_add(spk, "scripts/start-stop-status", start, 0o755, zeit)
        for h in HOOKS:
            tar_add(spk, "scripts/" + h, LEER_SKRIPT.encode(), 0o755, zeit)
        tar_ordner(spk, "conf", zeit)
        tar_add(spk, "conf/privilege", PRIVILEGE.encode(), 0o644, zeit)
        for icon in ("PACKAGE_ICON.PNG", "PACKAGE_ICON_256.PNG"):
            tar_add(spk, icon, open(os.path.join(HIER, icon), "rb").read(), 0o644, zeit)
    return datei


def main():
    ap = argparse.ArgumentParser(description="Synology-Paket (DSM 7) des Multi-Configurators bauen")
    ap.add_argument("--out", default=os.path.join(HIER, "dist"), help="Ausgabeordner")
    ap.add_argument("--build", type=int, default=1,
                    help="Build-Nummer hinter der Version (Vorgabe 1; bei gleicher Version hochzaehlen)")
    a = ap.parse_args()
    datei = bauen(a.out, a.build)
    print("Gebaut: %s (%d KB)" % (datei, (os.path.getsize(datei) + 1023) // 1024))
    return datei


if __name__ == "__main__":
    main()
