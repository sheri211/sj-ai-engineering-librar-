import unittest
from decimal import Decimal as D
from sj_trader.indicators import Candle
from sj_trader.backtest import BacktestConfig
from sj_trader.dataset import HistoricalDatasetManifest
from sj_trader.research import evaluate_strategy_suite,ResearchError
from sj_trader.benchmark import run_buy_and_hold,compare_to_buy_and_hold
from sj_trader.backtest import BacktestResult
class ResearchTests(unittest.TestCase):
 def setUp(self):
  self.cs=tuple(Candle.from_values(i*1000,D(str(100+i)),D(str(102+i)),D(str(98+i)),D(str(100+i)),D("1")) for i in range(1,31))
  self.cfg=BacktestConfig(D("10000"),1000,D("10"),D("5"))
  self.man=HistoricalDatasetManifest("nobitex","BTCIRT",1000,1000,31000,32000,"/v2/trades",10,30,30,D("1"),(),"a"*64,"complete")
 def test_buy_hold_comparison_baseline(self):
  b=run_buy_and_hold(self.cs,self.cfg)
  self.assertEqual(len(b.fills),1)
  self.assertEqual(b.fills[0].side.value,"buy")
  self.assertEqual(b.final_equity,b.equity_curve[-1].equity)
 def test_ranking_requires_nobitex_btcirt_and_complete_evidence(self):
  result=evaluate_strategy_suite(self.cs,{"no-trade":lambda history:None},self.cfg,self.man,
       training_bars=5,test_bars=5,minimum_folds=2,minimum_closed_trades=0)
  self.assertEqual(result.symbol,"BTCIRT")
  self.assertTrue(result.evaluations[0].eligible)
  self.assertEqual(len(result.evaluations[0].walk_forward.folds),5)
 def test_partial_dataset_cannot_be_ranked_as_eligible(self):
  from dataclasses import replace
  partial=replace(self.man,completeness="observed_partial_stream")
  result=evaluate_strategy_suite(self.cs,{"no-trade":lambda history:None},self.cfg,partial,
       training_bars=5,test_bars=5,minimum_folds=2,minimum_closed_trades=0)
  self.assertFalse(result.evaluations[0].eligible)
  self.assertIn("dataset_not_certified_complete",result.evaluations[0].reasons)
 def test_gapped_manifest_is_rejected(self):
  from dataclasses import replace
  from sj_trader.dataset import DatasetGap
  bad=replace(self.man,gaps=(DatasetGap(5000,6000),))
  with self.assertRaises(ResearchError):
   evaluate_strategy_suite(self.cs,{"x":lambda h:None},self.cfg,bad,training_bars=5,test_bars=5)
if __name__=="__main__":unittest.main()
