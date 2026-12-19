import tempfile
import unittest
from pathlib import Path
from decimal import Decimal as D

from sj_trader.reconciliation import BalanceSnapshot, OrderSnapshot, TradeSnapshot, reconcile_snapshots
from sj_trader.reconciliation_store import ReconciliationStore, ReconciliationStoreError
from sj_trader.risk import RiskGuard


class ReconciliationStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "safety.sqlite"
        self.store = ReconciliationStore(self.path)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_mismatch_is_durable_and_trips_risk_guard(self):
        guard = RiskGuard(database=self.path)
        local = [BalanceSnapshot("btc", D("1"), D("0"))]
        remote = [BalanceSnapshot("btc", D("0.9"), D("0"))]
        report = reconcile_snapshots(local, remote, [], [])
        run_id = self.store.record(report, observed_at_ms=1000, risk_guard=guard)
        self.assertGreater(run_id, 0)
        self.assertTrue(self.store.halted)
        self.assertTrue(guard.halted)
        guard.close()
        self.store.close()
        self.store = ReconciliationStore(self.path)
        restored = RiskGuard(database=self.path)
        self.assertTrue(self.store.halted)
        self.assertTrue(restored.halted)
        self.assertEqual(self.store.latest()["differences"][0]["category"], "balance_available")
        restored.close()

    def test_reset_requires_latest_consistent_report_and_operator(self):
        mismatch = reconcile_snapshots(
            [BalanceSnapshot("btc", D("1"), D("0"))],
            [BalanceSnapshot("btc", D("0.9"), D("0"))], [], [])
        self.store.record(mismatch, observed_at_ms=1000)
        with self.assertRaises(ReconciliationStoreError):
            self.store.reset(operator_confirmed=True, health_checks_passed=True)
        # A balance-only report is consistent but has no independent order/fill
        # evidence, so it must never clear the safety latch.
        balance_only = reconcile_snapshots(
            [BalanceSnapshot("btc", D("1"), D("0"))],
            [BalanceSnapshot("btc", D("1"), D("0"))], [], [])
        self.store.record(balance_only, observed_at_ms=2000)
        with self.assertRaises(ReconciliationStoreError):
            self.store.reset(operator_confirmed=True, health_checks_passed=True)

        order = OrderSnapshot("o1", "c1", "BTCIRT", "buy", "Done",
                              D("0.1"), D("0.1"), D("0"))
        trade = TradeSnapshot("t1", "o1", "BTCIRT", "buy",
                              D("0.1"), D("100"), D("0"), 1700000000000)
        complete_sample = reconcile_snapshots(
            [BalanceSnapshot("btc", D("1"), D("0"))],
            [BalanceSnapshot("btc", D("1"), D("0"))],
            [order], [order], local_trades=[trade], remote_trades=[trade])
        self.store.record(complete_sample, observed_at_ms=3000)
        with self.assertRaises(ReconciliationStoreError):
            self.store.reset(operator_confirmed=True, health_checks_passed=True,
                             history_coverage_attested=True)
        fee_audit = {
            "complete": True, "total_fills": 1, "checked_fills": 1,
            "unresolved_fee_currency_trade_ids": (),
            "zero_fee_missing_currency_trade_ids": (),
            "unmatched_asset_movement_trade_ids": (),
        }
        self.store.record(complete_sample, observed_at_ms=4000, fee_audit=fee_audit)
        with self.assertRaises(ReconciliationStoreError):
            self.store.reset(operator_confirmed=False, health_checks_passed=True,
                             history_coverage_attested=True)
        with self.assertRaises(ReconciliationStoreError):
            self.store.reset(operator_confirmed=True, health_checks_passed=True,
                             history_coverage_attested=False)
        self.store.reset(operator_confirmed=True, health_checks_passed=True,
                         history_coverage_attested=True)
        self.assertFalse(self.store.halted)


    def test_fee_audit_rejects_forged_or_inconsistent_summary(self):
        report = reconcile_snapshots(
            [BalanceSnapshot("btc", D("1"), D("0"))],
            [BalanceSnapshot("btc", D("1"), D("0"))], [], [])
        invalid_audits = [
            {"complete": True, "total_fills": 2, "checked_fills": 1},
            {"complete": True, "total_fills": 1, "checked_fills": 1,
             "unresolved_fee_currency_trade_ids": ("t1",)},
            {"complete": True, "total_fills": True, "checked_fills": 1},
            {"complete": True, "total_fills": 1, "checked_fills": 1,
             "exchange_fee_currency_independently_verified": True},
            {"complete": True, "total_fills": 2, "checked_fills": 2,
             "unresolved_fee_currency_trade_ids": ("t1",),
             "zero_fee_missing_currency_trade_ids": ("t1",)},
        ]
        for audit in invalid_audits:
            with self.subTest(audit=audit):
                with self.assertRaises(ReconciliationStoreError):
                    self.store.record(report, observed_at_ms=5000, fee_audit=audit)

    def test_latest_report_exposes_local_audit_without_claiming_remote_verification(self):
        report = reconcile_snapshots(
            [BalanceSnapshot("btc", D("1"), D("0"))],
            [BalanceSnapshot("btc", D("1"), D("0"))], [], [])
        audit = {"complete": True, "total_fills": 1, "checked_fills": 1,
                 "unresolved_fee_currency_trade_ids": (),
                 "zero_fee_missing_currency_trade_ids": (),
                 "unmatched_asset_movement_trade_ids": (),
                 "exchange_fee_currency_independently_verified": False}
        self.store.record(report, observed_at_ms=6000, fee_audit=audit)
        latest = self.store.latest()
        self.assertTrue(latest["fee_audit_complete"])
        self.assertEqual(latest["fee_audit_total_fills"], 1)
        self.assertEqual(latest["fee_audit_checked_fills"], 1)
        self.assertEqual(latest["fee_audit_unresolved_fills"], 0)
        self.assertFalse(latest["exchange_fee_currency_independently_verified"])



if __name__ == "__main__":
    unittest.main()
