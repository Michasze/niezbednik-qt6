"""Convert Strapi Dynamic Zones to a small, network-free subset understood by QML."""
from html import escape
from html.parser import HTMLParser
import re


def rich(value):
    return {"type": "rich", "html": value}


def picture(src, caption="", radius=0, alt=""):
    if not src:
        raise ValueError("Blok obrazu bez pliku. Sprawdź thumbnail i populate w Strapi.")
    return {"type": "picture", "image": src, "caption": caption or "",
            "radius": max(0, radius or 0), "alt": alt or ""}


def plain(text):
    return escape(text or "", quote=False).replace("\n", "<br>")


def color(value, fallback=""):
    return value if re.fullmatch(r"#[a-fA-F0-9]{3}(?:[a-fA-F0-9]{3})?", value or "") else fallback


class Editor(HTMLParser):
    """Split CKEditor figures out of HTML. Only whitelisted tags reach QTextDocument."""
    tags = {"p", "strong", "em", "i", "b", "u", "s", "blockquote", "ul", "ol",
            "li", "pre", "code", "sup", "sub", "table", "tr", "th", "td",
            "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self, media):
        super().__init__()
        self.media = media
        self.blocks = []
        self.markup = []
        self.caption = None
        self.last_image = None

    def flush(self):
        value = "".join(self.markup).strip()
        if re.sub(r"<[^>]*>", "", value).strip():
            self.blocks.append(rich(value))
        self.markup.clear()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in {"script", "style", "iframe", "video", "audio", "embed", "object", "oembed", "svg"}:
            raise ValueError(f"Element <{tag}> wymaga osobnego renderera offline.")
        if tag == "img":
            self.flush()
            self.last_image = picture(self.media(values.get("src")), alt=values.get("alt"))
            self.blocks.append(self.last_image)
        elif tag == "figcaption" and self.last_image is not None:
            self.caption = []
        elif self.caption is not None:
            if tag == "br":
                self.caption.append("\n")
        elif tag == "br":
            self.markup.append("<br>")
        elif tag in self.tags:
            self.markup.append(f"<{tag}>")

    def handle_data(self, data):
        if self.caption is not None:
            self.caption.append(data)
        else:
            self.markup.append(plain(data))

    def handle_endtag(self, tag):
        if tag == "figcaption" and self.caption is not None:
            self.last_image["caption"] = "".join(self.caption).strip()
            self.caption = None
        elif tag == "figure":
            self.last_image = None
        elif tag in self.tags and self.caption is None:
            self.markup.append(f"</{tag}>")

    def convert(self, value):
        self.feed(value or "")
        self.close()
        self.flush()
        return self.blocks


def inline(node):
    kind = node["type"]
    if kind == "text":
        text = plain(node.get("text"))
        for flag, tag in (("bold", "b"), ("italic", "i"), ("underline", "u"),
                          ("strikethrough", "s"), ("code", "code")):
            if node.get(flag):
                text = f"<{tag}>{text}</{tag}>"
        return text
    if kind == "heading":
        tag = "h" + str(min(6, max(1, int(node.get("level", 2)))))
    elif kind == "list":
        tag = "ol" if node.get("format") == "ordered" else "ul"
    else:
        tag = {"paragraph": "p", "link": "", "list-item": "li",
               "quote": "blockquote", "code": "pre"}.get(kind)
    if tag is None:
        raise ValueError(f"Nieobsługiwany węzeł Strapi Blocks: {kind}")
    body = "".join(inline(item) for item in node.get("children", []))
    return f"<{tag}>{body}</{tag}>" if tag else body


def strapi_blocks(nodes, media):
    chunk = []
    for node in nodes or []:
        if node["type"] == "image":
            if chunk:
                yield rich("".join(chunk))
                chunk.clear()
            image = node["image"]
            yield picture(media(image), image.get("caption"), alt=image.get("alternativeText"))
        else:
            chunk.append(inline(node))
    if chunk:
        yield rich("".join(chunk))


def tile(text, background):
    # The Strapi richtext field here is Markdown. Keep labels inert, including links.
    text = text or ""
    if "![" in text or re.search(r"<\s*img\b", text, re.I):
        raise ValueError("Wstaw zdjęcie jako blok obrazu, nie w etykiecie kafelka.")
    value = plain(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text))
    for pattern, tag in [(r"\*\*(.+?)\*\*", "b"), (r"\*([^*]+)\*", "i"),
                         (r"__(.+?)__", "b"), (r"~~(.+?)~~", "s")]:
        value = re.sub(pattern, rf"<{tag}>\1</{tag}>", value)
    return {"type": "tile", "html": value, "color": color(background, "#285944")}


def components(items):
    for item in items:
        if item["__component"] == "elementy.tresc":
            if "karta" not in item:
                raise ValueError("Brak populate dla elementy.tresc.karta")
            for card in item["karta"] or []:
                yield {**card, "__component": "elementy.karta"}
        else:
            yield item


def tabs(page, media, *, preview=False):
    tabbed = page.get("typPrezentacji") == "karty"
    result = []
    for item in components(page.get("tresc") or []):
        kind = item["__component"]
        if not result or (tabbed and kind == "elementy.karta"):
            result.append({"title": item.get("tytul") or f"Karta {len(result)+1}", "blocks": []})
        blocks = result[-1]["blocks"]
        if kind == "elementy.karta":
            if not tabbed and item.get("tytul"):
                blocks.append(rich("<h3>" + plain(item["tytul"]) + "</h3>"))
            blocks.extend(Editor(media).convert(item.get("tresc")))
        elif kind == "elementy.obraz":
            file = item.get("thumbnail") or {}
            if preview and not file and page.get("_status"):
                blocks.append(rich("<i>Brak obrazu w szkicu.</i>"))
                continue
            blocks.append(picture(media(file), item.get("podpis") or file.get("caption"),
                                  item.get("zaokraglenie", 10) if item.get("zaokraglony") else 0,
                                  file.get("alternativeText")))
        elif kind == "elementy.blok-tekstu":
            blocks.extend(strapi_blocks(item.get("tresc"), media))
        elif kind == "elementy.kafelek-artykulu":
            blocks.append(tile(item.get("tekst"), item.get("kolor")))
        elif kind == "elementy.kafelek-podstrony":
            if item.get("maObrazek", True) and item.get("thumbnail"):
                blocks.append(picture(media(item["thumbnail"]), item.get("nazwa")))
            else:
                blocks.append(tile(item.get("nazwa"), None))
            if item.get("maOpis", True) and item.get("opis"):
                blocks.append(rich(plain(item["opis"])))
        elif kind == "elementy.karta-menu":
            for icon in item.get("ikona") or []:
                blocks.append(picture(media(icon)))
            blocks.append(tile(item.get("podpis"), None))
        else:
            raise ValueError(f"Nieznany komponent: {kind}")
    return result or [{"title": "", "blocks": []}]
