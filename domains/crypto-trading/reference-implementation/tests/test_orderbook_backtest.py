import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from types import SimpleNamespace

from sj_trader.backtest import BacktestFill, BacktestResult, EquityPoint, RejectedSignal, SignalSide
from sj_trader.market_data import parse_order_book
from sj_trader.orderbook_backtest import evaluate_orderbook_backtest_diagnostics
from sj_trader.storage import NobitexMarketStore


class OrderBookBacktestBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = NobitexMarketStore(Path(self.temp.name) / "bridge.sqlite3")
        payload = (
            b'{"status":"ok","lastUpdate":10000,"lastTradePrice":"100",'
            b'"bids":[["99","2"]],"asks":[["101","2"]]}'
        )
        book = parse_order_book("BTCIRT", payload)
        self.store.store_orderbook_snapshot(
            book=book, raw_payload=payload, captured_at_ms=10100
        )

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_maps_only_accepted_fills_and_reports_missing_snapshot_coverage(self):
        fill = BacktestFill(
            decision_time_ms=10500,
            execution_time_ms=11000,
            side=SignalSide.BUY,
            quantity=D("1"),
            execution_price=D("101"),
            fee_quote=D("0"),
        )
        result = BacktestResult(
            fills=(fill,), rejections=(),
            equity_curve=(EquityPoint(12000, D("100"), D("1"), D("100"), D("200")),),
            initial_equity=D("100"), final_equity=D("200"),
            total_return=D("1"), max_drawdown=D("0"),
        )
        fold = SimpleNamespace(fold_number=1, result=result)
        evaluation = SimpleNamespace(name="TEST", walk_forward=SimpleNamespace(folds=(fold,)))
        ranking = SimpleNamespace(symbol="BTCIRT", evaluations=(evaluation,))
        report = evaluate_orderbook_backtest_diagnostics(self.store, ranking)
        row = report.strategies[0]
        self.assertEqual(row.requested_fills, 1)
        self.assertEqual(row.fully_filled, 1)
        self.assertEqual(row.full_fill_coverage, D("1"))
        self.assertTrue(report.hypothetical_only)
        self.assertFalse(report.actual_fills_verified)
        self.assertIn("do not", report.interpretation)
        self.assertIn("strategy PnL", report.interpretation)

    def test_rejected_execution_attempts_are_replayed_separately(self):
        rejected = RejectedSignal(
            decision_time_ms=10500, reason="insufficient_quote_balance",
            side=SignalSide.BUY, quantity=D("1"), execution_time_ms=11000,
            stage="execution",
        )
        result = BacktestResult(
            fills=(), rejections=(rejected,), equity_curve=(),
            initial_equity=D("100"), final_equity=D("100"),
            total_return=D("0"), max_drawdown=D("0"),
        )
        fold = SimpleNamespace(fold_number=1, result=result)
        evaluation = SimpleNamespace(name="TEST", walk_forward=SimpleNamespace(folds=(fold,)))
        ranking = SimpleNamespace(symbol="BTCIRT", evaluations=(evaluation,))
        report = evaluate_orderbook_backtest_diagnostics(self.store, ranking)
        row = report.strategies[0]
        self.assertEqual(row.requested_fills, 0)
        self.assertEqual(row.rejected_signal_count, 1)
        self.assertEqual(row.rejected_execution_attempts, 1)
        self.assertEqual(row.rejected_depth_full, 1)
        self.assertEqual(row.rejected_without_execution_time, 0)

    def test_scheduling_rejections_are_counted_but_not_replayed(self):
        rejected = RejectedSignal(
            decision_time_ms=10500, reason="next_candle_gap",
            side=SignalSide.BUY, quantity=D("1"), execution_time_ms=None,
            stage="scheduling",
        )
        result = BacktestResult(
            fills=(), rejections=(rejected,), equity_curve=(),
            initial_equity=D("100"), final_equity=D("100"),
            total_return=D("0"), max_drawdown=D("0"),
        )
        fold = SimpleNamespace(fold_number=1, result=result)
        evaluation = SimpleNamespace(name="TEST", walk_forward=SimpleNamespace(folds=(fold,)))
        ranking = SimpleNamespace(symbol="BTCIRT", evaluations=(evaluation,))
        report = evaluate_orderbook_backtest_diagnostics(self.store, ranking)
        row = report.strategies[0]
        self.assertEqual(row.rejected_signal_count, 1)
        self.assertEqual(row.rejected_execution_attempts, 0)
        self.assertEqual(row.rejected_without_execution_time, 1)

    def test_empty_fill_fold_does_not_invent_depth_coverage(self):
        result = BacktestResult(
            fills=(), rejections=(), equity_curve=(),
            initial_equity=D("100"), final_equity=D("100"),
            total_return=D("0"), max_drawdown=D("0"),
        )
        evaluation = SimpleNamespace(
            name="FLAT",
            walk_forward=SimpleNamespace(folds=(SimpleNamespace(fold_number=1, result=result),)),
        )
        ranking = SimpleNamespace(symbol="BTCIRT", evaluations=(evaluation,))
        report = evaluate_orderbook_backtest_diagnostics(self.store, ranking)
        row = report.strategies[0]
        self.assertEqual(row.requested_fills, 0)
        self.assertEqual(row.full_fill_coverage, D("0"))
        self.assertIsNone(row.median_shortfall_bps)


if __name__ == "__main__":
    unittest.main()
