import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from sj_trader.market_data import parse_order_book
from sj_trader.orderbook_replay import (
    OrderBookDecision,
    replay_orderbook_decisions,
)
from sj_trader.storage import NobitexMarketStore


def make_payload(update_ms=10_000, bid="99", ask="101", bid_qty="1", ask_qty="1"):
    return (
        ('{"status":"ok","lastUpdate":%d,"lastTradePrice":"100",'
         '"bids":[["%s","%s"]],"asks":[["%s","%s"]]}')
        % (update_ms, bid, bid_qty, ask, ask_qty)
    ).encode()


class OrderBookReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = NobitexMarketStore(Path(self.temp.name) / "replay.sqlite3")

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def add_snapshot(self, captured_ms, update_ms=10_000, bid_qty="2", ask_qty="2"):
        payload = make_payload(
            update_ms=update_ms, bid_qty=bid_qty, ask_qty=ask_qty
        )
        book = parse_order_book("BTCIRT", payload)
        return self.store.store_orderbook_snapshot(
            book=book, raw_payload=payload, captured_at_ms=captured_ms
        )

    def test_selects_latest_snapshot_captured_before_decision(self):
        first = self.add_snapshot(10_100, update_ms=10_000)
        future = self.add_snapshot(10_600, update_ms=10_500)
        report = replay_orderbook_decisions(
            self.store,
            symbol="BTCIRT",
            decisions=(OrderBookDecision(10_500, "buy", D("1")),),
            maximum_capture_age_ms=2_000,
            maximum_exchange_age_ms=2_000,
        )
        item = report.observations[0]
        self.assertEqual(item.snapshot_id, first)
        self.assertNotEqual(item.snapshot_id, future)
        self.assertEqual(item.status, "estimated")
        self.assertEqual(report.full_fill_coverage, D("1"))
        self.assertTrue(report.hypothetical_only)
        self.assertFalse(report.actual_fills_verified)

    def test_future_snapshot_is_never_used(self):
        self.add_snapshot(10_501, update_ms=10_500)
        report = replay_orderbook_decisions(
            self.store,
            symbol="BTCIRT",
            decisions=(OrderBookDecision(10_500, "buy", D("1")),),
        )
        self.assertEqual(report.missing_count, 1)
        self.assertIsNone(report.observations[0].snapshot_id)

    def test_stale_latest_snapshot_is_reported_not_replaced(self):
        old = self.add_snapshot(10_000, update_ms=10_000)
        newer_but_stale = self.add_snapshot(10_100, update_ms=10_100)
        report = replay_orderbook_decisions(
            self.store,
            symbol="BTCIRT",
            decisions=(OrderBookDecision(15_000, "buy", D("1")),),
            maximum_capture_age_ms=1_000,
            maximum_exchange_age_ms=10_000,
        )
        item = report.observations[0]
        self.assertEqual(item.snapshot_id, newer_but_stale)
        self.assertNotEqual(item.snapshot_id, old)
        self.assertEqual(item.status, "stale")
        self.assertEqual(report.stale_count, 1)

    def test_partial_depth_is_counted_separately(self):
        self.add_snapshot(10_100, bid_qty="1", ask_qty="1")
        report = replay_orderbook_decisions(
            self.store,
            symbol="BTCIRT",
            decisions=(OrderBookDecision(10_500, "buy", D("2")),),
        )
        self.assertEqual(report.partial_count, 1)
        self.assertEqual(report.fully_filled_count, 0)
        self.assertEqual(report.observations[0].estimate.unfilled_base_quantity, D("1"))

    def test_exchange_timestamp_after_decision_is_invalid(self):
        self.add_snapshot(10_100, update_ms=10_600)
        report = replay_orderbook_decisions(
            self.store,
            symbol="BTCIRT",
            decisions=(OrderBookDecision(10_500, "buy", D("1")),),
        )
        self.assertEqual(report.invalid_count, 1)
        self.assertEqual(
            report.observations[0].reason,
            "exchange_timestamp_after_decision",
        )


    def test_indexed_asof_lookup_returns_latest_captured_snapshot(self):
        older = self.add_snapshot(10_100, update_ms=10_000)
        latest = self.add_snapshot(10_200, update_ms=10_100)
        future = self.add_snapshot(10_600, update_ms=10_500)
        row = self.store.latest_orderbook_snapshot_before_capture("BTCIRT", 10_500)
        self.assertEqual(int(row["id"]), latest)
        self.assertNotEqual(int(row["id"]), older)
        self.assertNotEqual(int(row["id"]), future)
        self.assertEqual(self.store.schema_version(), 5)


    def test_execution_time_snapshot_is_used_without_lookahead(self):
        decision_book = self.add_snapshot(10_100, update_ms=10_000)
        execution_book = self.add_snapshot(10_900, update_ms=10_800)
        after_execution = self.add_snapshot(11_100, update_ms=11_000)
        report = replay_orderbook_decisions(
            self.store,
            symbol="BTCIRT",
            decisions=(OrderBookDecision(
                10_500, "buy", D("1"), observation_time_ms=11_000
            ),),
            maximum_capture_age_ms=2_000,
            maximum_exchange_age_ms=2_000,
        )
        item = report.observations[0]
        self.assertEqual(item.snapshot_id, execution_book)
        self.assertNotEqual(item.snapshot_id, decision_book)
        self.assertNotEqual(item.snapshot_id, after_execution)
        self.assertEqual(item.decision_time_ms, 10_500)
        self.assertEqual(item.observation_time_ms, 11_000)
        self.assertEqual(item.status, "estimated")

    def test_observation_time_cannot_precede_decision_time(self):
        with self.assertRaises(ValueError):
            replay_orderbook_decisions(
                self.store,
                symbol="BTCIRT",
                decisions=(OrderBookDecision(
                    10_500, "buy", D("1"), observation_time_ms=10_400
                ),),
            )

    def test_empty_and_invalid_inputs(self):
        empty = replay_orderbook_decisions(
            self.store, symbol="BTCIRT", decisions=()
        )
        self.assertEqual(empty.requested_count, 0)
        with self.assertRaises(ValueError):
            replay_orderbook_decisions(
                self.store,
                symbol="BTCIRT",
                decisions=(OrderBookDecision(1, "buy", 1.0),),
            )


if __name__ == "__main__":
    unittest.main()
