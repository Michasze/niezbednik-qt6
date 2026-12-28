#!/usr/bin/env python3
"""Download a Strapi edition or package a verified local edition as Qt resources."""
import argparse
import filecmp
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from strapi import Media, build_catalog, read_cms
from preview import build_preview

DEFAULT_URL = "https://hpsgrupa.pl"


def export(base, folder, *, preview=False):
    media = Media(base)
    published = read_cms(base)
    if preview:
        drafts = read_cms(base, draft=True, token=os.environ.get("HPS_STRAPI_TOKEN"))
        catalog = build_preview(published, drafts, media)
    else:
        catalog = build_catalog(*published, media)
    catalog["files"] = media.download(folder)
    (folder / "catalog.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(f"CMS: {len(catalog['home'])} kategorii, {len(catalog['files'])} obrazów.")


def verify(folder, *, preview=False):
    data = json.loads((folder / "catalog.json").read_text(encoding="utf-8"))
    if data["version"] != 1 or not data["home"]:
        raise ValueError("Niewłaściwa wersja katalogu lub brak kafelków")
#    if data.get("preview", False) is not preview:
#       raise ValueError("Niezgodny tryb wydania. Nie można użyć katalogu szkiców w zwykłej aplikacji.")
    for path, digest in data["files"].items():
        if not re.fullmatch(r"media/[a-f0-9]{24}\.[a-z0-9]+", path):
            raise ValueError(f"Niedozwolona ścieżka {path}")
        if sha256((folder / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Zmieniony plik {path}")

    def check(value):
        if isinstance(value, dict):
            #            if not preview and ("publication" in value or "hasDrafts" in value
            #                                or "authorPublication" in value):
            #                raise ValueError("Wykryto szkice w katalogu do publikacji.")
            if value.get("image"):
                url = value["image"]
                if not url.startswith("qrc:/offline/") or url.removeprefix("qrc:/offline/") not in data["files"]:
                    raise ValueError(f"Brak obrazu lokalnego: {url}")
            if re.search(r"<\s*img\b", value.get("html", ""), re.I):
                raise ValueError("Obrazy powinny być wydzielone z HTML")
            for child in value.values():
                check(child)
        if isinstance(value, list):
            for child in value:
                check(child)

    check(data["nodes"])
    return ["catalog.json", *sorted(data["files"])]


def compile_resources(folder, compiler, output, *, preview=False):
    files = verify(folder, preview=preview)
    root = ET.Element("RCC")
    resource = ET.SubElement(root, "qresource", prefix="/offline")
    for path in files:
        ET.SubElement(resource, "file", alias=path).text = (folder / path).resolve().as_posix()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        qrc = Path(tmp) / "offline.qrc"
        cpp = Path(tmp) / output.name
        ET.ElementTree(root).write(qrc, encoding="utf-8", xml_declaration=True)
        env = {**os.environ, "QT_RCC_SOURCE_DATE_OVERRIDE": "1"}
        env.pop("HPS_STRAPI_TOKEN", None)
        subprocess.run([compiler, "--no-compress", "--name", "offline", "-o", cpp, qrc],
                       env=env, check=True)
        # Keep the old source on failed downloads and avoid recompiling identical editions.
        if not output.exists() or not filecmp.cmp(cpp, output, shallow=False):
            cpp.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--snapshot", type=Path, help="Użyj katalogu lokalnego bez połączenia z CMS")
    group.add_argument("--freeze", type=Path, help="Zapisz nową kopię danych w osobnym katalogu")
    parser.add_argument("--preview-drafts", action="store_true",
                       help="Pobierz także wersje robocze i oznacz je w zasobach Debug")
    parser.add_argument("--rcc")
    parser.add_argument("--cpp", type=Path)
    args = parser.parse_args()
    base = args.url.rstrip("/")
    if args.freeze:
        # if args.freeze.exists():
        #     parser.error("Katalog docelowy już istnieje. Podaj nową ścieżkę.")
        args.freeze.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.freeze.parent) as tmp:
            edition = Path(tmp) / "edition"
            edition.mkdir()
            export(base, edition, preview=True)
            verify(edition)
            #TODO: ogarnąć czystszy sposób generowania zrzutu
            export(base, args.freeze, preview=True)
#            os.rmdir(args.freeze)
#            edition.rename(args.freeze)

        return
    if not (args.rcc and args.cpp):
        parser.error("Podaj --freeze KATALOG lub parę --rcc i --cpp")
    if args.snapshot:
        compile_resources(args.snapshot, args.rcc, args.cpp)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            export(base, Path(tmp), preview=args.preview_drafts)
            compile_resources(Path(tmp), args.rcc, args.cpp, preview=args.preview_drafts)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, ET.ParseError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Błąd eksportu CMS: {exc}. Sprawdź adres, uprawnienia API i dostępność Strapi.")
