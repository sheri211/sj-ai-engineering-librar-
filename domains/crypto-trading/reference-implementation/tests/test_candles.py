import unittest
from decimal import Decimal as D
from sj_trader.market_data import PublicTrade
from sj_trader.candles import CandleBuildError, build_candles

def trade(ts, price, volume="1", side="buy"):
    return PublicTrade(ts,D(price),D(volume),side)

class CandleAggregationTests(unittest.TestCase):
    def test_builds_ohlcv_and_sorts_out_of_order_trades(self):
        rows=[trade(1200,"12","2"),trade(1000,"10","1"),trade(1100,"11","3","sell")]
        got=build_candles(rows,1000,as_of_ms=2000)
        self.assertEqual(len(got),2)
        first=got[0].candle
        self.assertEqual((first.open,first.high,first.low,first.close,first.volume),(D("10"),D("11"),D("10"),D("11"),D("4")))
        self.assertEqual(got[0].trade_count,2)
        self.assertTrue(got[0].is_closed)
    def test_incomplete_latest_candle_is_marked_not_silently_closed(self):
        got=build_candles([trade(1500,"10")],1000,as_of_ms=1800)
        self.assertFalse(got[0].is_closed)
    def test_no_synthetic_empty_candles(self):
        got=build_candles([trade(1000,"10"),trade(3500,"12")],1000,as_of_ms=5000)
        self.assertEqual([x.start_ms for x in got],[1000,3000])
    def test_identical_trade_rows_are_not_deduplicated(self):
        got=build_candles([trade(1000,"10"),trade(1000,"10")],1000,as_of_ms=2000)
        self.assertEqual(got[0].trade_count,2)
        self.assertEqual(got[0].candle.volume,D("2"))
    def test_invalid_interval_rejected(self):
        with self.assertRaises(CandleBuildError):
            build_candles([],0,as_of_ms=2000)
    def test_zero_volume_is_allowed_but_price_must_be_valid(self):
        got=build_candles([trade(1000,"10","0")],1000,as_of_ms=2000)
        self.assertEqual(got[0].candle.volume,D("0"))

if __name__ == "__main__": unittest.main()
