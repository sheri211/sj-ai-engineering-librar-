"""Causal fusion of displayed liquidity regimes and depth-imbalance persistence.

This module describes visible order-book state only. It does not infer signed
aggressive flow, intent, spoofing, actual fills, or trading profitability.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .liquidity_regime import evaluate_liquidity_regimes
from .orderbook_microstructure import analyze_stored_order_book


class MarketStateError(ValueError):
    pass


@dataclass(frozen=True)
class LiquidityContractionEpisode:
    start_ms: int
    end_ms: int
    event_count: int
    worst_depth_change_ratio: Decimal


@dataclass(frozen=True)
class MarketStateObservation:
    snapshot_id: int
    captured_at_ms: int
    liquidity_regime: str
    quote_depth_imbalance: Decimal
    imbalance_direction: str
    directional_samples: int
    persistence_ratio: Decimal | None
    persistent_direction: str | None
    composite_state: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class MarketStateReport:
    symbol: str
    observations: tuple[MarketStateObservation, ...]
    liquidity_episodes: tuple[LiquidityContractionEpisode, ...]
    state_counts: dict[str, int]
    persistent_bid_depth_observations: int
    persistent_ask_depth_observations: int
    hypothetical_only: bool = True
    signed_trade_flow_verified: bool = False
    predictive_edge_verified: bool = False
    execution_authorized: bool = False


def _positive_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise MarketStateError(f"{name} must be a positive integer")
    return value


def _decimal(value: Any, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (Decimal, str, int)):
        raise MarketStateError(f"{name} must be Decimal/string/integer")
    try:
        result = Decimal(str(value))
    except Exception as exc:
        raise MarketStateError(f"{name} is invalid") from exc
    if not result.is_finite():
        raise MarketStateError(f"{name} must be finite")
    return result


def evaluate_market_state(
    store: Any, *, symbol: str, start_ms: int, end_ms: int,
    top_n: int = 5, imbalance_window: int = 5,
    minimum_directional_samples: int = 4,
    persistence_threshold: Decimal | str = "0.80",
    minimum_abs_imbalance: Decimal | str = "0.10",
    maximum_snapshot_gap_ms: int = 15000,
    maximum_exchange_age_ms: int = 2000,
    depth_contraction_threshold: Decimal | str = "0.40",
    baseline_window: int = 20, minimum_baseline: int = 5,
) -> MarketStateReport:
    """Fuse prior-only liquidity regimes with rolling visible-depth dominance.

    Persistence is computed from the current and preceding valid snapshots only.
    Gaps, stale records and invalid records reset the rolling direction window.
    The terms BID/ASK DEPTH DOMINANCE refer only to displayed quote depth, not
    the side of executed trades or future price direction.
    """
    if not isinstance(symbol, str) or not symbol:
        raise MarketStateError("symbol is required")
    _positive_int(top_n, "top_n")
    if top_n > 100:
        raise MarketStateError("top_n cannot exceed 100")
    _positive_int(imbalance_window, "imbalance_window")
    _positive_int(minimum_directional_samples, "minimum_directional_samples")
    if minimum_directional_samples > imbalance_window:
        raise MarketStateError("minimum_directional_samples cannot exceed imbalance_window")
    _positive_int(maximum_snapshot_gap_ms, "maximum_snapshot_gap_ms")
    threshold = _decimal(persistence_threshold, "persistence_threshold")
    min_imbalance = _decimal(minimum_abs_imbalance, "minimum_abs_imbalance")
    contraction_threshold = _decimal(depth_contraction_threshold, "depth_contraction_threshold")
    if contraction_threshold <= 0 or contraction_threshold >= 1:
        raise MarketStateError("depth_contraction_threshold must be in (0, 1)")
    if threshold <= 0 or threshold > 1:
        raise MarketStateError("persistence_threshold must be in (0, 1]")
    if min_imbalance <= 0 or min_imbalance >= 1:
        raise MarketStateError("minimum_abs_imbalance must be in (0, 1)")

    regimes = evaluate_liquidity_regimes(
        store, symbol=symbol, start_ms=start_ms, end_ms=end_ms,
        top_n=top_n, baseline_window=baseline_window,
        minimum_baseline=minimum_baseline,
        maximum_snapshot_gap_ms=maximum_snapshot_gap_ms,
        maximum_exchange_age_ms=maximum_exchange_age_ms,
        depth_contraction_threshold=contraction_threshold,
    )

    history: list[tuple[int, str]] = []
    output: list[MarketStateObservation] = []
    episode_events: list[tuple[int, Decimal]] = []
    episodes: list[LiquidityContractionEpisode] = []
    previous_valid_capture: int | None = None
    persistent_bid = persistent_ask = 0

    def close_episode() -> None:
        nonlocal episode_events
        if episode_events:
            ratios = [item[1] for item in episode_events]
            episodes.append(LiquidityContractionEpisode(
                episode_events[0][0], episode_events[-1][0],
                len(episode_events), min(ratios)))
            episode_events = []

    for item in regimes.observations:
        reasons: list[str] = []
        hard_invalid = any(reason in {
            "exchange_timestamp_future_or_stale",
            "invalid_or_inconsistent_snapshot",
        } for reason in item.reasons)
        if hard_invalid:
            history.clear()
            previous_valid_capture = None
            close_episode()
            output.append(MarketStateObservation(
                item.snapshot_id, item.captured_at_ms, "UNKNOWN",
                Decimal(0), "UNKNOWN", 0, None, None, "UNKNOWN",
                ("stale_or_invalid_snapshot_reset_persistence_window",)))
            continue

        if (previous_valid_capture is not None
                and item.captured_at_ms - previous_valid_capture > maximum_snapshot_gap_ms):
            history.clear()
            close_episode()
            reasons.append("snapshot_gap_reset_persistence_window")

        try:
            metrics = analyze_stored_order_book(store, item.snapshot_id, top_n=top_n)
            imbalance = metrics.quote_depth_imbalance
        except Exception as exc:
            history.clear()
            previous_valid_capture = None
            close_episode()
            output.append(MarketStateObservation(
                item.snapshot_id, item.captured_at_ms, "UNKNOWN",
                Decimal(0), "UNKNOWN", 0, None, None, "UNKNOWN",
                ("stored_snapshot_integrity_or_metric_failure",)))
            continue

        if imbalance >= min_imbalance:
            direction = "BID_DEPTH_DOMINANT"
        elif imbalance <= -min_imbalance:
            direction = "ASK_DEPTH_DOMINANT"
        else:
            direction = "BALANCED_DEPTH"

        history.append((item.captured_at_ms, direction))
        history = history[-imbalance_window:]
        directional = [value for _, value in history if value != "BALANCED_DEPTH"]
        same_count = sum(value == direction for value in directional) if direction != "BALANCED_DEPTH" else 0
        persistence = (
            Decimal(same_count) / Decimal(len(directional))
            if direction != "BALANCED_DEPTH" and len(directional) >= minimum_directional_samples
            else None
        )
        persistent = direction if persistence is not None and persistence >= threshold else None

        if item.regime == "UNKNOWN":
            composite = "UNKNOWN"
            reasons.append("snapshot_valid_but_liquidity_regime_not_classified")
        elif item.regime in {"SPREAD_WIDENING", "THIN_BOOK", "DEPTH_CONTRACTION"}:
            composite = "LIQUIDITY_STRESS"
            reasons.append("liquidity_regime_flags_market_depth_or_spread_stress")
        elif persistent == "BID_DEPTH_DOMINANT":
            composite = "PERSISTENT_BID_DEPTH_DOMINANCE"
            reasons.append("bid_side_displayed_quote_depth_dominates_rolling_window")
            persistent_bid += 1
        elif persistent == "ASK_DEPTH_DOMINANT":
            composite = "PERSISTENT_ASK_DEPTH_DOMINANCE"
            reasons.append("ask_side_displayed_quote_depth_dominates_rolling_window")
            persistent_ask += 1
        elif direction == "BALANCED_DEPTH":
            composite = "BALANCED_DISPLAYED_DEPTH"
        elif persistence is None:
            composite = "INSUFFICIENT_DIRECTIONAL_HISTORY"
            reasons.append("minimum_directional_sample_count_not_met")
        else:
            composite = "MIXED_DISPLAYED_DEPTH"
            reasons.append("depth_dominance_not_persistent")

        contraction_observed = (
            item.depth_change_ratio is not None
            and item.depth_change_ratio <= -contraction_threshold
        )
        if contraction_observed:
            if episode_events and item.captured_at_ms - episode_events[-1][0] > maximum_snapshot_gap_ms:
                close_episode()
            episode_events.append((item.captured_at_ms, item.depth_change_ratio))
        elif item.regime == "UNKNOWN":
            close_episode()

        output.append(MarketStateObservation(
            item.snapshot_id, item.captured_at_ms, item.regime, imbalance,
            direction, len(directional), persistence, persistent, composite,
            tuple(reasons)))
        previous_valid_capture = item.captured_at_ms

    close_episode()
    counts: dict[str, int] = {}
    for item in output:
        counts[item.composite_state] = counts.get(item.composite_state, 0) + 1
    return MarketStateReport(
        symbol, tuple(output), tuple(episodes), counts,
        persistent_bid, persistent_ask)
