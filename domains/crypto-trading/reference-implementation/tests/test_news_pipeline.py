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
                <pubDate>Sat, 19 Dec 2026 11:00:00 +0000</pubDate>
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
