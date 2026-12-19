"""Capture read-only Nobitex BTCIRT order-book snapshots for future research.

This collects forward-in-time observations. Nobitex's public current-book
endpoint is not a historical order-book archive; this script cannot backfill
past depth or prove that displayed liquidity would persist for an execution.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Allow direct execution from the reference-implementation checkout without
# requiring an editable package installation.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from sj_trader.market_data import (
    MarketDataError, MarketDataRateLimitError, NobitexPublicMarketData,
    parse_order_book,
)
from sj_trader.storage import NobitexMarketStore


def positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if number <= 0 or number != number or number == float("inf"):
        raise argparse.ArgumentTypeError("must be finite and positive")
    return number


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Capture read-only Nobitex BTCIRT order-book snapshots")
    parser.add_argument("--database", required=True, help="SQLite database path")
    parser.add_argument("--symbol", default="BTCIRT", choices=("BTCIRT",))
    parser.add_argument("--duration-seconds", type=positive_float, default=3600)
    parser.add_argument("--interval-seconds", type=positive_float, default=10)
    args = parser.parse_args(argv)
    if args.interval_seconds < 5:
        parser.error("--interval-seconds must be at least 5 seconds")

    deadline = time.monotonic() + args.duration_seconds
    captured = 0
    failed = 0
    client = NobitexPublicMarketData()
    db_path = Path(args.database).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with NobitexMarketStore(db_path) as store:
            while time.monotonic() < deadline:
                started = time.monotonic()
                try:
                    request_started_at_ms = time.time_ns() // 1_000_000
                    raw = client.order_book_payload(args.symbol)
                    captured_at_ms = time.time_ns() // 1_000_000
                    book = parse_order_book(args.symbol, raw)
                    store.store_orderbook_snapshot(
                        book=book, raw_payload=raw, captured_at_ms=captured_at_ms,
                        request_started_at_ms=request_started_at_ms)
                    captured += 1
                except MarketDataRateLimitError as exc:
                    failed += 1
                    wait = exc.backoff_seconds if exc.backoff_seconds is not None else args.interval_seconds
                    print(f"Rate limited; waiting {wait:g}s before next read.", file=sys.stderr)
                    time.sleep(min(wait, max(0, deadline - time.monotonic())))
                except (MarketDataError, OSError, ValueError) as exc:
                    failed += 1
                    print(f"Snapshot capture failed: {type(exc).__name__}", file=sys.stderr)

                remaining = args.interval_seconds - (time.monotonic() - started)
                if remaining > 0 and time.monotonic() < deadline:
                    time.sleep(min(remaining, max(0, deadline - time.monotonic())))
    except Exception as exc:
        print(f"Capture stopped: {type(exc).__name__}", file=sys.stderr)
        return 2

    print(f"symbol={args.symbol} captured={captured} failed={failed}")
    print("Historical depth is available only from the time collection began.")
    return 0 if captured > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
