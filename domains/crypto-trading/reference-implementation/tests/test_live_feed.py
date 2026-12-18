import json
import tempfile
import unittest
from pathlib import Path
from sj_trader.live_feed import NobitexLiveTradeFeed
from sj_trader.market_data import NobitexPublicMarketData
from sj_trader.storage import NobitexMarketStore


class FakeClock:
    def __init__(self): self.value = 100.0
    def __call__(self): return self.value
    def advance(self, seconds): self.value += seconds


class LiveFeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = NobitexMarketStore(Path(self.tmp.name) / "market.db")
        self.clock = FakeClock()
        self.payload = json.dumps({"status":"ok","trades":[
            {"time":1700000000000,"price":"2500000000","volume":"0.001","type":"buy"},
            {"time":1700000001000,"price":"2501000000","volume":"0.002","type":"sell"}
        ]}).encode()
        def transport(url, timeout):
            self.assertIn("/v2/trades/BTCIRT", url)
            return self.payload
        self.client = NobitexPublicMarketData(transport=transport)
        self.feed = NobitexLiveTradeFeed(self.store,client=self.client,
            clock_ms=lambda: 1700000010000,min_interval_seconds=2.0)
        # Replace monotonic clock source for deterministic rate-limit test.
        import sj_trader.live_feed as module
        self.original_monotonic = module.time.monotonic
        module.time.monotonic = self.clock

    def tearDown(self):
        import sj_trader.live_feed as module
        module.time.monotonic = self.original_monotonic
        self.store.close()
        self.tmp.cleanup()

    def test_persists_trades_and_raw_payload(self):
        result=self.feed.poll_once()
        self.assertEqual(len(result.trades),2)
        self.assertTrue(result.ingestion.inserted)
        rows=self.store._conn.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
        self.assertEqual(rows,2)
        raw=self.store._conn.execute("SELECT raw_payload FROM raw_batches").fetchone()[0]
        self.assertEqual(bytes(raw),self.payload)

    def test_duplicate_payload_is_idempotent(self):
        first=self.feed.poll_once()
        self.clock.advance(2)
        second=self.feed.poll_once()
        self.assertTrue(first.ingestion.inserted)
        self.assertFalse(second.ingestion.inserted)
        self.assertEqual(self.store._conn.execute("SELECT COUNT(*) FROM raw_batches").fetchone()[0],1)

    def test_rate_guard_blocks_too_frequent_poll(self):
        self.feed.poll_once()
        with self.assertRaises(RuntimeError): self.feed.poll_once()


if __name__ == "__main__": unittest.main()
