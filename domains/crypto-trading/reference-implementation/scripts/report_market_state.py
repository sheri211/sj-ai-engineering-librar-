"""Report causal market-state and visible-depth persistence diagnostics."""
from __future__ import annotations
import argparse
import json
import sys
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sj_trader.market_state import evaluate_market_state
from sj_trader.storage import NobitexMarketStore


def positive_int(value: str) -> int:
    try:
        result = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if result <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return result


def encode(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze causal BTCIRT liquidity and displayed-depth persistence")
    parser.add_argument("--database", required=True)
    parser.add_argument("--symbol", default="BTCIRT", choices=("BTCIRT",))
    parser.add_argument("--start-ms", type=positive_int, required=True)
    parser.add_argument("--end-ms", type=positive_int, required=True)
    parser.add_argument("--top-n", type=positive_int, default=5)
    parser.add_argument("--imbalance-window", type=positive_int, default=5)
    parser.add_argument("--minimum-directional-samples", type=positive_int, default=4)
    parser.add_argument("--persistence-threshold", default="0.80")
    parser.add_argument("--minimum-abs-imbalance", default="0.10")
    parser.add_argument("--maximum-snapshot-gap-ms", type=positive_int, default=15000)
    parser.add_argument("--maximum-exchange-age-ms", type=positive_int, default=2000)
    parser.add_argument("--depth-contraction-threshold", default="0.40")
    parser.add_argument("--baseline-window", type=positive_int, default=20)
    parser.add_argument("--minimum-baseline", type=positive_int, default=5)
    args = parser.parse_args(argv)
    if args.end_ms <= args.start_ms:
        parser.error("--end-ms must be greater than --start-ms")
    if args.top_n > 100 or args.minimum_directional_samples > args.imbalance_window:
        parser.error("invalid top-N or persistence sample configuration")
    try:
        with NobitexMarketStore(Path(args.database).expanduser()) as store:
            report = evaluate_market_state(
                store, symbol=args.symbol, start_ms=args.start_ms,
                end_ms=args.end_ms, top_n=args.top_n,
                imbalance_window=args.imbalance_window,
                minimum_directional_samples=args.minimum_directional_samples,
                persistence_threshold=args.persistence_threshold,
                minimum_abs_imbalance=args.minimum_abs_imbalance,
                maximum_snapshot_gap_ms=args.maximum_snapshot_gap_ms,
                maximum_exchange_age_ms=args.maximum_exchange_age_ms,
                depth_contraction_threshold=args.depth_contraction_threshold,
                baseline_window=args.baseline_window,
                minimum_baseline=args.minimum_baseline)
        print(json.dumps(asdict(report), ensure_ascii=False, sort_keys=True,
                         indent=2, default=encode))
        return 0
    except Exception as exc:
        print(f"Market-state analysis failed: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
