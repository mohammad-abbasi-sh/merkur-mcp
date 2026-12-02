"""Live tests — hit the real merkur.de RSS feeds and article pages.
Cautious: few requests.

Run:  pytest tests/test_live.py -v
Skip: pytest -m "not live"  (or set MERKUR_SKIP_LIVE=1)
"""
import json
import os
import pathlib
import sys
import unittest

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from merkur_mcp import server as srv

pytestmark = pytest.mark.live
SKIP = os.environ.get("MERKUR_SKIP_LIVE") == "1"


@pytest.mark.skipif(SKIP, reason="MERKUR_SKIP_LIVE=1")
class TestLive(unittest.TestCase):
    def test_latest_live(self):
        out = json.loads(srv.merkur_latest(limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(i["title"] and i["link"] for i in out["items"]))
        self.assertTrue(all(
            i["link"].startswith("https://www.merkur.de/") for i in out["items"]
        ))
        # Every item carries an image; descriptions are never empty.
        self.assertTrue(all(i["image_url"] for i in out["items"]))
        self.assertTrue(all(i["description"] for i in out["items"]))
        print(f"\nLIVE latest: {out['count']} items, first: {out['items'][0]['title']}")

    def test_section_live(self):
        for section in ("politik", "lokales", "sport", "bayern"):
            out = json.loads(srv.merkur_section(section, limit=3))
            self.assertNotIn("error", out)
            self.assertGreaterEqual(out["count"], 1)
            self.assertTrue(all(
                i["section"] == section for i in out["items"]
            ))
            print(f"\nLIVE section {section}: {out['count']} items")

    def test_section_invalid_live(self):
        out = json.loads(srv.merkur_section("hamburg", limit=3))
        self.assertIn("error", out)

    def test_search_live(self):
        out = json.loads(srv.merkur_search_news("Bayern", limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        print(f"\nLIVE search 'Bayern': {out['total_results']} hits")

    def test_by_author_live(self):
        # Pick an author from the live feed, then filter by them.
        latest = json.loads(srv.merkur_latest(limit=40))
        self.assertNotIn("error", latest)
        authors = [i["author"] for i in latest["items"] if i["author"]]
        self.assertTrue(authors, "no author on any live feed item")
        out = json.loads(srv.merkur_by_author(authors[0], limit=5))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(
            authors[0].casefold() in i["author"].casefold()
            for i in out["items"]
        ))
        print(f"\nLIVE by_author '{authors[0]}': {out['count']} items")

    def test_sections_live(self):
        out = json.loads(srv.merkur_sections())
        self.assertNotIn("error", out)
        self.assertEqual(out["count"], 11)

    def test_get_article_live(self):
        latest = json.loads(srv.merkur_latest(limit=1))
        self.assertNotIn("error", latest)
        url = latest["items"][0]["link"]
        out = json.loads(srv.merkur_get_article(url))
        self.assertNotIn("error", out)
        self.assertTrue(out["title"])
        self.assertGreaterEqual(out["word_count"], 1)
        self.assertFalse(out["paywalled"])
        print(f"\nLIVE article: {out['title'][:80]} ({out['word_count']} words, kind={out['kind']})")

    def test_health_live(self):
        out = json.loads(srv.merkur_health())
        self.assertEqual(out["status"], "ok")
        print(f"\nLIVE health: {out}")
