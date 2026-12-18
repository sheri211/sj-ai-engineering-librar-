import unittest
from decimal import Decimal as D

from sj_trader.indicators import Candle
from sj_trader.regime import (
    MarketRegime, RegimeError, classify_market_regime,
)


class MarketRegimeTests(unittest.TestCase):
    def rising(self, count=6):
        return [Candle.from_values(i+1,10+i,12+i,9+i,11+i,1) for i in range(count)]

    def flat(self, count=6):
        return [Candle.from_values(i+1,10,12,9,11,1) for i in range(count)]

    def test_insufficient_history_is_unknown(self):
        result=classify_market_regime(self.rising(4),period=3)
        self.assertEqual(result.regime,MarketRegime.UNKNOWN)
        self.assertIsNone(result.adx)
        self.assertIsNone(result.atr_pct)

    def test_strong_directional_movement_is_trending_not_directional_forecast(self):
        result=classify_market_regime(self.rising(),period=3)
        self.assertEqual(result.regime,MarketRegime.TRENDING)
        self.assertEqual(result.adx,D(100))
        self.assertIn("direction is not inferred",result.explanation)

    def test_flat_price_path_is_ranging(self):
        result=classify_market_regime(self.flat(),period=3)
        self.assertEqual(result.regime,MarketRegime.RANGING)
        self.assertEqual(result.adx,D(0))

    def test_high_volatility_requires_explicit_threshold(self):
        candles=self.rising()
        normal=classify_market_regime(candles,period=3)
        volatile=classify_market_regime(
            candles,period=3,high_volatility_atr_pct="10"
        )
        self.assertEqual(normal.regime,MarketRegime.TRENDING)
        self.assertEqual(volatile.regime,MarketRegime.HIGH_VOLATILITY)
        self.assertGreaterEqual(volatile.atr_pct,D(10))

    def test_invalid_threshold_relationship_is_rejected(self):
        with self.assertRaises(RegimeError):
            classify_market_regime(self.rising(),period=3,
                                   range_adx_threshold=30,trend_adx_threshold=20)

    def test_float_threshold_is_rejected(self):
        with self.assertRaises(RegimeError):
            classify_market_regime(self.rising(),period=3,
                                   high_volatility_atr_pct=2.5)

    def test_empty_series_is_rejected(self):
        with self.assertRaises(RegimeError):
            classify_market_regime([],period=3)


if __name__=="__main__":
    unittest.main()
