"""Validate forward-captured order-book quality and emit a JSON report."""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from sj_trader.storage import NobitexMarketStore
from sj_trader.orderbook_capture_validation import validate_orderbook_capture

def main(argv=None):
    p=argparse.ArgumentParser(description="Validate stored Nobitex order-book capture quality")
    p.add_argument("--database",required=True)
    p.add_argument("--symbol",default="BTCIRT",choices=("BTCIRT",))
    p.add_argument("--start-ms",type=int,required=True)
    p.add_argument("--end-ms",type=int,default=None)
    p.add_argument("--minimum-snapshots",type=int,default=100)
    p.add_argument("--maximum-gap-ms",type=int,default=30000)
    p.add_argument("--maximum-duplicate-ratio",type=float,default=0.95)
    p.add_argument("--output",default=None)
    a=p.parse_args(argv); end=a.end_ms or (time.time_ns()//1_000_000+1)
    database=Path(a.database).expanduser(); database.parent.mkdir(parents=True,exist_ok=True)
    with NobitexMarketStore(database) as store:
        report=validate_orderbook_capture(store,symbol=a.symbol,start_ms=a.start_ms,end_ms=end,
            minimum_snapshots=a.minimum_snapshots,maximum_gap_ms=a.maximum_gap_ms,
            maximum_duplicate_ratio=a.maximum_duplicate_ratio)
    payload=json.dumps(report.__dict__,ensure_ascii=False,indent=2)
    if a.output: Path(a.output).expanduser().write_text(payload+"\n",encoding="utf-8")
    print(payload)
    return 0 if report.eligible_for_research else 2
if __name__=="__main__": raise SystemExit(main())
