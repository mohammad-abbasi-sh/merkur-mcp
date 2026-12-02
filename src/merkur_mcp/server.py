"""MCP server: unofficial read-only access to merkur.de, the
Münchner Merkur — the big Bavarian regional daily (Ippen
group) for Munich, its surroundings and Bavaria — via its
official RSS feeds (no key, no login) and article pages (full
text from the server-rendered <article> paragraphs)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for merkur.de, the Münchner
Merkur — the big Bavarian regional daily (Ippen group) for
Munich, its surroundings and Bavaria — via its official RSS
feeds (no key, no login) and article pages. The latest news
(the main feed, 40 items, newest first), news by section
(politik, lokales, sport, bayern, deutschland, welt,
wirtschaft, boulevard, verbraucher, leben, wissen — the eleven
section feeds, 40 items each), keyword search across the main +
section feeds (title + teaser + section + author), news by
author (the feeds' dc:creator field), the sections directory,
and full article text (the server-rendered <article>
paragraphs — a Politik article sampled 14 paragraphs / 4,899
chars — with the Stand date line, the Von byline and the
share-widget JavaScript blob filtered out). Feed items carry
an author (dc:creator, on about half the items) and an image
(media:thumbnail, 1200x675, on all items); they carry no
category, so the section comes from the link path. No JSON-LD
articleBody exists on merkur.de pages. No video pages were
found in any feed. No paywalled article could be sampled (no
"Merkur+" marker on any sampled article; the "Abo" hits are
navigation links) — a paywalled page, if one appears, returns
paywalled=true with the teaser only, never fabricated text.
Built by Mohammad Abbasi \
(mohammad-abbasi-sh) — https://almanibama.ir · https://mabbasi.ir \
— Germany MCP factory.\
"""


_SOURCE = "merkur.de"
_DISCLAIMER = "Unofficial read-only data from merkur.de's public RSS feeds and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("merkur-mcp", instructions=INSTRUCTIONS)


def _feed_items(url: str) -> dict:
    parsed = _dom.parse_rss(_http.fetch_feed(url))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "items": merged,
    }


def _feed_page(url: str, limit: int) -> dict:
    data = _feed_items(url)
    return {
        "feed_title": data["feed_title"],
        "total_results": data["total_results"],
        "count": min(limit, data["total_results"]),
        "items": data["items"][:limit],
    }


def _search_all_feeds() -> list:
    all_items: list = []
    for url in _dom.SEARCH_FEEDS:
        all_items.extend(_feed_items(url)["items"])
    return _dom.dedupe_sort(all_items)


@mcp.tool()
def merkur_latest(limit: int = 10) -> str:
    """Top merkur.de news (the official main RSS feed, 40 items),
    newest first. limit: 1..40 (default 10). Every item carries
    a title, a per-article link for merkur_get_article, a teaser,
    the section (from the link path: politik, lokales, sport,
    bayern, deutschland, welt, wirtschaft, boulevard,
    verbraucher, leben, wissen), the author (dc:creator — empty
    on about half the items), an image URL (media:thumbnail,
    1200x675) and publish time. The feed carries no category."""
    try:
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.MAIN_FEED, lim)
    except (_http.MerkurError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def merkur_section(section: str, limit: int = 10) -> str:
    """Latest merkur.de news from one section (the official
    section RSS feed, 40 items). section: "politik", "lokales",
    "sport", "bayern", "deutschland", "welt", "wirtschaft",
    "boulevard", "verbraucher", "leben" or "wissen".
    limit: 1..40 (default 10). Same item shape as
    merkur_latest."""
    try:
        if not (section or "").strip():
            return _ok({"error": "section must not be empty"})
        key = _dom.validate_section(section)
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.SECTION_FEEDS[key], lim)
        out["section"] = _dom.SECTION_LABELS[key]
    except (_http.MerkurError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def merkur_search_news(query: str, limit: int = 10) -> str:
    """Search merkur.de news by keyword (title + teaser + section
    + author) across the official main RSS feed and the eleven
    section feeds. query: free text, e.g. "Bayern" or "Söder".
    limit: 1..40 (default 10). Newest first, de-duplicated by
    link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.search_items(merged, query.strip())
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.MerkurError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def merkur_by_author(author: str, limit: int = 10) -> str:
    """Latest merkur.de news by one author (the feeds'
    dc:creator field) across the official main RSS feed and the
    eleven section feeds. author: free text, e.g. "Franziska
    Schwarz" (substring match, case-insensitive). limit: 1..40
    (default 10). Newest first, de-duplicated by link. About
    half the feed items carry no author, so those never match."""
    try:
        if not (author or "").strip():
            return _ok({"error": "author must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.filter_by_author(merged, author.strip())
        out = {
            "author": author.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.MerkurError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def merkur_sections() -> str:
    """The merkur.de sections with their official RSS feed URLs
    — politik, lokales, sport, bayern, deutschland, welt,
    wirtschaft, boulevard, verbraucher, leben, wissen. Use
    merkur_section to read one section's stories. (Static
    directory: the feeds carry no category data to derive this
    from live.)"""
    out = {
        "total_results": len(_dom.sections_directory()),
        "count": len(_dom.sections_directory()),
        "sections": _dom.sections_directory(),
    }
    return _ok(out)


@mcp.tool()
def merkur_get_article(url: str) -> str:
    """Full text of one merkur.de article page (the
    server-rendered <article> paragraphs — the Stand date line,
    the Von byline and the share-widget JavaScript blob are
    filtered out). url: a merkur.de article URL, e.g. from
    merkur_latest (/politik/<slug>-zr-<id>.html). Returns title,
    publish time, author ("" on agency pieces without a byline),
    section, body text and its word count. merkur.de pages carry
    no JSON-LD articleBody. A paywalled page, if one appears,
    returns paywalled=true with the teaser only — never
    fabricated text. Feed URLs, the home page and off-site links
    are refused. Nothing is ever fabricated."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        note = ""
        if article["paywalled"]:
            note = (
                "This article is paywalled (Merkur+): only the "
                "teaser is available, the full text is not."
            )
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "section": article["section"],
            "kind": article["kind"],
            "teaser_only": article["teaser_only"],
            "paywalled": article["paywalled"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "note": note,
        }
    except (_http.MerkurError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def merkur_health() -> str:
    """Check whether the merkur.de RSS feed is reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall
    or rate limit) or error, plus the HTTP status and the probed
    URL. One polite request; it does not fetch any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())
