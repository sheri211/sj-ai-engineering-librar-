import unittest
from decimal import Decimal as D
from sj_trader.reconciliation import (
    BalanceSnapshot, OrderSnapshot, TradeSnapshot, ReconciliationError, reconcile_snapshots,
)


class ReconciliationTests(unittest.TestCase):
    def test_equal_snapshots_are_consistent(self):
        balance = BalanceSnapshot("btc", D("0.5"), D("0.1"))
        order = OrderSnapshot("10", "client-10", "BTCIRT", "buy", "Active",
                              D("0.2"), D("0.1"), D("0.0001"))
        report = reconcile_snapshots([balance], [balance], [order], [order])
        self.assertTrue(report.consistent)
        self.assertEqual(report.differences, ())

    def test_balance_mismatch_is_critical(self):
        local = BalanceSnapshot("btc", D("0.5"), D("0"))
        remote = BalanceSnapshot("btc", D("0.4"), D("0"))
        report = reconcile_snapshots([local], [remote], [], [])
        self.assertFalse(report.consistent)
        self.assertEqual(report.differences[0].severity, "critical")

    def test_missing_remote_order_is_critical(self):
        order = OrderSnapshot("10", None, "BTCIRT", "buy", "Active",
                              D("0.2"), D("0"), D("0"))
        report = reconcile_snapshots([], [], [order], [])
        self.assertFalse(report.consistent)
        self.assertEqual(report.differences[0].category, "order_missing")


    def test_independent_trade_fill_and_fee_mismatch_is_detected(self):
        local = TradeSnapshot("trade-1", "order-1", "BTCIRT", "buy",
                              D("0.1"), D("100"), D("0.001"), 1000)
        remote = TradeSnapshot("trade-1", "order-1", "BTCIRT", "buy",
                               D("0.1"), D("100"), D("0.002"), 1000)
        report = reconcile_snapshots([], [], [], [],
                                     local_trades=[local], remote_trades=[remote])
        self.assertFalse(report.consistent)
        self.assertEqual(report.checked_trades, 1)
        self.assertEqual(report.differences[0].category, "trade_fee")
        self.assertEqual(report.differences[0].severity, "critical")

    def test_missing_remote_fill_is_critical(self):
        local = TradeSnapshot("trade-1", "order-1", "BTCIRT", "buy",
                              D("0.1"), D("100"), D("0.001"), 1000)
        report = reconcile_snapshots([], [], [], [], local_trades=[local])
        self.assertFalse(report.consistent)
        self.assertEqual(report.differences[0].category, "trade_missing")

    def test_unknown_status_rejected(self):
        with self.assertRaises(ReconciliationError):
            OrderSnapshot("10", None, "BTCIRT", "buy", "unknown",
                          D("1"), D("0"), D("0"))


if __name__ == "__main__":
    unittest.main()
