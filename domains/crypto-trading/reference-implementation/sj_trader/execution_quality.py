"""Empirical execution-quality diagnostics from locally captured Nobitex books.

Only measured request round-trip durations are eligible for latency calibration.
Legacy schema-v5 rows were migrated with a zero duration and are conservatively
classified as unknown. These diagnostics do not establish order acceptance/fills.
"""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

class ExecutionQualityError(ValueError):
    pass

def _nearest_rank(values: tuple[int, ...], percentile: int) -> int:
    if not values or percentile not in (50, 95, 99):
        raise ExecutionQualityError("unsupported percentile or empty sample")
    ordered = sorted(values)
    rank = max(1, (percentile * len(ordered) + 99) // 100)
    return ordered[rank - 1]

@dataclass(frozen=True)
class LatencyProfile:
    symbol: str
    requested_samples: int
    measured_samples: int
    unknown_samples: int
    minimum_ms: int | None
    median_ms: int | None
    p95_ms: int | None
    p99_ms: int | None
    maximum_ms: int | None
    minimum_samples_required: int
    calibration_sufficient: bool
    source: str = "local_client_request_round_trip"
    one_way_network_latency_measured: bool = False
    exchange_processing_latency_measured: bool = False

@dataclass(frozen=True)
class SpreadProfile:
    symbol: str
    requested_snapshots: int
    valid_snapshots: int
    invalid_snapshots: int
    median_spread_bps: Decimal | None
    p95_spread_bps: Decimal | None
    maximum_spread_bps: Decimal | None
    source: str = "persisted_visible_top_of_book"
    exchange_fee_included: bool = False

def measure_request_latency(store: Any, *, symbol: str, start_ms: int, end_ms: int,
                            minimum_samples: int = 30) -> LatencyProfile:
    """Summarize measured HTTP request round trips in a local capture interval.

    Zero-duration rows are excluded because schema-v5 migration used zero to
    represent unknown legacy timing. This also conservatively excludes genuine
    same-millisecond requests.
    """
    if not isinstance(symbol, str) or not symbol.strip():
        raise ExecutionQualityError("symbol is required")
    if (isinstance(start_ms, bool) or not isinstance(start_ms, int)
            or isinstance(end_ms, bool) or not isinstance(end_ms, int)
            or start_ms <= 0 or end_ms <= start_ms):
        raise ExecutionQualityError("invalid capture time range")
    if isinstance(minimum_samples, bool) or not isinstance(minimum_samples, int) or minimum_samples < 1:
        raise ExecutionQualityError("minimum_samples must be a positive integer")
    rows = store.orderbook_snapshot_rows_by_capture(symbol, start_ms, end_ms)
    measured, unknown = [], 0
    for row in rows:
        duration, started, captured = row["request_duration_ms"], row["request_started_at_ms"], row["captured_at_ms"]
        if duration is None or started is None or duration <= 0 or captured - started != duration:
            unknown += 1
        else:
            measured.append(int(duration))
    samples = tuple(measured)
    enough = len(samples) >= minimum_samples
    return LatencyProfile(
        symbol, len(rows), len(samples), unknown,
        min(samples) if samples else None,
        _nearest_rank(samples, 50) if samples else None,
        _nearest_rank(samples, 95) if samples else None,
        _nearest_rank(samples, 99) if samples else None,
        max(samples) if samples else None,
        minimum_samples, enough,
    )

def measure_top_of_book_spread(store: Any, *, symbol: str, start_ms: int,
                               end_ms: int) -> SpreadProfile:
    """Measure visible best-bid/ask spread from persisted normalized levels."""
    if not isinstance(symbol, str) or not symbol.strip():
        raise ExecutionQualityError("symbol is required")
    if (isinstance(start_ms, bool) or not isinstance(start_ms, int)
            or isinstance(end_ms, bool) or not isinstance(end_ms, int)
            or start_ms <= 0 or end_ms <= start_ms):
        raise ExecutionQualityError("invalid capture time range")
    rows = store.orderbook_snapshot_rows_by_capture(symbol, start_ms, end_ms)
    spreads, invalid = [], 0
    for row in rows:
        levels = store.orderbook_snapshot_levels(int(row["id"]))
        bids = [Decimal(x["price"]) for x in levels if x["side"] == "bid"]
        asks = [Decimal(x["price"]) for x in levels if x["side"] == "ask"]
        if not bids or not asks:
            invalid += 1
            continue
        bid, ask = max(bids), min(asks)
        midpoint = (bid + ask) / Decimal(2)
        if midpoint <= 0 or ask <= bid:
            invalid += 1
            continue
        spreads.append((ask - bid) / midpoint * Decimal(10000))
    ordered = sorted(spreads)
    def percentile(p):
        if not ordered:
            return None
        return ordered[max(1, (p * len(ordered) + 99) // 100) - 1]
    return SpreadProfile(
        symbol, len(rows), len(spreads), invalid,
        percentile(50), percentile(95), max(spreads) if spreads else None,
    )
