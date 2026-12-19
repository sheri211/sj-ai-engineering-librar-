import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from sj_trader.market_data import parse_order_book
from sj_trader.storage import NobitexMarketStore
from sj_trader.depth_profile import DepthProfileError, evaluate_depth_size_profile


class DepthProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = NobitexMarketStore(Path(self.tmp.name) / "market.sqlite3")
    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()
    def save(self, captured, bid_qty="1", ask_qty="1"):
        payload = ('{"status":"ok","lastUpdate":%d,"lastTradePrice":"100",'
                   '"bids":[["99","%s"]],"asks":[["101","%s"]]}'
                   % (captured - 1, bid_qty, ask_qty)).encode()
        book = parse_order_book("BTCIRT", payload)
        self.store.store_orderbook_snapshot(book=book, raw_payload=payload,
            captured_at_ms=captured, request_started_at_ms=captured - 10)
    def test_size_profile_reports_full_and_partial_depth_separately(self):
        self.save(1100, "1", "1")
        self.save(1200, "3", "3")
        report = evaluate_depth_size_profile(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=1300,
            base_quantities=(Decimal("2"),),
        )
        self.assertEqual(report.snapshot_count, 2)
        buy_small, buy_large, sell_small, sell_large = report.results
        self.assertEqual((buy_small.side, buy_small.fully_filled, buy_small.partial), ("buy", 1, 1))
        self.assertEqual((buy_large.fully_filled, buy_large.partial), (1, 1))
        self.assertEqual((sell_small.side, sell_small.fully_filled, sell_small.partial), ("sell", 1, 1))
        self.assertTrue(report.hypothetical_only)
        self.assertFalse(report.actual_fills_verified)
    def test_stale_exchange_book_is_counted_not_priced(self):
        payload = b'{"status":"ok","lastUpdate":1,"lastTradePrice":"100","bids":[["99","2"]],"asks":[["101","2"]]}'
        book = parse_order_book("BTCIRT", payload)
        self.store.store_orderbook_snapshot(book=book, raw_payload=payload,
            captured_at_ms=2000, request_started_at_ms=1990)
        report = evaluate_depth_size_profile(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=3000,
            base_quantities=(Decimal("1"),), maximum_exchange_age_ms=100,
        )
        self.assertEqual(report.results[0].stale, 1)
        self.assertIsNone(report.results[0].median_shortfall_bps)
    def test_invalid_sizes_and_duplicate_sizes_rejected(self):
        for sizes in ((), (Decimal("0"),), (Decimal("1"), Decimal("1")), (1.0,)):
            with self.subTest(sizes=sizes), self.assertRaises(DepthProfileError):
                evaluate_depth_size_profile(
                    self.store, symbol="BTCIRT", start_ms=1000, end_ms=2000,
                    base_quantities=sizes,
                )
    def test_empty_window_has_zero_coverage_not_fake_samples(self):
        report = evaluate_depth_size_profile(
            self.store, symbol="BTCIRT", start_ms=1000, end_ms=2000,
            base_quantities=(Decimal("0.001"),),
        )
        self.assertEqual(report.snapshot_count, 0)
        self.assertEqual(report.results[0].full_fill_coverage, Decimal(0))
        self.assertIsNone(report.results[0].p95_shortfall_bps)


if __name__ == "__main__":
    unittest.main()
