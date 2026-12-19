"""Report hypothetical visible order-book depth coverage by order size."""
from __future__ import annotations
import argparse
import json
import sys
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sj_trader.depth_profile import evaluate_depth_size_profile
from sj_trader.storage import NobitexMarketStore


def parse_quantities(value: str) -> tuple[Decimal, ...]:
    try:
        parts = value.split(",")
        if not parts or any(not part.strip() for part in parts):
            raise ValueError
        quantities = tuple(Decimal(part.strip()) for part in parts)
    except (InvalidOperation, ValueError) as exc:
        raise argparse.ArgumentTypeError("use comma-separated positive decimal quantities") from exc
    if len(quantities) > 50 or any(not item.is_finite() or item <= 0 for item in quantities):
        raise argparse.ArgumentTypeError("provide 1-50 finite positive quantities")
    if len(set(quantities)) != len(quantities):
        raise argparse.ArgumentTypeError("quantities must be unique")
    return quantities


def encode(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def positive_int(value: str) -> int:
    try:
        result = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if result <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Analyze captured Nobitex BTCIRT visible depth")
    parser.add_argument("--database", required=True)
    parser.add_argument("--symbol", default="BTCIRT", choices=("BTCIRT",))
    parser.add_argument("--start-ms", type=positive_int, required=True)
    parser.add_argument("--end-ms", type=positive_int, required=True)
    parser.add_argument("--quantities", type=parse_quantities, required=True,
                        help="comma-separated BTC sizes, e.g. 0.001,0.005,0.01")
    parser.add_argument("--maximum-exchange-age-ms", type=int, default=2000)
    args = parser.parse_args(argv)
    if args.end_ms <= args.start_ms:
        parser.error("--end-ms must be greater than --start-ms")
    if args.maximum_exchange_age_ms < 0:
        parser.error("--maximum-exchange-age-ms must be non-negative")
    try:
        with NobitexMarketStore(Path(args.database).expanduser()) as store:
            report = evaluate_depth_size_profile(
                store, symbol=args.symbol, start_ms=args.start_ms,
                end_ms=args.end_ms, base_quantities=args.quantities,
                maximum_exchange_age_ms=args.maximum_exchange_age_ms,
            )
        print(json.dumps(asdict(report), ensure_ascii=False, sort_keys=True,
                         indent=2, default=encode))
        return 0
    except Exception as exc:
        print(f"Depth profile failed: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
