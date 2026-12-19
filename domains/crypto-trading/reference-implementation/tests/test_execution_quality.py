import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from sj_trader.market_data import parse_order_book
from sj_trader.storage import NobitexMarketStore
from sj_trader.execution_quality import (
    ExecutionQualityError, measure_request_latency, measure_top_of_book_spread,
)

class ExecutionQualityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = NobitexMarketStore(Path(self.tmp.name) / "market.sqlite3")
    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()
    def save(self, captured, duration, bid="99", ask="101"):
        payload = ('{"status":"ok","lastUpdate":%d,"lastTradePrice":"100",'
                   '"bids":[["%s","2"]],"asks":[["%s","3"]]}' % (captured - 1, bid, ask)).encode()
        book = parse_order_book("BTCIRT", payload)
        self.store.store_orderbook_snapshot(book=book, raw_payload=payload,
            captured_at_ms=captured, request_started_at_ms=captured - duration)
    def test_latency_profile_uses_only_positive_consistent_measured_durations(self):
        self.save(1100, 10); self.save(1200, 20); self.save(1300, 0)
        profile = measure_request_latency(self.store, symbol="BTCIRT",
            start_ms=1000, end_ms=1400, minimum_samples=2)
        self.assertEqual((profile.requested_samples, profile.measured_samples, profile.unknown_samples), (3, 2, 1))
        self.assertEqual((profile.median_ms, profile.p95_ms, profile.maximum_ms), (10, 20, 20))
        self.assertTrue(profile.calibration_sufficient)
        self.assertFalse(profile.one_way_network_latency_measured)
    def test_latency_insufficient_samples_never_claims_calibration(self):
        self.save(1100, 8)
        profile = measure_request_latency(self.store, symbol="BTCIRT",
            start_ms=1000, end_ms=1200, minimum_samples=30)
        self.assertFalse(profile.calibration_sufficient)
        self.assertEqual(profile.p99_ms, 8)
    def test_spread_profile_uses_best_visible_bid_ask(self):
        self.save(1100, 10, bid="99", ask="101")
        profile = measure_top_of_book_spread(self.store, symbol="BTCIRT",
            start_ms=1000, end_ms=1200)
        self.assertEqual(profile.valid_snapshots, 1)
        self.assertEqual(profile.median_spread_bps, Decimal("200"))
        self.assertEqual(profile.invalid_snapshots, 0)
    def test_invalid_ranges_and_sample_threshold_rejected(self):
        with self.assertRaises(ExecutionQualityError):
            measure_request_latency(self.store, symbol="BTCIRT", start_ms=2000, end_ms=1000)
        with self.assertRaises(ExecutionQualityError):
            measure_request_latency(self.store, symbol="BTCIRT", start_ms=1000, end_ms=2000, minimum_samples=0)

if __name__ == "__main__":
    unittest.main()
