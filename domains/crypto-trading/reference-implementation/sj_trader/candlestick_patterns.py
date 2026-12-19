"""Deterministic candlestick morphology features; patterns are not trade signals.

Only completed, strictly ordered candles should be supplied by the caller.
All ratios use Decimal arithmetic and are invariant to absolute price scale.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Sequence

from .indicators import Candle

D = Decimal


class CandlestickPatternError(ValueError):
    """Invalid or ambiguous candle sequence."""


class PatternBias(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


@dataclass(frozen=True)
class PatternMatch:
    pattern: str
    bias: PatternBias
    start_index: int
    end_index: int
    timestamp_ms: int
    body_fraction: Decimal
    upper_shadow_fraction: Decimal
    lower_shadow_fraction: Decimal
    confirmed_by_close: bool = True


def _validate(candles: Sequence[Candle], interval_ms: int) -> None:
    if not candles:
        raise CandlestickPatternError("candles must not be empty")
    if any(not isinstance(c, Candle) for c in candles):
        raise CandlestickPatternError("all values must be Candle instances")
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, int) or interval_ms <= 0:
        raise CandlestickPatternError("interval_ms must be a positive integer")
    if any(b.timestamp_ms - a.timestamp_ms != interval_ms for a, b in zip(candles, candles[1:])):
        raise CandlestickPatternError("candles must be contiguous at the declared interval")


def _shape(c: Candle) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    span = c.high - c.low
    if span <= 0:
        # A zero-range candle has no interpretable wick/body proportions.
        return D(0), D(0), D(0), D(0)
    body = abs(c.close - c.open)
    upper = c.high - max(c.open, c.close)
    lower = min(c.open, c.close) - c.low
    return body / span, upper / span, lower / span, span


def detect_candlestick_patterns(candles: Sequence[Candle], *, interval_ms: int) -> tuple[PatternMatch, ...]:
    """Return morphology matches on completed candles; never emit orders/signals.

    Implemented patterns: doji, neutral long-lower/upper-shadow small-body
    geometries, bullish/bearish_engulfing, inside_bar, outside_bar and
    bullish/bearish_marubozu. Contextual reversal labels are intentionally not
    inferred without an explicit trend/structure classifier.
    """
    _validate(candles, interval_ms)
    found: list[PatternMatch] = []

    for i, candle in enumerate(candles):
        body_f, upper_f, lower_f, span = _shape(candle)
        if span == 0:
            continue
        bullish = candle.close > candle.open
        bearish = candle.close < candle.open

        def add(name: str, bias: PatternBias, start: int = i) -> None:
            found.append(PatternMatch(
                pattern=name,
                bias=bias,
                start_index=start,
                end_index=i,
                timestamp_ms=candle.timestamp_ms + interval_ms,
                body_fraction=body_f,
                upper_shadow_fraction=upper_f,
                lower_shadow_fraction=lower_f,
            ))

        if body_f <= D("0.10"):
            add("doji", PatternBias.NEUTRAL)

        # A small real body near the high with a long lower rejection wick.
        if body_f <= D("0.35") and lower_f >= max(body_f * 2, D("0.55")) and upper_f <= D("0.15"):
            add("long_lower_shadow_small_body", PatternBias.NEUTRAL)

        # Context determines whether this geometry is a hammer-family reversal label.
        if body_f <= D("0.35") and upper_f >= max(body_f * 2, D("0.55")) and lower_f <= D("0.15"):
            add("long_upper_shadow_small_body", PatternBias.NEUTRAL)

        if body_f >= D("0.90") and bullish and upper_f <= D("0.05") and lower_f <= D("0.05"):
            add("bullish_marubozu", PatternBias.BULLISH)
        if body_f >= D("0.90") and bearish and upper_f <= D("0.05") and lower_f <= D("0.05"):
            add("bearish_marubozu", PatternBias.BEARISH)

        if i == 0:
            continue
        previous = candles[i - 1]
        _, _, _, prev_span = _shape(previous)
        if prev_span == 0:
            continue

        # Crypto trades continuously: require body engulfment, not a session gap.
        previous_low = min(previous.open, previous.close)
        previous_high = max(previous.open, previous.close)
        current_low = min(candle.open, candle.close)
        current_high = max(candle.open, candle.close)
        if previous.close < previous.open and bullish and current_low <= previous_low and current_high >= previous_high:
            add("bullish_engulfing", PatternBias.BULLISH, i - 1)
        if previous.close > previous.open and bearish and current_low <= previous_low and current_high >= previous_high:
            add("bearish_engulfing", PatternBias.BEARISH, i - 1)

        if candle.high < previous.high and candle.low > previous.low:
            add("inside_bar", PatternBias.NEUTRAL, i - 1)
        if candle.high > previous.high and candle.low < previous.low:
            add("outside_bar", PatternBias.NEUTRAL, i - 1)

    return tuple(found)
