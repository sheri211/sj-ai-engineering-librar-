"""Bounded RSS/Atom ingestion with source allowlists and persistent deduplication.

Feed URLs and trust weights are explicit configuration. The collector does not
treat syndication as independent confirmation and never creates trade signals.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import time
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from .news_agent import NewsItem


class NewsIngestionError(RuntimeError):
    pass


@dataclass(frozen=True)
class NewsFeed:
    source_id: str
    url: str
    enabled: bool = True


@dataclass(frozen=True)
class NewsFeedHealth:
    source_id: str
    last_attempt_ms: int
    last_success_ms: int | None
    consecutive_failures: int
    last_error: str | None
    last_item_count: int


@dataclass(frozen=True)
class NewsIngestionReport:
    items: tuple[NewsItem, ...]
    fetched_feeds: int
    rejected_feeds: tuple[tuple[str, str], ...]
    duplicates: int
    source_health: tuple[NewsFeedHealth, ...] = ()


def _canonical_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise NewsIngestionError("article URL must be HTTPS without credentials")
    query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid"}]
    return urlunparse(("https", parsed.hostname.lower(), parsed.path or "/",
                       "", urlencode(sorted(query)), ""))


def _published(value: str) -> str:
    value = (value or "").strip()
    if not value:
        raise NewsIngestionError("publication timestamp is absent")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            raise NewsIngestionError("publication timestamp is not parseable") from None
    if dt.tzinfo is None:
        raise NewsIngestionError("publication timestamp has no timezone")
    return dt.astimezone(timezone.utc).isoformat()


def _text(element, names):
    for name in names:
        found = element.find(name)
        if found is not None and found.text:
            return found.text.strip()
    return ""


class PersistentNewsCollector:
    def __init__(self, database: str | Path, feeds: tuple[NewsFeed, ...], *,
                 max_feed_bytes: int = 2_000_000, timeout_seconds: int = 8,
                 max_items_per_feed: int = 100, fetcher=None):
        if not feeds or not 1 <= max_feed_bytes <= 10_000_000:
            raise ValueError("valid feeds and bounded response size are required")
        self.feeds = tuple(feeds)
        self.max_feed_bytes = max_feed_bytes
        self.timeout_seconds = timeout_seconds
        self.max_items_per_feed = max_items_per_feed
        self.fetcher = fetcher or self._fetch
        self.db = sqlite3.connect(str(database), timeout=15)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS news_seen(
            content_hash TEXT PRIMARY KEY, canonical_url TEXT NOT NULL,
            source_id TEXT NOT NULL, published_at TEXT NOT NULL,
            first_seen_ms INTEGER NOT NULL)""")
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(news_seen)")}
        if "title_hash" not in columns:
            self.db.execute("ALTER TABLE news_seen ADD COLUMN title_hash TEXT")
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_news_url ON news_seen(canonical_url)")
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_news_title_hash ON news_seen(title_hash, published_at)")
        self.db.execute("""CREATE TABLE IF NOT EXISTS news_story_observations(
            observation_hash TEXT PRIMARY KEY, canonical_url TEXT NOT NULL,
            title TEXT NOT NULL, text TEXT NOT NULL, published_at TEXT NOT NULL,
            fetched_at TEXT NOT NULL, source_id TEXT NOT NULL)""")
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_news_story_published ON news_story_observations(published_at)")
        self.db.execute("""CREATE TABLE IF NOT EXISTS news_feed_health(
            source_id TEXT PRIMARY KEY, last_attempt_ms INTEGER NOT NULL,
            last_success_ms INTEGER, consecutive_failures INTEGER NOT NULL,
            last_error TEXT, last_item_count INTEGER NOT NULL)""")

    def close(self):
        self.db.close()

    def recent_story_items(self, *, now_ms: int, max_age_hours: int = 72):
        """Return persisted raw observations for lineage; includes syndicated duplicates."""
        if now_ms <= 0 or not 1 <= max_age_hours <= 168:
            raise ValueError("valid now_ms and max_age_hours are required")
        from datetime import timedelta
        cutoff = datetime.fromtimestamp(now_ms / 1000, timezone.utc) - timedelta(hours=max_age_hours)
        upper = datetime.fromtimestamp(now_ms / 1000, timezone.utc).isoformat()
        rows = self.db.execute("""SELECT canonical_url,title,published_at,fetched_at,source_id,text
            FROM news_story_observations
            WHERE published_at>=? AND published_at<=?
            ORDER BY published_at,source_id""",
            (cutoff.isoformat(), upper)).fetchall()
        return tuple(NewsItem(*row) for row in rows)

    def source_health(self):
        rows = self.db.execute("""SELECT source_id,last_attempt_ms,last_success_ms,
            consecutive_failures,last_error,last_item_count
            FROM news_feed_health ORDER BY source_id""").fetchall()
        return tuple(NewsFeedHealth(*row) for row in rows)

    def _record_health(self, source_id, now_ms, *, success, item_count=0, error=None):
        previous = self.db.execute("""SELECT last_success_ms,consecutive_failures
            FROM news_feed_health WHERE source_id=?""", (source_id,)).fetchone()
        last_success = now_ms if success else (previous[0] if previous else None)
        failures = 0 if success else ((previous[1] if previous else 0) + 1)
        self.db.execute("""INSERT INTO news_feed_health VALUES(?,?,?,?,?,?)
            ON CONFLICT(source_id) DO UPDATE SET
            last_attempt_ms=excluded.last_attempt_ms,
            last_success_ms=excluded.last_success_ms,
            consecutive_failures=excluded.consecutive_failures,
            last_error=excluded.last_error,last_item_count=excluded.last_item_count""",
            (source_id, now_ms, last_success, failures,
             None if success else str(error)[:1000], item_count))
        self.db.commit()

    def _fetch(self, url: str) -> tuple[bytes, str]:
        request = urllib.request.Request(url, headers={"User-Agent": "SJ-Trader-NewsResearch/1.0",
                                                       "Accept": "application/rss+xml, application/atom+xml, application/xml"})
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            final = response.geturl()
            if urlparse(final).hostname != urlparse(url).hostname or urlparse(final).scheme != "https":
                raise NewsIngestionError("feed redirected outside its configured publisher host")
            data = response.read(self.max_feed_bytes + 1)
            if len(data) > self.max_feed_bytes:
                raise NewsIngestionError("feed exceeds configured size limit")
            return data, final

    def collect(self, *, now_ms: int | None = None) -> NewsIngestionReport:
        now_ms = int(time.time() * 1000) if now_ms is None else now_ms
        accepted, rejected, duplicates, fetched = [], [], 0, 0
        for feed in self.feeds:
            if not feed.enabled:
                continue
            try:
                parsed = urlparse(feed.url)
                if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                    raise NewsIngestionError("feed URL must be HTTPS without credentials")
                if not feed.source_id or len(feed.source_id) > 100:
                    raise NewsIngestionError("invalid source identifier")
                body, final_url = self.fetcher(feed.url)
                if urlparse(final_url).hostname != parsed.hostname:
                    raise NewsIngestionError("feed host changed after redirect")
                root = ET.fromstring(body)
                entries = root.findall("./channel/item")
                if not entries:
                    entries = root.findall("{http://www.w3.org/2005/Atom}entry")
                feed_items = 0
                feed_duplicates = 0
                feed_accepted = []
                for entry in entries[:self.max_items_per_feed]:
                    title = _text(entry, ("title", "{http://www.w3.org/2005/Atom}title"))
                    link = _text(entry, ("link",))
                    if not link:
                        atom_link = entry.find("{http://www.w3.org/2005/Atom}link")
                        if atom_link is not None:
                            link = atom_link.attrib.get("href", "")
                    description = _text(entry, ("description", "summary",
                        "{http://www.w3.org/2005/Atom}summary", "{http://www.w3.org/2005/Atom}content"))
                    pub = _text(entry, ("pubDate", "published", "updated",
                        "{http://www.w3.org/2005/Atom}published", "{http://www.w3.org/2005/Atom}updated",
                        "{http://purl.org/dc/elements/1.1/}date"))
                    canonical = _canonical_url(link)
                    published = _published(pub)
                    if not title or len(title) > 500 or len(description) > 50000:
                        raise NewsIngestionError("feed item has invalid title or summary length")
                    normalized_title = re.sub(r"\s+", " ", title).strip().casefold()
                    digest = hashlib.sha256((normalized_title + "\n"
                        + re.sub(r"\s+", " ", description).strip().casefold()).encode()).hexdigest()
                    title_hash = hashlib.sha256(normalized_title.encode()).hexdigest()
                    from datetime import timedelta
                    published_dt = datetime.fromisoformat(published)
                    lower = (published_dt - timedelta(hours=36)).isoformat()
                    upper = (published_dt + timedelta(hours=36)).isoformat()
                    fetched_at = datetime.fromtimestamp(now_ms / 1000, timezone.utc).isoformat()
                    observation_hash = hashlib.sha256(
                        (feed.source_id + "\\n" + canonical + "\\n" + published
                         + "\\n" + digest).encode()).hexdigest()
                    self.db.execute("""INSERT OR IGNORE INTO news_story_observations
                        (observation_hash,canonical_url,title,text,published_at,fetched_at,source_id)
                        VALUES(?,?,?,?,?,?,?)""",
                        (observation_hash, canonical, title, description, published,
                         fetched_at, feed.source_id))
                    # Reuse of an article URL is not sufficient to call a later
                    # revision a duplicate: publishers often update a story in place.
                    # Exact content and near-time title matches remain deduplicated.
                    exists = self.db.execute("""SELECT 1 FROM news_seen
                        WHERE content_hash=?
                           OR (title_hash=? AND published_at BETWEEN ? AND ?)""",
                        (digest, title_hash, lower, upper)).fetchone()
                    if exists:
                        feed_duplicates += 1
                        continue
                    self.db.execute("""INSERT INTO news_seen
                        (content_hash,canonical_url,source_id,published_at,first_seen_ms,title_hash)
                        VALUES(?,?,?,?,?,?)""",
                        (digest, canonical, feed.source_id, published, now_ms, title_hash))
                    feed_accepted.append(NewsItem(canonical, title, published,
                        datetime.fromtimestamp(now_ms / 1000, timezone.utc).isoformat(),
                        feed.source_id, description))
                    feed_items += 1
                self.db.commit()
                accepted.extend(feed_accepted)
                duplicates += feed_duplicates
                self._record_health(feed.source_id, now_ms, success=True, item_count=feed_items)
                fetched += 1
            except Exception as exc:
                self.db.rollback()
                rejected.append((feed.source_id, str(exc)))
                self._record_health(feed.source_id, now_ms, success=False, error=exc)
        return NewsIngestionReport(tuple(accepted), fetched, tuple(rejected), duplicates,
                                   self.source_health())
