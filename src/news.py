"""Headlines via Yahoo Finance RSS (free, no API key).

Fetches the last 24 hours of headlines per ticker, deduplicates
near-identical titles, and caps the list so the brief stays short.
Failures return an empty list rather than raising.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

RSS_URL = (
    "https://feeds.finance.yahoo.com/rss/2.0/headline"
    "?s={ticker}&region=US&lang=en-US"
)


@dataclass
class Headline:
    title: str
    link: str
    published: datetime | None = None
    source: str = ""


def _normalize(title: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", title.lower()).strip()


def dedupe_headlines(
    headlines: list[Headline], similarity_threshold: float = 0.85
) -> list[Headline]:
    """Drop headlines whose titles are near-duplicates of an earlier one."""
    kept: list[Headline] = []
    kept_normalized: list[str] = []
    for headline in headlines:
        normalized = _normalize(headline.title)
        if not normalized:
            continue
        duplicate = any(
            SequenceMatcher(None, normalized, seen).ratio()
            >= similarity_threshold
            for seen in kept_normalized
        )
        if not duplicate:
            kept.append(headline)
            kept_normalized.append(normalized)
    return kept


def fetch_headlines(
    ticker: str, hours: int = 24, limit: int = 3
) -> list[Headline]:
    """Return up to `limit` deduplicated headlines from the last `hours`."""
    try:
        import feedparser

        feed = feedparser.parse(RSS_URL.format(ticker=ticker.upper()))
    except Exception:
        return []

    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    headlines: list[Headline] = []
    for entry in getattr(feed, "entries", []):
        published = _entry_datetime(entry)
        if published is not None and published < cutoff:
            continue
        title = (getattr(entry, "title", "") or "").strip()
        if not title:
            continue
        headlines.append(
            Headline(
                title=title,
                link=getattr(entry, "link", "") or "",
                published=published,
                source=_entry_source(entry),
            )
        )

    return dedupe_headlines(headlines)[:limit]


def _entry_datetime(entry) -> datetime | None:
    parsed = getattr(entry, "published_parsed", None)
    if parsed is None:
        return None
    try:
        return datetime(*parsed[:6], tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _entry_source(entry) -> str:
    source = getattr(entry, "source", None)
    if source is not None:
        title = getattr(source, "title", "")
        if title:
            return title
    return ""
