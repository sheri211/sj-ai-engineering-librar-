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
    def test_order_events_are_append_only_and_track_partial_fill(self):
        active = OrderSnapshot("2", "client-2", "BTCIRT", "buy", "Active", D("1"), D("0"), D("0"))
        partial = OrderSnapshot("2", "client-2", "BTCIRT", "buy", "PartiallyDone", D("1"), D("0.4"), D("0.001"))
        done = OrderSnapshot("2", "client-2", "BTCIRT", "buy", "Done", D("1"), D("1"), D("0.002"))
        self.manager.apply_remote_snapshot(active, observed_at_ms=1000)
        self.manager.apply_remote_snapshot(partial, observed_at_ms=2000)
        self.manager.apply_remote_snapshot(done, observed_at_ms=3000)
        events = self.manager.order_events("2")
        self.assertEqual([event.status for event in events], ["Active", "PartiallyDone", "Done"])
        self.assertEqual(events[-1].filled, D("1"))
        self.assertEqual(len(events[-1].snapshot_sha256), 64)

    def test_duplicate_snapshot_event_is_idempotent(self):
        active = OrderSnapshot("3", "client-3", "BTCIRT", "buy", "Active", D("1"), D("0"), D("0"))
        self.manager.apply_remote_snapshot(active, observed_at_ms=1000)
        self.manager.apply_remote_snapshot(active, observed_at_ms=1000)
        self.assertEqual(len(self.manager.order_events("3")), 1)

    def test_late_fill_after_cancel_is_preserved_in_event_history(self):
        canceled = OrderSnapshot("4", "client-4", "BTCIRT", "buy", "Canceled", D("1"), D("0.2"), D("0.001"))
        late_fill = OrderSnapshot("4", "client-4", "BTCIRT", "buy", "Canceled", D("1"), D("0.35"), D("0.0015"))
        self.manager.apply_remote_snapshot(canceled, observed_at_ms=1000)
        self.manager.apply_remote_snapshot(late_fill, observed_at_ms=2000)
        events = self.manager.order_events("4")
        self.assertEqual(len(events), 2)
        self.assertEqual(events[-1].filled, D("0.35"))
        self.assertEqual(self.manager.observed_orders()[0].filled, D("0.35"))

    def test_rejected_transition_does_not_append_event(self):
        done = OrderSnapshot("5", "client-5", "BTCIRT", "buy", "Done", D("1"), D("1"), D("0"))
        active = OrderSnapshot("5", "client-5", "BTCIRT", "buy", "Active", D("1"), D("1"), D("0"))
        self.manager.apply_remote_snapshot(done, observed_at_ms=1000)
        with self.assertRaises(OrderStateError):
            self.manager.apply_remote_snapshot(active, observed_at_ms=2000)
        self.assertEqual(len(self.manager.order_events("5")), 1)

    def test_event_timestamp_rejects_bool_and_float(self):
        active = OrderSnapshot("6", "client-6", "BTCIRT", "buy", "Active", D("1"), D("0"), D("0"))
        for timestamp in (True, 1.5, 0):
            with self.subTest(timestamp=timestamp):
                with self.assertRaises(OrderStateError):
                    self.manager.apply_remote_snapshot(active, observed_at_ms=timestamp)
        self.assertEqual(self.manager.order_events("6"), ())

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

    def test_remote_order_identity_and_original_amount_are_immutable(self):
        original = OrderSnapshot("7", "client-7", "BTCIRT", "buy", "Active", D("1"), D("0"), D("0"))
        changed_client = OrderSnapshot("7", "other-client", "BTCIRT", "buy", "Active", D("1"), D("0"), D("0"))
        changed_amount = OrderSnapshot("7", "client-7", "BTCIRT", "buy", "Active", D("2"), D("0"), D("0"))
        self.manager.apply_remote_snapshot(original, observed_at_ms=1000)
        for changed in (changed_client, changed_amount):
            with self.subTest(changed=changed):
                with self.assertRaises(OrderStateError):
                    self.manager.apply_remote_snapshot(changed, observed_at_ms=2000)
        self.assertEqual(len(self.manager.order_events("7")), 1)

    def test_cumulative_fee_cannot_decrease(self):
        first = OrderSnapshot("8", "client-8", "BTCIRT", "buy", "PartiallyDone", D("1"), D("0.5"), D("0.002"))
        lower_fee = OrderSnapshot("8", "client-8", "BTCIRT", "buy", "PartiallyDone", D("1"), D("0.5"), D("0.001"))
        self.manager.apply_remote_snapshot(first, observed_at_ms=1000)
        with self.assertRaises(OrderStateError):
            self.manager.apply_remote_snapshot(lower_fee, observed_at_ms=2000)
        self.assertEqual(len(self.manager.order_events("8")), 1)


if __name__ == "__main__":
    unittest.main()
