import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from sj_trader.market_data import parse_order_book
from sj_trader.storage import NobitexMarketStore
from sj_trader.liquidity_regime import evaluate_liquidity_regimes, LiquidityRegimeError


class LiquidityRegimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=NobitexMarketStore(Path(self.tmp.name)/"db.sqlite3")
    def tearDown(self):
        self.store.close(); self.tmp.cleanup()
    def add(self, captured, bid_qty="10", ask_qty="10", spread="2"):
        half=Decimal(spread)/Decimal(2)
        bid=Decimal("100")-half; ask=Decimal("100")+half
        payload=(
            '{"status":"ok","lastUpdate":%d,"lastTradePrice":"100",'
            '"bids":[["%s","%s"],["%s","%s"]],'
            '"asks":[["%s","%s"],["%s","%s"]]}'
            % (captured-10,bid,bid_qty,bid-1,bid_qty,ask,ask_qty,ask+1,ask_qty)
        ).encode()
        book=parse_order_book("BTCIRT",payload)
        return self.store.store_orderbook_snapshot(book=book,raw_payload=payload,
            captured_at_ms=captured,request_started_at_ms=captured-5)
    def test_baseline_is_causal_and_depth_contraction_requires_close_captures(self):
        for i in range(7):
            self.add(1000+i*1000)
        self.add(8000,bid_qty="4",ask_qty="4")
        report=evaluate_liquidity_regimes(self.store,symbol="BTCIRT",
            start_ms=1000,end_ms=9000,baseline_window=5,minimum_baseline=3,
            maximum_snapshot_gap_ms=2000,maximum_exchange_age_ms=100)
        self.assertEqual(len(report.observations),8)
        self.assertEqual(report.observations[-1].regime,"DEPTH_CONTRACTION")
        self.assertLess(report.observations[-1].depth_change_ratio,Decimal("-0.4"))
        self.assertFalse(report.actual_cancellations_verified)
        self.assertFalse(report.predictive_edge_verified)
    def test_large_midpoint_move_prevents_false_withdrawal(self):
        self.add(1000); self.add(2000)
        payload=b'{"status":"ok","lastUpdate":2990,"lastTradePrice":"110","bids":[["109","4"],["108","4"]],"asks":[["111","4"],["112","4"]]}'
        book=parse_order_book("BTCIRT",payload)
        self.store.store_orderbook_snapshot(book=book,raw_payload=payload,
            captured_at_ms=3000,request_started_at_ms=2995)
        report=evaluate_liquidity_regimes(self.store,symbol="BTCIRT",
            start_ms=1000,end_ms=4000,baseline_window=5,minimum_baseline=2,
            maximum_snapshot_gap_ms=2000,maximum_exchange_age_ms=100)
        last=report.observations[-1]
        self.assertEqual(last.regime,"UNKNOWN")
        self.assertIsNone(last.depth_change_ratio)
        self.assertIn("midpoint_repricing_makes_depth_comparison_ambiguous",last.reasons)
    def test_snapshot_gap_breaks_consecutive_comparison(self):
        self.add(1000); self.add(5000,bid_qty="2",ask_qty="2")
        report=evaluate_liquidity_regimes(self.store,symbol="BTCIRT",
            start_ms=1000,end_ms=6000,maximum_snapshot_gap_ms=1000,
            maximum_exchange_age_ms=100,minimum_baseline=1,baseline_window=2)
        self.assertEqual(report.skipped_gaps,1)
        self.assertIsNone(report.observations[-1].depth_change_ratio)
    def test_invalid_configuration_rejected(self):
        self.add(1000)
        with self.assertRaises(LiquidityRegimeError):
            evaluate_liquidity_regimes(self.store,symbol="BTCIRT",
                start_ms=1000,end_ms=2000,depth_contraction_threshold="1.2")
    def test_empty_window_has_no_synthetic_observations(self):
        report=evaluate_liquidity_regimes(self.store,symbol="BTCIRT",
            start_ms=1000,end_ms=2000)
        self.assertEqual(report.observations,())
        self.assertEqual(report.depth_contraction_events,0)


if __name__=="__main__":
    unittest.main()
