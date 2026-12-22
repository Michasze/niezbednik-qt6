import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import export
from preview import build_preview
from strapi import Media, collection, expand_categories, fetch, read_cms


BASE = "https://hpsgrupa.pl"


def article(key, text="Treść"):
    return {"documentId": key, "nazwa": key, "podstrona": {"documentId": "folder"},
            "tresc": [{"id": 13, "__component": "elementy.karta", "tresc": text}]}


def fixture():
    return (
        [{"id": 1, "tytul": "Historia", "kategoria_glowna": {"documentId": "cat"}}],
        [{"documentId": "cat", "slug": "historia", "podstronas": [{"documentId": "folder"}]}],
        [{"documentId": "folder", "nazwa": "Postacie", "artykuly": [{"documentId": "a"}]}],
        [article("a")], [], [])


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.published = fixture()
        self.drafts = copy.deepcopy(self.published)

    def preview(self):
        return build_preview(self.published, self.drafts, Media(BASE))

    def test_strapi_returns_drafts_of_published_documents_too(self):
        a = self.drafts[3][0]
        a.update(id=987, publishedAt=None, updatedAt="2026-01-01")
        a["podstrona"].update(id=9, nazwa="Inna nazwa")
        a["tresc"][0]["id"] = 33
        self.drafts[0][0]["id"] = 44
        result = self.preview()
        self.assertTrue(result["preview"])
        self.assertNotIn("homePublication", result)
        self.assertNotIn("publication", result["nodes"]["a"])
        self.assertEqual(result["nodes"]["_drafts"]["children"], [])

    def test_only_new_and_edited_documents_appear_once(self):
        self.drafts[3][0] = article("a", "Poprawiony tekst")
        self.drafts[3].extend([article("nowy"), {**article("osobny"), "podstrona": None}])
        self.drafts[2][0]["artykuly"].append({"documentId": "nowy"})
        nodes = self.preview()["nodes"]
        self.assertEqual(nodes["a"]["publication"], "modified")
        self.assertIn("Poprawiony tekst", nodes["a"]["tabs"][0]["blocks"][0]["html"])
        self.assertEqual(nodes["nowy"]["publication"], "draft")
        self.assertEqual(nodes["folder"]["children"], ["a", "nowy"])
        self.assertNotIn("publication", nodes["folder"])
        self.assertTrue(nodes["cat"]["hasDrafts"])
        self.assertTrue(nodes["folder"]["hasDrafts"])
        self.assertEqual(nodes["_drafts"]["children"], ["a", "nowy", "osobny"])

    def test_missing_draft_does_not_remove_published_page(self):
        self.drafts[3].clear()
        self.assertNotIn("publication", self.preview()["nodes"]["a"])

    def test_home_and_new_category(self):
        self.drafts[1].append({"documentId": "new", "slug": "new", "podstronas": []})
        self.drafts[0].append({"tytul": "Nowa", "kategoria_glowna": {"documentId": "new"}})
        result = self.preview()
        self.assertEqual(result["homePublication"], "modified")
        self.assertEqual(result["home"], ["cat", "new"])
        self.assertEqual(result["nodes"]["new"]["publication"], "draft")

    def test_unfinished_image_in_draft(self):
        self.drafts[3].append({**article("test"), "tresc": [{"__component": "elementy.obraz"}]})
        node = self.preview()["nodes"]["test"]
        self.assertIn("Brak obrazu", node["tabs"][0]["blocks"][0]["html"])

    def test_quote_has_own_status_in_both_views(self):
        for data in (self.published, self.drafts):
            data[1][0]["slug"] = "cytaty"
            data[5].append({"documentId": "p", "imie": "Jan"})
            data[4].append({"documentId": "q", "autor": {"documentId": "p"}, "tresc": "Cytat"})
        self.drafts[4].append({"documentId": "q2", "autor": {"documentId": "p"}, "tresc": "Drugi"})
        nodes = self.preview()["nodes"]
        for quotes in (nodes["author-p"]["tabs"][0]["blocks"], nodes["cat"]["quotes"]):
            self.assertNotIn("publication", quotes[0])
            self.assertEqual(quotes[1]["publication"], "draft")
        self.assertEqual(nodes["_drafts"]["children"], ["author-p"])

    @patch("strapi.fetch")
    def test_preview_parameters_on_every_endpoint(self, request):
        def fake(url, **kwargs):
            if urlsplit(url).path == "/api/strona-glowna":
                return json.dumps({"data": {"tresc": self.published[0]}})
            return json.dumps({"data": [], "meta": {"pagination": {"page": 1, "pageCount": 0, "total": 0}}})

        request.side_effect = fake
        read_cms(BASE, draft=True, token="test-token")
        self.assertEqual(request.call_count, 6)
        for call in request.call_args_list:
            self.assertEqual(parse_qs(urlsplit(call.args[0]).query)["status"], ["draft"])
            self.assertEqual(call.kwargs["token"], "test-token")
        request.reset_mock()
        read_cms(BASE)
        self.assertEqual(request.call_count, 6)
        for call in request.call_args_list:
            self.assertNotIn("status=draft", call.args[0])
            self.assertNotIn("token", call.kwargs)

    @patch("strapi.fetch")
    def test_pagination_and_deep_categories(self, request):
        def response(rows, page=1, count=1):
            return json.dumps({"data": rows, "meta": {"pagination": {
                "page": page, "pageCount": count, "total": count}}})
        section = {"documentId": "sub"}
        request.side_effect = [response([article("a")], 1, 2), response([article("b")], 2, 2),
                               response([{"documentId": "cat", "podstronas": [
                                   {**section, "podstrony": []}]}])]
        self.assertEqual(len(collection(BASE, "strony?populate=*", draft=True)), 2)
        expand_categories(BASE, [{"podstronas": [section.copy()]}], [section], draft=True)
        self.assertIn("pagination[page]=2", request.call_args_list[1].args[0])
        for call in request.call_args_list:
            self.assertEqual(call.args[0].count("status=draft"), 1)

    def test_token_not_sent_to_another_origin_or_to_media(self):
        for url in ("http://hpsgrupa.pl/api/strony", "https://example.org/api/strony",
                    BASE + "/uploads/test.png", BASE + ".example.org/api/strony"):
            with self.assertRaises(ValueError):
                fetch(url, token="test-token")

    @patch("export.read_cms")
    def test_normal_export_never_requests_drafts_even_with_token(self, read):
        read.return_value = self.published
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HPS_STRAPI_TOKEN="secret"):
            folder = Path(tmp)
            export.export(BASE, folder)
            read.assert_called_once_with(BASE)
            self.assertEqual(export.verify(folder), ["catalog.json"])
            data = (folder / "catalog.json").read_text(encoding="utf-8")
            for key in ("secret", "preview", "publication", "_drafts"):
                self.assertNotIn(key, data)

    @patch("export.read_cms")
    def test_preview_cannot_be_reused_as_release_snapshot(self, read):
        self.drafts[3].append(article("ukryty"))
        read.side_effect = [self.published, self.drafts]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HPS_STRAPI_TOKEN="secret"):
            folder = Path(tmp)
            export.export(BASE, folder, preview=True)
            read.assert_called_with(BASE, draft=True, token="secret")
            self.assertEqual(export.verify(folder, preview=True), ["catalog.json"])
            self.assertNotIn("secret", (folder / "catalog.json").read_text(encoding="utf-8"))
            with self.assertRaisesRegex(ValueError, "tryb wydania"):
                export.verify(folder)

    @patch("export.read_cms")
    def test_draft_access_failure_stops_the_build(self, read):
        read.side_effect = [self.published, ValueError("403")]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "403"):
                export.export(BASE, Path(tmp), preview=True)
            self.assertFalse((Path(tmp) / "catalog.json").exists())
