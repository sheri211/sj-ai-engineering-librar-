"""Quality gate for forward-captured Nobitex order-book observations."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
from typing import Any

class CaptureValidationError(ValueError):
    pass

@dataclass(frozen=True)
class OrderBookCaptureQuality:
    symbol: str
    snapshots: int
    distinct_payloads: int
    duplicate_payload_ratio: float
    median_interval_ms: int | None
    p95_interval_ms: int | None
    maximum_interval_ms: int | None
    future_exchange_timestamps: int
    stale_exchange_timestamps: int
    request_timing_measured: int
    request_timing_unknown: int
    eligible_for_research: bool
    blockers: tuple[str, ...]
    historical_backfill_available: bool = False
    actual_execution_verified: bool = False

def _nearest_rank(values: list[int], percentile: int) -> int | None:
    if not values: return None
    ordered=sorted(values)
    return ordered[max(1,(percentile*len(ordered)+99)//100)-1]

def validate_orderbook_capture(store: Any, *, symbol: str, start_ms: int, end_ms: int,
                                minimum_snapshots: int = 100,
                                maximum_exchange_age_ms: int = 5000,
                                maximum_gap_ms: int = 30000,
                                maximum_duplicate_ratio: float = 0.50) -> OrderBookCaptureQuality:
    if not isinstance(symbol,str) or not symbol.strip(): raise CaptureValidationError("symbol is required")
    if (isinstance(start_ms,bool) or not isinstance(start_ms,int) or start_ms<=0
        or isinstance(end_ms,bool) or not isinstance(end_ms,int) or end_ms<=start_ms):
        raise CaptureValidationError("invalid capture interval")
    if isinstance(minimum_snapshots,bool) or not isinstance(minimum_snapshots,int) or minimum_snapshots<2:
        raise CaptureValidationError("minimum_snapshots must be >= 2")
    if isinstance(maximum_exchange_age_ms,bool) or not isinstance(maximum_exchange_age_ms,int) or maximum_exchange_age_ms<0:
        raise CaptureValidationError("maximum_exchange_age_ms must be non-negative")
    if isinstance(maximum_gap_ms,bool) or not isinstance(maximum_gap_ms,int) or maximum_gap_ms<1:
        raise CaptureValidationError("maximum_gap_ms must be positive")
    if isinstance(maximum_duplicate_ratio,bool) or not isinstance(maximum_duplicate_ratio,(float,int)) or not 0<=maximum_duplicate_ratio<=1:
        raise CaptureValidationError("maximum_duplicate_ratio must be in [0,1]")
    rows=store.orderbook_snapshot_rows_by_capture(symbol,start_ms,end_ms)
    intervals=[]; future=0; stale=0; measured=0; unknown=0; hashes=[]; previous=None
    for row in rows:
        captured=int(row["captured_at_ms"]); exchange=int(row["exchange_update_ms"])
        if exchange>captured: future+=1
        if captured-exchange<0 or captured-exchange>maximum_exchange_age_ms: stale+=1
        if previous is not None:
            delta=captured-previous
            if delta<=0: raise CaptureValidationError("capture timestamps are not strictly increasing")
            intervals.append(delta)
        previous=captured
        digest=row["payload_sha256"]
        if not isinstance(digest,str) or len(digest)!=64:
            raise CaptureValidationError("snapshot payload hash is malformed")
        try: int(digest,16)
        except ValueError: raise CaptureValidationError("snapshot payload hash is not hexadecimal") from None
        raw_payload=row["raw_payload"]
        if not isinstance(raw_payload,(bytes,bytearray)) or hashlib.sha256(raw_payload).hexdigest()!=digest:
            raise CaptureValidationError("stored raw payload does not match its SHA-256 digest")
        hashes.append(digest)
        duration=row["request_duration_ms"]; started=row["request_started_at_ms"]
        if duration is not None and started is not None and int(duration)>0 and captured-int(started)==int(duration): measured+=1
        else: unknown+=1
    count=len(rows); distinct=len(set(hashes)); duplicate_ratio=(count-distinct)/count if count else 1.0
    blockers=[]
    if count<minimum_snapshots: blockers.append("insufficient_snapshot_count")
    if future: blockers.append("future_exchange_timestamps")
    if stale: blockers.append("stale_or_invalid_exchange_timestamps")
    if intervals and max(intervals)>maximum_gap_ms: blockers.append("capture_gaps_exceed_limit")
    if duplicate_ratio>maximum_duplicate_ratio: blockers.append("excessive_repeated_payloads")
    return OrderBookCaptureQuality(symbol,count,distinct,duplicate_ratio,_nearest_rank(intervals,50),
        _nearest_rank(intervals,95),max(intervals) if intervals else None,future,stale,measured,unknown,
        not blockers,tuple(blockers))
