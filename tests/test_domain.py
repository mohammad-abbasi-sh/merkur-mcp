"""Offline tests — parse the recorded merkur.de fixtures only,
no network.

Run:  pytest tests/test_domain.py -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from merkur_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestParseRss(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_rss(_read("feed.xml"))
        self.items = self.feed["items"]

    def test_feed_shape(self):
        # 40 items in the XML; the channel <link> is not an item.
        self.assertEqual(self.feed["count"], 40)
        self.assertEqual(len(self.items), 40)
        self.assertEqual(self.feed["feed_title"], "Merkur.de - Startseite")

    def test_first_item_fields(self):
        first = self.items[0]
        self.assertEqual(
            first["title"],
            "Erdbeben am Vesuv und in den Phlegräischen Feldern: "
            "Mehrere Erdstöße erschüttern Region um Neapel",
        )
        self.assertEqual(
            first["link"],
            "https://www.merkur.de/welt/erdbeben-serie-in-italien-"
            "vesuv-und-phlegraeische-felder-zittern-zr-94618570.html",
        )
        self.assertEqual(
            first["description"],
            "Innerhalb weniger Stunden bebt die Erde am Vesuv und in "
            "den Phlegräischen Feldern. Fachleute erklären, was hinter "
            "dem zeitlichen Zusammentreffen steckt.",
        )
        self.assertEqual(first["published"], "2026-12-02T10:18:58+00:00")
        self.assertEqual(first["section"], "welt")
        # Agency pieces carry no dc:creator.
        self.assertEqual(first["author"], "")
        self.assertEqual(
            first["image_url"],
            "https://www.merkur.de/assets/images/45/93/"
            "45093273-ausblick-auf-neapel-und-den-vesuv-ref.jpg",
        )

    def test_authors_and_images(self):
        # 20 of 40 items carry a dc:creator; all 40 carry a
        # media:thumbnail image.
        self.assertEqual(
            sum(1 for i in self.items if i["author"]), 20
        )
        self.assertEqual(
            sum(1 for i in self.items if i["image_url"]), 40
        )

    def test_descriptions_never_empty(self):
        self.assertTrue(all(i["description"] for i in self.items))

    def test_section_from_link_path(self):
        counts = {}
        for i in self.items:
            counts[i["section"]] = counts.get(i["section"], 0) + 1
        self.assertEqual(counts.get("boulevard"), 9)
        self.assertEqual(counts.get("lokales"), 8)
        self.assertEqual(counts.get("politik"), 5)
        self.assertEqual(counts.get("verbraucher"), 4)
        self.assertEqual(counts.get("deutschland"), 3)
        self.assertEqual(counts.get("sport"), 3)
        self.assertEqual(counts.get("leben"), 3)
        self.assertEqual(counts.get("wirtschaft"), 2)
        self.assertEqual(counts.get("welt"), 1)
        self.assertEqual(counts.get("wissen"), 1)
        self.assertEqual(counts.get("bayern"), 1)

    def test_no_offsite_links(self):
        self.assertTrue(all(
            i["link"].startswith("https://www.merkur.de/")
            for i in self.items
        ))

    def test_no_query_params_in_links(self):
        self.assertTrue(all("?" not in i["link"] for i in self.items))

    def test_dedupe_sort_newest_first(self):
        merged = dom.dedupe_sort(self.items * 2)
        self.assertEqual(len(merged), 40)
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_invalid_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_rss("<not xml")


class TestSectionFeeds(unittest.TestCase):
    def test_politik_feed(self):
        feed = dom.parse_rss(_read("feed-politik.xml"))
        self.assertEqual(feed["count"], 40)
        self.assertEqual(feed["feed_title"], "Merkur.de - Politik")
        self.assertTrue(all(i["section"] == "politik" for i in feed["items"]))


class TestValidation(unittest.TestCase):
    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(10), 10)
        self.assertEqual(dom.validate_limit(40), 40)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(41)

    def test_validate_section(self):
        self.assertEqual(dom.validate_section("Politik"), "politik")
        self.assertEqual(dom.validate_section("LOKALES"), "lokales")
        self.assertEqual(dom.validate_section("boulevard"), "boulevard")
        with self.assertRaises(ValueError):
            dom.validate_section("hamburg")


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_search_title(self):
        found = dom.search_items(self.items, "Spritpreis")
        self.assertEqual(len(found), 3)
        self.assertTrue(all(
            "spritpreis" in (i["title"] + i["description"]).casefold()
            for i in found
        ))

    def test_search_section(self):
        found = dom.search_items(self.items, "boulevard")
        self.assertEqual(len(found), 9)

    def test_search_author(self):
        found = dom.search_items(self.items, "Schwarz")
        self.assertEqual(len(found), 2)

    def test_search_empty_query(self):
        with self.assertRaises(ValueError):
            dom.search_items(self.items, "  ")


class TestFilterByAuthor(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_by_author(self):
        found = dom.filter_by_author(self.items, "Schwarz")
        self.assertEqual(len(found), 2)
        self.assertTrue(all(
            "schwarz" in i["author"].casefold() for i in found
        ))

    def test_by_author_case_insensitive(self):
        found = dom.filter_by_author(self.items, "sven trautwein")
        self.assertEqual(len(found), 2)

    def test_by_author_no_match(self):
        self.assertEqual(dom.filter_by_author(self.items, "Niemand"), [])

    def test_by_author_empty(self):
        with self.assertRaises(ValueError):
            dom.filter_by_author(self.items, "  ")


class TestSectionsDirectory(unittest.TestCase):
    def test_directory(self):
        entries = dom.sections_directory()
        self.assertEqual(len(entries), 11)
        slugs = [e["slug"] for e in entries]
        self.assertEqual(
            slugs,
            ["politik", "lokales", "sport", "bayern", "deutschland",
             "welt", "wirtschaft", "boulevard", "verbraucher",
             "leben", "wissen"],
        )
        self.assertTrue(all(
            e["feed"].startswith("https://www.merkur.de/")
            and e["feed"].endswith("/rssfeed.rdf")
            for e in entries
        ))


class TestParseArticle(unittest.TestCase):
    def test_welt_agency_piece(self):
        # No "Von:" byline on agency pieces — author is "".
        # The JS blob and the Stand date line are filtered out;
        # the cooperation credit is kept as real text.
        art = dom.parse_article(
            _read("article-welt.html"),
            "https://www.merkur.de/welt/erdbeben-serie-in-italien-"
            "vesuv-und-phlegraeische-felder-zittern-zr-94618570.html",
        )
        self.assertEqual(
            art["title"],
            "Erdbeben am Vesuv und in den Phlegräischen Feldern: "
            "Mehrere Erdstöße erschüttern Region um Neapel",
        )
        self.assertEqual(art["word_count"], 255)
        self.assertEqual(art["body"].count("\n\n") + 1, 6)
        self.assertTrue(art["body"].startswith(
            "Innerhalb weniger Stunden bebt die Erde am Vesuv und in "
            "den Phlegräischen Feldern."
        ))
        self.assertNotIn("KommentareDruckenTeilen", art["body"])
        self.assertNotIn("function(a,b)", art["body"])
        self.assertNotIn("Stand:", art["body"])
        self.assertIn("Kooperation mit Corriere della Sera", art["body"])
        self.assertEqual(art["author"], "")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-02T10:18:00+00:00")
        self.assertEqual(art["section"], "welt")

    def test_politik_with_byline(self):
        art = dom.parse_article(
            _read("article-politik.html"),
            "https://www.merkur.de/politik/spritpreisdeckel-im-"
            "kabinett-kritik-an-der-neuen-formel-zr-94618568.html",
        )
        self.assertEqual(
            art["title"],
            "Spritpreisdeckel kommt mit neuer Formel – beruhigt "
            "das die Kritiker?",
        )
        self.assertEqual(art["word_count"], 720)
        self.assertEqual(art["body"].count("\n\n") + 1, 14)
        self.assertTrue(art["body"].startswith(
            "Während der Tankrabatt zum Jahresende ausläuft, soll "
            "ab Januar ein Deckel greifen"
        ))
        self.assertNotIn("KommentareDruckenTeilen", art["body"])
        self.assertEqual(art["author"], "Franziska Schwarz")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-02T10:18:00+00:00")
        self.assertEqual(art["section"], "politik")

    def test_lokales_with_byline(self):
        art = dom.parse_article(
            _read("article-lokales.html"),
            "https://www.merkur.de/lokales/muenchen/hoffnung-bei-"
            "alzheimer-tum-testet-neues-medikament-zr-94618262.html",
        )
        self.assertEqual(art["word_count"], 716)
        self.assertEqual(art["body"].count("\n\n") + 1, 10)
        self.assertEqual(art["author"], "Martina Williams")
        self.assertEqual(art["published"], "2026-12-02T10:00:00+00:00")
        self.assertEqual(art["section"], "lokales")

    def test_boulevard_with_byline(self):
        art = dom.parse_article(
            _read("article-boulevard.html"),
            "https://www.merkur.de/boulevard/the-voice-of-germany-"
            "isaac-roosevelt-65-ist-tot-zr-94618569.html",
        )
        self.assertEqual(
            art["title"],
            "„The Voice of Germany“-Isaac Roosevelt (†65) ist tot",
        )
        self.assertEqual(art["word_count"], 382)
        self.assertEqual(art["body"].count("\n\n") + 1, 7)
        self.assertEqual(art["author"], "Kathy Yaruchyk")
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["section"], "boulevard")

    def test_paywalled_synthetic(self):
        # Defensive branch: marker + empty body -> paywalled,
        # teaser from the meta description, never fabricated text.
        html = (
            "<html><head><title>Test | merkur.de</title>"
            '<meta name="description" content="Teaser text here.">'
            "</head><body>"
            '<div class="paywall">Nur mit Merkur+ lesbar.</div>'
            "<article>"
            "<p>Stand: 02.12.2026, 11:18 Uhr</p>"
            "</article></body></html>"
        )
        art = dom.parse_article(html, "https://www.merkur.de/welt/x.html")
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["body"], "")
        self.assertEqual(art["description"], "Teaser text here.")
        self.assertEqual(art["word_count"], 0)

    def test_no_body_no_marker_raises(self):
        with self.assertRaises(ValueError):
            dom.parse_article("<html><body>nothing here</body></html>")


if __name__ == "__main__":
    unittest.main()
