"""Historical visible-depth capacity profiles from locally captured Nobitex books.

The engine sweeps each retained snapshot independently for caller-supplied
base-asset sizes. It reports hypothetical displayed depth, never actual fills.
"""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Iterable
from .orderbook_cost import OrderBookCostError, estimate_stored_snapshot_cost


class DepthProfileError(ValueError):
    pass


@dataclass(frozen=True)
class DepthSizeResult:
    side: str
    requested_base_quantity: Decimal
    snapshots: int
    fully_filled: int
    partial: int
    stale: int
    invalid: int
    full_fill_coverage: Decimal
    median_shortfall_bps: Decimal | None
    p95_shortfall_bps: Decimal | None
    median_executed_quote_notional: Decimal | None


@dataclass(frozen=True)
class DepthProfileReport:
    symbol: str
    start_ms: int
    end_ms: int
    snapshot_count: int
    results: tuple[DepthSizeResult, ...]
    hypothetical_only: bool = True
    actual_fills_verified: bool = False
    source: str = "locally_captured_public_orderbook_snapshots"


def _nearest_rank(values: list[Decimal], percentile: int) -> Decimal | None:
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, (percentile * len(ordered) + 99) // 100)
    return ordered[rank - 1]


def _median(values: list[Decimal]) -> Decimal | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / Decimal(2)


def evaluate_depth_size_profile(
    store: Any, *, symbol: str, start_ms: int, end_ms: int,
    base_quantities: Iterable[Decimal],
    maximum_exchange_age_ms: int = 2_000,
) -> DepthProfileReport:
    """Sweep requested sizes against every stored snapshot in a capture window.

    Spread/impact statistics are computed only for fully filled sizes. Partial
    observations remain visible in coverage counts but their partial VWAP is
    not mixed into full-size execution-cost percentiles.
    """
    if not isinstance(symbol, str) or not symbol.strip():
        raise DepthProfileError("symbol is required")
    if (isinstance(start_ms, bool) or not isinstance(start_ms, int)
            or isinstance(end_ms, bool) or not isinstance(end_ms, int)
            or start_ms <= 0 or end_ms <= start_ms):
        raise DepthProfileError("invalid capture time range")
    if (isinstance(maximum_exchange_age_ms, bool)
            or not isinstance(maximum_exchange_age_ms, int)
            or maximum_exchange_age_ms < 0):
        raise DepthProfileError("maximum_exchange_age_ms must be non-negative integer")
    try:
        quantities = tuple(base_quantities)
    except TypeError as exc:
        raise DepthProfileError("base_quantities must be iterable") from exc
    if not quantities or len(quantities) > 50:
        raise DepthProfileError("provide between 1 and 50 base quantities")
    if any(not isinstance(q, Decimal) or not q.is_finite() or q <= 0 for q in quantities):
        raise DepthProfileError("quantities must be finite positive Decimal values")
    if len(set(quantities)) != len(quantities):
        raise DepthProfileError("base quantities must be unique")

    rows = store.orderbook_snapshot_rows_by_capture(symbol, start_ms, end_ms)
    results = []
    for side in ("buy", "sell"):
        for quantity in quantities:
            full = partial = stale = invalid = 0
            shortfalls: list[Decimal] = []
            notionals: list[Decimal] = []
            for row in rows:
                snapshot_id = int(row["id"])
                captured_at = int(row["captured_at_ms"])
                try:
                    estimate = estimate_stored_snapshot_cost(
                        store, snapshot_id, side=side,
                        base_quantity=quantity, now_ms=captured_at,
                        maximum_age_ms=maximum_exchange_age_ms,
                    )
                except OrderBookCostError as exc:
                    if "stale" in str(exc):
                        stale += 1
                    else:
                        invalid += 1
                    continue
                if estimate.fully_filled:
                    full += 1
                    if estimate.implementation_shortfall_bps is not None:
                        shortfalls.append(estimate.implementation_shortfall_bps)
                    notionals.append(estimate.executed_quote_notional)
                else:
                    partial += 1
            total = len(rows)
            results.append(DepthSizeResult(
                side=side, requested_base_quantity=quantity,
                snapshots=total, fully_filled=full, partial=partial,
                stale=stale, invalid=invalid,
                full_fill_coverage=Decimal(full) / Decimal(total) if total else Decimal(0),
                median_shortfall_bps=_median(shortfalls),
                p95_shortfall_bps=_nearest_rank(shortfalls, 95),
                median_executed_quote_notional=_median(notionals),
            ))
    return DepthProfileReport(
        symbol, start_ms, end_ms, len(rows), tuple(results)
    )
