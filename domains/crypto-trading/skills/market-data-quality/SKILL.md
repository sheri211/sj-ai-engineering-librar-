---
name: market-data-quality
description: Ingest, normalize, validate and monitor exchange market data for trading and backtesting.
version: 1.0.0
status: draft
---

# Market Data Quality

## Workflow
1. Capture source endpoint, schema/version, exchange timestamp and local receive timestamp.
2. Validate symbol, numeric domains, sequence/order, timestamp monotonicity and payload shape.
3. Deduplicate using documented event identifiers or deterministic keys.
4. Detect gaps, stale feeds, reconnect boundaries and inconsistent snapshots.
5. Store raw observations immutably and normalized values separately.
6. Use Decimal for financial values; normalize time to UTC.
7. Record source and construction method for candles and derived bars.
8. Exclude corrupted windows from strategy evaluation; never silently interpolate tradable prices.
9. Monitor REST/WS divergence and periodically reconcile snapshots.

## Acceptance
Fixtures cover duplicate trades, missing intervals, clock drift, malformed decimals, symbol changes, reconnect gaps and out-of-order messages.


## Purpose
Protect all strategy decisions and research outputs from malformed, stale, incomplete or misaligned Nobitex market data.

## Validation
Reject stale/future/out-of-order inputs, malformed Decimal values, conflicting duplicates and unverified candle completeness. Preserve raw provenance and never fabricate missing tradable prices.

This skill grants no order authority and cannot enable live trading.
