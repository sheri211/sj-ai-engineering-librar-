import unittest
from decimal import Decimal as D

from sj_trader.backtest import BacktestConfig
from sj_trader.dataset import HistoricalDatasetManifest
from sj_trader.indicators import Candle
from sj_trader.cost_sensitivity import evaluate_cost_sensitivity
from sj_trader.research import ResearchError


class CostSensitivityTests(unittest.TestCase):
    def setUp(self):
        self.candles = tuple(
            Candle.from_values(i * 1000, D(str(100 + i)), D(str(102 + i)),
                               D(str(98 + i)), D(str(100 + i)), D("1"))
            for i in range(1, 41)
        )
        self.config = BacktestConfig(D("10000"), 1000, D("10"), D("5"))
        self.manifest = HistoricalDatasetManifest(
            "nobitex", "BTCIRT", 1000, 1000, 41000, 42000,
            "/market/udf/history", 10, 40, 40, D("1"), (),
            "b" * 64, "complete")

    def test_cartesian_grid_includes_flat_and_buy_hold_costs(self):
        report = evaluate_cost_sensitivity(
            self.candles, {"NO_TRADE": lambda history: None},
            self.config, self.manifest,
            fee_levels_bps=("0", "10"), spread_levels_bps=("0", "20"),
            slippage_levels_bps=("0", "5"), training_bars=5,
            test_bars=5, minimum_folds=2, minimum_closed_trades=0)
        self.assertEqual(len(report.scenarios), 8)
        self.assertEqual(report.venue, "nobitex")
        self.assertEqual(report.symbol, "BTCIRT")
        self.assertFalse(report.assumptions_are_exchange_verified)
        first = report.scenarios[0]
        self.assertEqual(first.effective_round_trip_cost_bps, D("0"))
        self.assertEqual({row["strategy"] for row in first.strategy_results}, {"NO_TRADE"})
        self.assertEqual(first.strategy_results[0]["median_excess_vs_always_flat"], D("0"))
        self.assertEqual(len(report.break_even), 1)
        self.assertTrue(report.break_even[0]["found"])

    def test_invalid_negative_cost_level_rejected(self):
        with self.assertRaises(ResearchError):
            evaluate_cost_sensitivity(
                self.candles, {"NO_TRADE": lambda history: None},
                self.config, self.manifest,
                fee_levels_bps=("-1",), spread_levels_bps=("0",),
                slippage_levels_bps=("0",), training_bars=5,
                test_bars=5, minimum_folds=2, minimum_closed_trades=0)

    def test_float_and_boolean_cost_levels_are_rejected(self):
        for invalid in (0.1, True):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ResearchError):
                    evaluate_cost_sensitivity(
                        self.candles, {"NO_TRADE": lambda history: None},
                        self.config, self.manifest,
                        fee_levels_bps=(invalid,), spread_levels_bps=("0",),
                        slippage_levels_bps=("0",), training_bars=5,
                        test_bars=5, minimum_folds=2, minimum_closed_trades=0)

    def test_scenario_count_is_bounded(self):
        with self.assertRaises(ResearchError):
            evaluate_cost_sensitivity(
                self.candles, {"NO_TRADE": lambda history: None},
                self.config, self.manifest,
                fee_levels_bps=("0", "1"), spread_levels_bps=("0", "1"),
                slippage_levels_bps=("0", "1"), training_bars=5,
                test_bars=5, minimum_folds=2, minimum_closed_trades=0,
                maximum_scenarios=7)

    def test_always_flat_name_is_reserved(self):
        with self.assertRaises(ResearchError):
            evaluate_cost_sensitivity(
                self.candles, {"ALWAYS_FLAT": lambda history: None},
                self.config, self.manifest,
                fee_levels_bps=("0",), spread_levels_bps=("0",),
                slippage_levels_bps=("0",), training_bars=5,
                test_bars=5, minimum_folds=2, minimum_closed_trades=0)


if __name__ == "__main__":
    unittest.main()
