"""Download official Nobitex BTCIRT OHLC pages into a local SQLite research store."""
from __future__ import annotations
import argparse
import json
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))

from sj_trader.historical_data import NobitexHistoricalCandleClient,backfill_to_store
from sj_trader.storage import NobitexMarketStore

def main():
    parser=argparse.ArgumentParser(description="Read-only Nobitex BTCIRT OHLC backfill")
    parser.add_argument("--from",dest="from_seconds",type=int,required=True,help="Unix timestamp in seconds, inclusive")
    parser.add_argument("--to",dest="to_seconds",type=int,required=True,help="Unix timestamp in seconds, exclusive")
    parser.add_argument("--resolution",default="1",choices=("1","5","15","30","60","180","240","360","720","D","1D","2D","3D"))
    parser.add_argument("--database",default="data/nobitex_market.sqlite3")
    parser.add_argument("--max-pages",type=int,default=100)
    args=parser.parse_args()
    now_ms=int(time.time()*1000)
    client=NobitexHistoricalCandleClient()
    with NobitexMarketStore(args.database) as store:
        result,manifest_id,manifest=backfill_to_store(
            client,store,resolution=args.resolution,from_seconds=args.from_seconds,
            to_seconds=args.to_seconds,generated_at_ms=now_ms,as_of_ms=now_ms,
            max_pages=args.max_pages)
    print(json.dumps({
        "venue":"nobitex","symbol":"BTCIRT","resolution":args.resolution,
        "database":str(Path(args.database).resolve()),
        "pages_requested":result.pages_requested,
        "pagination_terminated":result.terminated_by_short_page,
        "candles_received":len(result.candles),
        "closed_candles":manifest.observed_closed_candles,
        "expected_slots":manifest.expected_slots,
        "coverage_ratio":str(manifest.coverage_ratio),
        "gaps":[{"start_ms":g.start_ms,"end_ms":g.end_ms} for g in manifest.gaps],
        "dataset_sha256":manifest.dataset_sha256,
        "manifest_id":manifest_id,
        "completeness":manifest.completeness,
        "warning":"Observed API OHLC dataset; do not treat as exchange-certified complete history."
    },ensure_ascii=False,indent=2))
    if not result.terminated_by_short_page:
        print("WARNING: page limit reached; pagination did not prove completion.",file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
