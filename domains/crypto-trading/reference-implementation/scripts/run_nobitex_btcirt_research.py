"""Run reproducible Nobitex BTCIRT strategy research against a local SQLite dataset.

No exchange credentials, order placement, or network access are used here.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sj_trader.backtest import BacktestConfig, BacktestError
from sj_trader.monte_carlo import moving_block_bootstrap
from sj_trader.research import run_nobitex_btcirt_research
from sj_trader.cost_sensitivity import run_nobitex_btcirt_cost_sensitivity
from sj_trader.orderbook_backtest import evaluate_orderbook_backtest_diagnostics
from sj_trader.execution_latency import (evaluate_latency_scenarios, LatencyScenario, DelayedOrderIntent)
from sj_trader.storage import NobitexMarketStore
from sj_trader.strategies import (
    BollingerStrategy, BreakoutStrategy, EmaCrossoverStrategy,
    MacdStrategy, RsiStrategy,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Research/rank strategies on local Nobitex BTCIRT OHLC data")
    parser.add_argument("--database", default="data/nobitex_market.sqlite3")
    parser.add_argument("--from-ms", type=int, required=True, help="Inclusive UTC Unix milliseconds")
    parser.add_argument("--to-ms", type=int, required=True, help="Exclusive UTC Unix milliseconds")
    parser.add_argument("--interval-ms", type=int, default=3_600_000, help="Default: 1h")
    parser.add_argument("--initial-irt", default="1000000", help="Paper/backtest quote balance in IRT")
    parser.add_argument("--quantity-btc", default="0.00005", help="Fixed spot order quantity used only in simulation")
    parser.add_argument("--fee-bps", default="10")
    parser.add_argument("--slippage-bps", default="5")
    parser.add_argument("--spread-bps", default="0", help="Full quoted spread in basis points; scenario assumption")
    parser.add_argument("--training-bars", type=int, default=500)
    parser.add_argument("--test-bars", type=int, default=168)
    parser.add_argument("--step-bars", type=int, default=168)
    parser.add_argument("--minimum-coverage", default="0.95")
    parser.add_argument("--fee-grid-bps", default="0,5,10,20")
    parser.add_argument("--spread-grid-bps", default="0,10,25")
    parser.add_argument("--slippage-grid-bps", default="0,5,10")
    parser.add_argument("--orderbook-max-capture-age-ms", type=int, default=2000)
    parser.add_argument("--orderbook-max-exchange-age-ms", type=int, default=2000)
    parser.add_argument("--latency-grid-ms", default="0,250,500,1000,2000", help="Hypothetical signal-to-arrival stress grid; not measured latency")
    parser.add_argument("--monte-carlo-iterations", type=int, default=1000)
    parser.add_argument("--monte-carlo-block-size", type=int, default=24)
    parser.add_argument("--output", default="reports/btcirt_strategy_ranking")
    args = parser.parse_args()

    if args.to_ms <= args.from_ms or args.interval_ms <= 0:
        parser.error("invalid time range or interval")
    if (args.to_ms - args.from_ms) % args.interval_ms:
        parser.error("requested duration must be a whole number of candle intervals")
    if not 100 <= args.monte_carlo_iterations <= 50000 or args.monte_carlo_block_size <= 0:
        parser.error("invalid Monte Carlo iterations or block size")
    # Dataset-manifest validation below checks the actual observed candle phase.
    # Nobitex hourly candles can be offset from Unix-hour boundaries.

    quantity = Decimal(args.quantity_btc)
    strategies = {
        "EMA_12_26": EmaCrossoverStrategy(12, 26, quantity),
        "RSI_14_30_70": RsiStrategy(14, Decimal("30"), Decimal("70"), quantity),
        "MACD_12_26_9": MacdStrategy(12, 26, 9, quantity),
        "BOLLINGER_20_2": BollingerStrategy(20, Decimal("2"), quantity),
        "BREAKOUT_20": BreakoutStrategy(20, quantity),
    }
    config = BacktestConfig(
        initial_quote_balance=Decimal(args.initial_irt),
        interval_ms=args.interval_ms,
        fee_bps=Decimal(args.fee_bps),
        slippage_bps=Decimal(args.slippage_bps),
        spread_bps=Decimal(args.spread_bps),
    )
    now_ms = int(time.time() * 1000)
    with NobitexMarketStore(args.database) as store:
        ranking = run_nobitex_btcirt_research(
            store,
            interval_ms=args.interval_ms,
            requested_start_ms=args.from_ms,
            requested_end_ms=args.to_ms,
            generated_at_ms=now_ms,
            source_endpoint="/market/udf/history",
            config=config,
            strategies=strategies,
            training_bars=args.training_bars,
            test_bars=args.test_bars,
            step_bars=args.step_bars,
            minimum_coverage=Decimal(args.minimum_coverage),
            minimum_folds=3,
            minimum_closed_trades=3,
        )
        cost_report = run_nobitex_btcirt_cost_sensitivity(
            store,
            interval_ms=args.interval_ms,
            requested_start_ms=args.from_ms,
            requested_end_ms=args.to_ms,
            generated_at_ms=now_ms,
            source_endpoint="/market/udf/history",
            config=config,
            strategies=strategies,
            fee_levels_bps=args.fee_grid_bps.split(","),
            spread_levels_bps=args.spread_grid_bps.split(","),
            slippage_levels_bps=args.slippage_grid_bps.split(","),
            training_bars=args.training_bars,
            test_bars=args.test_bars,
            step_bars=args.step_bars,
            minimum_coverage=Decimal(args.minimum_coverage),
            minimum_folds=3,
            minimum_closed_trades=3,
        )
        orderbook_diagnostics = evaluate_orderbook_backtest_diagnostics(
            store,
            ranking,
            maximum_capture_age_ms=args.orderbook_max_capture_age_ms,
            maximum_exchange_age_ms=args.orderbook_max_exchange_age_ms,
        )
        latency_values = sorted(set(int(value.strip()) for value in args.latency_grid_ms.split(",")))
        if not latency_values or any(value < 0 for value in latency_values) or len(latency_values) > 20:
            parser.error("--latency-grid-ms must contain 1..20 unique non-negative integers")
        latency_reports = []
        for evaluation in ranking.evaluations:
            latency_intents = tuple(
                DelayedOrderIntent(fill.decision_time_ms, fill.side.value, fill.quantity)
                for fold in evaluation.walk_forward.folds
                for fill in fold.result.fills
            )
            latency_report = evaluate_latency_scenarios(
                store, symbol="BTCIRT", intents=latency_intents,
                scenarios=tuple(LatencyScenario(f"stress_{value}ms", 0, value, 0) for value in latency_values),
                maximum_capture_age_ms=args.orderbook_max_capture_age_ms,
                maximum_exchange_age_ms=args.orderbook_max_exchange_age_ms,
            )
            latency_reports.append((evaluation.name, latency_report))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for position, item in enumerate(ranking.evaluations, start=1):
        records.append({
            "rank": position,
            "strategy": item.name,
            "eligible": item.eligible,
            "rank_score": str(item.rank_score),
            "median_return": str(item.median_fold_return),
            "median_buy_hold_return": str(item.median_benchmark_return),
            "median_excess_return": str(item.median_excess_return),
            "median_drawdown": str(item.median_fold_drawdown),
            "worst_fold_return": str(item.worst_fold_return),
            "folds": len(item.walk_forward.folds),
            "fills": item.total_fills,
            "rejections": item.total_rejections,
            "reasons": list(item.reasons),
        })
    monte_carlo_reports = []
    for evaluation in ranking.evaluations:
        fold_reports = []
        for fold in evaluation.walk_forward.folds:
            observation_count = len(fold.result.equity_curve)
            if observation_count < 2:
                fold_reports.append({
                    "fold": fold.fold_number,
                    "status": "insufficient_equity_observations",
                    "observations": observation_count,
                })
                continue
            block_size = min(args.monte_carlo_block_size, observation_count)
            try:
                report = moving_block_bootstrap(
                    fold.result,
                    iterations=args.monte_carlo_iterations,
                    block_size=block_size,
                    seed=20261219 + fold.fold_number,
                )
            except BacktestError as exc:
                fold_reports.append({
                    "fold": fold.fold_number,
                    "status": "rejected",
                    "reason": str(exc),
                })
                continue
            fold_reports.append({
                "fold": fold.fold_number,
                "status": "ok",
                "iterations": report.iterations,
                "observations": report.observations,
                "block_size": report.block_size,
                "seed": report.seed,
                "terminal_return_p05": str(report.terminal_return_p05),
                "terminal_return_median": str(report.terminal_return_median),
                "terminal_return_p95": str(report.terminal_return_p95),
                "probability_of_loss": str(report.probability_of_loss),
                "max_drawdown_median": str(report.max_drawdown_median),
                "max_drawdown_p95": str(report.max_drawdown_p95),
                "method": report.method,
                "hypothetical_only": report.hypothetical_only,
                "live_profitability_verified": report.live_profitability_verified,
            })
        monte_carlo_reports.append({
            "strategy": evaluation.name,
            "source": "chronological_out_of_sample_walk_forward_fold_equity",
            "folds": fold_reports,
        })

    payload = {
        "venue": ranking.venue,
        "symbol": ranking.symbol,
        "interval_ms": args.interval_ms,
        "range_ms": [args.from_ms, args.to_ms],
        "initial_quote_balance_irt": str(config.initial_quote_balance),
        "execution_cost_assumptions": {
            "fee_bps_per_fill": str(config.fee_bps),
            "full_spread_bps": str(config.spread_bps),
            "slippage_bps_per_fill": str(config.slippage_bps),
            "provenance": "operator_supplied_scenario_assumptions",
            "exchange_fee_schedule_verified": False,
            "warning": "These are simulation assumptions, not verified account-specific Nobitex fees or measured live execution costs.",
        },
        "dataset_sha256": ranking.dataset_sha256,
        "coverage_ratio": str(ranking.coverage_ratio),
        "completeness": ranking.completeness,
        "simulation_only": True,
        "live_trading_enabled": False,
        "strategies": records,
        "oos_monte_carlo_stress": {
            "iterations_per_fold": args.monte_carlo_iterations,
            "requested_block_size": args.monte_carlo_block_size,
            "method": "moving_block_bootstrap_of_each_chronological_OOS_fold_equity_curve",
            "interpretation": "Descriptive path stress only; not a probability forecast, strategy promotion gate, or live profitability proof.",
            "strategies": monte_carlo_reports,
        },
        "latency_stress_diagnostics": {
            "hypothetical_only": True,
            "actual_fills_verified": False,
            "execution_acceptance_verified": False,
            "latency_values_are_measured": False,
            "interpretation": "Per-strategy signal-to-arrival stress replay against locally captured visible depth. Assumed delays do not modify backtest PnL and do not prove order acceptance or actual fills.",
            "strategies": [{
                "strategy": strategy_name,
                "intent_count": report.intent_count,
                "scenarios": [{
                    "name": item.scenario.name,
                    "processing_ms": item.scenario.processing_ms,
                    "network_ms_assumption": item.scenario.network_ms,
                    "exchange_arrival_ms_assumption": item.scenario.exchange_arrival_ms,
                    "requested": item.replay.requested_count,
                    "fully_filled_depth_estimates": item.replay.fully_filled_count,
                    "partial_depth_estimates": item.replay.partial_count,
                    "missing": item.replay.missing_count,
                    "stale": item.replay.stale_count,
                    "invalid": item.replay.invalid_count,
                    "full_fill_coverage": str(item.replay.full_fill_coverage),
                    "median_shortfall_bps": None if item.replay.median_shortfall_bps is None else str(item.replay.median_shortfall_bps),
                    "p95_shortfall_bps": None if item.replay.p95_shortfall_bps is None else str(item.replay.p95_shortfall_bps),
                } for item in report.scenarios],
            } for strategy_name, report in latency_reports],
        },
        "orderbook_diagnostics": {
            "symbol": orderbook_diagnostics.symbol,
            "hypothetical_only": orderbook_diagnostics.hypothetical_only,
            "actual_fills_verified": orderbook_diagnostics.actual_fills_verified,
            "interpretation": orderbook_diagnostics.interpretation,
            "maximum_capture_age_ms": args.orderbook_max_capture_age_ms,
            "maximum_exchange_age_ms": args.orderbook_max_exchange_age_ms,
            "strategies": [{
                "strategy": row.strategy,
                "requested_accepted_fills": row.requested_fills,
                "fully_filled_depth_estimates": row.fully_filled,
                "partial_depth_estimates": row.partial,
                "missing_snapshots": row.missing,
                "stale_snapshots": row.stale,
                "invalid_snapshots": row.invalid,
                "full_fill_coverage": str(row.full_fill_coverage),
                "median_full_fill_shortfall_bps": (
                    str(row.median_shortfall_bps) if row.median_shortfall_bps is not None else None
                ),
                "p95_full_fill_shortfall_bps": (
                    str(row.p95_shortfall_bps) if row.p95_shortfall_bps is not None else None
                ),
                "folds": [{
                    "fold": fold.fold_number,
                    "requested": fold.replay.requested_count,
                    "fully_filled": fold.replay.fully_filled_count,
                    "partial": fold.replay.partial_count,
                    "missing": fold.replay.missing_count,
                    "stale": fold.replay.stale_count,
                    "invalid": fold.replay.invalid_count,
                } for fold in row.folds],
            } for row in orderbook_diagnostics.strategies],
        },
        "cost_sensitivity": {
            "assumptions_are_exchange_verified": cost_report.assumptions_are_exchange_verified,
            "grid_scenario_count": len(cost_report.scenarios),
            "scenarios": [{
                "fee_bps_per_fill": str(s.fee_bps_per_fill),
                "full_spread_bps": str(s.full_spread_bps),
                "slippage_bps_per_fill": str(s.slippage_bps_per_fill),
                "effective_round_trip_cost_bps": str(s.effective_round_trip_cost_bps),
                "strategies": [{
                    k: (str(v) if isinstance(v, Decimal) else list(v) if isinstance(v, tuple) else v)
                    for k, v in row.items()
                } for row in s.strategy_results],
            } for s in cost_report.scenarios],
            "break_even": [{
                k: (str(v) if isinstance(v, Decimal) else v)
                for k, v in row.items()
            } for row in cost_report.break_even],
            "break_even_definition": "first tested grid point with median OOS excess return versus Buy & Hold <= 0; not an interpolated continuous threshold",
            "always_flat_baseline": "included in every scenario; cost-invariant reference",
        },
        "interpretation": "A ranking is descriptive research, not a return forecast. Eligibility is evidence-gated; observed_partial_stream data cannot qualify for live use.",
    }
    json_path = output.with_suffix(".json")
    csv_path = output.with_suffix(".csv")
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=[k for k in records[0]] if records else ["rank", "strategy"])
        writer.writeheader()
        for row in records:
            writer.writerow({**row, "reasons": ";".join(row["reasons"])})
    print(json.dumps({
        "json_report": str(json_path.resolve()),
        "csv_report": str(csv_path.resolve()),
        "dataset_sha256": ranking.dataset_sha256,
        "coverage_ratio": str(ranking.coverage_ratio),
        "completeness": ranking.completeness,
        "strategy_count": len(records),
        "eligible_count": sum(1 for row in records if row["eligible"]),\n        "monte_carlo_fold_reports": sum(len(item["folds"]) for item in monte_carlo_reports),
        "cost_sensitivity_scenarios": len(cost_report.scenarios),
        "cost_sensitivity_break_even": [{
            k: (str(v) if isinstance(v, Decimal) else v) for k, v in row.items()
        } for row in cost_report.break_even],
        "ranking": records,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
