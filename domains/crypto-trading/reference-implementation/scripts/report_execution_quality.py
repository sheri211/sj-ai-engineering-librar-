"""Print empirical latency and spread diagnostics from a local capture database."""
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

from sj_trader.execution_quality import measure_request_latency, measure_top_of_book_spread
from sj_trader.storage import NobitexMarketStore


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def encode(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Analyze captured Nobitex BTCIRT execution-quality observations")
    parser.add_argument("--database", required=True, help="SQLite database used by capture_nobitex_orderbook.py")
    parser.add_argument("--symbol", default="BTCIRT", choices=("BTCIRT",))
    parser.add_argument("--start-ms", type=positive_int, required=True, help="Inclusive local capture timestamp in Unix ms")
    parser.add_argument("--end-ms", type=positive_int, required=True, help="Exclusive local capture timestamp in Unix ms")
    parser.add_argument("--minimum-samples", type=positive_int, default=30)
    args = parser.parse_args(argv)
    if args.end_ms <= args.start_ms:
        parser.error("--end-ms must be greater than --start-ms")
    try:
        with NobitexMarketStore(Path(args.database).expanduser()) as store:
            latency = measure_request_latency(
                store, symbol=args.symbol, start_ms=args.start_ms,
                end_ms=args.end_ms, minimum_samples=args.minimum_samples,
            )
            spread = measure_top_of_book_spread(
                store, symbol=args.symbol, start_ms=args.start_ms, end_ms=args.end_ms,
            )
        print(json.dumps({
            "latency": asdict(latency),
            "spread": asdict(spread),
            "research_only": True,
            "actual_fills_verified": False,
        }, ensure_ascii=False, sort_keys=True, indent=2, default=encode))
        return 0
    except Exception as exc:
        print(f"Execution-quality analysis failed: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
