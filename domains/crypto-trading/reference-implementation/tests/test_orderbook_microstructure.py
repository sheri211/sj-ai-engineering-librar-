import unittest
from decimal import Decimal
from sj_trader.market_data import parse_order_book
from sj_trader.orderbook_microstructure import MicrostructureError, analyze_order_book


class OrderBookMicrostructureTests(unittest.TestCase):
    def make_book(self, bid1="2", ask1="1"):
        return parse_order_book("BTCIRT", {
            "status":"ok", "lastUpdate":1000, "lastTradePrice":"100",
            "bids":[["99",bid1],["98","3"],["97","4"]],
            "asks":[["101",ask1],["102","2"],["103","3"]],
        })
    def test_depth_imbalance_and_microprice_are_decimal_metrics(self):
        metrics=analyze_order_book(self.make_book(),top_n=2)
        self.assertEqual(metrics.bid_base_depth,Decimal("5"))
        self.assertEqual(metrics.ask_base_depth,Decimal("3"))
        self.assertGreater(metrics.quote_depth_imbalance,0)
        self.assertGreater(metrics.microprice,Decimal("100"))
        self.assertGreater(metrics.microprice_offset_bps,0)
        self.assertFalse(metrics.signed_trade_flow_measured)
    def test_balanced_top_level_quote_has_zero_imbalance(self):
        metrics=analyze_order_book(self.make_book(bid1="1",ask1=str(Decimal("99")/Decimal("101"))),top_n=1)
        self.assertEqual(metrics.top_level_quote_imbalance,Decimal(0))
    def test_invalid_depth_window_rejected(self):
        for value in (0,-1,101,True,1.5):
            with self.subTest(value=value),self.assertRaises(MicrostructureError):
                analyze_order_book(self.make_book(),top_n=value)
    def test_persisted_snapshot_raw_payload_integrity(self):
        import tempfile
        from pathlib import Path
        from sj_trader.storage import NobitexMarketStore
        from sj_trader.orderbook_microstructure import analyze_stored_order_book
        with tempfile.TemporaryDirectory() as tmp:
            store=NobitexMarketStore(Path(tmp)/"market.sqlite3")
            try:
                payload=b'{"status":"ok","lastUpdate":999,"lastTradePrice":"100","bids":[["99","2"],["98","3"]],"asks":[["101","1"],["102","2"]]}'
                book=parse_order_book("BTCIRT",payload)
                sid=store.store_orderbook_snapshot(book=book,raw_payload=payload,captured_at_ms=1000,request_started_at_ms=990)
                self.assertEqual(analyze_stored_order_book(store,sid,top_n=2).levels_used,2)
            finally:
                store.close()

if __name__=="__main__":
    unittest.main()
