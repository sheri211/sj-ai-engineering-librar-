"""Causal swing-structure, break, change-of-character and sweep analysis.

Pivot points are timestamped when confirmed (after right-side bars close), never
at their historical origin for live availability. This module emits descriptive
events and zones only; it does not create trade signals or orders.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Sequence

from .indicators import Candle

D = Decimal


class MarketStructureError(ValueError):
    """Invalid market-structure input."""


class SwingKind(str, Enum):
    HIGH = "high"
    LOW = "low"


class StructureLabel(str, Enum):
    HH = "higher_high"
    LH = "lower_high"
    HL = "higher_low"
    LL = "lower_low"


class StructureEventType(str, Enum):
    SWING_HIGH = "swing_high"
    SWING_LOW = "swing_low"
    HIGHER_HIGH = "higher_high"
    LOWER_HIGH = "lower_high"
    HIGHER_LOW = "higher_low"
    LOWER_LOW = "lower_low"
    BOS_BULLISH = "bos_bullish"
    BOS_BEARISH = "bos_bearish"
    CHOCH_BULLISH = "choch_bullish"
    CHOCH_BEARISH = "choch_bearish"
    LIQUIDITY_SWEEP_HIGH = "liquidity_sweep_high"
    LIQUIDITY_SWEEP_LOW = "liquidity_sweep_low"


class StructureBias(str, Enum):
    UNKNOWN = "unknown"
    BULLISH = "bullish"
    BEARISH = "bearish"


@dataclass(frozen=True)
class SwingPoint:
    kind: SwingKind
    price: Decimal
    origin_index: int
    confirmation_index: int
    origin_time_ms: int
    confirmation_time_ms: int


@dataclass(frozen=True)
class StructureEvent:
    event_type: StructureEventType
    timestamp_ms: int
    available_index: int
    reference_price: Decimal
    observed_close: Decimal


@dataclass(frozen=True)
class PriceZone:
    kind: SwingKind
    lower: Decimal
    upper: Decimal
    pivot_price: Decimal
    origin_time_ms: int
    available_time_ms: int


@dataclass(frozen=True)
class MarketStructureReport:
    swing_points: tuple[SwingPoint, ...]
    events: tuple[StructureEvent, ...]
    zones: tuple[PriceZone, ...]
    bias: StructureBias
    left_bars: int
    right_bars: int
    interval_ms: int
    zone_buffer_bps: Decimal
    as_of_time_ms: int

    @property
    def latest_event(self) -> StructureEvent | None:
        return self.events[-1] if self.events else None


def _validate(candles: Sequence[Candle], left_bars: int, right_bars: int,
              interval_ms: int, zone_buffer_bps: Decimal) -> None:
    if not candles:
        raise MarketStructureError("candles must not be empty")
    if any(not isinstance(c, Candle) for c in candles):
        raise MarketStructureError("all values must be Candle instances")
    if any(b.timestamp_ms <= a.timestamp_ms for a, b in zip(candles, candles[1:])):
        raise MarketStructureError("candle timestamps must be strictly increasing")
    for name, value in (("left_bars", left_bars), ("right_bars", right_bars)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise MarketStructureError(f"{name} must be a positive integer")
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, int) or interval_ms <= 0:
        raise MarketStructureError("interval_ms must be a positive integer")
    if any(b.timestamp_ms - a.timestamp_ms != interval_ms for a, b in zip(candles, candles[1:])):
        raise MarketStructureError("candles must be contiguous at the declared interval")
    if not isinstance(zone_buffer_bps, Decimal) or not zone_buffer_bps.is_finite():
        raise MarketStructureError("zone_buffer_bps must be a finite Decimal")
    if zone_buffer_bps < 0 or zone_buffer_bps > D(10000):
        raise MarketStructureError("zone_buffer_bps must be between 0 and 10000")


def analyze_market_structure(
    candles: Sequence[Candle],
    *,
    left_bars: int = 2,
    right_bars: int = 2,
    interval_ms: int,
    zone_buffer_bps: Decimal = D("10"),
) -> MarketStructureReport:
    """Analyze confirmed pivots and causal structure events.

    A pivot at i is only available at i + right_bars. BOS/CHoCH requires a
    candle close through the most recently confirmed opposing swing level.
    Sweeps are wick excursions through a confirmed level that close back inside.
    """
    _validate(candles, left_bars, right_bars, interval_ms, zone_buffer_bps)
    swings: list[SwingPoint] = []
    events: list[StructureEvent] = []
    zones: list[PriceZone] = []
    previous_high: SwingPoint | None = None
    previous_low: SwingPoint | None = None
    last_high: SwingPoint | None = None
    last_low: SwingPoint | None = None
    bias = StructureBias.UNKNOWN
    broken_highs: set[int] = set()
    broken_lows: set[int] = set()

    for confirmation_index, candle in enumerate(candles):
        bar_close_time_ms = candle.timestamp_ms + interval_ms
        # Preserve levels that were confirmed before this candle. A candle may
        # confirm a newer pivot and break an older swing at the same close.
        reference_high = last_high
        reference_low = last_low
        origin_index = confirmation_index - right_bars
        if origin_index >= left_bars:
            pivot = candles[origin_index]
            left = candles[origin_index-left_bars:origin_index]
            right = candles[origin_index+1:confirmation_index+1]
            is_high = all(pivot.high > item.high for item in left) and all(
                pivot.high > item.high for item in right
            )
            is_low = all(pivot.low < item.low for item in left) and all(
                pivot.low < item.low for item in right
            )

            if is_high:
                point = SwingPoint(
                    SwingKind.HIGH, pivot.high, origin_index, confirmation_index,
                    pivot.timestamp_ms, bar_close_time_ms,
                )
                swings.append(point)
                event_type = StructureEventType.SWING_HIGH
                if previous_high is not None:
                    if point.price > previous_high.price:
                        event_type = StructureEventType.HIGHER_HIGH
                        events.append(StructureEvent(event_type, bar_close_time_ms,
                                                     confirmation_index, point.price, candle.close))
                    elif point.price < previous_high.price:
                        event_type = StructureEventType.LOWER_HIGH
                        events.append(StructureEvent(event_type, bar_close_time_ms,
                                                     confirmation_index, point.price, candle.close))
                events.append(StructureEvent(StructureEventType.SWING_HIGH,
                                             candle.timestamp_ms, confirmation_index,
                                             point.price, candle.close))
                previous_high = last_high = point
                buffer = point.price * zone_buffer_bps / D(10000)
                zones.append(PriceZone(SwingKind.HIGH, point.price-buffer,
                                       point.price+buffer, point.price,
                                       point.origin_time_ms, point.confirmation_time_ms))

            if is_low:
                point = SwingPoint(
                    SwingKind.LOW, pivot.low, origin_index, confirmation_index,
                    pivot.timestamp_ms, candle.timestamp_ms,
                )
                swings.append(point)
                if previous_low is not None:
                    if point.price > previous_low.price:
                        events.append(StructureEvent(StructureEventType.HIGHER_LOW,
                                                     candle.timestamp_ms, confirmation_index,
                                                     point.price, candle.close))
                    elif point.price < previous_low.price:
                        events.append(StructureEvent(StructureEventType.LOWER_LOW,
                                                     candle.timestamp_ms, confirmation_index,
                                                     point.price, candle.close))
                events.append(StructureEvent(StructureEventType.SWING_LOW,
                                             candle.timestamp_ms, confirmation_index,
                                             point.price, candle.close))
                previous_low = last_low = point
                buffer = point.price * zone_buffer_bps / D(10000)
                zones.append(PriceZone(SwingKind.LOW, point.price-buffer,
                                       point.price+buffer, point.price,
                                       point.origin_time_ms, point.confirmation_time_ms))

        # A structure level can be broken only once. Use confirmed pivots only.
        if reference_high is not None and confirmation_index > reference_high.confirmation_index:
            if candle.close > reference_high.price and reference_high.origin_index not in broken_highs:
                kind = (StructureEventType.CHOCH_BULLISH
                        if bias == StructureBias.BEARISH
                        else StructureEventType.BOS_BULLISH)
                events.append(StructureEvent(kind, bar_close_time_ms, confirmation_index,
                                             reference_high.price, candle.close))
                bias = StructureBias.BULLISH
                broken_highs.add(reference_high.origin_index)
            elif candle.high > reference_high.price and candle.close <= reference_high.price:
                events.append(StructureEvent(StructureEventType.LIQUIDITY_SWEEP_HIGH,
                                             candle.timestamp_ms, confirmation_index,
                                             reference_high.price, candle.close))

        if reference_low is not None and confirmation_index > reference_low.confirmation_index:
            if candle.close < reference_low.price and reference_low.origin_index not in broken_lows:
                kind = (StructureEventType.CHOCH_BEARISH
                        if bias == StructureBias.BULLISH
                        else StructureEventType.BOS_BEARISH)
                events.append(StructureEvent(kind, bar_close_time_ms, confirmation_index,
                                             reference_low.price, candle.close))
                bias = StructureBias.BEARISH
                broken_lows.add(reference_low.origin_index)
            elif candle.low < reference_low.price and candle.close >= reference_low.price:
                events.append(StructureEvent(StructureEventType.LIQUIDITY_SWEEP_LOW,
                                             candle.timestamp_ms, confirmation_index,
                                             reference_low.price, candle.close))

    return MarketStructureReport(
        tuple(swings), tuple(events), tuple(zones), bias,
        left_bars, right_bars, interval_ms, zone_buffer_bps,
        candles[-1].timestamp_ms + interval_ms,
    )
