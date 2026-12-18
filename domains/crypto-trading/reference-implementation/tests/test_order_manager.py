import tempfile
import unittest
from pathlib import Path
from decimal import Decimal as D
from sj_trader.order_manager import OrderManager, OrderStateError
from sj_trader.reconciliation import OrderSnapshot


class OrderManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.manager = OrderManager(Path(self.tmp.name) / "orders.sqlite")
    def tearDown(self):
        self.manager.close()
        self.tmp.cleanup()
    def test_records_and_updates_partial_fill(self):
        active = OrderSnapshot("1", "client-1", "BTCIRT", "buy", "Active", D("1"), D("0"), D("0"))
        partial = OrderSnapshot("1", "client-1", "BTCIRT", "buy", "PartiallyDone", D("1"), D("0.4"), D("0.001"))
        self.manager.apply_remote_snapshot(active, observed_at_ms=1000)
        self.manager.apply_remote_snapshot(partial, observed_at_ms=2000)
        self.assertEqual(self.manager.observed_orders()[0].filled, D("0.4"))
    def test_terminal_order_cannot_reopen(self):
        done = OrderSnapshot("1", "client-1", "BTCIRT", "buy", "Done", D("1"), D("1"), D("0.001"))
        active = OrderSnapshot("1", "client-1", "BTCIRT", "buy", "Active", D("1"), D("1"), D("0.001"))
        self.manager.apply_remote_snapshot(done, observed_at_ms=1000)
        with self.assertRaises(OrderStateError):
            self.manager.apply_remote_snapshot(active, observed_at_ms=2000)
    def test_filled_quantity_cannot_decrease(self):
        partial = OrderSnapshot("1", None, "BTCIRT", "buy", "PartiallyDone", D("1"), D("0.5"), D("0"))
        older = OrderSnapshot("1", None, "BTCIRT", "buy", "PartiallyDone", D("1"), D("0.4"), D("0"))
        self.manager.apply_remote_snapshot(partial, observed_at_ms=1000)
        with self.assertRaises(OrderStateError):
            self.manager.apply_remote_snapshot(older, observed_at_ms=2000)


if __name__ == "__main__":
    unittest.main()
