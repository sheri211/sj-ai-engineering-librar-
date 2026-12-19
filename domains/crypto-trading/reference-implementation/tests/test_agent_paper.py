import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from decimal import Decimal as D

from sj_trader.agent_paper import AgentPaperBridge
from sj_trader.meta_agent import AgentEvidence, MetaAgent
from sj_trader.market_data import BookLevel, OrderBook
from sj_trader.paper import PaperTradingEngine
from sj_trader.paper_controller import PaperExecutionController
from sj_trader.risk import RiskGuard, RiskRejected
from sj_trader.news_agent import NewsReport, ValidatedNews
from sj_trader.news_pipeline import NewsPipelineReport
from sj_trader.news_sources import NewsIngestionReport
from sj_trader.news_lineage import StoryLineage
from sj_trader.market_state import MarketStateObservation, MarketStateReport
from sj_trader.indicators import Candle
from sj_trader.price_action_context import TimeframeInput, build_multi_timeframe_price_action_context


class AgentPaperBridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = PaperTradingEngine(Path(self.tmp.name)/"paper.sqlite",
                                         initial_quote="1000000")
        self.risk = RiskGuard()
        self.controller = PaperExecutionController(self.engine, self.risk)
        self.council = MetaAgent({"technical":"1","flow":"1","order_flow":"1","news":"1","ml":"1","price_action":"1"},
                                 min_agents=3,min_confidence="0.5",min_agreement="0.7",
                                 trusted_independence_groups=("test-technical-source","test-flow-source","test-ml-source"))
        self.bridge = AgentPaperBridge(self.council,self.controller,quantity="0.001")
        self.now = 1700000000000
        self.book = OrderBook("BTCIRT",self.now,D("100"),
            (BookLevel(D("99.9"),D("2")),),(BookLevel(D("100.1"),D("2")),))
        self.evidence = [
            AgentEvidence("technical","bullish",D("0.9"),D("1"),self.now,5,provenance_verified=True,independence_group="test-technical-source",evidence_fingerprint="technical-1"),
            AgentEvidence("flow","bullish",D("0.8"),D("1"),self.now,10,provenance_verified=True,independence_group="test-flow-source",evidence_fingerprint="flow-1"),
            AgentEvidence("ml","bullish",D("0.85"),D("1"),self.now,200,provenance_verified=True,independence_group="test-ml-source",evidence_fingerprint="ml-1"),
        ]

    def tearDown(self):
        self.engine.close()
        self.tmp.cleanup()

    def test_analysis_is_side_effect_free(self):
        result = self.bridge.evaluate(self.evidence,self.book,now_ms=self.now)
        self.assertEqual(result.council.action,"BULLISH_BIAS")
        self.assertFalse(result.executed)
        self.assertIsNone(result.paper_fill)
        self.assertEqual(self.engine.account("100").fills,())

    def test_execution_is_only_paper_and_requires_risk_unlock(self):
        normal_state = MarketStateReport(
            "BTCIRT",
            (MarketStateObservation(
                1, self.now, "NORMAL", D("0.12"), "BID_DEPTH_DOMINANT",
                4, D("0.80"), "BID_DEPTH_DOMINANT",
                "PERSISTENT_BID_DEPTH_DOMINANCE", ()
            ),),
            (), {"PERSISTENT_BID_DEPTH_DOMINANCE": 1}, 1, 0
        )
        with self.assertRaises(RiskRejected):
            self.bridge.evaluate(
                self.evidence, self.book, now_ms=self.now, execute=True,
                market_state_report=normal_state)
        self.risk.reset(operator_confirmed=True,health_checks_passed=True)
        result = self.bridge.evaluate(
            self.evidence, self.book, now_ms=self.now, execute=True,
            market_state_report=normal_state)
        self.assertTrue(result.executed)
        self.assertEqual(result.paper_fill.side,"buy")
        self.assertEqual(len(self.engine.account("100").fills),1)



    def test_generic_execution_cannot_bypass_market_state_gate(self):
        self.risk.reset(operator_confirmed=True, health_checks_passed=True)
        result = self.bridge.evaluate(
            self.evidence, self.book, now_ms=self.now, execute=True)
        self.assertEqual(result.council.action, "ABSTAIN")
        self.assertFalse(result.executed)
        self.assertIsNone(result.paper_fill)
        self.assertIn("market_state_missing_or_unverified", result.council.reasons)

    def test_actual_specialist_reports_flow_through_adapters(self):
        flow = SimpleNamespace(signal="BUY_PRESSURE",volume_imbalance=D("0.8"),
            depth_imbalance=D("0.7"),reasons=(),observed_at_ms=self.now,trade_count=20)
        news_item = SimpleNamespace(published_at_ms=self.now-1000,credibility_weight=0.9)
        news_item_2 = SimpleNamespace(published_at_ms=self.now-2000,credibility_weight=0.85)
        news = SimpleNamespace(status="validated_news_available",accepted=(news_item,news_item_2),
                               aggregate_sentiment=0.8)
        forecast = SimpleNamespace(label="up",probabilities=(0.05,0.10,0.85),
                                   trained_samples=500)
        result = self.bridge.evaluate_specialists(flow,news,forecast,self.book,
                                                    now_ms=self.now)
        self.assertEqual(result.council.action,"ABSTAIN")
        self.assertFalse(result.executed)
        self.assertTrue(any("news:invalid_or_unavailable" == reason
                            for reason in result.council.abstentions))

    def test_price_action_context_is_forwarded_but_abstains_as_correlated(self):
        flow = SimpleNamespace(signal="BUY_PRESSURE", volume_imbalance=D("0.8"),
            depth_imbalance=D("0.7"), reasons=(), observed_at_ms=self.now, trade_count=20)
        news = SimpleNamespace(status="not_available", accepted=(), aggregate_sentiment=0.0)
        forecast = SimpleNamespace(label="flat", probabilities=(0.2, 0.6, 0.2),
                                   trained_samples=500)
        candles = tuple(Candle.from_values(i, 10+i, 12+i, 8+i, 11+i, 10)
                        for i in range(1, 8))
        price_action = build_multi_timeframe_price_action_context(
            (TimeframeInput("1m", 1, candles),),
            as_of_time_ms=8, left_bars=1, right_bars=1,
        )
        result = self.bridge.evaluate_specialists(
            flow, news, forecast, self.book, now_ms=self.now,
            price_action_report=price_action,
        )
        self.assertFalse(result.executed)
        self.assertIn("price_action:invalid_or_unavailable", result.council.abstentions)

    def test_conflicted_news_lineage_forces_council_abstention(self):
        flow = SimpleNamespace(signal="BUY_PRESSURE", volume_imbalance=D("0.8"),
            depth_imbalance=D("0.7"), reasons=(), observed_at_ms=self.now, trade_count=20)
        accepted = (
            ValidatedNews("a", "https://a.example/story", self.now-1000, 1.0,
                          "a"*64, 0.8, "positive", 0.9),
            ValidatedNews("b", "https://b.example/story", self.now-2000, 1.0,
                          "b"*64, 0.7, "positive", 0.8),
        )
        analysis = NewsReport(accepted, (), 0.75, "validated_news_available")
        lineage = StoryLineage("story-1", 2, ("a", "b"),
            ("https://a.example/story", "https://b.example/story"),
            ("correction",), True, "manual review required")
        news = NewsPipelineReport(NewsIngestionReport((), 2, (), 0),
                                  analysis, False, (lineage,))
        forecast = SimpleNamespace(label="up", probabilities=(0.05, 0.10, 0.85),
                                   trained_samples=500)
        result = self.bridge.evaluate_specialists(flow, news, forecast, self.book,
                                                   now_ms=self.now, execute=True)
        self.assertEqual(result.council.action, "ABSTAIN")
        self.assertFalse(result.executed)

    def test_stale_agent_evidence_abstains_without_execution(self):
        stale = [AgentEvidence(x.name,x.direction,x.score,x.reliability,
                               self.now-100000,x.evidence_count) for x in self.evidence]
        result = self.bridge.evaluate(stale,self.book,now_ms=self.now,execute=True)
        self.assertEqual(result.council.action,"ABSTAIN")
        self.assertFalse(result.executed)


    def test_market_state_gate_requires_fresh_normal_regime(self):
        observation = MarketStateObservation(
            1, self.now, "NORMAL", D("0.12"), "BID_DEPTH_DOMINANT",
            4, D("0.80"), "BID_DEPTH_DOMINANT",
            "PERSISTENT_BID_DEPTH_DOMINANCE", ()
        )
        report = MarketStateReport(
            "BTCIRT", (observation,), (), {"PERSISTENT_BID_DEPTH_DOMINANCE": 1}, 1, 0
        )
        self.assertIsNone(self.bridge._market_state_gate_reason(report, self.now))
        self.assertEqual(
            self.bridge._market_state_gate_reason(None, self.now),
            "market_state_missing_or_unverified"
        )

    def test_market_state_gate_blocks_stress_and_stale_reports(self):
        stress = MarketStateObservation(
            1, self.now, "THIN_BOOK", D("0.12"), "BID_DEPTH_DOMINANT",
            4, D("0.80"), "BID_DEPTH_DOMINANT", "LIQUIDITY_STRESS", ()
        )
        stress_report = MarketStateReport("BTCIRT", (stress,), (), {"LIQUIDITY_STRESS": 1}, 0, 0)
        self.assertEqual(
            self.bridge._market_state_gate_reason(stress_report, self.now),
            "market_state_risk_gate_abstained"
        )
        normal_old = MarketStateObservation(
            1, self.now - 20000, "NORMAL", D("0.12"), "BID_DEPTH_DOMINANT",
            4, D("0.80"), "BID_DEPTH_DOMINANT",
            "PERSISTENT_BID_DEPTH_DOMINANCE", ()
        )
        stale_report = MarketStateReport(
            "BTCIRT", (normal_old,), (), {"PERSISTENT_BID_DEPTH_DOMINANCE": 1}, 1, 0
        )
        self.assertEqual(
            self.bridge._market_state_gate_reason(stale_report, self.now),
            "market_state_stale"
        )



if __name__ == "__main__":
    unittest.main()
