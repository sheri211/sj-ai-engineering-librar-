import unittest
from decimal import Decimal as D

from sj_trader.indicators import Candle
from sj_trader.backtest import SignalSide
from sj_trader.strategies import EmaCrossoverStrategy, StrategyError


def candles(closes):
    return tuple(
        Candle.from_values(i*1000+1000,D(str(close)),D(str(max(close,10)+1)),
                           D(str(min(close,10)-1)),D(str(close)),D("1"))
        for i,close in enumerate(closes)
    )


class EmaCrossoverStrategyTests(unittest.TestCase):
    def test_waits_for_sufficient_history(self):
        strategy=EmaCrossoverStrategy(fast_period=2,slow_period=3,quantity="0.01")
        self.assertIsNone(strategy(candles([10,10,10])))
        self.assertIsNone(strategy(candles([10,10,10,10])))

    def test_emits_buy_on_bullish_cross(self):
        strategy=EmaCrossoverStrategy(fast_period=2,slow_period=3,quantity="0.01")
        history=candles([10,10,10,10,12])
        self.assertEqual(strategy(history).side,SignalSide.BUY)
        self.assertEqual(strategy(history).quantity,"0.01")

    def test_emits_sell_on_bearish_cross(self):
        strategy=EmaCrossoverStrategy(fast_period=2,slow_period=3)
        history=candles([10,10,10,14,10])
        self.assertEqual(strategy(history).side,SignalSide.SELL)

    def test_no_signal_without_new_cross(self):
        strategy=EmaCrossoverStrategy(fast_period=2,slow_period=3)
        self.assertIsNone(strategy(candles([10,10,10,10,12,14])))

    def test_rejects_invalid_periods_and_quantity(self):
        with self.assertRaises(StrategyError):
            EmaCrossoverStrategy(fast_period=3,slow_period=3)
        with self.assertRaises(StrategyError):
            EmaCrossoverStrategy(quantity=D("NaN"))
        with self.assertRaises(StrategyError):
            EmaCrossoverStrategy(quantity=D("0"))

    def test_rejects_non_monotonic_history(self):
        strategy=EmaCrossoverStrategy(fast_period=2,slow_period=3)
        valid=candles([10,10,10,10,12])
        invalid=(valid[0],valid[2],valid[1],valid[3],valid[4])
        with self.assertRaises(StrategyError):
            strategy(invalid)


if __name__=="__main__":
    unittest.main()
