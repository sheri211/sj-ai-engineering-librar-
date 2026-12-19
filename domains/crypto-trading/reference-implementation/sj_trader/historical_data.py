"""Read-only Nobitex historical OHLC client with bounded page retrieval."""
from __future__ import annotations
import json
import math
import time
import urllib.parse
import urllib.request
import urllib.error
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Callable
from .indicators import Candle, IndicatorError
from .candles import AggregatedCandle
from .dataset import HistoricalDatasetManifest

BASE_URL="https://apiv2.nobitex.ir"
RESOLUTIONS={
 "1":60_000,"5":300_000,"15":900_000,"30":1_800_000,
 "60":3_600_000,"180":10_800_000,"240":14_400_000,
 "360":21_600_000,"720":43_200_000,"D":86_400_000,
 "1D":86_400_000,"2D":172_800_000,"3D":259_200_000,
}
MAX_CANDLES_PER_PAGE=500
MIN_REQUEST_INTERVAL_SECONDS=1.05

class HistoricalDataError(RuntimeError):pass
class HistoricalTransientError(HistoricalDataError):pass
class HistoricalRateLimitError(HistoricalDataError):pass

@dataclass(frozen=True)
class HistoricalFetchResult:
    symbol:str
    resolution:str
    interval_ms:int
    candles:tuple[Candle,...]
    pages_requested:int
    terminated_by_short_page:bool
    raw_pages:tuple[bytes,...]
    page_candles:tuple[tuple[Candle,...],...]

Transport=Callable[[str,float],bytes]

def _http_get(url,timeout):
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"SJTrader/0.1 read-only"},method="GET")
    try:
        with urllib.request.urlopen(req,timeout=timeout) as response:
            if response.status!=200:raise HistoricalDataError(f"unexpected HTTP status {response.status}")
            return response.read()
    except urllib.error.HTTPError as exc:
        body=exc.read()
        if exc.code==429:raise HistoricalRateLimitError("Nobitex OHLC rate limit HTTP 429; stop and retry after cooldown") from exc
        if 500<=exc.code<=599:raise HistoricalTransientError(f"Nobitex OHLC transient HTTP {exc.code}") from exc
        raise HistoricalDataError(f"Nobitex OHLC HTTP {exc.code}") from exc
    except (urllib.error.URLError,TimeoutError,OSError) as exc:
        raise HistoricalTransientError("Nobitex OHLC transport failed transiently") from exc

def _decimal(value,field):
    if isinstance(value,bool) or not isinstance(value,(str,int,Decimal)):
        raise HistoricalDataError(f"{field} must be a decimal string or JSON number")
    try:v=value if isinstance(value,Decimal) else Decimal(str(value))
    except (InvalidOperation,ValueError) as exc:raise HistoricalDataError(f"{field} is invalid") from exc
    if not v.is_finite() or v<0:raise HistoricalDataError(f"{field} must be finite and non-negative")
    return v

def parse_historical_ohlc(payload:bytes|str|dict)->tuple[Candle,...]:
    try:
        data=payload if isinstance(payload,dict) else json.loads(payload,parse_float=Decimal)
    except (json.JSONDecodeError,UnicodeDecodeError,TypeError) as exc:raise HistoricalDataError("invalid OHLC JSON") from exc
    if not isinstance(data,dict):raise HistoricalDataError("OHLC response must be an object")
    status=data.get("s")
    if status=="no_data":return ()
    if status!="ok":raise HistoricalDataError(f"Nobitex OHLC status is not ok: {status!r}")
    arrays=[data.get(k) for k in ("t","o","h","l","c","v")]
    if any(not isinstance(a,list) for a in arrays):raise HistoricalDataError("OHLC arrays t/o/h/l/c/v are required")
    if len({len(a) for a in arrays})!=1:raise HistoricalDataError("OHLC arrays have inconsistent lengths")
    if len(arrays[0])>MAX_CANDLES_PER_PAGE:raise HistoricalDataError("response exceeds documented 500-candle page limit")
    result=[]
    for i,(ts,o,h,l,c,v) in enumerate(zip(*arrays)):
        if isinstance(ts,bool) or not isinstance(ts,int) or ts<=0:raise HistoricalDataError(f"t[{i}] must be positive Unix seconds")
        try:
            candle=Candle.from_values(ts*1000,_decimal(o,f"o[{i}]"),_decimal(h,f"h[{i}]"),
                                      _decimal(l,f"l[{i}]"),_decimal(c,f"c[{i}]"),_decimal(v,f"v[{i}]"))
        except (IndicatorError,ValueError) as exc:raise HistoricalDataError(f"invalid OHLC row {i}") from exc
        result.append(candle)
    if any(b.timestamp_ms<=a.timestamp_ms for a,b in zip(result,result[1:])):
        raise HistoricalDataError("OHLC timestamps must be strictly increasing and unique")
    return tuple(result)

