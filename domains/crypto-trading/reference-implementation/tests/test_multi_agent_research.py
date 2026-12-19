import unittest
from decimal import Decimal as D
from sj_trader.market_data import OrderBook,BookLevel,PublicTrade
from sj_trader.order_flow_agent import OrderFlowAgent
from sj_trader.news_agent import NewsItem,NewsIntelligenceAgent
from sj_trader.meta_agent import AgentEvidence,MetaAgent
from sj_trader.model_drift import DriftObservation,ModelDriftMonitor

class ResearchAgentTests(unittest.TestCase):
    def test_order_flow_abstains_until_trade_side_semantics_are_verified(self):
        now=1766000000000
        book=OrderBook("BTCIRT",now,D("100"),(BookLevel(D("99"),D("8")),),(BookLevel(D("101"),D("2")),))
        trades=(PublicTrade(now,D("100"),D("3"),"buy"),PublicTrade(now,D("100"),D("1"),"sell"))
        result=OrderFlowAgent().analyze(book,trades,now_ms=now)
        self.assertEqual(result.signal,"NEUTRAL")
        self.assertEqual(result.volume_imbalance,D("0.5"))
        self.assertFalse(result.trade_side_semantics_verified)
        self.assertIn("trade_type_side_semantics_unverified",result.reasons)

    def test_news_rejects_untrusted_domain_and_accepts_fresh_verified_source(self):
        now="2026-12-19T00:00:00+00:00"
        agent=NewsIntelligenceAgent({"example.com":0.8})
        items=[NewsItem("https://example.com/a","Market growth","2026-12-18T23:55:00+00:00",now,"trusted","growth adoption"),
               NewsItem("https://evil.test/a","Crash","2026-12-18T23:55:00+00:00",now,"bad","crash")]
        report=agent.analyze(items,now_ms=1797638400000)
        self.assertEqual(len(report.accepted),1)
        self.assertEqual(report.rejected[0][1],"unapproved_source_domain")

    def test_meta_agent_abstains_when_evidence_disagrees(self):
        now=1766000000000
        council=MetaAgent({"technical":"1","flow":"1","ml":"1"},min_agents=3,min_confidence="0.2",min_agreement="0.7",trusted_independence_groups=("chart_feed","exchange_flow","independent_model_data"))
        evidence=[AgentEvidence("technical","bullish",D("0.9"),D("1"),now,10,provenance_verified=True,independence_group="chart_feed",evidence_fingerprint="chart-1"),
                  AgentEvidence("flow","bearish",D("0.8"),D("1"),now,10,provenance_verified=True,independence_group="exchange_flow",evidence_fingerprint="flow-1"),
                  AgentEvidence("ml","bullish",D("0.7"),D("1"),now,10,provenance_verified=True,independence_group="independent_model_data",evidence_fingerprint="ml-1")]
        self.assertEqual(council.evaluate(evidence,now_ms=now).action,"ABSTAIN")

    def test_meta_agent_abstains_on_non_finite_evidence(self):
        now=1766000000000
        council=MetaAgent({"a":"1","b":"1","c":"1"},min_agents=3,trusted_independence_groups=("source-a","source-b","source-c"))
        evidence=[AgentEvidence("a","bullish",D("NaN"),D("1"),now,1,provenance_verified=True,independence_group="source-a",evidence_fingerprint="a-1"),
                  AgentEvidence("b","bullish",D("0.8"),D("1"),now,1,provenance_verified=True,independence_group="source-b",evidence_fingerprint="b-1"),
                  AgentEvidence("c","bullish",D("0.8"),D("1"),now,1,provenance_verified=True,independence_group="source-c",evidence_fingerprint="c-1")]
        result=council.evaluate(evidence,now_ms=now)
        self.assertEqual(result.action,"ABSTAIN")
        self.assertIn("a:invalid_evidence",result.abstentions)


    def test_meta_agent_rejects_unverified_provenance(self):
        now=1766000000000
        council=MetaAgent({"a":"1","b":"1","c":"1"},min_agents=3,trusted_independence_groups=("same-feed","third-feed"))
        evidence=[AgentEvidence(n,"bullish",D("0.9"),D("1"),now,5) for n in ("a","b","c")]
        result=council.evaluate(evidence,now_ms=now)
        self.assertEqual(result.action,"ABSTAIN")
        self.assertEqual(sum(reason.endswith(":unverified_provenance") for reason in result.abstentions),3)

    def test_meta_agent_counts_one_vote_per_source_group(self):
        now=1766000000000
        council=MetaAgent({"a":"1","b":"1","c":"1"},min_agents=3,trusted_independence_groups=("same-feed","third-feed"))
        evidence=[
            AgentEvidence("a","bullish",D("0.9"),D("1"),now,5,provenance_verified=True,independence_group="same-feed",evidence_fingerprint="x"),
            AgentEvidence("b","bullish",D("0.9"),D("1"),now,5,provenance_verified=True,independence_group="same-feed",evidence_fingerprint="y"),
            AgentEvidence("c","bullish",D("0.9"),D("1"),now,5,provenance_verified=True,independence_group="third-feed",evidence_fingerprint="z"),
        ]
        result=council.evaluate(evidence,now_ms=now)
        self.assertEqual(result.action,"ABSTAIN")
        self.assertIn("a:correlated_source_group",result.abstentions)
        self.assertIn("b:correlated_source_group",result.abstentions)


    def test_meta_agent_rejects_provenance_group_not_in_trust_registry(self):
        now=1766000000000
        council=MetaAgent({"a":"1","b":"1","c":"1"},min_agents=3,
                          trusted_independence_groups=("approved-source",))
        evidence=[
            AgentEvidence("a","bullish",D("0.9"),D("1"),now,5,provenance_verified=True,independence_group="unapproved-source",evidence_fingerprint="a"),
            AgentEvidence("b","bullish",D("0.9"),D("1"),now,5,provenance_verified=True,independence_group="approved-source",evidence_fingerprint="b"),
            AgentEvidence("c","bullish",D("0.9"),D("1"),now,5,provenance_verified=True,independence_group="another-unapproved",evidence_fingerprint="c"),
        ]
        result=council.evaluate(evidence,now_ms=now)
        self.assertEqual(result.action,"ABSTAIN")
        self.assertIn("a:untrusted_independence_group",result.abstentions)
        self.assertIn("c:untrusted_independence_group",result.abstentions)

    def test_drift_monitor_detects_accuracy_collapse(self):
        monitor=ModelDriftMonitor(min_window=20,accuracy_drop_limit=0.1)
        for i in range(20): monitor.add_reference(DriftObservation(i+1,(0.9,0.05,0.05),0,(float(i),)))
        report=None
        for i in range(20): report=monitor.add_observation(DriftObservation(100+i,(0.05,0.9,0.05),0,(float(i+100),)))
        self.assertEqual(report.status,"drift_detected")
        self.assertIn("out_of_sample_accuracy_drop",report.alerts)

if __name__=="__main__": unittest.main()