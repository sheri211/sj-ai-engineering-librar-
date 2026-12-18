import unittest
from sj_trader.collector import NobitexTradeCollector
from sj_trader.market_data import NobitexPublicMarketData
from sj_trader.storage import NobitexMarketStore

RAW=b'{"status":"ok","trades":[{"time":1766000000000,"price":"100","volume":"0.01","type":"buy"}]}'

class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.store=NobitexMarketStore(":memory:")
        self.calls=[]
        self.client=NobitexPublicMarketData(
            transport=lambda url,timeout: (self.calls.append(url) or RAW)
        )
        self.clock_values=iter([1766000000.0,1766000000.1,1766000000.2,1766000000.3])
        self.sleeps=[]
        self.collector=NobitexTradeCollector(
            self.client,self.store,poll_interval_seconds=2.5,
            clock=lambda: next(self.clock_values),
            monotonic=lambda: 10.0,
            sleep=lambda seconds: self.sleeps.append(seconds),
        )
    def tearDown(self):
        self.store.close()
    def test_collects_only_nobitex_public_btcirt_trades(self):
        outcome=self.collector.collect_once()
        self.assertEqual(outcome.symbol,"BTCIRT")
        self.assertEqual(outcome.trade_count,1)
        self.assertEqual(self.calls,["https://apiv2.nobitex.ir/v2/trades/BTCIRT"])
        self.assertEqual(self.store.raw_batch_count(),1)
        row=self.store._conn.execute("SELECT price,volume,side FROM trades").fetchone()
        self.assertEqual((row["price"],row["volume"],row["side"]),("100","0.01","buy"))
    def test_enforces_minimum_poll_interval_between_requests(self):
        self.collector.collect_once()
        self.collector.collect_once()
        self.assertEqual(self.sleeps,[2.5])
    def test_rejects_too_fast_polling_configuration(self):
        with self.assertRaises(ValueError):
            NobitexTradeCollector(self.client,self.store,poll_interval_seconds=1.0)
    def test_rejects_non_initial_market(self):
        with self.assertRaises(ValueError):
            NobitexTradeCollector(self.client,self.store,symbol="ETHIRT")

if __name__=="__main__": unittest.main()
