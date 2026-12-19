import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from sj_trader.execution_latency import (
    DelayedOrderIntent, LatencyScenario, evaluate_latency_scenarios,
)
from sj_trader.market_data import parse_order_book
from sj_trader.storage import NobitexMarketStore


class ExecutionLatencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = NobitexMarketStore(Path(self.temp.name) / "latency.sqlite3")
        payload = (
            b'{"status":"ok","lastUpdate":10000,"lastTradePrice":"100",'
            b'"bids":[["99","2"]],"asks":[["101","2"]]}'
        )
        book = parse_order_book("BTCIRT", payload)
        self.store.store_orderbook_snapshot(book=book, raw_payload=payload, captured_at_ms=10100)
        payload2 = (
            b'{"status":"ok","lastUpdate":12000,"lastTradePrice":"100",'
            b'"bids":[["99","2"]],"asks":[["102","2"]]}'
        )
        book2 = parse_order_book("BTCIRT", payload2)
        self.store.store_orderbook_snapshot(book=book2, raw_payload=payload2, captured_at_ms=12100)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_latency_moves_book_selection_to_simulated_arrival_time(self):
        intents = [DelayedOrderIntent(10500, "buy", D("1"))]
        scenarios = [
            LatencyScenario("fast", 100, 0),
            LatencyScenario("slow", 1000, 1000),
        ]
        report = evaluate_latency_scenarios(
            self.store, symbol="BTCIRT", intents=intents, scenarios=scenarios,
            maximum_capture_age_ms=5000, maximum_exchange_age_ms=5000,
        )
        fast, slow = report.scenarios
        self.assertEqual(fast.arrival_times_ms, (10600,))
        self.assertEqual(slow.arrival_times_ms, (12500,))
        self.assertEqual(fast.replay.observations[0].snapshot_id, 1)
        self.assertEqual(slow.replay.observations[0].snapshot_id, 2)
        self.assertTrue(report.hypothetical_only)
        self.assertFalse(report.actual_fills_verified)
        self.assertFalse(report.execution_acceptance_verified)

    def test_no_future_snapshot_is_used_for_arrival(self):
        report = evaluate_latency_scenarios(
            self.store, symbol="BTCIRT",
            intents=[DelayedOrderIntent(10500, "buy", D("1"))],
            scenarios=[LatencyScenario("fast", 0, 0)],
            maximum_capture_age_ms=5000, maximum_exchange_age_ms=5000,
        )
        observation = report.scenarios[0].replay.observations[0]
        self.assertEqual(observation.snapshot_id, 1)
        self.assertNotEqual(observation.snapshot_id, 2)

    def test_invalid_scenarios_and_intents_are_rejected(self):
        with self.assertRaises(ValueError):
            LatencyScenario("bad", -1, 0)
        with self.assertRaises(ValueError):
            LatencyScenario("bad", True, 0)
        with self.assertRaises(ValueError):
            DelayedOrderIntent(1000, "short", D("1"))
        with self.assertRaises(ValueError):
            evaluate_latency_scenarios(
                self.store, symbol="BTCIRT", intents=[],
                scenarios=[LatencyScenario("same", 1, 1), LatencyScenario("same", 2, 2)],
            )


if __name__ == "__main__":
    unittest.main()