class NobitexHistoricalCandleClient:
    """Public unauthenticated OHLC history. One request per >=1.05s, max 500 rows/page."""
    def __init__(self,base_url=BASE_URL,timeout=10.0,transport:Transport=_http_get,
                 monotonic:Callable[[],float]=time.monotonic,sleep:Callable[[float],None]=time.sleep,
                 max_retries=2,retry_base_seconds=1.0):
        if not base_url.startswith("https://"):raise ValueError("base_url must use HTTPS")
        if timeout<=0:raise ValueError("timeout must be positive")
        if isinstance(max_retries,bool) or not isinstance(max_retries,int) or not 0<=max_retries<=5:
            raise ValueError("max_retries must be between 0 and 5")
        if (isinstance(retry_base_seconds,bool) or not isinstance(retry_base_seconds,(int,float))
                or not math.isfinite(float(retry_base_seconds)) or not 0<float(retry_base_seconds)<=30):
            raise ValueError("retry_base_seconds must be finite and in (0, 30]")
        self.base_url=base_url.rstrip("/");self.timeout=timeout;self.transport=transport
        self.monotonic=monotonic;self.sleep=sleep;self.last_request=None
        self.max_retries=max_retries;self.retry_base_seconds=float(retry_base_seconds)
    def fetch_page(self,*,symbol="BTCIRT",resolution="1",from_seconds,to_seconds,page=1):
        if symbol!="BTCIRT":raise ValueError("initial historical backfill scope is BTCIRT only")
        if resolution not in RESOLUTIONS:raise ValueError("unsupported Nobitex resolution")
        for name,value in (("from_seconds",from_seconds),("to_seconds",to_seconds),("page",page)):
            if isinstance(value,bool) or not isinstance(value,int) or value<=0:raise ValueError(f"{name} must be positive integer")
        if to_seconds<=from_seconds:raise ValueError("to_seconds must exceed from_seconds")
        query=urllib.parse.urlencode({"symbol":symbol,"resolution":resolution,"from":from_seconds,"to":to_seconds,"page":page})
        url=f"{self.base_url}/market/udf/history?{query}"
        raw=None
        for attempt in range(self.max_retries+1):
            if self.last_request is not None:
                wait=MIN_REQUEST_INTERVAL_SECONDS-(self.monotonic()-self.last_request)
                if wait>0:self.sleep(wait)
            self.last_request=self.monotonic()
            try:
                raw=self.transport(url,self.timeout)
                break
            except HistoricalRateLimitError:
                # A 429 is an explicit stop signal; do not hammer the endpoint.
                raise
            except HistoricalTransientError:
                if attempt>=self.max_retries: raise
                self.sleep(self.retry_base_seconds*(2**attempt))
        if raw is None: raise HistoricalDataError("Nobitex OHLC request returned no payload")
        candles=parse_historical_ohlc(raw)
        interval=RESOLUTIONS[resolution]
        # Candle boundaries may be anchored to the exchange's local session timezone
        # (for example UTC+03:30 hourly bars); cadence, not Unix epoch modulo,
        # is the invariant. The chronological model validates exact intervals.
        if any(b.timestamp_ms-a.timestamp_ms != interval for a,b in zip(candles,candles[1:])):
            raise HistoricalDataError("exchange returned non-contiguous candle timestamps")
        if any(c.timestamp_ms<from_seconds*1000 or c.timestamp_ms>=to_seconds*1000 for c in candles):
            raise HistoricalDataError("exchange returned candles outside requested range")
        return raw,candles
    def fetch_range(self,*,symbol="BTCIRT",resolution="1",from_seconds,to_seconds,max_pages=100):
        if isinstance(max_pages,bool) or not isinstance(max_pages,int) or not 1<=max_pages<=10000:
            raise ValueError("max_pages must be between 1 and 10000")
        raw_pages=[];page_rows=[];all_rows={};short=False
        for page in range(1,max_pages+1):
            raw,rows=self.fetch_page(symbol=symbol,resolution=resolution,from_seconds=from_seconds,
                                     to_seconds=to_seconds,page=page)
            raw_pages.append(raw);page_rows.append(rows)
            for candle in rows:
                prior=all_rows.get(candle.timestamp_ms)
                if prior is not None and prior!=candle:
                    raise HistoricalDataError("conflicting duplicate candle across pages")
                all_rows[candle.timestamp_ms]=candle
            if len(rows)<MAX_CANDLES_PER_PAGE:
                short=True;break
        ordered=tuple(all_rows[k] for k in sorted(all_rows))
        return HistoricalFetchResult(symbol,resolution,RESOLUTIONS[resolution],ordered,
                                     len(raw_pages),short,tuple(raw_pages),tuple(page_rows))


def backfill_to_store(client:NobitexHistoricalCandleClient,store,*,resolution="1",
                      from_seconds,to_seconds,generated_at_ms,as_of_ms,max_pages=100):
    """Fetch official OHLC pages, persist raw responses + bars, then save a manifest.

    The manifest intentionally remains observed_partial_stream: a successful
    API response and gap-free returned bars do not independently certify that
    every exchange candle/activity was present.
    """
    result=client.fetch_range(resolution=resolution,from_seconds=from_seconds,
                              to_seconds=to_seconds,max_pages=max_pages)
    endpoint="/market/udf/history"
    for raw,rows in zip(result.raw_pages,result.page_candles):
        batch=store.store_raw_market_payload(endpoint=endpoint,symbol="BTCIRT",
                                               raw_payload=raw,received_at_ms=generated_at_ms)
        bars=tuple(AggregatedCandle(c,result.interval_ms,0,
                    c.timestamp_ms+result.interval_ms<=as_of_ms) for c in rows)
        store.store_candles("BTCIRT",bars,source_batch_id=batch.batch_id)
    requested_start_ms=from_seconds*1000;requested_end_ms=to_seconds*1000
    phase=(result.candles[0].timestamp_ms % result.interval_ms
           if result.candles else requested_start_ms % result.interval_ms)
    start_ms=requested_start_ms + ((phase-requested_start_ms) % result.interval_ms)
    end_ms=requested_end_ms - ((requested_end_ms-phase) % result.interval_ms)
    if end_ms <= start_ms:
        raise HistoricalDataError("requested range contains no complete exchange-aligned candle slots")
    manifest=store.build_dataset_manifest_from_store(
        symbol="BTCIRT",interval_ms=result.interval_ms,
        requested_start_ms=start_ms,requested_end_ms=end_ms,
        generated_at_ms=generated_at_ms,source_endpoint=endpoint)
    manifest_id=store.save_dataset_manifest(manifest)
    return result,manifest_id,manifest
