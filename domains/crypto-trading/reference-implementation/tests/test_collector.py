import unittest
from sj_trader.collector import NobitexTradeCollector, CollectorError
from sj_trader.market_data import NobitexPublicMarketData, MarketDataRateLimitError
from sj_trader.storage import NobitexMarketStore

RAW=b'{"status":"ok","trades":[{"time":1766000000000,"price":"100","volume":"0.01","type":"buy"}]}'

class _StopAfterWait:
    def __init__(self):
        self.waits=[]
        self.stopped=False
    def is_set(self):
        return self.stopped
    def set(self):
        self.stopped=True
    def wait(self, seconds):
        self.waits.append(seconds)
        self.stopped=True
        return True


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
        self.assertTrue(outcome.quality.is_acceptable)
        self.assertEqual(self.calls,["https://apiv2.nobitex.ir/v2/trades/BTCIRT"])
        self.assertEqual(self.store.raw_batch_count(),1)
        row=self.store._conn.execute("SELECT price,volume,side FROM trades").fetchone()
        self.assertEqual((row["price"],row["volume"],row["side"]),("100","0.01","buy"))
    def test_rejects_future_timestamp_before_persisting_batch(self):
        future_raw=(
            b'{"status":"ok","trades":[{"time":1766000020000,'
            b'"price":"100","volume":"0.01","type":"buy"}]}'
        )
        client=NobitexPublicMarketData(
            transport=lambda url,timeout: future_raw
        )
        collector=NobitexTradeCollector(
            client,self.store,poll_interval_seconds=2.5,
            clock=lambda: 1766000000.0,
        )
        with self.assertRaises(CollectorError):
            collector.collect_once()
        self.assertEqual(self.store.raw_batch_count(),0)
        failed=self.store._conn.execute(
            "SELECT status,error_code FROM ingestion_runs"
        ).fetchone()
        self.assertEqual(failed["status"],"failed")
        self.assertEqual(failed["error_code"],"CollectorError")

    def test_enforces_minimum_poll_interval_between_requests(self):
        self.collector.collect_once()
        self.collector.collect_once()
        self.assertEqual(self.sleeps,[2.5])
    def test_rejects_too_fast_polling_configuration(self):
        with self.assertRaises(ValueError):
            NobitexTradeCollector(self.client,self.store,poll_interval_seconds=1.0)
    def test_rate_limit_waits_for_server_backoff_without_exponential_retry(self):
        rate_limited_client=NobitexPublicMarketData(
            transport=lambda url,timeout: (_ for _ in ()).throw(
                MarketDataRateLimitError(
                    "429",backoff_seconds=17,response_body=b'{"backOff":17}'
                )
            )
        )
        collector=NobitexTradeCollector(
            rate_limited_client,self.store,poll_interval_seconds=2.5,
            clock=lambda: 1766000000.0,
            monotonic=lambda: 10.0,
        )
        stopper=_StopAfterWait()
        collector._stop=stopper
        collector.run_forever()
        self.assertEqual(stopper.waits,[17.0])

    def test_malformed_rate_limit_uses_conservative_fallback(self):
        rate_limited_client=NobitexPublicMarketData(
            transport=lambda url,timeout: (_ for _ in ()).throw(
                MarketDataRateLimitError(
                    "429",backoff_seconds=None,response_body=b"bad"
                )
            )
        )
        collector=NobitexTradeCollector(
            rate_limited_client,self.store,poll_interval_seconds=2.5,
            clock=lambda: 1766000000.0,
            monotonic=lambda: 10.0,
        )
        stopper=_StopAfterWait()
        collector._stop=stopper
        collector.run_forever()
        self.assertEqual(stopper.waits,[30.0])

    def test_rejects_non_initial_market(self):
        with self.assertRaises(ValueError):
            NobitexTradeCollector(self.client,self.store,symbol="ETHIRT")

if __name__=="__main__": unittest.main()
