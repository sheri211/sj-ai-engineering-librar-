import tempfile
import unittest
from pathlib import Path

from sj_trader.news_agent import NewsItem
from sj_trader.news_pipeline import NewsResearchPipeline
from sj_trader.news_sources import NewsFeed


class PipelineTests(unittest.TestCase):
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
