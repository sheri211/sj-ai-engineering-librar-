# Nobitex BTCIRT Public Trade Collector

## Official contract

The collector uses only the public Nobitex endpoint:

- Method: `GET`
- Path: `/v2/trades/BTCIRT`
- Base URL: `https://apiv2.nobitex.ir`
- Authentication: none
- Documented limit: 60 requests/minute

Official reference: https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md

The general Nobitex API guidance says rate limits are endpoint-specific, may depend on caller IP/account, can change under load, and a 429 response may include a `backOff` duration. Repeatedly ignoring limits can cause temporary blocking. The collector therefore uses a conservative minimum 2-second interval (30 requests/minute) and exponential cooldown after errors. Operators must re-check the official documentation before changing this interval.

## Current implementation

`sj_trader.collector.NobitexTradeCollector`:
- is locked to the initial BTCIRT market;
- calls the raw public-trades method and preserves the exact response bytes;
- parses and stores normalized trades with their raw batch;
- records ingestion start/success/failure;
- enforces a minimum per-process request interval;
- backs off after failures rather than tight-looping;
- contains no API key, account endpoint, trading, withdrawal or transfer method.

## Critical identity limitation

The public recent-trades response currently parsed by this project contains time, price, volume and side, but no stable trade ID/cursor in the documented example/contract. Polling responses can overlap. Exact payload replay is idempotent, but overlapping different payloads are not safely deduplicated.

For this reason, the collector stores each response as an independent raw batch and normalized batch. It does NOT combine successive polling batches into one continuous authoritative candle series. Doing so without trade identity/reconciliation can double-count volume and distort OHLCV.

## Rate limiting and process model

The 2-second minimum is local to one collector instance. It is not a distributed limiter and does not coordinate multiple processes or machines. Run one collector process for this endpoint per source IP unless a shared limiter is implemented. Do not lower the interval just because the published ceiling is 60/minute; the exchange may return dynamic `backOff` values.

### HTTP 429 and server backOff handling

The HTTP transport now catches `urllib.error.HTTPError` separately. For HTTP 429 it preserves the response body and exposes a typed `MarketDataRateLimitError` with HTTP status and parsed `backoff_seconds`. The parser accepts only finite, positive JSON numeric values; malformed bodies or invalid values leave the backoff unset.

The collector handles this exception before the generic market-data error path. It waits for the server-provided `backOff` value (minimum one second) before the next request. If the response body is malformed or has no usable `backOff`, it waits 30 seconds conservatively. It does not immediately retry and does not apply the generic exponential cooldown on top of a valid server backoff.

Other network and parser failures continue to use a bounded exponential cooldown (2–60 seconds). The server backoff is not silently shortened; a very large value can therefore pause collection for a long time. The raw 429 body is retained on the exception for diagnostics, but failed response bodies are not yet persisted in SQLite.

## Operational safety

- Start with a read-only public endpoint; no key is needed.
- Do not use VPN/proxy to evade access controls or regional restrictions.
- Stop collection cleanly before copying the SQLite database for backup.
- Monitor disk growth; raw payload retention is currently unbounded.
- Treat missing intervals as unknown until proven recoverable; the endpoint is a recent-trades feed, not a historical backfill API.

## Validation status

Unit tests now cover HTTP 429 parsing, malformed/invalid `backOff` values, server-backoff waiting, and the 30-second fallback. They are committed but have not yet been executed in a clean Windows environment. A GitHub commit or read-back verification is not evidence that tests passed.
