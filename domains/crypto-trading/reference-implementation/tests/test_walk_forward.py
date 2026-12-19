import unittest
from decimal import Decimal as D

from sj_trader.indicators import Candle
from sj_trader.backtest import BacktestConfig, SignalSide
from sj_trader.walk_forward import (
    StrategyDecision, WalkForwardError, evaluate_walk_forward,
)


def make_candles(count, starts=None):
    starts=starts or [1000*(i+1) for i in range(count)]
    return [Candle.from_values(
                ts,D("100"),max(D("102"),D("100")+D(i)),
                min(D("98"),D("100")+D(i)),D("100")+D(i),D("1")
            ) for i,ts in enumerate(starts)]


class WalkForwardTests(unittest.TestCase):
    def setUp(self):
        self.config=BacktestConfig(D("1000"),1000,D("0"),D("0"))

    def test_strategy_only_receives_prefix_available_at_each_close(self):
        candles=make_candles(7)
        seen=[]
        def strategy(history):
            seen.append(tuple(x.timestamp_ms for x in history))
            self.assertEqual(history[-1].timestamp_ms, candles[len(history)-1].timestamp_ms)
            self.assertEqual(history,tuple(candles[:len(history)]))
            return StrategyDecision(SignalSide.BUY,"1") if len(history)==3 else None
        result=evaluate_walk_forward(
            candles,strategy,self.config,training_bars=2,test_bars=2,step_bars=2
        )
        self.assertEqual(len(result.folds),2)
        self.assertEqual([x.training_bars_available for x in result.folds],[2,4])
        self.assertEqual([len(x) for x in seen],[3,4,5,6])
        self.assertEqual(len(result.folds[0].result.fills),1)
        self.assertEqual(result.folds[0].result.fills[0].execution_time_ms,4000)

    def test_each_fold_starts_with_fresh_quote_balance(self):
        candles=make_candles(7)
        def buy_first_test(history):
            return StrategyDecision(SignalSide.BUY,"1") if len(history) in (3,5) else None
        result=evaluate_walk_forward(
            candles,buy_first_test,self.config,training_bars=2,test_bars=2,step_bars=2
        )
        self.assertEqual(result.folds[0].result.initial_equity,D("1000"))
        self.assertEqual(result.folds[1].result.initial_equity,D("1000"))

    def test_strategy_output_contract_is_enforced(self):
        candles=make_candles(5)
        with self.assertRaises(WalkForwardError):
            evaluate_walk_forward(candles,lambda history: "buy",self.config,
                                  training_bars=2,test_bars=2)

    def test_invalid_strategy_quantity_is_rejected(self):
        candles=make_candles(5)
        with self.assertRaises(WalkForwardError):
            evaluate_walk_forward(
                candles,lambda history: StrategyDecision(SignalSide.BUY,"NaN"),
                self.config,training_bars=2,test_bars=2
            )

    def test_consistent_nonzero_exchange_interval_phase_is_accepted(self):
        candles=make_candles(7,starts=[1_800_000 + 1000*i for i in range(7)])
        result=evaluate_walk_forward(
            candles,lambda history: None,self.config,training_bars=2,test_bars=2
        )
        self.assertEqual(len(result.folds),2)

    def test_mixed_interval_phases_are_rejected(self):
        candles=make_candles(6,starts=[1000,2000,3000,4500,5500,6500])
        with self.assertRaises(WalkForwardError):
            evaluate_walk_forward(candles,lambda history: None,self.config,
                                  training_bars=2,test_bars=2)

    def test_gaps_are_rejected_instead_of_bridged(self):
        candles=make_candles(6,starts=[1000,2000,3000,5000,6000,7000])
        with self.assertRaises(WalkForwardError):
            evaluate_walk_forward(candles,lambda history: None,self.config,
                                  training_bars=2,test_bars=2)

    def test_no_complete_fold_is_rejected(self):
        with self.assertRaises(WalkForwardError):
            evaluate_walk_forward(make_candles(3),lambda history: None,self.config,
                                  training_bars=2,test_bars=2)

    def test_invalid_window_sizes_are_rejected(self):
        with self.assertRaises(WalkForwardError):
            evaluate_walk_forward(make_candles(6),lambda history: None,self.config,
                                  training_bars=0,test_bars=2)


if __name__=="__main__":
    unittest.main()
