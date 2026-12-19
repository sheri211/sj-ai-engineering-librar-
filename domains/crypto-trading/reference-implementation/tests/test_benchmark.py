import unittest
from dataclasses import replace
from decimal import Decimal as D

from sj_trader.indicators import Candle
from sj_trader.backtest import BacktestConfig
from sj_trader.benchmark import run_buy_and_hold, compare_to_buy_and_hold
from sj_trader.performance import calculate_performance


class BenchmarkTests(unittest.TestCase):
    def candles(self):
        return [
            Candle.from_values(i * 1000 + 1000, D(str(p)), D(str(p + 1)),
                               D(str(p - 1)), D(str(p)), D("1"))
            for i, p in enumerate([100, 110, 120])
        ]

    def test_buys_once_with_fee_and_marks_to_market(self):
        cs = self.candles()
        cfg = BacktestConfig(D("1000"), 1000, D("10"), D("5"))
        result = run_buy_and_hold(cs, cfg)
        self.assertEqual(len(result.fills), 1)
        self.assertEqual(result.fills[0].execution_time_ms, 2000)
        self.assertEqual(result.fills[0].side.value, "buy")
        self.assertEqual(result.equity_curve[0].equity, result.initial_equity)
        self.assertEqual(result.equity_curve[0].base_quantity, D("0"))
        self.assertEqual(len(result.equity_curve), len(cs))
        self.assertEqual(result.rejections, ())
        performance = calculate_performance(result)
        self.assertEqual(performance.realized_pnl, D("0"))
        self.assertGreater(result.final_equity, result.initial_equity)

    def test_spread_is_included_in_initial_buy_execution(self):
        cs = [
            Candle.from_values(i * 1000 + 1000, D("100"), D("101"),
                               D("99"), D("100"), D("1"))
            for i in range(2)
        ]
        cfg = BacktestConfig(D("1000"), 1000, D("0"), D("0"), D("200"))
        result = run_buy_and_hold(cs, cfg)
        self.assertEqual(result.fills[0].execution_price, D("101"))

    def test_requires_contiguous_candles(self):
        cs = [
            Candle.from_values(t, D("100"), D("101"), D("99"), D("100"), D("1"))
            for t in (1000, 3000)
        ]
        with self.assertRaises(ValueError):
            run_buy_and_hold(cs, BacktestConfig(D("1000"), 1000))

    def test_comparison_requires_exact_timestamp_alignment(self):
        cs = self.candles()
        cfg = BacktestConfig(D("1000"), 1000)
        baseline = run_buy_and_hold(cs, cfg)
        altered_curve = list(baseline.equity_curve)
        altered_curve[-1] = replace(
            altered_curve[-1], timestamp_ms=altered_curve[-1].timestamp_ms + 1000
        )
        mismatched = replace(baseline, equity_curve=tuple(altered_curve))
        with self.assertRaisesRegex(ValueError, "timestamps"):
            compare_to_buy_and_hold(cs, mismatched, cfg)

    def test_comparison_rejects_empty_strategy_curve(self):
        cs = self.candles()
        cfg = BacktestConfig(D("1000"), 1000)
        baseline = run_buy_and_hold(cs, cfg)
        empty = replace(baseline, equity_curve=())
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            compare_to_buy_and_hold(cs, empty, cfg)


if __name__ == "__main__":
    unittest.main()
