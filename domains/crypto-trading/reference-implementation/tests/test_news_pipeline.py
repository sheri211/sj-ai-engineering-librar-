import tempfile
import unittest
from pathlib import Path

from sj_trader.news_agent import NewsItem
from sj_trader.news_pipeline import NewsResearchPipeline
from sj_trader.news_sources import NewsFeed


class PipelineTests(unittest.TestCase):
    def test_pipeline_exposes_correction_and_conflicting_story_lineage(self):
        with tempfile.TemporaryDirectory() as tmp:
            feeds = (
                NewsFeed("publisher-a", "https://a.example/rss"),
                NewsFeed("publisher-b", "https://b.example/rss"),
            )
            pipeline = NewsResearchPipeline(Path(tmp) / "lineage.sqlite3",
                feeds=feeds, source_weights={"a.example": 0.8, "b.example": 0.7})
            bodies = {
                "a.example": b"""<rss version="2.0"><channel><item>
                <title>Bitcoin ETF approved by regulator</title>
                <link>https://a.example/story</link>
                <pubDate>Sat, 19 Dec 2026 10:00:00 +0000</pubDate>
                <description>The regulator approved the ETF.</description>
                </item></channel></rss>""",
                "b.example": b"""<rss version="2.0"><channel><item>
                <title>Correction: Bitcoin ETF rejected by regulator</title>
                <link>https://b.example/story</link>
                <pubDate>Sat, 19 Dec 2026 10:05:00 +0000</pubDate>
                <description>The regulator rejected the ETF.</description>
                </item></channel></rss>""",
            }
            pipeline.collector.fetcher = lambda url: (bodies[url.split("/")[2]], url)
            try:
                report = pipeline.run(now_ms=1797675000000)
                self.assertFalse(report.trading_authorized)
                self.assertEqual(len(report.story_lineages), 1)
                story = report.story_lineages[0]
                self.assertIn("correction", story.revision_types)
                self.assertTrue(story.polarity_conflict)
                self.assertEqual(len(report.story_source_assessments), 1)
                _, source_report = report.story_source_assessments[0]
                self.assertEqual(source_report.status, "unverified")
                self.assertEqual(source_report.corroboration_count, 0)
            finally:
                pipeline.close()

    def test_lineage_persists_across_separate_collection_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            pipeline = NewsResearchPipeline(Path(tmp) / "persistent-lineage.sqlite3",
                feeds=(NewsFeed("publisher", "https://news.example/rss"),),
                source_weights={"news.example": 0.8})
            versions = [
                b"""<rss version="2.0"><channel><item>
                <title>Bitcoin ETF approved by regulator</title>
                <link>https://news.example/story</link>
                <pubDate>Sat, 19 Dec 2026 10:00:00 +0000</pubDate>
                <description>The regulator approved the ETF.</description>
                </item></channel></rss>""",
                b"""<rss version="2.0"><channel><item>
                <title>Correction: Bitcoin ETF rejected by regulator</title>
                <link>https://news.example/story</link>
                <pubDate>Sat, 19 Dec 2026 10:05:00 +0000</pubDate>
                <description>The regulator rejected the ETF.</description>
                </item></channel></rss>""",
            ]
            position = {"value": 0}
            def fetch(url):
                body = versions[position["value"]]
                position["value"] += 1
                return body, url
            pipeline.collector.fetcher = fetch
            try:
                first = pipeline.run(now_ms=1797675000000)
                second = pipeline.run(now_ms=1797675060000)
                self.assertEqual(len(first.story_lineages), 0)
                self.assertEqual(len(second.story_lineages), 1)
                self.assertIn("correction", second.story_lineages[0].revision_types)
                self.assertTrue(second.story_lineages[0].polarity_conflict)
            finally:
                pipeline.close()

    def test_pipeline_never_authorizes_trading_and_uses_verified_domain_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            pipeline = NewsResearchPipeline(Path(tmp) / "news.sqlite3",
                feeds=(NewsFeed("source", "https://news.example/rss"),),
                source_weights={"news.example": 0.8})
            try:
                # The actual network collector is deliberately not called in
                # this unit test; the analyzer contract is checked separately.
                report = pipeline.analyzer.analyze([
                    NewsItem("https://news.example/a", "Bitcoin adoption growth",
                        "2026-12-19T10:00:00+00:00", "2026-12-19T10:01:00+00:00",
                        "source", "Institutional adoption growth")
                ], now_ms=1797675000000)
                self.assertEqual(report.status, "insufficient_verified_news")
                self.assertEqual(len(report.accepted), 1)
            finally:
                pipeline.close()


if __name__ == "__main__":
    unittest.main()
