"""Run a reproducible ML walk-forward experiment on locally backfilled Nobitex BTCIRT data."""
from __future__ import annotations
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

from sj_trader.historical_data import RESOLUTIONS
from sj_trader.storage import NobitexMarketStore
from sj_trader.research_runner import load_candles
from sj_trader.ml_walk_forward import evaluate_expanding_walk_forward
from sj_trader.regimes import classify_regimes

def main():
    parser=argparse.ArgumentParser(description="BTCIRT ML expanding-window walk-forward experiment")
    parser.add_argument("--database",default="data/nobitex_market.sqlite3")
    parser.add_argument("--resolution",default="5",choices=tuple(RESOLUTIONS))
    parser.add_argument("--min-train-candles",type=int,default=350)
    parser.add_argument("--test-block-candles",type=int,default=100)
    parser.add_argument("--folds",type=int,default=5)
    parser.add_argument("--horizon",type=int,default=3)
    parser.add_argument("--edge-bps",type=float,default=12.0)
    parser.add_argument("--epochs",type=int,default=80)
    parser.add_argument("--output",default="reports/btcirt-ml-walk-forward.json")
    args=parser.parse_args()
    interval=RESOLUTIONS[args.resolution]
    with NobitexMarketStore(args.database) as store:
        candles=load_candles(store,interval_ms=interval)
        if len(candles)<args.min_train_candles+args.test_block_candles+args.horizon:
            raise SystemExit("Insufficient local BTCIRT candles. Run backfill_nobitex_btcirt.py first.")
        result=evaluate_expanding_walk_forward(candles,interval_ms=interval,horizon=args.horizon,
            edge_bps=args.edge_bps,min_train_candles=args.min_train_candles,
            test_block_candles=args.test_block_candles,max_folds=args.folds,epochs=args.epochs)
        manifests=store._conn.execute("SELECT manifest_json FROM dataset_manifests WHERE venue=? AND symbol=? AND interval_ms=? ORDER BY generated_at_ms DESC LIMIT 1",
            ("nobitex","BTCIRT",interval)).fetchone()
    manifest=json.loads(manifests["manifest_json"]) if manifests else None
    regime_points=classify_regimes(candles)
    oos_start=result.folds[0].test_start_ms
    oos_end=result.folds[-1].test_end_ms
    oos_regimes=sorted({p.regime.value for p in regime_points if oos_start <= p.timestamp_ms <= oos_end})
    oos_days=(oos_end-oos_start)/86400000
    payload={
        "venue":"nobitex","symbol":"BTCIRT","resolution":args.resolution,
        "generated_at":datetime.now(timezone.utc).isoformat(),
        "database":str(Path(args.database).resolve()),"candles":len(candles),
        "first_candle_ms":candles[0].timestamp_ms,"last_candle_ms":candles[-1].timestamp_ms,
        "dataset_sha256":result.dataset_sha256,\n        "out_of_sample_start_ms":oos_start,"out_of_sample_end_ms":oos_end,\n        "out_of_sample_days":oos_days,"out_of_sample_regimes":oos_regimes,
        "manifest_completeness":manifest.get("completeness","manifest_missing") if manifest else "manifest_missing",
        "manifest_coverage_ratio":manifest.get("coverage_ratio") if manifest else None,
        "folds":[f.__dict__ for f in result.folds],
        "predictions":result.predictions,"accuracy":result.accuracy,
        "balanced_accuracy":result.balanced_accuracy,"always_flat_accuracy":result.always_flat_accuracy,
        "brier_score":result.brier_score,"log_loss":result.log_loss,
        "eligible":result.eligible,"blockers":list(result.blockers),
        "warning":"Research only. Partial/unverified history is not exchange-certified complete. No Paper or Live orders are executed."
    }
    target=Path(args.output); target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(payload,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    print(json.dumps(payload,ensure_ascii=False,indent=2,default=str))
    return 0 if result.eligible else 2

if __name__=="__main__": raise SystemExit(main())