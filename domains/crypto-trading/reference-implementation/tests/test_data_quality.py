import unittest
from decimal import Decimal as D

from sj_trader.candles import AggregatedCandle
from sj_trader.data_quality import inspect_candles, inspect_trades
from sj_trader.indicators import Candle
from sj_trader.market_data import PublicTrade


class TradeQualityTests(unittest.TestCase):
    def test_detects_stale_out_of_order_and_duplicate_candidates_without_removing(self):
        rows = [
            PublicTrade(1000, D("10"), D("1"), "buy"),
            PublicTrade(900, D("10"), D("1"), "buy"),
            PublicTrade(900, D("10"), D("1"), "buy"),
        ]
        report = inspect_trades(rows, received_at_ms=200000, max_age_ms=1000)
        codes = [issue.code for issue in report.issues]
        self.assertIn("stale_trade", codes)
        self.assertIn("out_of_order", codes)
        self.assertIn("duplicate_candidate", codes)
        self.assertEqual(report.row_count, 3)
        self.assertTrue(report.is_acceptable)  # warnings do not silently discard rows

    def test_flags_future_timestamp_as_error(self):
        report = inspect_trades(
            [PublicTrade(20000, D("10"), D("0"), "sell")],
            received_at_ms=10000,
        )
        self.assertFalse(report.is_acceptable)
        self.assertIn("future_trade", [x.code for x in report.issues])

    def test_rejects_non_finite_decimal_values(self):
        report = inspect_trades(
            [PublicTrade(10000, D("NaN"), D("1"), "buy")],
            received_at_ms=10000,
        )
        self.assertFalse(report.is_acceptable)
        self.assertIn("invalid_numeric", [x.code for x in report.issues])

    def test_empty_batch_is_valid_but_not_invented(self):
        report = inspect_trades([], received_at_ms=10000)
        self.assertEqual(report.row_count, 0)
        self.assertEqual(report.issues, ())


class CandleQualityTests(unittest.TestCase):
    def candle(self, start, close="10"):
        c = Candle(start, D("10"), max(D("10"), D(close)),
                   min(D("10"), D(close)), D(close), D("1"))
        return AggregatedCandle(c, 1000, 1, True)

    def test_reports_gap_without_claiming_data_loss(self):
        report = inspect_candles(
            [self.candle(1000), self.candle(2000), self.candle(5000)],
            interval_ms=1000,
        )
        self.assertEqual(report.gaps, ((3000, 5000),))
        self.assertIn("timestamp_gap", [x.code for x in report.issues])
        self.assertTrue(report.is_acceptable)

    def test_rejects_non_increasing_starts(self):
        report = inspect_candles(
            [self.candle(1000), self.candle(1000)],
            interval_ms=1000,
        )
        self.assertFalse(report.is_acceptable)
        self.assertIn("non_increasing_candle_time",
                      [x.code for x in report.issues])

    def test_rejects_non_finite_candle_values(self):
        bad = AggregatedCandle(
            Candle(1000, D("NaN"), D("11"), D("9"), D("10"), D("1")),
            1000, 1, True
        )
        report = inspect_candles([bad], interval_ms=1000)
        self.assertFalse(report.is_acceptable)
        self.assertIn("invalid_candle_numeric", [x.code for x in report.issues])

    def test_rejects_wrong_interval(self):
        report = inspect_candles([self.candle(1000)], interval_ms=2000)
        self.assertFalse(report.is_acceptable)
        self.assertIn("interval_mismatch", [x.code for x in report.issues])


if __name__ == "__main__":
    unittest.main()
