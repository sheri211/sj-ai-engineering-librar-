import unittest
from decimal import Decimal as D
from sj_trader.indicators import Candle
from sj_trader.backtest import BacktestConfig
from sj_trader.benchmark import run_buy_and_hold
from sj_trader.performance import calculate_performance
class BenchmarkTests(unittest.TestCase):
 def test_buys_once_with_fee_and_marks_to_market(self):
  cs=[Candle.from_values(i*1000+1000,D(str(p)),D(str(p+1)),D(str(p-1)),D(str(p)),D("1")) for i,p in enumerate([100,110,120])]
  cfg=BacktestConfig(D("1000"),1000,D("10"),D("5"))
  r=run_buy_and_hold(cs,cfg)
  self.assertEqual(len(r.fills),1)
  self.assertEqual(r.fills[0].execution_time_ms,2000)
  self.assertEqual(r.fills[0].side.value,"buy")
  self.assertEqual(r.equity_curve[0].equity,r.initial_equity)
  self.assertEqual(r.equity_curve[0].base_quantity,D("0"))
  self.assertEqual(len(r.equity_curve),len(cs))
  self.assertEqual(r.rejections,())
  p=calculate_performance(r)
  self.assertEqual(p.realized_pnl,D("0"))
  self.assertGreater(r.final_equity,r.initial_equity)
 def test_spread_is_included_in_initial_buy_execution(self):
  cs=[Candle.from_values(i*1000+1000,D("100"),D("101"),D("99"),D("100"),D("1")) for i in range(2)]
  cfg=BacktestConfig(D("1000"),1000,D("0"),D("0"),D("200"))
  r=run_buy_and_hold(cs,cfg)
  self.assertEqual(r.fills[0].execution_price,D("101"))
 def test_requires_contiguous_candles(self):
  cs=[Candle.from_values(t,D("100"),D("101"),D("99"),D("100"),D("1")) for t in (1000,3000)]
  with self.assertRaises(ValueError):run_buy_and_hold(cs,BacktestConfig(D("1000"),1000))
if __name__=="__main__":unittest.main()
