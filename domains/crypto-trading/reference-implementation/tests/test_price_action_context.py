import unittest
from sj_trader.indicators import Candle
from sj_trader.price_action_context import (PriceActionContextError,TimeframeInput,
 build_multi_timeframe_price_action_context,build_walk_forward_price_action_contexts)
def c(t,o=10,h=12,l=8,close=11):
    return Candle.from_values(t,o,h,l,close,10)
class PriceActionContextTests(unittest.TestCase):
    def test_higher_timeframe_partial_bar_is_excluded(self):
        one=TimeframeInput("1m",60000,tuple(c(1+i*60000) for i in range(5)))
        five=TimeframeInput("5m",300000,(c(1),c(300001)))
        report=build_multi_timeframe_price_action_context((one,five),as_of_time_ms=300001,left_bars=1,right_bars=1)
        self.assertEqual([x.completed_candle_count for x in report.timeframes],[5,1])
        self.assertEqual(report.timeframes[1].latest_available_time_ms,300001)
    def test_unclosed_higher_timeframe_is_explicitly_unavailable(self):
        one = TimeframeInput("1m", 60_000, tuple(c(1 + i * 60_000) for i in range(3)))
        five = TimeframeInput("5m", 300_000, (c(1),))
        report = build_multi_timeframe_price_action_context(
            (one, five), as_of_time_ms=120_001, left_bars=1, right_bars=1
        )
        self.assertEqual(report.unavailable_timeframes, ("5m",))
        self.assertEqual(len(report.timeframes), 1)
        self.assertEqual(report.structural_alignment.value, "unknown")

    def test_future_candle_does_not_change_earlier_walk_forward_context(self):
        base=TimeframeInput("1m",60000,(c(1),c(60001),c(120001)))
        reports=build_walk_forward_price_action_contexts((base,),decision_times_ms=(60001,120001),left_bars=1,right_bars=1)
        self.assertEqual(reports[0].timeframes[0].completed_candle_count,1)
        self.assertEqual(reports[1].timeframes[0].completed_candle_count,2)
        self.assertEqual(reports[0].as_of_time_ms,60001)
    def test_context_has_no_order_authority(self):
        frame=TimeframeInput("1m",1,tuple(c(i,10+i,12+i,8+i,11+i) for i in range(1,8)))
        report=build_multi_timeframe_price_action_context((frame,),as_of_time_ms=8,left_bars=1,right_bars=1)
        self.assertIn(report.structural_alignment,{"bullish","bearish","conflicting","unknown"})
        self.assertTrue(report.hypothetical_only)
        self.assertFalse(report.grants_trade_authority)
    def test_invalid_or_gapped_timeframe_fails_closed(self):
        with self.assertRaises(PriceActionContextError):
            build_multi_timeframe_price_action_context((),as_of_time_ms=100)
        bad=TimeframeInput("1m",1,(c(1),c(3)))
        with self.assertRaises(PriceActionContextError):
            build_multi_timeframe_price_action_context((bad,),as_of_time_ms=5,left_bars=1,right_bars=1)
    def test_decision_times_must_be_ordered(self):
        frame=TimeframeInput("1m",1,(c(1),c(2)))
        with self.assertRaises(PriceActionContextError):
            build_walk_forward_price_action_contexts((frame,),decision_times_ms=(3,2),left_bars=1,right_bars=1)
if __name__=="__main__":
    unittest.main()
