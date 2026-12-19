import json
import unittest
from decimal import Decimal as D
from urllib.parse import urlparse,parse_qs
from sj_trader.historical_data import (NobitexHistoricalCandleClient,HistoricalDataError,
    HistoricalTransientError,HistoricalRateLimitError,parse_historical_ohlc,backfill_to_store)
from sj_trader.storage import NobitexMarketStore

def payload(times=(120,180)):
 return json.dumps({"s":"ok","t":list(times),"o":[100,101][:len(times)],
  "h":[105,106][:len(times)],"l":[99,100][:len(times)],
  "c":[103,104][:len(times)],"v":[1.25,2.5][:len(times)]}).encode()

class HistoricalOHLCParsingTests(unittest.TestCase):
 def test_decimal_and_unix_seconds_are_converted_exactly(self):
  rows=parse_historical_ohlc(b'{"s":"ok","t":[120],"o":[100.1],"h":[101.2],"l":[99.1],"c":[100.9],"v":[0.123456789]}')
  self.assertEqual(rows[0].timestamp_ms,120000)
  self.assertEqual(rows[0].close,D("100.9"))
  self.assertEqual(rows[0].volume,D("0.123456789"))
 def test_no_data_is_empty(self):
  self.assertEqual(parse_historical_ohlc(b'{"s":"no_data"}'),())
 def test_rejects_mismatched_arrays(self):
  with self.assertRaises(HistoricalDataError):
   parse_historical_ohlc(b'{"s":"ok","t":[120],"o":[],"h":[1],"l":[1],"c":[1],"v":[1]}')
 def test_rejects_bad_ohlc_and_unsorted_timestamps(self):
  with self.assertRaises(HistoricalDataError):
   parse_historical_ohlc(b'{"s":"ok","t":[120],"o":[100],"h":[90],"l":[99],"c":[100],"v":[1]}')
  with self.assertRaises(HistoricalDataError):
   parse_historical_ohlc(b'{"s":"ok","t":[180,120],"o":[100,100],"h":[101,101],"l":[99,99],"c":[100,100],"v":[1,1]}')

class HistoricalClientTests(unittest.TestCase):
 def test_uses_official_endpoint_and_seconds_page_params(self):
  urls=[]
  client=NobitexHistoricalCandleClient(transport=lambda url,timeout:(urls.append(url) or payload()))
  raw,rows=client.fetch_page(from_seconds=120,to_seconds=300,page=2)
  q=parse_qs(urlparse(urls[0]).query)
  self.assertEqual(urlparse(urls[0]).path,"/market/udf/history")
  self.assertEqual(q,{"symbol":["BTCIRT"],"resolution":["1"],"from":["120"],"to":["300"],"page":["2"]})
  self.assertEqual(len(rows),2)
 def test_accepts_exchange_timezone_offset_hourly_candle_boundary(self):
  client=NobitexHistoricalCandleClient(transport=lambda url,timeout:payload(times=(1800,)))
  _raw,rows=client.fetch_page(resolution="60",from_seconds=1800,to_seconds=5400)
  self.assertEqual(rows[0].timestamp_ms,1800000)
  self.assertNotEqual(rows[0].timestamp_ms % 3600000,0)
 def test_transient_timeout_retries_with_bounded_backoff(self):
  clock=[0.0];calls=[];sleeps=[]
  def sleep(seconds):
   sleeps.append(seconds);clock[0]+=seconds
  def transport(url,timeout):
   calls.append(url)
   if len(calls)==1:raise HistoricalTransientError("simulated timeout")
   return payload()
  client=NobitexHistoricalCandleClient(transport=transport,monotonic=lambda:clock[0],sleep=sleep,max_retries=2)
  _raw,rows=client.fetch_page(from_seconds=120,to_seconds=300)
  self.assertEqual(len(rows),2)
  self.assertEqual(len(calls),2)
  self.assertIn(1.0,sleeps)
 def test_rate_limit_is_not_retried(self):
  calls=[]
  def transport(url,timeout):
   calls.append(url);raise HistoricalRateLimitError("HTTP 429")
  client=NobitexHistoricalCandleClient(transport=transport,max_retries=5,sleep=lambda _:None)
  with self.assertRaises(HistoricalRateLimitError):
   client.fetch_page(from_seconds=120,to_seconds=300)
  self.assertEqual(len(calls),1)
 def test_fetch_range_stops_after_short_page(self):
  calls=[]
  def transport(url,timeout):
   calls.append(url)
   return payload()
  client=NobitexHistoricalCandleClient(transport=transport)
  result=client.fetch_range(from_seconds=120,to_seconds=300)
  self.assertEqual(result.pages_requested,1)
  self.assertTrue(result.terminated_by_short_page)
  self.assertEqual(len(result.candles),2)
  self.assertEqual(len(calls),1)
 def test_backfill_persists_raw_pages_candles_and_manifest(self):
  store=NobitexMarketStore(":memory:")
  try:
   client=NobitexHistoricalCandleClient(transport=lambda url,timeout:payload())
   result,manifest_id,manifest=backfill_to_store(client,store,from_seconds=120,to_seconds=300,
        generated_at_ms=400000,as_of_ms=400000)
   self.assertEqual(store.raw_batch_count(),1)
   self.assertEqual(len(store.candle_rows("BTCIRT",60000)),2)
   self.assertEqual(manifest.source_endpoint,"/market/udf/history")
   self.assertEqual(manifest.observed_closed_candles,2)
   self.assertEqual(manifest.completeness,"observed_partial_stream")
   self.assertEqual(store.load_dataset_manifest(manifest_id).dataset_sha256,manifest.dataset_sha256)
  finally:store.close()
 def test_rejects_non_btcirt_and_bad_resolution(self):
  client=NobitexHistoricalCandleClient(transport=lambda u,t:payload())
  with self.assertRaises(ValueError):client.fetch_page(symbol="ETHIRT",resolution="1",from_seconds=120,to_seconds=300)
  with self.assertRaises(ValueError):client.fetch_page(resolution="2m",from_seconds=120,to_seconds=300)

if __name__=="__main__":unittest.main()
