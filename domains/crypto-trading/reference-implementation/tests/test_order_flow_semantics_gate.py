import unittest
from decimal import Decimal
from sj_trader.market_data import parse_order_book, PublicTrade
from sj_trader.order_flow_agent import OrderFlowAgent
from sj_trader.agent_adapters import order_flow_evidence


class OrderFlowSemanticsGateTests(unittest.TestCase):
    def test_unverified_trade_type_never_creates_directional_pressure(self):
        book=parse_order_book("BTCIRT",{
            "status":"ok","lastUpdate":1000,"lastTradePrice":"100",
            "bids":[["99","10"],["98","9"]],
            "asks":[["101","1"],["102","1"]],
        })
        trades=(
            PublicTrade(1000,Decimal("100"),Decimal("8"),"buy"),
            PublicTrade(1000,Decimal("100"),Decimal("2"),"sell"),
        )
        report=OrderFlowAgent().analyze(book,trades,now_ms=1000)
        self.assertEqual(report.signal,"NEUTRAL")
        self.assertFalse(report.trade_side_semantics_verified)
        self.assertIn("trade_type_side_semantics_unverified",report.reasons)
        evidence=order_flow_evidence(report,reliability="1")
        self.assertEqual(evidence.reliability,Decimal(0))
        self.assertEqual(evidence.status,"unverified_trade_side_semantics")

    def test_static_depth_imbalance_remains_available_as_diagnostic(self):
        book=parse_order_book("BTCIRT",{
            "status":"ok","lastUpdate":1000,"lastTradePrice":"100",
            "bids":[["99","10"]],"asks":[["101","1"]],
        })
        trades=(PublicTrade(1000,Decimal("100"),Decimal("1"),"buy"),)
        report=OrderFlowAgent().analyze(book,trades,now_ms=1000)
        self.assertGreater(report.depth_imbalance,0)
        self.assertEqual(report.signal,"NEUTRAL")


if __name__=="__main__":
    unittest.main()
