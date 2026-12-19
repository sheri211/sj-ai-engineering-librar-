import unittest
from decimal import Decimal as D

from sj_trader.backtest import BacktestResult, EquityPoint, BacktestError
from sj_trader.monte_carlo import moving_block_bootstrap


def sample_result():
    equities = (D("1010"), D("1000"), D("1030"), D("1020"), D("1040"))
    points = tuple(
        EquityPoint(
            timestamp_ms=(index + 1) * 60_000,
            quote_balance=value,
            base_quantity=D("0"),
            mark_price=D("100"),
            equity=value,
        )
        for index, value in enumerate(equities)
    )
    return BacktestResult(
        fills=(),
        rejections=(),
        equity_curve=points,
        initial_equity=D("1000"),
        final_equity=equities[-1],
        total_return=equities[-1] / D("1000") - D("1"),
        max_drawdown=D("10") / D("1010"),
    )


class MonteCarloTests(unittest.TestCase):
    def test_bootstrap_is_reproducible_and_reports_uncertainty(self):
        result = sample_result()
        first = moving_block_bootstrap(result, iterations=500, block_size=2, seed=7)
        second = moving_block_bootstrap(result, iterations=500, block_size=2, seed=7)
        self.assertEqual(first, second)
        self.assertEqual(first.observations, 5)
        self.assertEqual(first.iterations, 500)
        self.assertGreaterEqual(first.probability_of_loss, D("0"))
        self.assertLessEqual(first.probability_of_loss, D("1"))
        self.assertLessEqual(first.terminal_return_p05, first.terminal_return_median)
        self.assertLessEqual(first.terminal_return_median, first.terminal_return_p95)
        self.assertTrue(first.hypothetical_only)
        self.assertFalse(first.live_profitability_verified)

    def test_invalid_parameters_rejected(self):
        result = sample_result()
        for kwargs in (
            {"iterations": True},
            {"iterations": 99},
            {"iterations": 50001},
            {"block_size": 0},
            {"block_size": 6},
            {"seed": True},
            {"seed": -1},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(BacktestError):
                    moving_block_bootstrap(result, **kwargs)

    def test_inconsistent_result_rejected(self):
        result = sample_result()
        broken = BacktestResult(
            result.fills, result.rejections, result.equity_curve,
            result.initial_equity, D("999"), result.total_return,
            result.max_drawdown,
        )
        with self.assertRaises(BacktestError):
            moving_block_bootstrap(broken, iterations=100, block_size=2)


if __name__ == "__main__":
    unittest.main()
