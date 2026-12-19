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

from sj_trader.backtest import BacktestConfig
from sj_trader.research import run_nobitex_btcirt_research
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
    parser.add_argument("--output", default="reports/btcirt_strategy_ranking")
    args = parser.parse_args()

    if args.to_ms <= args.from_ms or args.interval_ms <= 0:
        parser.error("invalid time range or interval")
    if args.from_ms % args.interval_ms or args.to_ms % args.interval_ms:
        parser.error("from/to must align to the requested candle interval")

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
        "eligible_count": sum(1 for row in records if row["eligible"]),
        "ranking": records,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
