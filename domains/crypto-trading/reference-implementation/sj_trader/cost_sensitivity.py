"""Cartesian transaction-cost sensitivity analysis for Nobitex BTCIRT spot research."""
from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from itertools import product

from .backtest import BacktestConfig
from .dataset import HistoricalDatasetManifest
from .indicators import Candle
from .research import ResearchError, evaluate_strategy_suite
from .storage import NobitexMarketStore


@dataclass(frozen=True)
class CostScenarioResult:
    fee_bps_per_fill: Decimal
    full_spread_bps: Decimal
    slippage_bps_per_fill: Decimal
    effective_round_trip_cost_bps: Decimal
    strategy_results: tuple[dict, ...]


@dataclass(frozen=True)
class CostSensitivityReport:
    venue: str
    symbol: str
    dataset_sha256: str
    scenarios: tuple[CostScenarioResult, ...]
    break_even: tuple[dict, ...]
    assumptions_are_exchange_verified: bool = False


def _levels(values, name):
    if isinstance(values, (str, bytes)):
        raise ResearchError(f"{name} levels must be a sequence, not a single string")
    try:
        raw = tuple(values)
    except TypeError as exc:
        raise ResearchError(f"{name} levels must be an iterable of decimal values") from exc
    if not raw:
        raise ResearchError(f"{name} must contain at least one level")
    if any(isinstance(value, (float, bool)) for value in raw):
        raise ResearchError(f"{name} levels must not contain float or bool values")
    try:
        result = tuple(value if isinstance(value, Decimal) else Decimal(str(value))
                       for value in raw)
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ResearchError(f"{name} levels contain an invalid decimal value") from exc
    if any(not value.is_finite() or value < 0 for value in result):
        raise ResearchError(f"{name} levels must be finite and non-negative")
    return tuple(sorted(set(result)))


def evaluate_cost_sensitivity(candles, strategies, config, manifest, *,
        fee_levels_bps, spread_levels_bps, slippage_levels_bps,
        training_bars, test_bars, step_bars=None, minimum_coverage=Decimal("0.95"),
        minimum_folds=3, minimum_closed_trades=3, maximum_scenarios=100):
    """Re-run identical chronological OOS folds over every cost-grid point.

    Costs are scenario inputs, not claims about the user's account fee tier.
    Buy & Hold is recalculated at each scenario's costs. Always Flat is run
    through the same OOS windows and is cost-invariant.
    """
    fees = _levels(fee_levels_bps, "fee")
    spreads = _levels(spread_levels_bps, "spread")
    slippages = _levels(slippage_levels_bps, "slippage")
    if isinstance(maximum_scenarios, bool) or not isinstance(maximum_scenarios, int) or maximum_scenarios < 1:
        raise ResearchError("maximum_scenarios must be a positive integer")
    scenario_count = len(fees) * len(spreads) * len(slippages)
    if scenario_count > maximum_scenarios:
        raise ResearchError(
            f"cost grid has {scenario_count} scenarios; maximum is {maximum_scenarios}"
        )
    if not strategies:
        raise ResearchError("at least one strategy is required")
    flat = lambda history: None
    all_strategies = dict(strategies)
    if "ALWAYS_FLAT" in all_strategies:
        raise ResearchError("ALWAYS_FLAT is a reserved strategy name")
    all_strategies["ALWAYS_FLAT"] = flat

    scenarios = []
    for fee, spread, slippage in product(fees, spreads, slippages):
        scenario_config = replace(config, fee_bps=fee, spread_bps=spread,
                                  slippage_bps=slippage)
        ranking = evaluate_strategy_suite(
            candles, all_strategies, scenario_config, manifest,
            training_bars=training_bars, test_bars=test_bars,
            step_bars=step_bars, minimum_coverage=minimum_coverage,
            minimum_folds=minimum_folds,
            minimum_closed_trades=minimum_closed_trades,
        )
        by_name = {item.name: item for item in ranking.evaluations}
        flat_result = by_name["ALWAYS_FLAT"]
        rows = []
        for name in strategies:
            item = by_name[name]
            rows.append({
                "strategy": name,
                "median_net_return": item.median_fold_return,
                "worst_fold_net_return": item.worst_fold_return,
                "median_max_drawdown": item.median_fold_drawdown,
                "median_buy_hold_net_return": item.median_benchmark_return,
                "median_excess_vs_buy_hold": item.median_excess_return,
                "median_excess_vs_always_flat": item.median_fold_return - flat_result.median_fold_return,
                "fills": item.total_fills,
                "rejections": item.total_rejections,
                "eligible": item.eligible,
                "reasons": item.reasons,
            })
        effective = Decimal(2) * fee + spread + Decimal(2) * slippage
        scenarios.append(CostScenarioResult(fee, spread, slippage, effective, tuple(rows)))

    # Break-even is the first tested cost point, in ascending round-trip
    # friction, where median OOS excess return over Buy & Hold is non-positive.
    break_even = []
    ordered = sorted(scenarios, key=lambda x: (
        x.effective_round_trip_cost_bps, x.fee_bps_per_fill,
        x.full_spread_bps, x.slippage_bps_per_fill))
    for name in strategies:
        crossing = next((scenario for scenario in ordered
            if next(row for row in scenario.strategy_results
                    if row["strategy"] == name)["median_excess_vs_buy_hold"] <= 0), None)
        break_even.append({
            "strategy": name,
            "first_tested_non_positive_excess_cost_bps": (
                crossing.effective_round_trip_cost_bps if crossing else None),
            "fee_bps_per_fill": crossing.fee_bps_per_fill if crossing else None,
            "full_spread_bps": crossing.full_spread_bps if crossing else None,
            "slippage_bps_per_fill": crossing.slippage_bps_per_fill if crossing else None,
            "meaning": "first tested grid point at or below Buy & Hold; not a continuous mathematical threshold",
            "found": crossing is not None,
        })
    return CostSensitivityReport("nobitex", "BTCIRT", manifest.dataset_sha256,
                                 tuple(scenarios), tuple(break_even))


def run_nobitex_btcirt_cost_sensitivity(store: NobitexMarketStore, *,
        interval_ms, requested_start_ms, requested_end_ms, generated_at_ms,
        source_endpoint, config, strategies, fee_levels_bps, spread_levels_bps,
        slippage_levels_bps, training_bars, test_bars, step_bars=None,
        minimum_coverage=Decimal("0.95"), minimum_folds=3,
        minimum_closed_trades=3):
    try:
        manifest = store.build_dataset_manifest_from_store(
            symbol="BTCIRT", interval_ms=interval_ms,
            requested_start_ms=requested_start_ms,
            requested_end_ms=requested_end_ms,
            generated_at_ms=generated_at_ms, source_endpoint=source_endpoint)
        rows = store.candle_rows("BTCIRT", interval_ms)
        candles = tuple(Candle.from_values(
            int(row["start_ms"]), row["open"], row["high"], row["low"],
            row["close"], row["volume"])
            for row in rows
            if requested_start_ms <= int(row["start_ms"]) < requested_end_ms
            and bool(row["is_closed"]))
    except Exception as exc:
        raise ResearchError("could not load BTCIRT data for cost sensitivity") from exc
    return evaluate_cost_sensitivity(
        candles, strategies, config, manifest,
        fee_levels_bps=fee_levels_bps, spread_levels_bps=spread_levels_bps,
        slippage_levels_bps=slippage_levels_bps,
        training_bars=training_bars, test_bars=test_bars,
        step_bars=step_bars, minimum_coverage=minimum_coverage,
        minimum_folds=minimum_folds, minimum_closed_trades=minimum_closed_trades)
