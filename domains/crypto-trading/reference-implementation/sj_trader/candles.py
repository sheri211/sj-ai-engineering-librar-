"""Deterministic OHLCV aggregation for Nobitex public trade records."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable
from .indicators import Candle, IndicatorError
from .market_data import PublicTrade

class CandleBuildError(ValueError):
    pass

@dataclass(frozen=True)
class AggregatedCandle:
    candle: Candle
    interval_ms: int
    trade_count: int
    is_closed: bool

    @property
    def start_ms(self) -> int:
        return self.candle.timestamp_ms

    @property
    def end_ms(self) -> int:
        return self.start_ms + self.interval_ms

def build_candles(
    trades: Iterable[PublicTrade],
    interval_ms: int,
    *,
    as_of_ms: int,
) -> tuple[AggregatedCandle, ...]:
    """Aggregate trades into UTC epoch-aligned candles; never fabricate empty bars.

    A candle is closed only when its exclusive end boundary is <= as_of_ms.
    Identical-looking trades are NOT deduplicated because the public trade
    contract does not provide a stable unique trade ID; dedup belongs upstream
    where exchange IDs or persisted ingestion keys are available.
    """
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, int) or interval_ms <= 0:
        raise CandleBuildError("interval_ms must be a positive integer")
    if isinstance(as_of_ms, bool) or not isinstance(as_of_ms, int) or as_of_ms <= 0:
        raise CandleBuildError("as_of_ms must be a positive Unix-millisecond timestamp")
    rows = tuple(trades)
    for row in rows:
        if not isinstance(row, PublicTrade):
            raise CandleBuildError("all rows must be PublicTrade instances")
        if row.timestamp_ms <= 0 or row.price <= 0 or row.volume < 0:
            raise CandleBuildError("trade timestamp/price/volume is invalid")
        if row.side not in {"buy", "sell"}:
            raise CandleBuildError("trade side is invalid")
    ordered = sorted(rows, key=lambda x: x.timestamp_ms)
    buckets: dict[int, list[PublicTrade]] = {}
    for trade in ordered:
        start = (trade.timestamp_ms // interval_ms) * interval_ms
        buckets.setdefault(start, []).append(trade)
    result=[]
    for start, items in sorted(buckets.items()):
        prices=[x.price for x in items]
        volume=sum((x.volume for x in items), Decimal("0"))
        try:
            candle=Candle(
                timestamp_ms=start,
                open=prices[0],
                high=max(prices),
                low=min(prices),
                close=prices[-1],
                volume=volume,
            )
        except IndicatorError as exc:
            raise CandleBuildError("aggregated OHLCV failed validation") from exc
        result.append(AggregatedCandle(
            candle=candle,
            interval_ms=interval_ms,
            trade_count=len(items),
            is_closed=(start + interval_ms <= as_of_ms),
        ))
    return tuple(result)
