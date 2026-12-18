"""Conservative quality checks for Nobitex market data.

Checks report anomalies; they never silently repair, deduplicate, or fabricate data.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from .candles import AggregatedCandle
from .market_data import PublicTrade


@dataclass(frozen=True)
class QualityIssue:
    code: str
    severity: str
    message: str
    row_index: int | None = None
    timestamp_ms: int | None = None


@dataclass(frozen=True)
class TradeQualityReport:
    row_count: int
    issues: tuple[QualityIssue, ...]

    @property
    def is_acceptable(self) -> bool:
        return not any(x.severity == "error" for x in self.issues)


@dataclass(frozen=True)
class CandleQualityReport:
    row_count: int
    gaps: tuple[tuple[int, int], ...]
    issues: tuple[QualityIssue, ...]

    @property
    def is_acceptable(self) -> bool:
        return not any(x.severity == "error" for x in self.issues)


def inspect_trades(
    trades: Iterable[PublicTrade],
    *,
    received_at_ms: int,
    max_age_ms: int = 120_000,
    future_tolerance_ms: int = 5_000,
) -> TradeQualityReport:
    """Inspect one response batch in its original order.

    Identical rows are reported as duplicate candidates only. Without a stable
    exchange trade ID, they are not removed: two legitimate trades may look alike.
    """
    if received_at_ms <= 0 or max_age_ms < 0 or future_tolerance_ms < 0:
        raise ValueError("invalid quality-check time configuration")
    rows = tuple(trades)
    issues: list[QualityIssue] = []
    seen: dict[tuple[int, Decimal, Decimal, str], int] = {}
    previous_time: int | None = None

    for index, trade in enumerate(rows):
        if not isinstance(trade, PublicTrade):
            issues.append(QualityIssue("invalid_record", "error",
                                       "Row is not a PublicTrade instance", index))
            continue
        numeric_values = (trade.price, trade.volume)
        numeric_valid = all(
            isinstance(value, Decimal) and value.is_finite()
            for value in numeric_values
        )
        timestamp_valid = (
            isinstance(trade.timestamp_ms, int)
            and not isinstance(trade.timestamp_ms, bool)
            and trade.timestamp_ms > 0
        )
        if (not timestamp_valid or not numeric_valid
                or trade.price <= 0 or trade.volume < 0):
            issues.append(QualityIssue("invalid_numeric", "error",
                                       "Timestamp, price or volume is outside the accepted domain",
                                       index,
                                       trade.timestamp_ms if timestamp_valid else None))
            continue
        if trade.side not in {"buy", "sell"}:
            issues.append(QualityIssue("invalid_side", "error",
                                       "Trade side is not buy or sell", index,
                                       trade.timestamp_ms))
        if previous_time is not None and trade.timestamp_ms < previous_time:
            issues.append(QualityIssue("out_of_order", "warning",
                                       "Trade timestamps are not non-decreasing in response order",
                                       index, trade.timestamp_ms))
        previous_time = trade.timestamp_ms

        age = received_at_ms - trade.timestamp_ms
        if age > max_age_ms:
            issues.append(QualityIssue("stale_trade", "warning",
                                       "Trade is older than the configured freshness threshold",
                                       index, trade.timestamp_ms))
        elif age < -future_tolerance_ms:
            issues.append(QualityIssue("future_trade", "error",
                                       "Trade timestamp is too far ahead of receive time",
                                       index, trade.timestamp_ms))

        fingerprint = (trade.timestamp_ms, trade.price, trade.volume, trade.side)
        if fingerprint in seen:
            issues.append(QualityIssue("duplicate_candidate", "warning",
                                       f"Identical-looking row also appears at index {seen[fingerprint]}; retained",
                                       index, trade.timestamp_ms))
        else:
            seen[fingerprint] = index

    return TradeQualityReport(len(rows), tuple(issues))


def inspect_candles(
    candles: Iterable[AggregatedCandle],
    *,
    interval_ms: int,
) -> CandleQualityReport:
    """Validate candle boundaries/order and report missing starts between rows.

    A gap is an observed timestamp discontinuity, not proof of lost exchange data:
    this feed may legitimately have no trades in an interval.
    """
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, int) or interval_ms <= 0:
        raise ValueError("interval_ms must be a positive integer")
    rows = tuple(candles)
    issues: list[QualityIssue] = []
    starts: list[int] = []

    for index, item in enumerate(rows):
        if not isinstance(item, AggregatedCandle):
            issues.append(QualityIssue("invalid_candle", "error",
                                       "Row is not an AggregatedCandle", index))
            continue
        c = item.candle
        decimal_fields = (c.open, c.high, c.low, c.close, c.volume)
        if not all(isinstance(value, Decimal) and value.is_finite()
                   for value in decimal_fields):
            issues.append(QualityIssue("invalid_candle_numeric", "error",
                                       "Candle values must be finite Decimal numbers",
                                       index, c.timestamp_ms))
            continue
        if (not isinstance(c.timestamp_ms, int)
                or isinstance(c.timestamp_ms, bool) or c.timestamp_ms < 0):
            issues.append(QualityIssue("invalid_candle_time", "error",
                                       "Candle timestamp must be a non-negative integer",
                                       index))
            continue
        if item.interval_ms != interval_ms:
            issues.append(QualityIssue("interval_mismatch", "error",
                                       "Candle interval differs from requested interval",
                                       index, c.timestamp_ms))
        if c.timestamp_ms % interval_ms != 0:
            issues.append(QualityIssue("unaligned_candle", "error",
                                       "Candle start is not aligned to UTC epoch interval",
                                       index, c.timestamp_ms))
        if c.low > c.high or c.low > min(c.open, c.close) or c.high < max(c.open, c.close):
            issues.append(QualityIssue("invalid_ohlc", "error",
                                       "OHLC bounds are inconsistent", index, c.timestamp_ms))
        if c.volume < 0 or item.trade_count < 0:
            issues.append(QualityIssue("invalid_volume_or_count", "error",
                                       "Volume and trade count must be non-negative",
                                       index, c.timestamp_ms))
        starts.append(c.timestamp_ms)

    gaps: list[tuple[int, int]] = []
    for previous, current in zip(starts, starts[1:]):
        if current <= previous:
            issues.append(QualityIssue("non_increasing_candle_time", "error",
                                       "Candle starts must be strictly increasing",
                                       timestamp_ms=current))
        elif current - previous > interval_ms:
            gaps.append((previous + interval_ms, current))
            issues.append(QualityIssue("timestamp_gap", "warning",
                                       "One or more candle starts are absent; cause is unknown",
                                       timestamp_ms=current))
    return CandleQualityReport(len(rows), tuple(gaps), tuple(issues))
