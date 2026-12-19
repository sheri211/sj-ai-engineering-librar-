import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from sj_trader.market_data import parse_order_book
from sj_trader.storage import NobitexMarketStore
from sj_trader.market_state import evaluate_market_state, MarketStateError


class MarketStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = NobitexMarketStore(Path(self.tmp.name) / "db.sqlite3")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def add(self, captured, bid_qty="20", ask_qty="5", spread="2"):
        half = Decimal(spread) / Decimal(2)
        bid, ask = Decimal("100") - half, Decimal("100") + half
        payload = (
            '{"status":"ok","lastUpdate":%d,"lastTradePrice":"100",'
            '"bids":[["%s","%s"],["%s","%s"]],'
            '"asks":[["%s","%s"],["%s","%s"]]}'
            % (captured - 10, bid, bid_qty, bid - 1, bid_qty,
               ask, ask_qty, ask + 1, ask_qty)
        ).encode()
        book = parse_order_book("BTCIRT", payload)
        self.store.store_orderbook_snapshot(
            book=book, raw_payload=payload, captured_at_ms=captured,
            request_started_at_ms=captured - 5)

    def test_persistent_displayed_bid_depth_is_not_called_trade_flow(self):
        for i in range(8):
            self.add(1000 + i * 1000)
        report = evaluate_market_state(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=9000,
            imbalance_window=5, minimum_directional_samples=4,
            persistence_threshold="0.8", minimum_abs_imbalance="0.1",
            maximum_snapshot_gap_ms=2000, maximum_exchange_age_ms=100,
            baseline_window=10, minimum_baseline=2)
        last = report.observations[-1]
        self.assertEqual(last.imbalance_direction, "BID_DEPTH_DOMINANT")
        self.assertEqual(last.persistent_direction, "BID_DEPTH_DOMINANT")
        self.assertEqual(last.composite_state, "PERSISTENT_BID_DEPTH_DOMINANCE")
        self.assertFalse(report.signed_trade_flow_verified)
        self.assertFalse(report.execution_authorized)

    def test_gap_resets_rolling_persistence(self):
        for i in range(4):
            self.add(1000 + i * 1000)
        self.add(10000)
        report = evaluate_market_state(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=11000,
            imbalance_window=4, minimum_directional_samples=3,
            maximum_snapshot_gap_ms=2000, maximum_exchange_age_ms=100,
            baseline_window=10, minimum_baseline=2)
        self.assertEqual(report.observations[-1].directional_samples, 1)
        self.assertIsNone(report.observations[-1].persistence_ratio)
        # The snapshot is valid, but the liquidity-regime classifier is
        # still warming up after the gap. Composite state therefore remains
        # UNKNOWN rather than implying a fully classified market condition.
        self.assertEqual(report.observations[-1].composite_state, "UNKNOWN")
        self.assertIn("snapshot_valid_but_liquidity_regime_not_classified",
                      report.observations[-1].reasons)

    def test_balanced_depth_does_not_create_directional_persistence(self):
        for i in range(7):
            self.add(1000 + i * 1000, bid_qty="10", ask_qty="10")
        report = evaluate_market_state(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=9000,
            imbalance_window=5, minimum_directional_samples=3,
            maximum_snapshot_gap_ms=2000, maximum_exchange_age_ms=100,
            baseline_window=10, minimum_baseline=3)
        self.assertIsNone(report.observations[-1].persistent_direction)
        self.assertEqual(report.observations[-1].composite_state,
                         "BALANCED_DISPLAYED_DEPTH")

    def test_depth_contraction_episode_is_preserved_when_thin_book_label_wins(self):
        for i in range(4):
            self.add(1000 + i * 1000, bid_qty="10", ask_qty="10")
        self.add(5000, bid_qty="4", ask_qty="4")
        report = evaluate_market_state(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=6000,
            maximum_snapshot_gap_ms=2000, maximum_exchange_age_ms=100,
            baseline_window=10, minimum_baseline=2,
            depth_contraction_threshold="0.40")
        self.assertEqual(len(report.liquidity_episodes), 1)
        self.assertEqual(report.liquidity_episodes[0].event_count, 1)
        self.assertLessEqual(report.liquidity_episodes[0].worst_depth_change_ratio,
                             Decimal("-0.40"))
        self.assertEqual(report.observations[-1].composite_state, "LIQUIDITY_STRESS")

    def test_configuration_rejects_bad_thresholds(self):
        with self.assertRaises(MarketStateError):
            evaluate_market_state(
                self.store, symbol="BTCIRT", start_ms=1000, end_ms=2000,
                persistence_threshold="1.1")

    def test_empty_range_is_empty(self):
        report = evaluate_market_state(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=2000)
        self.assertEqual(report.observations, ())
        self.assertEqual(report.liquidity_episodes, ())


if __name__ == "__main__":
    unittest.main()
