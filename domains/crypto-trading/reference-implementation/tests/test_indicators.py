import unittest
from decimal import Decimal as D
from sj_trader.indicators import (IndicatorError,Candle,sma,ema,rsi,true_range,atr,bollinger_bands,macd,adx)

class IndicatorTests(unittest.TestCase):
    def test_sma_warmup_and_values(self):
        self.assertEqual(sma([1,2,3,4],3),(None,None,D(2),D(3)))
    def test_ema_seeded_by_sma(self):
        got=ema([1,2,3,4,5],3)
        self.assertEqual(got[:3],(None,None,D(2)))
        self.assertEqual(got[3],D(3))
    def test_ema_short_input_preserves_input_length(self):
        self.assertEqual(ema([1,2],3),(None,None))
        self.assertEqual(ema([1],3),(None,))
    def test_rsi_constant_is_neutral(self):
        self.assertEqual(rsi([5,5,5,5],3)[3],D(50))
    def test_rsi_monotonic_up(self):
        self.assertEqual(rsi([1,2,3,4,5],3)[3],D(100))
    def test_true_range_accounts_for_gap(self):
        cs=[Candle.from_values(1,10,12,9,11,1),Candle.from_values(2,14,15,13,14,1)]
        self.assertEqual(true_range(cs),(D(3),D(4)))
    def test_atr_wilder_smoothing(self):
        cs=[Candle.from_values(i+1,10,12,9,11,1) for i in range(4)]
        self.assertEqual(atr(cs,3),(None,None,D(3),D(3)))
    def test_adx_wilder_warmup_and_strong_uptrend(self):
        cs=[Candle.from_values(i+1,10+i,12+i,9+i,11+i,1) for i in range(6)]
        values=adx(cs,3)
        self.assertEqual(values[:4],(None,None,None,None))
        self.assertEqual(values[4],D(100))
        self.assertEqual(values[5],D(100))
    def test_adx_flat_market_is_zero_after_warmup(self):
        cs=[Candle.from_values(i+1,10,12,9,11,1) for i in range(5)]
        values=adx(cs,3)
        self.assertIsNone(values[3])
        self.assertEqual(values[4],D(0))
    def test_adx_short_history_and_invalid_timestamps(self):
        cs=[Candle.from_values(i+1,10,12,9,11,1) for i in range(4)]
        self.assertEqual(adx(cs,3),(None,None,None,None))
        duplicate=[cs[0],Candle.from_values(1,10,12,9,11,1)]
        with self.assertRaises(IndicatorError): adx(duplicate,1)
    def test_adx_rejects_invalid_period(self):
        cs=[Candle.from_values(1,10,12,9,11,1)]
        with self.assertRaises(IndicatorError): adx(cs,0)
    def test_bollinger_middle_matches_sma(self):
        lo,mid,hi=bollinger_bands([1,2,3],3)
        self.assertEqual(mid[2],D(2)); self.assertLess(lo[2],mid[2]); self.assertGreater(hi[2],mid[2])
    def test_macd_warmup_and_alignment(self):
        line,sig,hist=macd(range(1,50),3,6,2)
        self.assertIsNone(line[4]); self.assertIsNotNone(line[5]); self.assertIsNone(sig[5]); self.assertIsNotNone(sig[6])
        self.assertEqual(len(line),len(sig)); self.assertEqual(len(line),len(hist))
    def test_float_rejected(self):
        with self.assertRaises(IndicatorError): sma([1.0,2],2)
    def test_invalid_ohlc_rejected(self):
        with self.assertRaises(IndicatorError): Candle.from_values(1,10,9,8,10,1)
    def test_invalid_period_rejected(self):
        with self.assertRaises(IndicatorError): sma([1,2],0)

if __name__ == '__main__': unittest.main()
