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

The current HTTP transport abstraction does not yet expose structured HTTP 429 response metadata. The collector uses conservative exponential cooldown after transport/parser errors; parsing and honoring an explicit server-provided `backOff` value is a follow-up improvement.

## Operational safety

- Start with a read-only public endpoint; no key is needed.
- Do not use VPN/proxy to evade access controls or regional restrictions.
- Stop collection cleanly before copying the SQLite database for backup.
- Monitor disk growth; raw payload retention is currently unbounded.
- Treat missing intervals as unknown until proven recoverable; the endpoint is a recent-trades feed, not a historical backfill API.

## Validation status

Unit tests were added in `tests/test_collector.py`, but have not yet been executed in a clean Windows environment. A GitHub commit or read-back verification is not evidence that tests passed.
