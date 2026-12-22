import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from blocks import tabs
from export import verify
from strapi import Media, build_catalog, collection, expand_categories, validate_image


def ref(key):
    return {"documentId": key}


def sub(key, children=(), **values):
    return {**ref(key), "nazwa": key, "artykuly": [], "podstrony": list(map(ref, children)), **values}


def article(key, **values):
    return {**ref(key), "nazwa": key, "tresc": [
        {"__component": "elementy.kafelek-artykulu", "tekst": "Tekst"}], **values}


def graph(sections, pages):
    tiles = [{"kategoria_glowna": ref("cat")}]
    categories = [{"slug": "historia", **ref("cat"), "podstronas": [ref("root")]}]
    return build_catalog(tiles, categories, sections, pages, [], [], Media("https://example.org"))


class ExportTests(unittest.TestCase):
    def test_graph(self):
        sections = [sub("root", ["middle"]), sub("middle", ["bottom"]),
                    sub("bottom", artykuly=[ref("article")])]
        pages = [article("article", podstrona=ref("bottom"), kategoria_glowna=ref("cat")),
                 article("intro", kategoria_glowna=ref("cat"), kolejnosc=1)]
        nodes = graph(sections, pages)["nodes"]
        self.assertEqual(nodes["cat"]["children"], ["intro", "root"])
        self.assertEqual(nodes["root"]["children"], ["middle"])
        self.assertEqual(nodes["middle"]["children"], ["bottom"])
        self.assertEqual(nodes["bottom"]["children"], ["article"])

    def test_order(self):
        nodes = graph([sub("root", ["leaf"], artykuly=[ref("a"), ref("b")]),
                       sub("leaf", kolejnosc=20)],
                      [article("b", kolejnosc=10), article("a", kolejnosc=30)])["nodes"]
        self.assertEqual(nodes["root"]["children"], ["b", "leaf", "a"])

    def test_cycle(self):
        with self.assertRaisesRegex(ValueError, "Cykl"):
            graph([sub("root", ["other"]), sub("other", ["root"])], [])

    @patch("strapi.collection")
    def test_nested_populate(self, request):
        sections = [ref("root"), ref("leaf")]
        categories = [{"podstronas": [{**ref("root"), "podstrony": [ref("leaf")]}]}]
        request.return_value = [{"podstronas": [{**ref("root"), "podstrony": [sub("leaf")]}]}]
        expand_categories("https://example.org", categories, sections)
        self.assertEqual(sections[1]["podstrony"], [])
        self.assertEqual(request.call_count, 1)

    @patch("strapi.fetch")
    def test_pagination(self, request):
        request.side_effect = [
            json.dumps({"data": [ref(str(i))], "meta": {"pagination": {
                "page": i, "pageCount": 2, "total": 2}}}) for i in (1, 2)]
        self.assertEqual(collection("https://example.org", "strony?populate=*"), [ref("1"), ref("2")])
        self.assertIn("&pagination[page]=2", request.call_args.args[0])

    def test_editor(self):
        media = Media("https://example.org")
        html = ('<p><i>A</i></p><figure><img src="/uploads/f.jpg" srcset="https://invalid/img">'
                '<figcaption>Próba<br>2</figcaption></figure><p><a href="x">B</a></p>')
        result = tabs({"typPrezentacji": "karty", "tresc": [
            {"__component": "elementy.tresc", "karta": [{"tytul": "I", "tresc": html},
                                                       {"tytul": "II", "tresc": html}]}]}, media)
        self.assertEqual(len(result), 2)
        self.assertEqual(len(media.files), 1)
        self.assertNotIn("https:", str(result))
        self.assertEqual(result[0]["blocks"][1]["caption"], "Próba\n2")
        self.assertEqual(result[1]["blocks"][2]["html"], "<p>B</p>")

    def test_mixed_components(self):
        blocks = tabs({"tresc": [
            {"__component": "elementy.kafelek-artykulu", "tekst": "**Wstęp**", "kolor": "#abcdef"},
            {"__component": "elementy.obraz", "thumbnail": {"url": "/uploads/f.jpg"}},
            {"__component": "elementy.blok-tekstu", "tresc": [
                {"type": "paragraph", "children": [{"type": "text", "bold": True, "text": "a<b"}]},
                {"type": "image", "image": {"url": "/uploads/g.jpg"}}]}]},
            Media("https://example.org"))[0]["blocks"]
        self.assertEqual([x["type"] for x in blocks], ["tile", "picture", "rich", "picture"])
        self.assertEqual(blocks[0]["html"], "<b>Wstęp</b>")
        self.assertIn("<b>a&lt;b</b>", blocks[2]["html"])

    def test_external_media(self):
        with self.assertRaises(ValueError):
            Media("https://example.org")("https://external.org/uploads/image.png")
        with self.assertRaises(ValueError):
            validate_image(".jpg", b"<html>not an image</html>")
        with self.assertRaises(ValueError):
            validate_image(".svg", b'<svg><image href="https://example.org/test"/></svg>')

    def test_snapshot(self):
        folder = ROOT / "snapshot"
        files = verify(folder)
        self.assertEqual(len(files), 22)
        self.assertEqual(len(json.loads((folder / "catalog.json").read_text(encoding="utf-8"))["home"]), 9)
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "copy"
            shutil.copytree(folder, copy)
            (copy / files[1]).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                verify(copy)


if __name__ == "__main__":
    unittest.main()
