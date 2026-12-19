import unittest
from decimal import Decimal as D
from sj_trader.agent_adapters import order_flow_evidence,news_evidence,news_pipeline_evidence,ml_evidence
from sj_trader.order_flow_agent import OrderFlowReport
from sj_trader.news_agent import NewsReport,ValidatedNews
from sj_trader.news_pipeline import NewsPipelineReport
from sj_trader.news_sources import NewsIngestionReport
from sj_trader.news_lineage import StoryLineage
from sj_trader.news_source_registry import StorySourceAssessment
from sj_trader.ml_forecaster import Forecast
from sj_trader.indicators import Candle
from sj_trader.price_action_context import TimeframeInput, build_multi_timeframe_price_action_context
from sj_trader.agent_adapters import price_action_evidence
from sj_trader.meta_agent import MetaAgent

class AgentAdapterTests(unittest.TestCase):
    def test_order_flow_conflict_is_marked_not_silently_voted(self):
        report=OrderFlowReport("BTCIRT",1000,10,D("8"),D("2"),D("0.6"),D("100"),D("-0.2"),D("0.4"),D("100"),D("10"),"BUY_PRESSURE",("top_level_depth_conflicts_with_trade_flow",))
        evidence=order_flow_evidence(report,reliability="0.8")
        self.assertEqual(evidence.direction,"neutral")
        self.assertEqual(evidence.reliability,D("0"))
        self.assertEqual(evidence.status,"unverified_trade_side_semantics")

    def test_news_requires_two_accepted_sources(self):
        item=ValidatedNews("src","https://example.com/a",1000,1.0,"a"*64,1.0,"positive",0.9)
        report=NewsReport((item,),(),1.0,"insufficient_verified_news")
        self.assertEqual(news_evidence(report,reliability="1").status,"insufficient_news")

    def test_conflicted_pipeline_lineage_blocks_news_evidence(self):
        items = (
            ValidatedNews("a", "https://a.example/story", 1000, 1.0, "a"*64, 0.8, "positive", 0.9),
            ValidatedNews("b", "https://b.example/story", 2000, 1.0, "b"*64, 0.6, "positive", 0.8),
        )
        analysis = NewsReport(items, (), 0.7, "validated_news_available")
        ingestion = NewsIngestionReport((), 2, (), 0)
        lineage = StoryLineage("story-1", 2, ("a", "b"),
            ("https://a.example/story", "https://b.example/story"),
            ("correction",), True, "manual review required")
        report = NewsPipelineReport(ingestion, analysis, False, (lineage,))
        evidence = news_pipeline_evidence(report, reliability="0.9")
        self.assertEqual(evidence.status, "conflicted")
        self.assertEqual(evidence.reliability, D("0"))

    def test_unverified_story_sources_force_zero_news_reliability(self):
        item = ValidatedNews("a", "https://a.example/story", 1000, 1.0,
            "a"*64, 0.8, "positive", 0.9)
        analysis = NewsReport((item,), (), 0.8, "validated_news_available")
        ingestion = NewsIngestionReport((), 1, (), 0)
        lineage = StoryLineage("story-2", 1, ("a",),
            ("https://a.example/story",), (), False, None)
        unverified = StorySourceAssessment(1, 0, 0, (), 0, (), "unverified",
            "ownership not verified")
        report = NewsPipelineReport(ingestion, analysis, False, (lineage,),
            (("story-2", unverified),))
        evidence = news_pipeline_evidence(report, reliability="0.9")
        self.assertEqual(evidence.status, "unverified_sources")
        self.assertEqual(evidence.reliability, D("0"))

    def test_unrelated_verified_story_cannot_launder_unverified_headlines(self):
        accepted = (
            ValidatedNews("x", "https://unverified.example/unrelated", 1000, 1.0,
                "a"*64, 1.0, "positive", 1.0),
            ValidatedNews("y", "https://unverified.example/other", 1100, 1.0,
                "b"*64, 1.0, "positive", 1.0),
        )
        analysis = NewsReport(accepted, (), 1.0, "validated_news_available")
        ingestion = NewsIngestionReport((), 2, (), 0)
        lineage = StoryLineage("trusted-story", 2, ("a", "b"),
            ("https://trusted.example/story-a", "https://trusted.example/story-b"),
            (), False, None)
        verified = StorySourceAssessment(2, 2, 2, ("group-a", "group-b"), 2, (),
            "independently_corroborated", "synthetic verified profile")
        report = NewsPipelineReport(ingestion, analysis, False, (lineage,),
            (("trusted-story", verified),))
        evidence = news_pipeline_evidence(report, reliability="0.9")
        self.assertEqual(evidence.status, "unverified_sources")
        self.assertEqual(evidence.reliability, D("0"))

    def test_only_urls_in_verified_lineage_contribute_to_news_sentiment(self):
        accepted = (
            ValidatedNews("a", "https://trusted.example/story-a", 1000, 1.0,
                "a"*64, 1.0, "positive", 0.9),
            ValidatedNews("b", "https://trusted.example/story-b", 1100, 1.0,
                "b"*64, -1.0, "negative", 0.9),
            ValidatedNews("c", "https://unverified.example/story-c", 1200, 1.0,
                "c"*64, -1.0, "negative", 1.0),
        )
        analysis = NewsReport(accepted, (), -0.33, "validated_news_available")
        ingestion = NewsIngestionReport((), 3, (), 0)
        lineage = StoryLineage("verified-story", 2, ("a", "b"),
            ("https://trusted.example/story-a", "https://trusted.example/story-b"),
            (), False, None)
        verified = StorySourceAssessment(2, 2, 2, ("group-a", "group-b"), 2, (),
            "independently_corroborated", "synthetic verified profile")
        report = NewsPipelineReport(ingestion, analysis, False, (lineage,),
            (("verified-story", verified),))
        evidence = news_pipeline_evidence(report, reliability="0.9")
        self.assertEqual(evidence.status, "ok")
        self.assertEqual(evidence.direction, "neutral")
        self.assertGreater(evidence.reliability, D("0"))
        self.assertTrue(evidence.provenance_verified)
        self.assertEqual(evidence.independence_group, "verified_news")
        self.assertEqual(len(evidence.evidence_fingerprint), 64)

    def test_ml_adapter_does_not_invent_reliability(self):
        forecast=Forecast("up",(0.1,0.2,0.7),0.7,"v1",500,100,"b"*64)
        evidence=ml_evidence(forecast,observed_at_ms=2000,reliability="0.25")
        self.assertEqual(evidence.direction,"bullish")
        self.assertEqual(evidence.reliability,D("0.25"))
        self.assertFalse(evidence.provenance_verified)
        self.assertEqual(evidence.independence_group, "")

    def test_price_action_evidence_is_never_an_independent_council_vote(self):
        candles = tuple(Candle.from_values(i, 10+i, 12+i, 8+i, 11+i, 10)
                        for i in range(1, 8))
        report = build_multi_timeframe_price_action_context(
            (TimeframeInput("1m", 1, candles),),
            as_of_time_ms=8, left_bars=1, right_bars=1,
        )
        evidence = price_action_evidence(report)
        self.assertEqual(evidence.reliability, D("0"))
        self.assertEqual(evidence.status, "correlated_ohlcv_features")
        self.assertFalse(evidence.provenance_verified)
        self.assertEqual(evidence.independence_group, "nobitex_btcirt_ohlcv")
        council = MetaAgent(
            {"price_action": D("1")}, min_agents=1,
            trusted_independence_groups=("nobitex_btcirt_ohlcv",),
        )
        decision = council.evaluate([evidence], now_ms=8)
        self.assertEqual(decision.action, "ABSTAIN")

if __name__=="__main__": unittest.main()
