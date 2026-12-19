"""Fetch real public Nobitex BTCIRT OHLC and run chronological out-of-sample ML validation.

This command is research-only. It does not access account credentials or submit orders.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from dataclasses import asdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sj_trader.historical_data import NobitexHistoricalCandleClient, RESOLUTIONS, backfill_to_store
from sj_trader.storage import NobitexMarketStore
from sj_trader.research_runner import load_candles
from sj_trader.ml_walk_forward import evaluate_expanding_walk_forward
from sj_trader.ml_model_selection import evaluate_nested_model_selection


def main():
    parser = argparse.ArgumentParser(description="Real Nobitex BTCIRT data + purged walk-forward validation")
    parser.add_argument("--from", dest="from_seconds", type=int, required=True)
    parser.add_argument("--to", dest="to_seconds", type=int, required=True)
    parser.add_argument("--resolution", default="5", choices=tuple(RESOLUTIONS))
    parser.add_argument("--database", default="data/nobitex_market.sqlite3")
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--min-train-candles", type=int, default=350)
    parser.add_argument("--test-block-candles", type=int, default=100)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--horizon", type=int, default=3)
    parser.add_argument("--edge-bps", type=float, default=12.0)
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--nested-selection", action="store_true",
                        help="Run nested inner-train-only hyperparameter selection on outer OOS folds")
    parser.add_argument("--nested-max-training-samples", type=int, default=2500)
    parser.add_argument("--output", default="reports/real-btcirt-validation.json")
    args = parser.parse_args()
    if args.to_seconds <= args.from_seconds:
        raise SystemExit("--to must be later than --from")

    now_ms = int(time.time() * 1000)
    interval_ms = RESOLUTIONS[args.resolution]
    with NobitexMarketStore(args.database) as store:
        fetched, manifest_id, manifest = backfill_to_store(
            NobitexHistoricalCandleClient(), store, resolution=args.resolution,
            from_seconds=args.from_seconds, to_seconds=args.to_seconds,
            generated_at_ms=now_ms, as_of_ms=now_ms, max_pages=args.max_pages)
        candles = load_candles(store, interval_ms=interval_ms)
        if len(candles) < args.min_train_candles + args.test_block_candles + args.horizon:
            raise SystemExit("Not enough real BTCIRT candles for the requested out-of-sample folds.")
        result = evaluate_expanding_walk_forward(
            candles, interval_ms=interval_ms, horizon=args.horizon,
            edge_bps=args.edge_bps, min_train_candles=args.min_train_candles,
            test_block_candles=args.test_block_candles, max_folds=args.folds,
            epochs=args.epochs)
        nested_result = None
        if args.nested_selection:
            nested_result = evaluate_nested_model_selection(
                candles, interval_ms=interval_ms, horizon=args.horizon,
                edge_bps=args.edge_bps,
                min_train_candles=max(500, args.min_train_candles),
                test_block_candles=args.test_block_candles,
                max_folds=args.folds,
                max_training_samples=args.nested_max_training_samples)

    coverage = float(manifest.coverage_ratio)
    blockers = list(result.blockers)
    if coverage < 0.99:
        blockers.append("observed_dataset_coverage_below_99_percent")
    if not fetched.terminated_by_short_page:
        blockers.append("historical_pagination_did_not_prove_completion")
    # Nobitex OHLC source is observed public data; API completeness is not independently certified.
    promotion_blockers = blockers + ["exchange_history_completeness_not_independently_certified"]
    payload = {
        "venue": "nobitex", "symbol": "BTCIRT", "resolution": args.resolution,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "requested_from_seconds": args.from_seconds, "requested_to_seconds": args.to_seconds,
        "pages_requested": fetched.pages_requested, "candles_received": len(fetched.candles),
        "closed_candles": manifest.observed_closed_candles,
        "expected_slots": manifest.expected_slots, "coverage_ratio": str(manifest.coverage_ratio),
        "manifest_completeness": manifest.completeness, "manifest_id": manifest_id,
        "dataset_sha256": result.dataset_sha256,
        "oos_predictions": result.predictions, "folds": [f.__dict__ for f in result.folds],
        "accuracy": result.accuracy, "balanced_accuracy": result.balanced_accuracy,
        "always_flat_accuracy": result.always_flat_accuracy,
        "majority_class_accuracy": result.majority_class_accuracy,
        "folds_beating_majority_class_baseline": sum(
            fold.accuracy > fold.majority_class_accuracy for fold in result.folds),
        "brier_score": result.brier_score, "log_loss": result.log_loss,
        "nested_model_selection": asdict(nested_result) if nested_result is not None else None,
        "nested_research_eligible": nested_result.eligible if nested_result is not None else False,
        "nested_research_blockers": list(nested_result.blockers) if nested_result is not None else ["nested_selection_not_requested"],
        "baseline_walk_forward_research_eligible": result.eligible and not blockers,
        "overall_research_eligible": (
            result.eligible and not blockers
            and (nested_result is None or nested_result.eligible)
        ),
        "research_eligible": result.eligible and not blockers,
        "research_eligible_scope": (
            "legacy alias for baseline_walk_forward_research_eligible; "
            "when nested selection is requested, use overall_research_eligible "
            "and nested_research_eligible for the complete interpretation"
        ),
        "research_blockers": blockers,
        "promotion_eligible": False, "promotion_blockers": promotion_blockers,
        "warning": "Real public OHLC data is used only when this script is executed successfully. Results are not a profit guarantee and do not enable live trading."
    }
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    # A completed experiment is a successful pipeline run even when its
    # research-eligibility gates fail; the report carries those blockers.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
