"""HTTP layer for merkur_mcp — plain httpx GETs against merkur.de.

Endpoints, all public, no key, no login:
- the official RSS feeds: https://www.merkur.de/rssfeed.rdf
  (main feed, 40 items) and the section feeds
  https://www.merkur.de/<section>/rssfeed.rdf (40 items each:
  politik, lokales, sport, bayern, deutschland, welt,
  wirtschaft, boulevard, verbraucher, leben, wissen).
- article pages: https://www.merkur.de/<section>/<slug>-<id>.html
  — the full text is read from the server-rendered <article>
  paragraphs (see domain.parse_article). Some articles carry a
  named author ("Von: ..." byline); agency pieces do not.

Only merkur.de is ever fetched. Feed items that link off-site
(none seen as of 2026-12-02) are never fetched: fetch_article
only accepts www.merkur.de article URLs ending in .html.
"""
from __future__ import annotations

import os
import ssl
import time
from urllib.parse import urlparse

import httpx

from . import domain as _dom

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
TIMEOUT = 25.0
ALLOWED_HOSTS = ("www.merkur.de", "merkur.de")
HEALTH_URL = "https://www.merkur.de/rssfeed.rdf"


class MerkurError(RuntimeError):
    pass


def _verify():
    """TLS trust store: the OS bundle when present, else httpx/certifi.

    The OS bundle matters behind MITM egress proxies (their CA is in the
    system store, not in certifi) and is the right default on Linux
    anyway; on systems without it we fall back to certifi.
    """
    for path in (
        "/etc/ssl/certs/ca-certificates.crt",
        ssl.get_default_verify_paths().openssl_cafile,
    ):
        if path and os.path.exists(path):
            return ssl.create_default_context(cafile=path)
    return True


def _client(accept: str) -> httpx.Client:
    # NOTE: we read the proxy URL from the environment but never log it.
    # trust_env=False because httpx fails to parse bracketed IPv6 entries
    # (e.g. [::1]) that some environments put in no_proxy.
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    return httpx.Client(
        headers={"User-Agent": UA, "Accept": accept},
        timeout=TIMEOUT,
        proxy=proxy or None,
        trust_env=False,
        verify=_verify(),
        follow_redirects=True,
    )


def _check_host(url: str) -> None:
    host = (urlparse(url).netloc or "").lower()
    if host not in ALLOWED_HOSTS:
        raise MerkurError(
            f"only {', '.join(ALLOWED_HOSTS)} pages are fetched "
            f"(got {host or url!r})"
        )


def _get(url: str, accept: str) -> str:
    """GET with one retry on 429/5xx and on transient network errors."""
    _check_host(url)
    last_exc: Exception | None = None
    r: httpx.Response | None = None
    for attempt in range(2):
        try:
            with _client(accept) as c:
                r = c.get(url)
        except httpx.HTTPError as e:
            last_exc = e
            if attempt == 0:
                time.sleep(1.0)
                continue
            raise MerkurError(f"network error fetching {url}: {e}") from e
        if r.status_code in (429, 500, 502, 503):
            if attempt == 0:
                time.sleep(1.0)
                continue
        break
    assert r is not None  # loop always assigns r or raises
    if r.status_code == 403:
        raise MerkurError(
            f"merkur.de returned HTTP 403 for {url} (bot wall) — try again later"
        )
    if r.status_code == 429:
        raise MerkurError(
            "merkur.de rate-limited the request (HTTP 429) — try again later"
        )
    if r.status_code != 200:
        raise MerkurError(f"merkur.de returned HTTP {r.status_code} for {url}")
    return r.text


def fetch_feed(url: str) -> str:
    """GET one of the official merkur.de RSS feeds; returns the raw XML text."""
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()
    ok = host in ALLOWED_HOSTS and parsed.path.endswith("/rssfeed.rdf")
    if not ok:
        raise MerkurError(
            f"only the merkur.de RSS feed URLs are fetched (got {url!r})"
        )
    return _get(url, "application/rss+xml, application/xml, text/xml, */*")


def fetch_article(url: str) -> str:
    """GET one merkur.de article page; returns the raw HTML.

    Article URLs end in .html (e.g.
    /politik/spritpreisdeckel-...-zr-94618568.html,
    /lokales/muenchen/<slug>-<id>.html). Feed URLs (/rssfeed.rdf),
    the home page and any other host are refused.
    """
    parsed = urlparse(url)
    if parsed.fragment:
        raise MerkurError(
            "URLs with a fragment are not articles (got {url!r})".format(url=url)
        )
    path = parsed.path
    if path.rstrip("/") in ("", "/index.html"):
        raise MerkurError(
            "only merkur.de article URLs are fetched — the home page "
            f"and feed URLs are not articles (got {url!r})"
        )
    if path.endswith(("/rssfeed.rdf", ".xml", ".rss", ".rdf")):
        raise MerkurError(
            "only merkur.de article URLs are fetched — feed URLs are "
            f"not articles (got {url!r})"
        )
    if not path.endswith(".html"):
        raise MerkurError(
            "only merkur.de article URLs (ending in .html) are fetched "
            f"(got {url!r})"
        )
    return _get(url, "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")


def health_check() -> dict:
    """One polite probe of the source feed.

    Returns {"status": "ok"|"blocked"|"error", "http_status": int|None,
    "url": ..., "detail": ...}. Used by the `merkur_health` tool
    and the daily smoke CI.
    """
    url = HEALTH_URL
    try:
        fetch_feed(url)
    except MerkurError as e:
        msg = str(e)
        if "403" in msg:
            return {"status": "blocked", "http_status": 403, "url": url, "detail": msg}
        if "429" in msg:
            return {"status": "blocked", "http_status": 429, "url": url, "detail": msg}
        return {"status": "error", "http_status": None, "url": url, "detail": msg}
    return {"status": "ok", "http_status": 200, "url": url}
