import tempfile
import unittest
from pathlib import Path
from decimal import Decimal as D
from sj_trader.market_data import PublicTrade, parse_order_book
from sj_trader.candles import build_candles
from sj_trader.storage import NobitexMarketStore, StoreError

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"data"/"market.sqlite3"
        self.store=NobitexMarketStore(self.path)
    def tearDown(self):
        self.store.close(); self.tmp.cleanup()
    def test_schema_migrates_to_v6(self):
        self.assertEqual(self.store.schema_version(),6)
    def test_existing_v1_database_upgrades_transactionally_to_v6(self):
        self.store._conn.execute("DROP INDEX dataset_manifest_range_idx")
        self.store._conn.execute("DROP TABLE dataset_manifests")
        self.store._conn.execute("DROP INDEX orderbook_snapshot_capture_idx")
        self.store._conn.execute("DROP INDEX orderbook_snapshot_symbol_time_idx")
        self.store._conn.execute("DROP TABLE orderbook_levels")
        self.store._conn.execute("DROP TABLE orderbook_snapshots")
        self.store._conn.execute("UPDATE schema_meta SET version=1 WHERE id=1")
        self.store.close()
        upgraded=NobitexMarketStore(self.path)
        try:
            self.assertEqual(upgraded.schema_version(),6)
            names={row[0] for row in upgraded._conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertIn("dataset_manifests",names)
        finally:
            upgraded.close()
        self.store=NobitexMarketStore(self.path)
    def test_orderbook_snapshots_store_depth_and_repeated_observations(self):
        payload=b'{"status":"ok","lastUpdate":1000,"lastTradePrice":"100","bids":[["99","2"]],"asks":[["101","3"]]}'
        book=parse_order_book("BTCIRT",payload)
        first=self.store.store_orderbook_snapshot(book=book,raw_payload=payload,captured_at_ms=1100,request_started_at_ms=1075)
        replay=self.store.store_orderbook_snapshot(book=book,raw_payload=payload,captured_at_ms=1100,request_started_at_ms=1075)
        later=self.store.store_orderbook_snapshot(book=book,raw_payload=payload,captured_at_ms=1200,request_started_at_ms=1190)
        metadata=self.store.orderbook_snapshot(first)["metadata"]
        self.assertEqual(metadata["request_started_at_ms"],1075)
        self.assertEqual(metadata["request_duration_ms"],25)
        later_metadata=self.store.orderbook_snapshot(later)["metadata"]
        self.assertEqual(later_metadata["request_duration_ms"],10)
        self.assertEqual(first,replay)
        self.assertNotEqual(first,later)
        snapshots=self.store.orderbook_snapshot_rows("BTCIRT",900,1300)
        self.assertEqual(len(snapshots),2)
        levels=self.store.orderbook_snapshot_levels(first)
        self.assertEqual([(x["side"],x["price"],x["quantity"]) for x in levels],
                         [("ask","101","3"),("bid","99","2")])

    def test_orderbook_request_timing_validation_and_duplicate_conflict(self):
        payload=b'{"status":"ok","lastUpdate":1000,"lastTradePrice":"100","bids":[["99","2"]],"asks":[["101","3"]]}'
        book=parse_order_book("BTCIRT",payload)
        with self.assertRaises(StoreError):
            self.store.store_orderbook_snapshot(book=book,raw_payload=payload,captured_at_ms=1100,request_started_at_ms=1200)
        self.store.store_orderbook_snapshot(book=book,raw_payload=payload,captured_at_ms=1100,request_started_at_ms=1050)
        with self.assertRaises(StoreError):
            self.store.store_orderbook_snapshot(book=book,raw_payload=payload,captured_at_ms=1100,request_started_at_ms=1060)

    def test_raw_batch_is_stored_and_exact_replay_is_idempotent(self):
        raw=b'{"status":"ok","trades":[]}'
        first=self.store.store_trade_batch(endpoint="/v2/trades/BTCIRT",symbol="BTCIRT",
            raw_payload=raw,trades=[],received_at_ms=1000)
        again=self.store.store_trade_batch(endpoint="/v2/trades/BTCIRT",symbol="BTCIRT",
            raw_payload=raw,trades=[],received_at_ms=2000)
        self.assertTrue(first.inserted); self.assertFalse(again.inserted)
        self.assertEqual(first.batch_id,again.batch_id); self.assertEqual(self.store.raw_batch_count(),1)
    def test_decimal_values_are_persisted_as_text(self):
        trades=[PublicTrade(1000,D("123.45000001"),D("0.00000003"),"buy")]
        self.store.store_trade_batch(endpoint="/v2/trades/BTCIRT",symbol="BTCIRT",
            raw_payload=b'payload-a',trades=trades,received_at_ms=1100)
        row=self.store._conn.execute("SELECT price,volume,typeof(price) ptype FROM trades").fetchone()
        self.assertEqual(row["price"],"123.45000001"); self.assertEqual(row["volume"],"3E-8")
        self.assertEqual(row["ptype"],"text")
    def test_overlapping_different_payloads_are_not_claimed_deduplicated(self):
        trade=PublicTrade(1000,D("100"),D("1"),"buy")
        a=self.store.store_trade_batch(endpoint="/v2/trades/BTCIRT",symbol="BTCIRT",
            raw_payload=b'batch-a',trades=[trade],received_at_ms=1100)
        b=self.store.store_trade_batch(endpoint="/v2/trades/BTCIRT",symbol="BTCIRT",
            raw_payload=b'batch-b',trades=[trade],received_at_ms=1200)
        self.assertNotEqual(a.batch_id,b.batch_id)
        count=self.store._conn.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
        self.assertEqual(count,2)
    def test_candle_upsert_and_read_order(self):
        trades=[PublicTrade(1000,D("10"),D("1"),"buy"),PublicTrade(1200,D("12"),D("2"),"sell")]
        candles=build_candles(trades,1000,as_of_ms=2000)
        self.store.store_candles("BTCIRT",candles)
        rows=self.store.candle_rows("BTCIRT",1000)
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]["close"],"12")
        self.store.store_candles("BTCIRT",candles)
        self.assertEqual(len(self.store.candle_rows("BTCIRT",1000)),1)
    def test_ingestion_run_lifecycle(self):
        run=self.store.record_ingestion_start("/v2/trades/BTCIRT","BTCIRT",1000)
        self.store.finish_ingestion(run,success=False,error_code="timeout",completed_at_ms=1200)
        row=self.store._conn.execute("SELECT status,error_code FROM ingestion_runs WHERE id=?",(run,)).fetchone()
        self.assertEqual((row["status"],row["error_code"]),("failed","timeout"))
    def test_gap_validation(self):
        with self.assertRaises(StoreError):
            self.store.record_gap("BTCIRT",60000,1000,1000,2000)
        self.store.record_gap("BTCIRT",60000,1000,61000,70000)
        self.assertEqual(self.store._conn.execute("SELECT COUNT(*) FROM data_gaps").fetchone()[0],1)

if __name__=="__main__": unittest.main()
