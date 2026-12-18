import unittest
from decimal import Decimal as D
from sj_trader.indicators import Candle
from sj_trader.regimes import classify_regimes,RegimeConfig,MarketRegime
class RegimeTests(unittest.TestCase):
 def test_warmup_unknown_and_output_length(self):
  cs=[Candle.from_values(i*1000+1000,D(str(100+i)),D(str(102+i)),D(str(98+i)),D(str(100+i)),D("1")) for i in range(10)]
  out=classify_regimes(cs,RegimeConfig(adx_period=3,ema_period=3,atr_period=3))
  self.assertEqual(len(out),len(cs));self.assertEqual(out[0].regime,MarketRegime.UNKNOWN)
 def test_no_future_rows_required(self):
  cs=[Candle.from_values(i*1000+1000,D(str(100+i)),D(str(102+i)),D(str(98+i)),D(str(100+i)),D("1")) for i in range(12)]
  cfg=RegimeConfig(adx_period=3,ema_period=3,atr_period=3)
  a=classify_regimes(cs[:8],cfg);b=classify_regimes(cs,cfg)
  self.assertEqual(a[-1],b[7])
if __name__=="__main__":unittest.main()
