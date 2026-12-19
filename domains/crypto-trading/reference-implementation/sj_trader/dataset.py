"""Provenance-aware historical dataset manifests for Nobitex candle research."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from .candles import AggregatedCandle


class DatasetError(ValueError):
    pass


@dataclass(frozen=True)
class DatasetGap:
    start_ms: int
    end_ms: int


@dataclass(frozen=True)
class HistoricalDatasetManifest:
    venue: str
    symbol: str
    interval_ms: int
    requested_start_ms: int
    requested_end_ms: int
    generated_at_ms: int
    source_endpoint: str
    collection_batch_count: int
    observed_closed_candles: int
    expected_slots: int
    coverage_ratio: Decimal
    gaps: tuple[DatasetGap, ...]
    dataset_sha256: str
    completeness: str = "observed_partial_stream"


def build_dataset_manifest(
    candles: Iterable[AggregatedCandle],
    *,
    symbol: str,
    interval_ms: int,
    requested_start_ms: int,
    requested_end_ms: int,
    generated_at_ms: int,
    source_endpoint: str,
    collection_batch_count: int,
) -> HistoricalDatasetManifest:
    """Describe only observed closed candles; never infer missing bars as zero-volume.

    The polling collector consumes a recent-trades endpoint, not a guaranteed
    complete historical feed. Therefore coverage is a count of observed closed
    candle slots, not proof that all market activity was captured.
    """
    if not symbol or symbol != "BTCIRT":
        raise DatasetError("this initial dataset builder is restricted to Nobitex BTCIRT")
    if source_endpoint not in {"/v2/trades/BTCIRT", "/market/udf/history"}:
        raise DatasetError("source_endpoint must be a supported Nobitex BTCIRT public market-data endpoint")
    for name, value in (
        ("interval_ms", interval_ms),
        ("requested_start_ms", requested_start_ms),
        ("requested_end_ms", requested_end_ms),
        ("generated_at_ms", generated_at_ms),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise DatasetError(f"{name} must be a positive integer")
    if interval_ms <= 0 or requested_end_ms <= requested_start_ms:
        raise DatasetError("invalid interval or requested time range")
    if requested_start_ms % interval_ms or requested_end_ms % interval_ms:
        raise DatasetError("requested boundaries must align to candle interval")
    if isinstance(collection_batch_count, bool) or not isinstance(collection_batch_count, int) or collection_batch_count < 0:
        raise DatasetError("collection_batch_count must be a non-negative integer")

    expected = (requested_end_ms - requested_start_ms) // interval_ms
    selected = []
    for item in candles:
        if not isinstance(item, AggregatedCandle) or item.interval_ms != interval_ms:
            raise DatasetError("all records must be AggregatedCandle at the requested interval")
        if not item.is_closed:
            continue
        if requested_start_ms <= item.start_ms < requested_end_ms:
            selected.append(item)
    selected.sort(key=lambda x: x.start_ms)
    starts = [x.start_ms for x in selected]
    if len(starts) != len(set(starts)):
        raise DatasetError("duplicate candle start timestamps are not allowed")
    # Exchange OHLC boundaries can follow the venue's local timezone. Infer
    # the phase from observed bars instead of assuming Unix-epoch alignment.
    phase = starts[0] % interval_ms if starts else 0
    if requested_start_ms % interval_ms != phase or requested_end_ms % interval_ms != phase:
        raise DatasetError("requested boundaries must align to the observed candle phase")
    if any(ts % interval_ms != phase for ts in starts):
        raise DatasetError("candle timestamps do not share one interval phase")

    present = set(starts)
    missing = [ts for ts in range(requested_start_ms, requested_end_ms, interval_ms) if ts not in present]
    gaps = []
    for ts in missing:
        if gaps and gaps[-1].end_ms == ts:
            gaps[-1] = DatasetGap(gaps[-1].start_ms, ts + interval_ms)
        else:
            gaps.append(DatasetGap(ts, ts + interval_ms))

    canonical = [
        {
            "start_ms": item.start_ms,
            "open": str(item.candle.open),
            "high": str(item.candle.high),
            "low": str(item.candle.low),
            "close": str(item.candle.close),
            "volume": str(item.candle.volume),
            "trade_count": item.trade_count,
        }
        for item in selected
    ]
    digest = hashlib.sha256(json.dumps(
        canonical, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()
    ratio = Decimal(len(selected)) / Decimal(expected) if expected else Decimal(0)
    return HistoricalDatasetManifest(
        venue="nobitex",
        symbol=symbol,
        interval_ms=interval_ms,
        requested_start_ms=requested_start_ms,
        requested_end_ms=requested_end_ms,
        generated_at_ms=generated_at_ms,
        source_endpoint=source_endpoint,
        collection_batch_count=collection_batch_count,
        observed_closed_candles=len(selected),
        expected_slots=expected,
        coverage_ratio=ratio,
        gaps=tuple(gaps),
        dataset_sha256=digest,
    )
