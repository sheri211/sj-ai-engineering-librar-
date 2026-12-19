import unittest
from decimal import Decimal as D

from sj_trader.indicators import Candle
from sj_trader.candlestick_patterns import (
    CandlestickPatternError, PatternBias, detect_candlestick_patterns,
)


def c(t, o, h, l, close, v=10):
    return Candle.from_values(t, o, h, l, close, v)


class CandlestickPatternTests(unittest.TestCase):
    def names(self, candles):
        return {(m.pattern, m.bias) for m in detect_candlestick_patterns(candles, interval_ms=1)}

    def test_doji_is_neutral(self):
        matches = detect_candlestick_patterns([c(1, 100, 105, 95, 100)], interval_ms=1)
        self.assertIn(("doji", PatternBias.NEUTRAL), {(m.pattern, m.bias) for m in matches})

    def test_hammer_geometry(self):
        self.assertIn(("long_lower_shadow_small_body", PatternBias.NEUTRAL), self.names([c(1, 104, 105, 90, 103)]))

    def test_inverted_hammer_and_shooting_star_geometry(self):
        names = self.names([c(1, 101, 116, 100, 102)])
        self.assertIn(("long_upper_shadow_small_body", PatternBias.NEUTRAL), names)
        self.assertEqual(len([x for x in names if x[0] in ("inverted_hammer", "shooting_star")]), 0)

    def test_bullish_and_bearish_engulfing(self):
        bullish = [c(1, 105, 106, 99, 100), c(2, 98, 108, 97, 107)]
        bearish = [c(1, 100, 106, 99, 105), c(2, 107, 108, 97, 98)]
        self.assertIn(("bullish_engulfing", PatternBias.BULLISH), self.names(bullish))
        self.assertIn(("bearish_engulfing", PatternBias.BEARISH), self.names(bearish))

    def test_inside_and_outside_bar(self):
        inside = [c(1, 100, 110, 90, 105), c(2, 102, 108, 92, 104)]
        outside = [c(1, 100, 110, 90, 105), c(2, 100, 112, 88, 104)]
        self.assertIn(("inside_bar", PatternBias.NEUTRAL), self.names(inside))
        self.assertIn(("outside_bar", PatternBias.NEUTRAL), self.names(outside))

    def test_marubozu(self):
        self.assertIn(("bullish_marubozu", PatternBias.BULLISH), self.names([c(1, 100, 110, 100, 110)]))
        self.assertIn(("bearish_marubozu", PatternBias.BEARISH), self.names([c(1, 110, 110, 100, 100)]))

    def test_matches_have_causal_indices_and_confirmation_timestamp(self):
        matches = detect_candlestick_patterns([
            c(1, 105, 106, 99, 100), c(2, 98, 108, 97, 107)
        ], interval_ms=1)
        engulf = next(m for m in matches if m.pattern == "bullish_engulfing")
        self.assertEqual((engulf.start_index, engulf.end_index, engulf.timestamp_ms), (0, 1, 3))
        self.assertTrue(engulf.confirmed_by_close)

    def test_zero_range_is_ignored(self):
        self.assertEqual(detect_candlestick_patterns([c(1, 100, 100, 100, 100)], interval_ms=1), ())

    def test_empty_and_duplicate_timestamps_rejected(self):
        with self.assertRaises(CandlestickPatternError):
            detect_candlestick_patterns([], interval_ms=1)
        with self.assertRaises(CandlestickPatternError):
            detect_candlestick_patterns([c(1, 100, 101, 99, 100), c(1, 100, 101, 99, 100)], interval_ms=1)

    def test_timestamp_is_candle_close_not_start(self):
        matches = detect_candlestick_patterns([c(1000, 100, 105, 95, 100)], interval_ms=60000)
        self.assertEqual(matches[0].timestamp_ms, 61000)

    def test_gapped_bars_are_rejected(self):
        with self.assertRaises(CandlestickPatternError):
            detect_candlestick_patterns([c(1, 100, 101, 99, 100), c(3, 100, 101, 99, 100)], interval_ms=1)

    def test_pattern_detector_rejects_non_candle(self):
        with self.assertRaises(CandlestickPatternError):
            detect_candlestick_patterns(["not a candle"], interval_ms=1)


if __name__ == "__main__":
    unittest.main()
