"""Order-book diagnostics for walk-forward backtest fills.

This bridge replays only fills accepted by the OHLC simulator. It is a
pre-trade, point-in-time visible-depth diagnostic, not a replacement fill model
and not an adjustment to strategy PnL. Rejected signals are not represented
because BacktestResult currently does not retain their side and quantity.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .orderbook_replay import OrderBookDecision, OrderBookReplayReport, replay_orderbook_decisions


@dataclass(frozen=True)
class FoldOrderBookDiagnostics:
    strategy: str
    fold_number: int
    replay: OrderBookReplayReport


@dataclass(frozen=True)
class StrategyOrderBookDiagnostics:
    strategy: str
    requested_fills: int
    fully_filled: int
    partial: int
    missing: int
    stale: int
    invalid: int
    full_fill_coverage: Decimal
    median_shortfall_bps: Decimal | None
    p95_shortfall_bps: Decimal | None
    folds: tuple[FoldOrderBookDiagnostics, ...]
    rejected_signal_count: int = 0
    rejected_execution_attempts: int = 0
    rejected_depth_full: int = 0
    rejected_depth_partial: int = 0
    rejected_depth_missing: int = 0
    rejected_depth_stale: int = 0
    rejected_depth_invalid: int = 0
    rejected_without_execution_time: int = 0


@dataclass(frozen=True)
class OrderBookBacktestDiagnostics:
    symbol: str
    strategies: tuple[StrategyOrderBookDiagnostics, ...]
    interpretation: str = (
        "Accepted fills and rejected execution attempts are diagnosed separately. "
        "Rejected signals without an execution timestamp are counted but excluded "
        "from book replay. Snapshots are selected as-of simulated execution time; "
        "estimates are hypothetical visible depth, not actual fills, and do not "
        "change strategy PnL."
    )
    hypothetical_only: bool = True
    actual_fills_verified: bool = False


def _median(values: list[Decimal]) -> Decimal | None:
    if not values:
        return None
    values.sort()
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / Decimal(2)


def evaluate_orderbook_backtest_diagnostics(
    store,
    ranking,
    *,
    maximum_capture_age_ms: int = 2_000,
    maximum_exchange_age_ms: int = 2_000,
) -> OrderBookBacktestDiagnostics:
    """Attach point-in-time depth diagnostics to every strategy's OOS fills."""
    results = []
    for evaluation in ranking.evaluations:
        fold_reports = []
        all_full_shortfalls: list[Decimal] = []
        requested = full = partial = missing = stale = invalid = 0
        rejected_count = rejected_attempts = rejected_full = rejected_partial = 0
        rejected_missing = rejected_stale = rejected_invalid = rejected_no_time = 0
        for fold in evaluation.walk_forward.folds:
            decisions = tuple(
                OrderBookDecision(
                    decision_time_ms=fill.decision_time_ms,
                    side=fill.side.value,
                    base_quantity=fill.quantity,
                    observation_time_ms=fill.execution_time_ms,
                )
                for fill in fold.result.fills
            )
            report = replay_orderbook_decisions(
                store,
                symbol=ranking.symbol,
                decisions=decisions,
                maximum_capture_age_ms=maximum_capture_age_ms,
                maximum_exchange_age_ms=maximum_exchange_age_ms,
            )
            fold_reports.append(FoldOrderBookDiagnostics(
                evaluation.name, fold.fold_number, report
            ))
            rejected_signals = tuple(fold.result.rejections)
            rejected_count += len(rejected_signals)
            rejected_decisions = tuple(
                OrderBookDecision(
                    decision_time_ms=item.decision_time_ms,
                    side=item.side.value,
                    base_quantity=item.quantity,
                    observation_time_ms=item.execution_time_ms,
                )
                for item in rejected_signals
                if item.execution_time_ms is not None
            )
            rejected_no_time += sum(item.execution_time_ms is None for item in rejected_signals)
            rejected_attempts += len(rejected_decisions)
            if rejected_decisions:
                rejected_report = replay_orderbook_decisions(
                    store,
                    symbol=ranking.symbol,
                    decisions=rejected_decisions,
                    maximum_capture_age_ms=maximum_capture_age_ms,
                    maximum_exchange_age_ms=maximum_exchange_age_ms,
                )
                rejected_full += rejected_report.fully_filled_count
                rejected_partial += rejected_report.partial_count
                rejected_missing += rejected_report.missing_count
                rejected_stale += rejected_report.stale_count
                rejected_invalid += rejected_report.invalid_count
            requested += report.requested_count
            full += report.fully_filled_count
            partial += report.partial_count
            missing += report.missing_count
            stale += report.stale_count
            invalid += report.invalid_count
            all_full_shortfalls.extend(
                observation.estimate.implementation_shortfall_bps
                for observation in report.observations
                if observation.status == "estimated"
                and observation.estimate is not None
                and observation.estimate.implementation_shortfall_bps is not None
            )
        p95_values = sorted(all_full_shortfalls)
        p95 = (
            p95_values[(95 * len(p95_values) + 99) // 100 - 1]
            if p95_values else None
        )
        results.append(StrategyOrderBookDiagnostics(
            strategy=evaluation.name,
            requested_fills=requested,
            fully_filled=full,
            partial=partial,
            missing=missing,
            stale=stale,
            invalid=invalid,
            full_fill_coverage=Decimal(full) / Decimal(requested) if requested else Decimal(0),
            median_shortfall_bps=_median(all_full_shortfalls),
            p95_shortfall_bps=p95,
            folds=tuple(fold_reports),
            rejected_signal_count=rejected_count,
            rejected_execution_attempts=rejected_attempts,
            rejected_depth_full=rejected_full,
            rejected_depth_partial=rejected_partial,
            rejected_depth_missing=rejected_missing,
            rejected_depth_stale=rejected_stale,
            rejected_depth_invalid=rejected_invalid,
            rejected_without_execution_time=rejected_no_time,
        ))
    return OrderBookBacktestDiagnostics(ranking.symbol, tuple(results))
