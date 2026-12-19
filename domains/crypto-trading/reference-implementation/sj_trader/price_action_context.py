"""Point-in-time multi-timeframe price-action context for research only."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Sequence
from .indicators import Candle
from .market_structure import MarketStructureReport, analyze_market_structure
from .candlestick_patterns import PatternMatch, detect_candlestick_patterns
class PriceActionContextError(ValueError):
    pass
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
    structural_alignment: str
    bullish_timeframes: int
    bearish_timeframes: int
    hypothetical_only: bool = True
    grants_trade_authority: bool = False
def _validate_timeframe(item: TimeframeInput) -> None:
    if not isinstance(item, TimeframeInput):
        raise PriceActionContextError("all entries must be TimeframeInput")
    if not isinstance(item.name, str) or not item.name.strip():
        raise PriceActionContextError("timeframe name must be non-empty")
    if isinstance(item.interval_ms, bool) or not isinstance(item.interval_ms, int) or item.interval_ms <= 0:
        raise PriceActionContextError("interval_ms must be a positive integer")
    if not item.candles or any(not isinstance(c, Candle) for c in item.candles):
        raise PriceActionContextError("timeframe must contain Candle history")
    if any(b.timestamp_ms <= a.timestamp_ms for a,b in zip(item.candles,item.candles[1:])):
        raise PriceActionContextError("candle start timestamps must be strictly increasing")
def build_multi_timeframe_price_action_context(timeframes: Sequence[TimeframeInput], *,
    as_of_time_ms: int, left_bars: int = 2, right_bars: int = 2,
    zone_buffer_bps=None) -> MultiTimeframePriceActionReport:
    """Build an as-of snapshot using only bars closed by as_of_time_ms."""
    if isinstance(as_of_time_ms,bool) or not isinstance(as_of_time_ms,int) or as_of_time_ms<=0:
        raise PriceActionContextError("as_of_time_ms must be a positive integer")
    if not timeframes:
        raise PriceActionContextError("at least one timeframe is required")
    names=set(); reports=[]
    for item in timeframes:
        _validate_timeframe(item)
        if item.name in names:
            raise PriceActionContextError("timeframe names must be unique")
        names.add(item.name)
        completed=tuple(c for c in item.candles if c.timestamp_ms+item.interval_ms<=as_of_time_ms)
        if not completed:
            raise PriceActionContextError(f"no completed candles available for timeframe {item.name}")
        if any(b.timestamp_ms-a.timestamp_ms!=item.interval_ms for a,b in zip(completed,completed[1:])):
            raise PriceActionContextError(f"gapped history in timeframe {item.name}")
        kwargs={"left_bars":left_bars,"right_bars":right_bars,"interval_ms":item.interval_ms}
        if zone_buffer_bps is not None:
            kwargs["zone_buffer_bps"]=zone_buffer_bps
        structure=analyze_market_structure(completed,**kwargs)
        patterns=detect_candlestick_patterns(completed,interval_ms=item.interval_ms)
        reports.append(TimeframePriceAction(item.name,item.interval_ms,len(completed),
            completed[-1].timestamp_ms+item.interval_ms,structure,patterns))
    biases={r.structure.bias.value for r in reports if r.structure.bias.value in {"bullish","bearish"}}
    bullish=sum(r.structure.bias.value=="bullish" for r in reports)
    bearish=sum(r.structure.bias.value=="bearish" for r in reports)
    alignment=("bullish" if biases=={"bullish"} else "bearish" if biases=={"bearish"}
               else "conflicting" if len(biases)>1 else "unknown")
    return MultiTimeframePriceActionReport(as_of_time_ms,tuple(reports),alignment,bullish,bearish)
def build_walk_forward_price_action_contexts(timeframes: Sequence[TimeframeInput], *,
    decision_times_ms: Sequence[int], left_bars: int = 2, right_bars: int = 2,
    zone_buffer_bps=None) -> tuple[MultiTimeframePriceActionReport,...]:
    """Create one as-of context per decision time; later bars cannot leak backward."""
    if not decision_times_ms:
        raise PriceActionContextError("decision_times_ms must not be empty")
    if any(isinstance(t,bool) or not isinstance(t,int) or t<=0 for t in decision_times_ms):
        raise PriceActionContextError("decision times must be positive integer milliseconds")
    if any(b<=a for a,b in zip(decision_times_ms,decision_times_ms[1:])):
        raise PriceActionContextError("decision times must be strictly increasing")
    return tuple(build_multi_timeframe_price_action_context(timeframes,as_of_time_ms=t,
        left_bars=left_bars,right_bars=right_bars,zone_buffer_bps=zone_buffer_bps)
        for t in decision_times_ms)
