"""Causal, snapshot-based liquidity regime diagnostics for Nobitex order books."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from statistics import median
from typing import Any
from .orderbook_microstructure import analyze_stored_order_book


class LiquidityRegimeError(ValueError):
    pass


@dataclass(frozen=True)
class LiquidityObservation:
    snapshot_id: int
    captured_at_ms: int
    exchange_age_ms: int
    spread_bps: Decimal
    displayed_quote_depth: Decimal
    quote_depth_imbalance: Decimal
    midpoint: Decimal
    regime: str
    depth_change_ratio: Decimal | None
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class LiquidityRegimeReport:
    symbol: str
    observations: tuple[LiquidityObservation, ...]
    counts: dict[str, int]
    depth_contraction_events: int
    skipped_stale: int
    skipped_invalid: int
    skipped_gaps: int
    hypothetical_only: bool = True
    predictive_edge_verified: bool = False
    actual_cancellations_verified: bool = False


def _positive_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise LiquidityRegimeError(f"{name} must be a positive integer")
    return value


def _positive_decimal(value: Any, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, Decimal, int)):
        raise LiquidityRegimeError(f"{name} must be Decimal/string/integer")
    try:
        result = Decimal(str(value))
    except Exception as exc:
        raise LiquidityRegimeError(f"{name} is invalid") from exc
    if not result.is_finite() or result <= 0:
        raise LiquidityRegimeError(f"{name} must be finite and positive")
    return result


def evaluate_liquidity_regimes(
    store: Any, *, symbol: str, start_ms: int, end_ms: int,
    top_n: int = 5, baseline_window: int = 20, minimum_baseline: int = 5,
    maximum_snapshot_gap_ms: int = 15000, maximum_exchange_age_ms: int = 2000,
    spread_widening_multiple: Decimal | str = "1.8",
    depth_thinning_ratio: Decimal | str = "0.55",
    depth_contraction_threshold: Decimal | str = "0.40",
    maximum_midpoint_move_ratio: Decimal | str = "0.01",
) -> LiquidityRegimeReport:
    """Classify snapshots using only prior valid observations (causal baseline).

    A depth contraction is emitted only for adjacent, sufficiently close local
    captures and only when midpoint repricing is below the configured bound.
    It describes a change in displayed top-N depth, not cancellations.
    """
    if not isinstance(symbol, str) or not symbol:
        raise LiquidityRegimeError("symbol is required")
    _positive_int(start_ms, "start_ms"); _positive_int(end_ms, "end_ms")
    if end_ms <= start_ms:
        raise LiquidityRegimeError("end_ms must be greater than start_ms")
    _positive_int(top_n, "top_n")
    if top_n > 100:
        raise LiquidityRegimeError("top_n cannot exceed 100")
    _positive_int(baseline_window, "baseline_window")
    _positive_int(minimum_baseline, "minimum_baseline")
    if minimum_baseline > baseline_window:
        raise LiquidityRegimeError("minimum_baseline cannot exceed baseline_window")
    _positive_int(maximum_snapshot_gap_ms, "maximum_snapshot_gap_ms")
    _positive_int(maximum_exchange_age_ms, "maximum_exchange_age_ms")
    spread_mult = _positive_decimal(spread_widening_multiple, "spread_widening_multiple")
    thin_ratio = _positive_decimal(depth_thinning_ratio, "depth_thinning_ratio")
    contraction = _positive_decimal(depth_contraction_threshold, "depth_contraction_threshold")
    max_mid_move = _positive_decimal(maximum_midpoint_move_ratio, "maximum_midpoint_move_ratio")
    if spread_mult <= 1 or thin_ratio >= 1 or contraction >= 1 or max_mid_move >= 1:
        raise LiquidityRegimeError("multipliers/ratios must be within their meaningful ranges")

    rows = store.orderbook_snapshot_rows_by_capture(symbol, start_ms, end_ms)
    observations: list[LiquidityObservation] = []
    history: list[tuple[Decimal, Decimal]] = []
    previous: tuple[int, Decimal, Decimal] | None = None
    skipped_stale = skipped_invalid = skipped_gaps = contractions = 0

    for row in rows:
        snapshot_id = int(row["id"])
        captured = int(row["captured_at_ms"])
        exchange_time = int(row["exchange_update_ms"])
        exchange_age = captured - exchange_time
        if exchange_age < 0 or exchange_age > maximum_exchange_age_ms:
            skipped_stale += 1
            previous = None
            history.clear()
            observations.append(LiquidityObservation(
                snapshot_id, captured, exchange_age, Decimal(0), Decimal(0),
                Decimal(0), Decimal(0), "UNKNOWN", None,
                ("exchange_timestamp_future_or_stale",)))
            continue
        try:
            metrics = analyze_stored_order_book(store, snapshot_id, top_n=top_n)
            depth = metrics.bid_quote_depth + metrics.ask_quote_depth
            midpoint = (metrics.microprice * 0) + (metrics.spread_bps * 0)
            record = store.orderbook_snapshot(snapshot_id)
            raw = record["metadata"]["raw_payload"]
            from .market_data import parse_order_book
            book = parse_order_book(symbol, raw)
            midpoint = (book.best_bid + book.best_ask) / Decimal(2)
            if depth <= 0 or metrics.spread_bps <= 0:
                raise LiquidityRegimeError("non-positive depth or spread")
        except Exception:
            skipped_invalid += 1
            previous = None
            history.clear()
            observations.append(LiquidityObservation(
                snapshot_id, captured, exchange_age, Decimal(0), Decimal(0),
                Decimal(0), Decimal(0), "UNKNOWN", None,
                ("invalid_or_inconsistent_snapshot",)))
            continue

        reasons: list[str] = []
        depth_change: Decimal | None = None
        midpoint_comparable = True
        adjacent = previous is not None and captured - previous[0] <= maximum_snapshot_gap_ms
        if previous is not None and not adjacent:
            skipped_gaps += 1
            reasons.append("snapshot_gap_exceeds_comparison_limit")
        if adjacent:
            _, prev_depth, prev_midpoint = previous
            midpoint_move = abs(midpoint - prev_midpoint) / prev_midpoint
            if midpoint_move <= max_mid_move:
                depth_change = (depth - prev_depth) / prev_depth
                if depth_change <= -contraction:
                    regime = "DEPTH_CONTRACTION"
                    reasons.append("top_n_displayed_depth_contracts_without_large_midpoint_repricing")
                    contractions += 1
                else:
                    regime = "NORMAL"
            else:
                midpoint_comparable = False
                regime = "UNKNOWN"
                reasons.append("midpoint_repricing_makes_depth_comparison_ambiguous")
        else:
            regime = "UNKNOWN"

        if len(history) >= minimum_baseline:
            prior_spreads = [x[0] for x in history[-baseline_window:]]
            prior_depths = [x[1] for x in history[-baseline_window:]]
            spread_baseline = Decimal(str(median(prior_spreads)))
            depth_baseline = Decimal(str(median(prior_depths)))
            if metrics.spread_bps >= spread_baseline * spread_mult:
                regime = "SPREAD_WIDENING"
                reasons.append("spread_exceeds_prior_rolling_median_multiple")
            elif (midpoint_comparable and regime != "DEPTH_CONTRACTION"
                  and depth <= depth_baseline * thin_ratio):
                regime = "THIN_BOOK"
                reasons.append("displayed_depth_below_prior_rolling_median_ratio")
            elif regime == "UNKNOWN":
                reasons.append("rolling_baseline_available_but_comparison_not_valid")
        else:
            reasons.append("warming_up_prior_snapshot_baseline")

        observations.append(LiquidityObservation(
            snapshot_id, captured, exchange_age, metrics.spread_bps, depth,
            metrics.quote_depth_imbalance, midpoint, regime, depth_change,
            tuple(reasons)))
        history.append((metrics.spread_bps, depth))
        history = history[-baseline_window:]
        previous = (captured, depth, midpoint)

    counts: dict[str, int] = {}
    for item in observations:
        counts[item.regime] = counts.get(item.regime, 0) + 1
    return LiquidityRegimeReport(
        symbol, tuple(observations), counts, contractions,
        skipped_stale, skipped_invalid, skipped_gaps)
