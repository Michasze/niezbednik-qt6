"""Read the public Strapi 5 API on the build host. No Qt or pip required."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import xml.etree.ElementTree as ET

from blocks import tabs


def warn(message):
    print("CMS:", message, file=sys.stderr)


class SameOrigin(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl)[:2] != urlsplit(req.full_url)[:2]:
            raise ValueError(f"Przekierowanie poza host CMS: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, *, token=None):
    request = Request(url, headers={"User-Agent": "Niezbednik/1.0"})
    if token:
        if not url.startswith("https://hpsgrupa.pl/api/"):
            raise ValueError("Token podglądu może być użyty tylko w API https://hpsgrupa.pl.")
        request.add_unredirected_header("Authorization", "Bearer " + token)
    for attempt in range(3):
        try:
            with build_opener(SameOrigin).open(request, timeout=35) as response:
                return response.read()
        except (URLError, TimeoutError, ConnectionError) as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429):
                raise ValueError(f"{url} — {exc}") from exc
            time.sleep(2**attempt)


def api(base, path, *, draft=False, token=None):
    if draft:
        path += ("&" if "?" in path else "?") + "status=draft"
    url = f"{base}/api/{path}"
    return json.loads(fetch(url, token=token) if token else fetch(url))


def collection(base, path, **options):
    result = []
    page = 1
    while True:
        suffix = ("&" if "?" in path else "?") + f"pagination[page]={page}"
        data = api(base, path + (suffix if page > 1 else ""), **options)
        rows = data["data"]
        if not isinstance(rows, list):
            raise ValueError(f"{path}: oczekiwano listy")
        result.extend(rows)
        meta = data["meta"]["pagination"]
        if meta["page"] != page:
            raise ValueError(f"{path}: niepoprawna paginacja")
        if page >= meta["pageCount"]:
            if len(result) != meta["total"] or len(set(ids(result))) != len(result):
                raise ValueError(f"{path}: dane zmieniły się podczas pobierania. Powtórz eksport.")
            return result
        page += 1


def ids(rows):
    return [row["documentId"] for row in rows]


def expand_categories(base, categories, sections, **options):
    # The current /podstrony middleware overrides populate. Get one further
    # relation via the category endpoint only if the previous level has children.
    index = {x["documentId"]: x for x in sections}

    def merge(rows, seen):
        for row in rows:
            key = row["documentId"]
            if key in seen:
                raise ValueError(f"Cykl w podstronach: {key}")
            section = index[key]
            if "podstrony" in row:
                section["podstrony"] = row["podstrony"]
            if "podstrony" not in section:
                missing.add(key)
            else:
                merge(section["podstrony"], seen | {key})

    previous = None
    depth = 1
    while True:
        missing = set()
        for category in categories:
            merge(category["podstronas"], set())
        if not missing:
            return
        if previous == missing:
            raise ValueError("Brak głębszych relacji. Dodaj podstrony w podstrony-populate.ts.")
        previous = missing
        path = "kategorie-glowne?populate[podstronas]" + "[populate][podstrony]" * depth
        categories = collection(base, path + "[populate][0]=podstrony", **options)
        depth += 1


def read_cms(base, *, draft=False, token=None):
    options = dict(draft=draft, token=token)
    paths = ["kategorie-glowne?populate[podstronas][populate][0]=podstrony",
             "podstrony", "strony", "cytaty", "postacie"]
    with ThreadPoolExecutor(4) as pool:
        home = pool.submit(api, base, "strona-glowna", **options)
        categories, sections, pages, quotes, people = pool.map(
            lambda p: collection(base, p, **options), paths)
        tiles = (home.result()["data"] or {}).get("tresc") or []
    if not tiles and not draft:
        raise ValueError("Pusta strona główna")
    expand_categories(base, categories, sections, **options)
    return tiles, categories, sections, pages, quotes, people


def validate_image(ext, data):
    if ext == ".svg":
        root = ET.fromstring(data)
        if root.tag.split("}")[-1] != "svg":
            raise ValueError("Niepoprawny SVG")
        for el in root.iter():
            if el.tag.split("}")[-1] in {"script", "foreignObject"}:
                raise ValueError("Aktywna treść SVG")
            for key, value in el.attrib.items():
                if key.split("}")[-1] == "href" and not value.startswith(("#", "data:image/")):
                    raise ValueError("Zewnętrzna zależność w SVG")
        return
    magic = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8", ".jpeg": b"\xff\xd8",
             ".webp": b"RIFF", ".gif": b"GIF", ".bmp": b"BM"}
    if ext not in magic or not data.startswith(magic[ext]) or (ext == ".webp" and data[8:12] != b"WEBP"):
        raise ValueError(f"Nieobsługiwany lub uszkodzony obraz {ext}")


class Media:
    def __init__(self, base):
        self.base = base
        self.files = {}

    def __call__(self, source):
        if not source:
            return ""
        src = source["url"] if isinstance(source, dict) else source
        url = urljoin(self.base + "/", src)
        parts = urlsplit(url)
        if parts[:2] != urlsplit(self.base)[:2] or not parts.path.startswith("/uploads/"):
            raise ValueError(f"Obraz spoza biblioteki CMS: {url}. Wgraj go do Strapi.")
        name = sha256(url.encode()).hexdigest()[:24] + PurePosixPath(parts.path).suffix.lower()
        self.files[url] = "media/" + name
        return "qrc:/offline/" + self.files[url]

    def download(self, out):
        (out / "media").mkdir(exist_ok=True)

        def copy(item):
            url, path = item
            data = fetch(url)
            try:
                validate_image(PurePosixPath(path).suffix, data)
            except (ValueError, ET.ParseError) as exc:
                raise ValueError(f"{url}: {exc}") from exc
            (out / path).write_bytes(data)
            return path, sha256(data).hexdigest()

        with ThreadPoolExecutor(5) as pool:
            return dict(pool.map(copy, self.files.items()))


def build_catalog(tiles, categories, sections, pages, quotes, people, media, *, preview=False):
    nodes, order, home = {}, {}, []
    categories_by_id = {c["documentId"]: c for c in categories}
    for item in categories + sections + pages:
        key = item["documentId"]
        if key in nodes:
            raise ValueError(f"Powtórzony documentId {key}")
        order[key] = item.get("kolejnosc")
        nodes[key] = {"title": item.get("nazwa") or "Bez tytułu", "description": item.get("opis") or "",
                      "image": media(item.get("thumbnail")), "kind": "folder", "children": []}
        if preview and item.get("_status"):
            nodes[key]["publication"] = item["_status"]

    for tile in tiles:
        if not tile.get("kategoria_glowna"):
            raise ValueError(f"Kafelek bez kategorii: {tile.get('tytul')}")
        key = tile["kategoria_glowna"]["documentId"]
        node = nodes[key]
        node["image"] = media(tile.get("thumbnail"))
        node["title"] = tile.get("tytul") or node["title"]
        home.append(key)

    for category in categories:
        key = category["documentId"]
        nodes[key]["children"] = ids(category["podstronas"])
    for section in sections:
        key = section["documentId"]
        nodes[key]["children"] = ids(section.get("podstrony", [])) + ids(section["artykuly"])
    for page in pages:
        key = page["documentId"]
        node = nodes[key]
        if "tresc" not in page:
            raise ValueError(f"{node['title']}: brak populate dla tresc")
        try:
            node.update(kind="article", tabs=tabs(page, media, preview=preview))
        except ValueError as exc:
            raise ValueError(f"{node['title']}: {exc}") from exc
        parent = page.get("podstrona") or page.get("kategoria_glowna")
        if parent:
            children = nodes[parent["documentId"]]["children"]
            if key not in children:
                children.append(key)
        if not any(t["blocks"] for t in node["tabs"]):
            warn(f"Brak bloków: {node['title']}")

    # Preserve the order of each relation. With kolejnosc, both types can interleave.
    for node in nodes.values():
        node["children"].sort(key=lambda k: (order[k] is None, order[k] or 0))

    quotes_node = next((nodes[k] for k, c in categories_by_id.items() if c["slug"] == "cytaty"), None)
    if quotes_node is not None:
        quotes_node.update(kind="quotes", quotes=[])
        authors = {p["documentId"]: p for p in people}
        grouped = {}
        for q in sorted(quotes, key=lambda x: x["indeks"] if x.get("indeks") is not None else 100):
            if (q.get("tresc") or "").strip():
                block = {"text": q["tresc"].strip()}
                if preview and q.get("_status"):
                    block["publication"] = q["_status"]
                grouped.setdefault((q.get("autor") or {}).get("documentId"), []).append(block)
        for author in sorted(grouped, key=lambda k: (authors.get(k, {}).get("order") is None,
                                                     authors.get(k, {}).get("order") or 0)):
            who = authors.get(author, {})
            title = who.get("imie") or "Autor nieznany"
            key = "author-" + (author or "unknown")
            texts = grouped[author]
            nodes[key] = {"kind": "article", "title": title, "description": f"Cytaty · {len(texts)}",
                          "image": media(who.get("thumbnail")), "children": [],
                          "tabs": [{"title": "", "blocks": [{"type": "quote", **t} for t in texts]}]}
            if preview and who.get("_status"):
                nodes[key]["publication"] = who["_status"]
            quotes_node["children"].append(key)
            for block in texts:
                quote = {**block, "author": title}
                if preview and who.get("_status"):
                    quote["authorPublication"] = who["_status"]
                quotes_node["quotes"].append(quote)
    elif quotes:
        raise ValueError("Znaleziono cytaty, ale nie ma kategorii o slugu cytaty.")

    seen = set()

    def visit(key, path):
        if key in path:
            raise ValueError(f"Cykl w nawigacji: {key}")
        if key not in seen:
            seen.add(key)
            for child in nodes[key]["children"]:
                visit(child, path | {key})

    for key in home:
        visit(key, set())
    for key in nodes.keys() - seen:
        if not preview or not nodes[key].get("publication"):
            warn(f"Poza nawigacją: {nodes[key]['title']} ({key})")
    return {"version": 1, "home": home, "nodes": nodes}
