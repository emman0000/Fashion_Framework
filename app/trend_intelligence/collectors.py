
from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlparse

import feedparser
import requests

logger = logging.getLogger(__name__)

# Initial fashion-industry RSS sources.
# These are discovery sources, not proof of consumer demand.
RSS_FEEDS = {
    "Vogue": "https://www.vogue.com/feed/rss",
    "Business of Fashion": "https://www.businessoffashion.com/feeds/news/",
}

# FashionUnited no longer serves the legacy RSS endpoint.  Its public news
# page remains a source of editorial links, collected with the same explicit
# evidence limitations as the RSS sources above.
HTML_NEWS_PAGES = {
    "FashionUnited": "https://fashionunited.com/news",
}

REQUEST_TIMEOUT = 15
USER_AGENT = "StocklineTrendResearch/1.0 (fashion research prototype)"


class _NewsLinkParser(HTMLParser):
    """Extract article anchors from a public news listing page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if href:
            self._href = href
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != "a" or self._href is None:
            return
        title = " ".join("".join(self._parts).split())
        self.links.append((self._href, title))
        self._href = None
        self._parts = []


def _normalise_date(entry: Any) -> str | None:
    """Convert an RSS publication date into ISO 8601."""
    parsed = getattr(entry, "published_parsed", None)

    if parsed:
        from calendar import timegm

        return datetime.fromtimestamp(
            timegm(parsed),
            tz=timezone.utc,
        ).isoformat()

    return None


def _make_signal_id(source: str, url: str, title: str) -> str:
    """Generate a stable identifier for an article."""
    raw = f"{source}|{url or title}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def collect_rss_feed(
    source_name: str,
    feed_url: str,
    max_items: int = 30,
) -> list[dict[str, Any]]:
    """Collect and standardise articles from one RSS feed."""
    try:
        response = requests.get(
            feed_url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        parsed_feed = feedparser.parse(response.content)

        if parsed_feed.bozo and not parsed_feed.entries:
            logger.warning("Could not parse RSS feed: %s", source_name)
            return []

        signals = []

        for entry in parsed_feed.entries[:max_items]:
            title = getattr(entry, "title", "").strip()
            url = getattr(entry, "link", "").strip()

            if not title:
                continue

            signals.append({
                "signal_id": _make_signal_id(source_name, url, title),
                "source_name": source_name,
                "source_type": "fashion_editorial",
                "title": title,
                "description": getattr(entry, "summary", ""),
                "url": url,
                "published_at": _normalise_date(entry),
                "collected_at": datetime.now(timezone.utc).isoformat(),
                "domain": urlparse(url).netloc if url else None,
                "evidence_type": "editorial_mention",
            })

        return signals

    except requests.RequestException as exc:
        logger.warning("RSS collection failed for %s: %s", source_name, exc)
        return []

    except Exception:
        logger.exception("Unexpected RSS parsing error for %s", source_name)
        return []


def collect_html_news_page(
    source_name: str,
    page_url: str,
    max_items: int = 30,
) -> list[dict[str, Any]]:
    """Collect article links from a public editorial listing without an RSS feed."""

    try:
        response = requests.get(
            page_url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        parser = _NewsLinkParser()
        parser.feed(response.text)
        parser.close()

        signals = []
        seen_urls = set()
        for href, title in parser.links:
            url = urljoin(page_url, href)
            path = urlparse(url).path

            # Restrict collection to article URLs on the public news path.
            if not path.startswith("/news/") or not title or url in seen_urls:
                continue

            seen_urls.add(url)
            signals.append({
                "signal_id": _make_signal_id(source_name, url, title),
                "source_name": source_name,
                "source_type": "fashion_editorial",
                "title": title,
                "description": "",
                "url": url,
                "published_at": None,
                "collected_at": datetime.now(timezone.utc).isoformat(),
                "domain": urlparse(url).netloc,
                "evidence_type": "editorial_mention",
            })

            if len(signals) >= max_items:
                break

        return signals

    except requests.RequestException as exc:
        logger.warning("News page collection failed for %s: %s", source_name, exc)
        return []

    except Exception:
        logger.exception("Unexpected news page parsing error for %s", source_name)
        return []

def collect_fashion_signals(
    max_items_per_source: int = 30,
) -> dict[str, Any]:
    """Collect fashion articles from all configured RSS sources."""
    all_signals = []
    source_results = {}

    for source_name, feed_url in RSS_FEEDS.items():
        signals = collect_rss_feed(
            source_name=source_name,
            feed_url=feed_url,
            max_items=max_items_per_source,
        )

        source_results[source_name] = {
            "articles_collected": len(signals),
            "status": "success" if signals else "empty_or_unavailable",
        }

        all_signals.extend(signals)

    for source_name, page_url in HTML_NEWS_PAGES.items():
        signals = collect_html_news_page(
            source_name=source_name,
            page_url=page_url,
            max_items=max_items_per_source,
        )

        source_results[source_name] = {
            "articles_collected": len(signals),
            "status": "success" if signals else "empty_or_unavailable",
        }

        all_signals.extend(signals)

    # Remove duplicate articles by stable signal ID.
    unique_signals = {
        signal["signal_id"]: signal
        for signal in all_signals
    }

    signals = list(unique_signals.values())

    return {
        "status": "success" if signals else "no_data",
        "total_signals": len(signals),
        "sources": source_results,
        "signals": signals,
    }
