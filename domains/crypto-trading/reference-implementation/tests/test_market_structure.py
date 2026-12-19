import unittest
from decimal import Decimal as D

from sj_trader.indicators import Candle
from sj_trader.market_structure import (
    MarketStructureError, StructureBias, StructureEventType, SwingKind,
    analyze_market_structure,
)


def c(t, o, h, l, close, v=10):
    return Candle.from_values(t, o, h, l, close, v)


class MarketStructureTests(unittest.TestCase):
    def test_pivot_is_available_only_after_right_bars_close(self):
        candles = [
            c(1, 10, 11, 9, 10),
            c(2, 10, 13, 9, 12),
            c(3, 12, 15, 11, 14),
            c(4, 14, 14, 10, 11),
            c(5, 11, 12, 8, 9),
        ]
        report = analyze_market_structure(candles, left_bars=1, right_bars=2, interval_ms=1)
        high = next(x for x in report.swing_points if x.kind == SwingKind.HIGH)
        self.assertEqual(high.origin_index, 2)
        self.assertEqual(high.confirmation_index, 4)
        self.assertEqual(high.origin_time_ms, 3)
        self.assertEqual(high.confirmation_time_ms, 6)
        self.assertEqual(high.confirmation_time_ms, candles[high.confirmation_index].timestamp_ms + 1)
        self.assertEqual(report.as_of_time_ms, candles[-1].timestamp_ms + 1)

    def test_high_and_low_pivots_create_zones(self):
        candles = [
            c(1, 10, 11, 9, 10),
            c(2, 10, 15, 8, 12),
            c(3, 12, 13, 10, 11),
            c(4, 11, 12, 7, 9),
            c(5, 9, 11, 9, 10),
        ]
        report = analyze_market_structure(candles, left_bars=1, right_bars=1, interval_ms=1)
        self.assertTrue(any(x.kind == SwingKind.HIGH for x in report.zones))
        self.assertTrue(any(x.kind == SwingKind.LOW for x in report.zones))
        self.assertTrue(all(x.lower <= x.pivot_price <= x.upper for x in report.zones))

    def test_sweep_requires_wick_through_and_close_back_inside(self):
        candles = [
            c(1, 10, 11, 9, 10),
            c(2, 10, 15, 9, 14),
            c(3, 14, 14, 10, 11),
            c(4, 11, 16, 10, 14),
        ]
        report = analyze_market_structure(candles, left_bars=1, right_bars=1, interval_ms=1)
        self.assertTrue(any(e.event_type == StructureEventType.LIQUIDITY_SWEEP_HIGH for e in report.events))

    def test_break_of_structure_requires_close_beyond_confirmed_level(self):
        candles = [
            c(1, 10, 11, 9, 10),
            c(2, 10, 15, 9, 14),
            c(3, 14, 14, 10, 11),
            c(4, 11, 16, 10, 16),
        ]
        report = analyze_market_structure(candles, left_bars=1, right_bars=1, interval_ms=1)
        self.assertTrue(any(e.event_type == StructureEventType.BOS_BULLISH for e in report.events))
        self.assertEqual(report.bias, StructureBias.BULLISH)



    def test_break_of_previous_swing_is_not_lost_when_same_bar_confirms_new_pivot(self):
        candles = [
            c(1, 10, 11, 9, 10),
            c(2, 10, 15, 9, 14),
            c(3, 14, 14, 10, 12),
            c(4, 16, 18, 12, 14),
            c(5, 14, 17, 13, 16),
        ]
        report = analyze_market_structure(candles, left_bars=1, right_bars=1, interval_ms=1)
        self.assertEqual(report.as_of_time_ms, 6)
        breaks = [e for e in report.events if e.event_type == StructureEventType.BOS_BULLISH]
        self.assertTrue(breaks)
        self.assertEqual(breaks[-1].reference_price, D("15"))
        self.assertEqual(breaks[-1].timestamp_ms, 6)
        self.assertEqual(report.bias, StructureBias.BULLISH)

    def test_countertrend_break_is_choch(self):
        candles = [
            c(1, 10, 11, 9, 10),
            c(2, 10, 15, 9, 14),
            c(3, 13, 14, 10, 12),
            c(4, 12, 16, 11, 16),
            c(5, 15, 15, 11, 14),
            c(6, 14, 14, 8, 9),
            c(7, 10, 12, 10, 11),
            c(8, 11, 12, 7, 7),
        ]
        report = analyze_market_structure(candles, left_bars=1, right_bars=1, interval_ms=1)
        event_types = [event.event_type for event in report.events]
        self.assertIn(StructureEventType.BOS_BULLISH, event_types)
        self.assertIn(StructureEventType.CHOCH_BEARISH, event_types)
        self.assertEqual(report.bias, StructureBias.BEARISH)

    def test_flat_equal_highs_do_not_create_duplicate_pivots(self):
        candles = [c(i, 10, 12, 9, 10) for i in range(1, 7)]
        report = analyze_market_structure(candles, left_bars=1, right_bars=1, interval_ms=1)
        self.assertFalse(any(x.kind == SwingKind.HIGH for x in report.swing_points))

    def test_invalid_inputs_fail_closed(self):
        with self.assertRaises(MarketStructureError):
            analyze_market_structure([], interval_ms=1)
        with self.assertRaises(MarketStructureError):
            analyze_market_structure([c(1, 10, 11, 9, 10)], left_bars=True, interval_ms=1)
        with self.assertRaises(MarketStructureError):
            analyze_market_structure([c(1, 10, 11, 9, 10)], zone_buffer_bps=D("-1"), interval_ms=1)
        with self.assertRaises(MarketStructureError):
            analyze_market_structure([c(1, 10, 11, 9, 10), c(1, 10, 11, 9, 10)], interval_ms=1)
        with self.assertRaises(MarketStructureError):
            analyze_market_structure([c(1, 10, 11, 9, 10), c(3, 10, 11, 9, 10)], interval_ms=1)


if __name__ == "__main__":
    unittest.main()
