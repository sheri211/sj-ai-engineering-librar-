# Nobitex BTCIRT Candle Data Pipeline

## Exchange scope

This pipeline is specifically for the SJ Trader Nobitex integration. The initial instrument is BTCIRT spot. It consumes only the documented public Nobitex recent-trades endpoint through `NobitexPublicMarketData.recent_trades("BTCIRT")`; it does not call private endpoints, authenticate, or place orders.

Official API reference: https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md

## Data flow

1. Request recent public trades for BTCIRT.
2. Validate exchange response and parse decimal price/volume and millisecond timestamps.
3. Persist raw response and normalized trade records in the future SQLite ingestion layer.
4. Deduplicate only when a stable exchange trade identifier or a rigorously defined persisted ingestion key is available. The current public trade model does not expose a stable unique trade ID.
5. Aggregate validated trades into UTC epoch-aligned OHLCV intervals.
6. Mark candles as closed only when the interval's exclusive end timestamp is no later than the supplied exchange/data watermark.
7. Feed completed candles to the technical-indicator library.
8. Keep incomplete candles visible for monitoring but exclude them from strategy decisions by default.

## Implemented aggregation contract

`sj_trader.candles.build_candles(trades, interval_ms, as_of_ms=...)`:
- accepts only parsed Nobitex `PublicTrade` records;
- sorts records by exchange timestamp before aggregation;
- uses UTC Unix-millisecond interval boundaries;
- computes open, high, low, close and summed base-asset volume;
- records trade count and closed/incomplete status;
- does not synthesize candles for empty intervals;
- does not silently deduplicate identical-looking trades;
- rejects invalid intervals, timestamps, prices, volumes and side values.

The caller must supply a trustworthy `as_of_ms` watermark. A local wall-clock timestamp is not automatically equivalent to the exchange's latest complete-data watermark. The ingestion layer must track exchange event time and local receive time separately.

## Initial supported intervals

The aggregator accepts any positive interval in milliseconds. Initial product configuration should expose:
- 1 minute: 60,000 ms
- 5 minutes: 300,000 ms
- 15 minutes: 900,000 ms
- 1 hour: 3,600,000 ms
- 4 hours: 14,400,000 ms

Intervals are derived from trades, not requested as pre-built exchange candles in this stage. This means historical completeness is limited by the trade endpoint's retention/window and the polling/ingestion continuity. It is not a substitute for a durable historical data collector.

## Known limitations and blockers

- The recent-trades endpoint returns a limited recent window; reliable multi-month backtests require continuous local collection or a separately verified licensed historical source.
- Polling can miss trades during process downtime. Gap detection and backfill are required before research results can be trusted.
- Identical trades cannot be safely deduplicated without a stable ID; do not deduplicate on timestamp/price/volume alone because distinct trades can share those values.
- Aggregated volume is base-asset volume. Quote turnover requires price × volume per trade and should be stored separately if needed.
- The current adapter has no websocket stream or private account data.
- No strategy should consume an incomplete candle unless a separately specified intrabar model is validated.
- No live execution is implemented or authorized.

## Acceptance tests

- Out-of-order trades produce chronological candles.
- OHLC and base volume match known fixtures exactly using Decimal.
- Empty intervals remain absent and are detected by a later data-quality layer.
- Latest incomplete candle is marked incomplete.
- Identical trade rows are not incorrectly discarded.
- Invalid data and interval values fail closed.
- Completed-candle indicator alignment has no future-data leakage.
- Backtest input uses only closed candles and records the source data watermark.

## Next implementation steps

1. Add SQLite persistence for raw payloads, normalized trades and candles.
2. Add ingestion cursors, duplicate protection where stable identifiers exist, and gap detection.
3. Add a Nobitex-specific polling scheduler respecting official rate limits.
4. Build regime detection and baseline BTCIRT spot strategies only after the data-quality gates are met.
