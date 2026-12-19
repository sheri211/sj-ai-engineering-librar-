import tempfile
import unittest
from pathlib import Path
from decimal import Decimal as D

from sj_trader.reconciliation import BalanceSnapshot, reconcile_snapshots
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
        consistent = reconcile_snapshots(
            [BalanceSnapshot("btc", D("1"), D("0"))],
            [BalanceSnapshot("btc", D("1"), D("0"))], [], [])
        self.store.record(consistent, observed_at_ms=2000)
        with self.assertRaises(ReconciliationStoreError):
            self.store.reset(operator_confirmed=False, health_checks_passed=True)
        self.store.reset(operator_confirmed=True, health_checks_passed=True)
        self.assertFalse(self.store.halted)


if __name__ == "__main__":
    unittest.main()
