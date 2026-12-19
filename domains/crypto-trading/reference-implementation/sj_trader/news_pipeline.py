"""Research-only orchestration of RSS collection and provenance-gated analysis."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .news_agent import NewsIntelligenceAgent, NewsReport
from .news_sources import NewsFeed, NewsIngestionReport, PersistentNewsCollector
from .news_lineage import StoryLineage, build_story_lineages


# Publisher domains and RSS endpoints are configuration defaults, not a claim
# that their reporting is unbiased or independently corroborated.
DEFAULT_FEEDS = (
    NewsFeed("coindesk", "https://www.coindesk.com/arc/outboundfeeds/rss/?outputType=xml"),
    NewsFeed("cointelegraph", "https://cointelegraph.com/rss"),
    NewsFeed("decrypt", "https://decrypt.co/feed"),
    NewsFeed("bitcoin_magazine", "https://bitcoinmagazine.com/feed"),
    NewsFeed("bitcoin_core", "https://bitcoincore.org/en/rss.xml"),
)
DEFAULT_SOURCE_WEIGHTS = {
    "www.coindesk.com": 0.75,
    "cointelegraph.com": 0.65,
    "decrypt.co": 0.65,
    "bitcoinmagazine.com": 0.65,
    "bitcoincore.org": 0.85,
}


@dataclass(frozen=True)
class NewsPipelineReport:
    ingestion: NewsIngestionReport
    analysis: NewsReport
    trading_authorized: bool = False
    story_lineages: tuple[StoryLineage, ...] = ()


class NewsResearchPipeline:
    """Collect and analyze headlines; output is research evidence only."""
    def __init__(self, database: str | Path, *, feeds=DEFAULT_FEEDS,
                 source_weights=DEFAULT_SOURCE_WEIGHTS):
        self.collector = PersistentNewsCollector(database, tuple(feeds))
        self.analyzer = NewsIntelligenceAgent(dict(source_weights))

    def close(self):
        self.collector.close()

    def run(self, *, now_ms: int) -> NewsPipelineReport:
        ingested = self.collector.collect(now_ms=now_ms)
        analyzed = self.analyzer.analyze(list(ingested.items), now_ms=now_ms)
        lineages = build_story_lineages(self.collector.recent_story_items(now_ms=now_ms))
        # A feed outage, thin sample or low source diversity must not be
        # converted into a directional trading instruction.
        return NewsPipelineReport(ingested, analyzed, False, lineages)
