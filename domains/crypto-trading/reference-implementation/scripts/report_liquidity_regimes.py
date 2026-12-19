"""Report causal liquidity regime diagnostics from locally captured Nobitex books."""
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

from sj_trader.liquidity_regime import evaluate_liquidity_regimes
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
    parser = argparse.ArgumentParser(description="Analyze captured Nobitex BTCIRT liquidity regimes")
    parser.add_argument("--database", required=True, help="SQLite database from capture_nobitex_orderbook.py")
    parser.add_argument("--symbol", default="BTCIRT", choices=("BTCIRT",))
    parser.add_argument("--start-ms", type=positive_int, required=True)
    parser.add_argument("--end-ms", type=positive_int, required=True)
    parser.add_argument("--top-n", type=positive_int, default=5)
    parser.add_argument("--baseline-window", type=positive_int, default=20)
    parser.add_argument("--minimum-baseline", type=positive_int, default=5)
    parser.add_argument("--maximum-snapshot-gap-ms", type=positive_int, default=15000)
    parser.add_argument("--maximum-exchange-age-ms", type=positive_int, default=2000)
    args = parser.parse_args(argv)
    if args.end_ms <= args.start_ms:
        parser.error("--end-ms must be greater than --start-ms")
    if args.top_n > 100 or args.minimum_baseline > args.baseline_window:
        parser.error("invalid top-N or baseline configuration")
    try:
        with NobitexMarketStore(Path(args.database).expanduser()) as store:
            report = evaluate_liquidity_regimes(
                store, symbol=args.symbol, start_ms=args.start_ms,
                end_ms=args.end_ms, top_n=args.top_n,
                baseline_window=args.baseline_window,
                minimum_baseline=args.minimum_baseline,
                maximum_snapshot_gap_ms=args.maximum_snapshot_gap_ms,
                maximum_exchange_age_ms=args.maximum_exchange_age_ms,
            )
        print(json.dumps(asdict(report), ensure_ascii=False, sort_keys=True,
                         indent=2, default=encode))
        return 0
    except Exception as exc:
        print(f"Liquidity regime analysis failed: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
