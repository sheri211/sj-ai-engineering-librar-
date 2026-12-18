"""Deterministic, explainable market-regime classification (no forecasts/orders)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Sequence

from .indicators import Candle, adx, atr


class RegimeError(ValueError):
    pass


class MarketRegime(str, Enum):
    UNKNOWN = "unknown"
    HIGH_VOLATILITY = "high_volatility"
    TRENDING = "trending"
    RANGING = "ranging"
    TRANSITIONAL = "transitional"


@dataclass(frozen=True)
class RegimeSnapshot:
    timestamp_ms: int
    regime: MarketRegime
    adx: Decimal | None
    atr: Decimal | None
    atr_pct: Decimal | None
    explanation: str


def _threshold(value: str | int | Decimal, name: str) -> Decimal:
    if isinstance(value, (float, bool)):
        raise RegimeError(f"{name} must be a decimal string, integer or Decimal")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise RegimeError(f"{name} is invalid") from exc
    if not result.is_finite():
        raise RegimeError(f"{name} must be finite")
    return result


def classify_market_regime(
    candles: Sequence[Candle],
    *,
    period: int = 14,
    trend_adx_threshold: str | int | Decimal = "25",
    range_adx_threshold: str | int | Decimal = "20",
    high_volatility_atr_pct: str | int | Decimal | None = None,
) -> RegimeSnapshot:
    """Classify the last completed candle supplied by the caller.

    ADX describes trend strength, not direction. ATR percentage is only used
    for the high-volatility branch when the caller supplies a threshold.
    Thresholds are explicit heuristics and require market/timeframe validation.
    """
    trend = _threshold(trend_adx_threshold, "trend_adx_threshold")
    ranging = _threshold(range_adx_threshold, "range_adx_threshold")
    if not (Decimal(0) <= ranging < trend <= Decimal(100)):
        raise RegimeError("ADX thresholds must satisfy 0 <= range < trend <= 100")
    volatility_limit = (
        None if high_volatility_atr_pct is None
        else _threshold(high_volatility_atr_pct, "high_volatility_atr_pct")
    )
    if volatility_limit is not None and volatility_limit <= 0:
        raise RegimeError("high_volatility_atr_pct must be positive")
    if not candles:
        raise RegimeError("candles must not be empty")
    values = adx(candles, period)
    atr_values = atr(candles, period)
    latest_adx = values[-1]
    latest_atr = atr_values[-1]
    last = candles[-1]
    if latest_adx is None or latest_atr is None:
        return RegimeSnapshot(
            last.timestamp_ms, MarketRegime.UNKNOWN, latest_adx,
            latest_atr, None, "insufficient history for ADX and ATR warm-up",
        )
    atr_pct = latest_atr / last.close * Decimal(100)
    if volatility_limit is not None and atr_pct >= volatility_limit:
        regime = MarketRegime.HIGH_VOLATILITY
        explanation = "ATR percentage meets or exceeds the configured volatility threshold"
    elif latest_adx >= trend:
        regime = MarketRegime.TRENDING
        explanation = "ADX meets or exceeds the configured trend-strength threshold; direction is not inferred"
    elif latest_adx <= ranging:
        regime = MarketRegime.RANGING
        explanation = "ADX is at or below the configured range-strength threshold"
    else:
        regime = MarketRegime.TRANSITIONAL
        explanation = "ADX lies between the configured range and trend thresholds"
    return RegimeSnapshot(last.timestamp_ms, regime, latest_adx, latest_atr, atr_pct, explanation)
