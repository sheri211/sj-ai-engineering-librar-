import unittest
from decimal import Decimal as D
from sj_trader.indicators import Candle
from sj_trader.strategies import RsiStrategy,MacdStrategy,BollingerStrategy,BreakoutStrategy,StrategyError
def cs(values):
 return tuple(Candle.from_values(i*1000+1000,D(str(v)),D(str(v+2)),D(str(v-2)),D(str(v)),D("1")) for i,v in enumerate(values))
class NewStrategyTests(unittest.TestCase):
 def test_rsi_waits_for_warmup_and_is_causal(self):
  s=RsiStrategy(period=3)
  self.assertIsNone(s(cs([10,9,8,7])))
  self.assertEqual(s(cs([10,9,8,7,12])).side.value,"buy")
 def test_macd_warmup(self):
  self.assertIsNone(MacdStrategy(2,4,2)(cs([10,9,8,7,8,9])))
 def test_bollinger_warmup(self):
  self.assertIsNone(BollingerStrategy(period=5)(cs([10,11,9,10,11])))
 def test_breakout_uses_prior_window_not_current_high(self):
  s=BreakoutStrategy(lookback=3)
  self.assertIsNone(s(cs([10,11,10,11])))
  d=s(cs([10,11,10,11,14]))
  self.assertIsNotNone(d);self.assertEqual(d.side.value,"buy")
 def test_bad_rsi_thresholds_rejected(self):
  with self.assertRaises(StrategyError):RsiStrategy(oversold=80,overbought=70)
if __name__=="__main__":unittest.main()
