"""Point-in-time multi-timeframe price-action context for research only.

Candle.timestamp_ms is the interval start. A candle is available only at
timestamp_ms + interval_ms. Incomplete higher-timeframe bars are not included.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Sequence

from .candlestick_patterns import PatternMatch, detect_candlestick_patterns
from .indicators import Candle
from .market_structure import MarketStructureReport, analyze_market_structure


class PriceActionContextError(ValueError):
    """Invalid or inconsistent point-in-time price-action input."""


class StructuralAlignment(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    CONFLICTING = "conflicting"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class TimeframeInput:
    name: str
    interval_ms: int
    candles: tuple[Candle, ...]


@dataclass(frozen=True)
class TimeframePriceAction:
    name: str
    interval_ms: int
    completed_candle_count: int
    latest_available_time_ms: int
    structure: MarketStructureReport
    patterns: tuple[PatternMatch, ...]


@dataclass(frozen=True)
class MultiTimeframePriceActionReport:
    as_of_time_ms: int
    timeframes: tuple[TimeframePriceAction, ...]
    structural_alignment: StructuralAlignment
    bullish_timeframes: int
    bearish_timeframes: int
    unavailable_timeframes: tuple[str, ...] = ()
    hypothetical_only: bool = True
    grants_trade_authority: bool = False


def _validate_timeframe(item: TimeframeInput) -> None:
    if not isinstance(item, TimeframeInput):
        raise PriceActionContextError("all entries must be TimeframeInput")
    if not isinstance(item.name, str) or not item.name.strip():
        raise PriceActionContextError("timeframe name must be non-empty")
    if (isinstance(item.interval_ms, bool) or not isinstance(item.interval_ms, int)
            or item.interval_ms <= 0):
        raise PriceActionContextError("interval_ms must be a positive integer")
    if not item.candles or any(not isinstance(candle, Candle) for candle in item.candles):
        raise PriceActionContextError("timeframe must contain Candle history")
    if any(right.timestamp_ms <= left.timestamp_ms
           for left, right in zip(item.candles, item.candles[1:])):
        raise PriceActionContextError("candle start timestamps must be strictly increasing")


def build_multi_timeframe_price_action_context(
    timeframes: Sequence[TimeframeInput],
    *,
    as_of_time_ms: int,
    left_bars: int = 2,
    right_bars: int = 2,
    zone_buffer_bps: Decimal | None = None,
) -> MultiTimeframePriceActionReport:
    """Build an as-of snapshot using only bars closed by as_of_time_ms."""
    if (isinstance(as_of_time_ms, bool) or not isinstance(as_of_time_ms, int)
            or as_of_time_ms <= 0):
        raise PriceActionContextError("as_of_time_ms must be a positive integer")
    if not timeframes:
        raise PriceActionContextError("at least one timeframe is required")

    names: set[str] = set()
    reports: list[TimeframePriceAction] = []
    unavailable: list[str] = []

    for item in timeframes:
        _validate_timeframe(item)
        if item.name in names:
            raise PriceActionContextError("timeframe names must be unique")
        names.add(item.name)

        completed = tuple(
            candle for candle in item.candles
            if candle.timestamp_ms + item.interval_ms <= as_of_time_ms
        )
        if not completed:
            unavailable.append(item.name)
            continue
        if any(right.timestamp_ms - left.timestamp_ms != item.interval_ms
               for left, right in zip(completed, completed[1:])):
            raise PriceActionContextError(f"gapped history in timeframe {item.name}")

        structure_args = {
            "left_bars": left_bars,
            "right_bars": right_bars,
            "interval_ms": item.interval_ms,
        }
        if zone_buffer_bps is not None:
            structure_args["zone_buffer_bps"] = zone_buffer_bps

        structure = analyze_market_structure(completed, **structure_args)
        patterns = detect_candlestick_patterns(completed, interval_ms=item.interval_ms)
        reports.append(TimeframePriceAction(
            name=item.name,
            interval_ms=item.interval_ms,
            completed_candle_count=len(completed),
            latest_available_time_ms=completed[-1].timestamp_ms + item.interval_ms,
            structure=structure,
            patterns=patterns,
        ))

    biases = {
        report.structure.bias for report in reports
        if report.structure.bias in {StructuralAlignment.BULLISH, StructuralAlignment.BEARISH}
    }
    bullish = sum(report.structure.bias.value == "bullish" for report in reports)
    bearish = sum(report.structure.bias.value == "bearish" for report in reports)

    if biases == {StructuralAlignment.BULLISH}:
        alignment = StructuralAlignment.BULLISH
    elif biases == {StructuralAlignment.BEARISH}:
        alignment = StructuralAlignment.BEARISH
    elif len(biases) > 1:
        alignment = StructuralAlignment.CONFLICTING
    else:
        alignment = StructuralAlignment.UNKNOWN

    return MultiTimeframePriceActionReport(
        as_of_time_ms=as_of_time_ms,
        timeframes=tuple(reports),
        structural_alignment=alignment,
        bullish_timeframes=bullish,
        bearish_timeframes=bearish,
        unavailable_timeframes=tuple(unavailable),
    )


def build_walk_forward_price_action_contexts(
    timeframes: Sequence[TimeframeInput],
    *,
    decision_times_ms: Sequence[int],
    left_bars: int = 2,
    right_bars: int = 2,
    zone_buffer_bps: Decimal | None = None,
) -> tuple[MultiTimeframePriceActionReport, ...]:
    """Create one as-of context per decision time; later bars cannot leak backward."""
    if not decision_times_ms:
        raise PriceActionContextError("decision_times_ms must not be empty")
    if any(isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp <= 0
           for timestamp in decision_times_ms):
        raise PriceActionContextError("decision times must be positive integer milliseconds")
    if any(right <= left for left, right in zip(decision_times_ms, decision_times_ms[1:])):
        raise PriceActionContextError("decision times must be strictly increasing")

    return tuple(
        build_multi_timeframe_price_action_context(
            timeframes,
            as_of_time_ms=decision_time,
            left_bars=left_bars,
            right_bars=right_bars,
            zone_buffer_bps=zone_buffer_bps,
        )
        for decision_time in decision_times_ms
    )
