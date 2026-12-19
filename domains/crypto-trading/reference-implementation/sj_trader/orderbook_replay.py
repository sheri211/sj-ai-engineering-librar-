"""Point-in-time replay of locally captured Nobitex order-book snapshots.

A snapshot is eligible only after its local captured_at_ms. Exchange update time
is separately checked for future timestamps and freshness. This is hypothetical
visible-depth execution analysis, not a claim about actual fills or queue position.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Iterable

from .orderbook_cost import (
    DepthCostEstimate,
    OrderBookCostError,
    estimate_stored_snapshot_cost,
)


@dataclass(frozen=True)
class OrderBookDecision:
    decision_time_ms: int
    side: Literal["buy", "sell"]
    base_quantity: Decimal
    observation_time_ms: int | None = None


@dataclass(frozen=True)
class ReplayObservation:
    decision_time_ms: int
    side: Literal["buy", "sell"]
    requested_base_quantity: Decimal
    observation_time_ms: int
    snapshot_id: int | None
    snapshot_capture_age_ms: int | None
    status: Literal["estimated", "partial", "missing", "stale", "invalid"]
    reason: str | None
    estimate: DepthCostEstimate | None


@dataclass(frozen=True)
class OrderBookReplayReport:
    symbol: str
    observations: tuple[ReplayObservation, ...]
    requested_count: int
    estimated_count: int
    fully_filled_count: int
    partial_count: int
    missing_count: int
    stale_count: int
    invalid_count: int
    full_fill_coverage: Decimal
    median_shortfall_bps: Decimal | None
    p95_shortfall_bps: Decimal | None
    hypothetical_only: bool = True
    actual_fills_verified: bool = False


def _validate_decision(item: OrderBookDecision) -> None:
    if not isinstance(item, OrderBookDecision):
        raise ValueError("decisions must contain OrderBookDecision records")
    if isinstance(item.decision_time_ms, bool) or not isinstance(item.decision_time_ms, int) or item.decision_time_ms <= 0:
        raise ValueError("decision_time_ms must be a positive integer")
    if item.side not in ("buy", "sell"):
        raise ValueError("decision side must be buy or sell")
    if not isinstance(item.base_quantity, Decimal) or not item.base_quantity.is_finite() or item.base_quantity <= 0:
        raise ValueError("base_quantity must be a finite positive Decimal")
    if item.observation_time_ms is not None:
        if (isinstance(item.observation_time_ms, bool)
                or not isinstance(item.observation_time_ms, int)
                or item.observation_time_ms < item.decision_time_ms):
            raise ValueError("observation_time_ms must be an integer no earlier than decision_time_ms")


def replay_orderbook_decisions(
    store,
    *,
    symbol: str,
    decisions: Iterable[OrderBookDecision],
    maximum_capture_age_ms: int = 2_000,
    maximum_exchange_age_ms: int = 2_000,
) -> OrderBookReplayReport:
    """Use only the latest snapshot captured no later than each decision time.

    Selection uses observation_time_ms when supplied (for example, next-bar
    execution time), otherwise decision_time_ms. The signal's decision time is
    retained separately. Selection is based on captured_at_ms, not lastUpdate.
    The chosen snapshot is not replaced by an older one if it is stale or invalid: doing so
    would conceal data-quality failures.
    """
    if not isinstance(symbol, str) or not symbol:
        raise ValueError("symbol is required")
    for value, name in (
        (maximum_capture_age_ms, "maximum_capture_age_ms"),
        (maximum_exchange_age_ms, "maximum_exchange_age_ms"),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")

    requested = tuple(decisions)
    for item in requested:
        _validate_decision(item)

    if not requested:
        return OrderBookReplayReport(
            symbol, (), 0, 0, 0, 0, 0, 0, 0, Decimal(0), None, None
        )

    observations: list[ReplayObservation] = []
    selected_by_time = {}

    for decision in requested:
        reference_time = (
            decision.observation_time_ms
            if decision.observation_time_ms is not None
            else decision.decision_time_ms
        )
        if reference_time not in selected_by_time:
            selected_by_time[reference_time] = (
                store.latest_orderbook_snapshot_before_capture(symbol, reference_time)
            )
        selected = selected_by_time[reference_time]
        if selected is None:
            observations.append(ReplayObservation(
                decision.decision_time_ms, decision.side, decision.base_quantity,
                reference_time, None, None, "missing", "no_snapshot_captured_before_decision", None
            ))
            continue

        snapshot_id = int(selected["id"])
        capture_age = reference_time - int(selected["captured_at_ms"])
        if capture_age > maximum_capture_age_ms:
            observations.append(ReplayObservation(
                decision.decision_time_ms, decision.side, decision.base_quantity,
                reference_time, snapshot_id, capture_age, "stale", "captured_snapshot_too_old", None
            ))
            continue
        if int(selected["exchange_update_ms"]) > reference_time:
            observations.append(ReplayObservation(
                decision.decision_time_ms, decision.side, decision.base_quantity,
                reference_time, snapshot_id, capture_age, "invalid", "exchange_timestamp_after_decision", None
            ))
            continue

        try:
            estimate = estimate_stored_snapshot_cost(
                store,
                snapshot_id,
                side=decision.side,
                base_quantity=decision.base_quantity,
                now_ms=reference_time,
                maximum_age_ms=maximum_exchange_age_ms,
            )
        except OrderBookCostError as exc:
            reason = str(exc)
            status = "stale" if "stale" in reason else "invalid"
            observations.append(ReplayObservation(
                decision.decision_time_ms, decision.side, decision.base_quantity,
                reference_time, snapshot_id, capture_age, status, reason, None
            ))
            continue

        observations.append(ReplayObservation(
            decision.decision_time_ms, decision.side, decision.base_quantity,
            reference_time, snapshot_id, capture_age,
            "estimated" if estimate.fully_filled else "partial",
            None if estimate.fully_filled else "visible_depth_insufficient",
            estimate,
        ))

    estimated = [x for x in observations if x.estimate is not None]
    full = [x for x in estimated if x.estimate and x.estimate.fully_filled]
    partial = [x for x in estimated if x.estimate and not x.estimate.fully_filled]
    # Aggregate only fully-filled observations. Partial-depth VWAPs cover
    # different fractions of requested size and are not directly comparable.
    shortfalls = sorted(
        x.estimate.implementation_shortfall_bps
        for x in full
        if x.estimate is not None and x.estimate.implementation_shortfall_bps is not None
    )
    if shortfalls:
        middle = len(shortfalls) // 2
        median = (
            shortfalls[middle] if len(shortfalls) % 2
            else (shortfalls[middle - 1] + shortfalls[middle]) / Decimal(2)
        )
        p95_index = (95 * len(shortfalls) + 99) // 100 - 1
        p95 = shortfalls[p95_index]
    else:
        median = p95 = None

    total = len(observations)
    return OrderBookReplayReport(
        symbol=symbol,
        observations=tuple(observations),
        requested_count=total,
        estimated_count=len(estimated),
        fully_filled_count=len(full),
        partial_count=len(partial),
        missing_count=sum(x.status == "missing" for x in observations),
        stale_count=sum(x.status == "stale" for x in observations),
        invalid_count=sum(x.status == "invalid" for x in observations),
        full_fill_coverage=Decimal(len(full)) / Decimal(total),
        median_shortfall_bps=median,
        p95_shortfall_bps=p95,
    )
