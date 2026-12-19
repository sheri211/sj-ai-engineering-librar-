import tempfile
import unittest
from pathlib import Path

from sj_trader.news_sources import NewsFeed, PersistentNewsCollector


RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><item>
<title>Bitcoin market structure update</title>
<link>https://news.example/story/1?utm_source=feed</link>
<pubDate>Sat, 19 Dec 2026 10:00:00 +0000</pubDate>
<description>Institutional market update.</description>
</item></channel></rss>"""


class NewsCollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "news.sqlite3"
        self.fetches = 0

    def tearDown(self):
        self.tmp.cleanup()

    def fetcher(self, url):
        self.fetches += 1
        return RSS, url

    def test_ingests_and_persistently_deduplicates(self):
        collector = PersistentNewsCollector(self.path,
            (NewsFeed("publisher-a", "https://news.example/rss"),), fetcher=self.fetcher)
        try:
            first = collector.collect(now_ms=1797675000000)
            self.assertEqual(first.fetched_feeds, 1)
            self.assertEqual(len(first.items), 1)
            self.assertEqual(first.items[0].url, "https://news.example/story/1")
            second = collector.collect(now_ms=1797675000000)
            self.assertEqual(len(second.items), 0)
            self.assertEqual(second.duplicates, 1)
            health = collector.source_health()
            self.assertEqual(len(health), 1)
            self.assertEqual(health[0].consecutive_failures, 0)
            self.assertEqual(health[0].last_item_count, 0)
            self.assertIsNotNone(health[0].last_success_ms)
        finally:
            collector.close()

    def test_syndicated_same_title_across_publishers_is_deduplicated(self):
        second = RSS.replace(b"news.example/story/1", b"mirror.example/story/99").replace(
            b"Institutional market update.", b"A syndicated copy with a different summary.")
        def fetch(url):
            return (RSS if "publisher-a" in url else second), "https://news.example/rss"
        feeds = (NewsFeed("publisher-a", "https://news.example/rss"),
                 NewsFeed("publisher-b", "https://mirror.example/rss"))
        collector = PersistentNewsCollector(self.path, feeds,
            fetcher=lambda url: (RSS if "news.example" in url else second,
                                 "https://" + ("news.example" if "news.example" in url else "mirror.example") + "/rss"))
        try:
            report = collector.collect(now_ms=1797675000000)
            self.assertEqual(len(report.items), 1)
            self.assertEqual(report.duplicates, 1)
        finally:
            collector.close()

    def test_changed_same_url_revision_is_retained(self):
        revisions = [
            RSS,
            RSS.replace(b"Bitcoin market structure update",
                        b"Correction: Bitcoin market structure update").replace(
                            b"Institutional market update.",
                            b"Corrected institutional market update."),
        ]
        index = {"value": 0}
        def fetch(_):
            body = revisions[index["value"]]
            index["value"] += 1
            return body, "https://news.example/rss"
        collector = PersistentNewsCollector(self.path,
            (NewsFeed("publisher-a", "https://news.example/rss"),), fetcher=fetch)
        try:
            first = collector.collect(now_ms=1797675000000)
            second = collector.collect(now_ms=1797675060000)
            self.assertEqual(len(first.items), 1)
            self.assertEqual(len(second.items), 1)
            self.assertIn("Correction", second.items[0].title)
        finally:
            collector.close()

    def test_redirect_to_other_host_is_rejected(self):
        def redirect(_):
            return RSS, "https://attacker.example/rss"
        collector = PersistentNewsCollector(self.path,
            (NewsFeed("publisher-a", "https://news.example/rss"),), fetcher=redirect)
        try:
            report = collector.collect(now_ms=1797675000000)
            self.assertEqual(len(report.items), 0)
            self.assertEqual(len(report.rejected_feeds), 1)
            health = collector.source_health()
            self.assertEqual(health[0].consecutive_failures, 1)
            self.assertIsNone(health[0].last_success_ms)
            self.assertIsNotNone(health[0].last_error)
        finally:
            collector.close()

    def test_feed_with_late_invalid_entry_is_atomic(self):
        broken = b"""<rss version="2.0"><channel>
        <item><title>Valid first item</title><link>https://news.example/valid</link>
        <pubDate>Sat, 19 Dec 2026 10:00:00 +0000</pubDate><description>Valid.</description></item>
        <item><title>Invalid second item</title><link>https://news.example/invalid</link>
        <description>Missing publication timestamp.</description></item>
        </channel></rss>"""
        collector = PersistentNewsCollector(self.path,
            (NewsFeed("publisher-a", "https://news.example/rss"),),
            fetcher=lambda url: (broken, url))
        try:
            report = collector.collect(now_ms=1797675000000)
            self.assertEqual(len(report.items), 0)
            self.assertEqual(len(report.rejected_feeds), 1)
            self.assertEqual(collector.db.execute("SELECT COUNT(*) FROM news_seen").fetchone()[0], 0)
            self.assertEqual(collector.source_health()[0].consecutive_failures, 1)
        finally:
            collector.close()

    def test_inactive_feed_is_not_requested(self):
        collector = PersistentNewsCollector(self.path,
            (NewsFeed("disabled", "https://news.example/rss", False),), fetcher=self.fetcher)
        try:
            report = collector.collect(now_ms=1797675000000)
            self.assertEqual(self.fetches, 0)
            self.assertEqual(report.fetched_feeds, 0)
        finally:
            collector.close()


if __name__ == "__main__":
    unittest.main()
