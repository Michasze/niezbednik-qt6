"""Merge two Strapi 5 views for a private, offline review build."""
from strapi import build_catalog, warn


def _value(value):
    """Compare content, not the database IDs of publication copies."""
    if isinstance(value, list):
        return [_value(v) for v in value]
    if isinstance(value, dict):
        if "url" in value and ("mime" in value or "documentId" in value):
            return {k: value.get(k) for k in ("url", "caption", "alternativeText")}
        if "documentId" in value:
            return value["documentId"]  # unrelated changes on a populated relation
        return {k: _value(v) for k, v in value.items()
                if k not in ("id", "createdAt", "updatedAt", "publishedAt")}
    return value


def _content(row):
    # Reverse relations (e.g. a new draft article under an existing folder)
    # do not turn the folder or the author into an edited document.
    return {k: _value(v) for k, v in row.items()
            if k not in ("id", "createdAt", "updatedAt", "publishedAt",
                         "artykuly", "cytaty", "podstronas")}


def _merge(published, drafts):
    public = {row["documentId"]: row for row in published}
    working = {row["documentId"]: row for row in drafts}
    # Retain the published order and append brand-new documents exactly once.
    for key, row in (public | working).items():
        if key not in public:
            yield {**row, "_status": "draft"}
        elif key in working and _content(row) != _content(public[key]):
            yield {**row, "_status": "modified"}
        else:
            yield row


def build_preview(published, drafts, media):
    public_tiles, *published_sets = published
    draft_tiles, *draft_sets = drafts
    merged = [list(_merge(p, d)) for p, d in zip(published_sets, draft_sets, strict=True)]
    tiles = [t for t in draft_tiles if t.get("kategoria_glowna")]
    if len(tiles) != len(draft_tiles):
        warn("Pominięto nieukończony kafelek bez kategorii w szkicu strony głównej.")
    if not tiles:
        warn("Szkic strony głównej bez kafelków. Użyto opublikowanego menu.")
        tiles = public_tiles
    catalog = build_catalog(tiles, *merged, media, preview=True)
    catalog["preview"] = True
    nodes = catalog["nodes"]
    if _value(tiles) != _value(public_tiles):
        catalog["homePublication"] = "modified"

    # Keep even unlinked drafts reachable. A quote opens the author's list,
    # where each individual text has its own publication status.
    review = []
    for key, node in nodes.items():
        has_quotes = any(b.get("publication") for t in node.get("tabs", [])
                         for b in t["blocks"] if b["type"] == "quote")
        if has_quotes:
            node["hasDrafts"] = True
        if node.get("publication") or has_quotes:
            review.append(key)

    visited = set()

    def mark_path(key):
        node = nodes[key]
        if key not in visited:
            visited.add(key)
            for child in node["children"]:
                if mark_path(child):
                    node["hasDrafts"] = True
        return node.get("publication") or node.get("hasDrafts")

    for key in catalog["home"]:
        mark_path(key)
    nodes["_drafts"] = {"kind": "folder", "title": "Szkice i zmiany", "description": "",
                        "image": "", "children": review}
    print(f"CMS: podgląd redakcyjny, pozycji na liście szkiców i zmian: {len(review)}.")
    return catalog
