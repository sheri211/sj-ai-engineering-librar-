# Nobitex Market Data Quality Checks

## Scope

`sj_trader.data_quality` provides deterministic, local checks for public Nobitex market data. It does not call the network, mutate the database, repair records, deduplicate trades, or create synthetic candles.

## Trade batch checks

`inspect_trades(trades, received_at_ms=..., max_age_ms=120000, future_tolerance_ms=5000)` reports:

- invalid record types and invalid numeric domains;
- non-monotonic timestamps in original response order;
- stale records relative to local receive time;
- timestamps too far in the future;
- identical-looking row fingerprints within one batch.

Identical-looking rows are warnings only. The public trade representation used here has no stable trade ID, so the engine must not delete them automatically. Legitimate trades can share timestamp, price, volume and side.

An empty batch is represented as an empty batch, not as evidence of a feed failure. A stale warning is a data-quality signal; it is not proof of exchange malfunction.

## Candle checks

`inspect_candles(candles, interval_ms=...)` checks interval consistency, UTC epoch alignment, OHLC bounds, non-negative volume/count and strictly increasing starts. It reports absent candle starts between supplied rows.

A reported timestamp gap does not prove data loss. The recent-trades feed is event-driven: an interval can contain no trades. Gap recovery must not fabricate flat candles or assert missing market activity. Only a source with documented continuous coverage/backfill semantics can establish a recoverable data gap.

## Acceptance behavior

Reports distinguish errors from warnings:
- Errors make `is_acceptable` false.
- Warnings remain visible but do not cause automatic row deletion or rewrite.

The caller must decide whether a report is sufficient for a specific research task. Strategy/backtest code should fail closed on invalid candle structure and explicitly define freshness and gap policies.

## Tests and limitations

Unit tests cover stale/out-of-order/duplicate-candidate trades, future timestamps, empty batches, candle gaps, ordering and interval mismatch. The tests are committed but have not yet been executed in a clean Windows environment. Read-back verification is not a test pass.

The module currently inspects in-memory batches and candle sequences. It is not yet wired into collector persistence or backtest admission; that integration is a separate step.


## Collector integration

The BTCIRT collector now runs `inspect_trades` immediately after parsing each public response and before persisting its raw batch/trade rows. Batches with error-severity findings (for example, timestamps too far in the future or invalid finite-number domains) are rejected and the ingestion run is marked failed. Warning-level findings, including stale trades and duplicate candidates, remain visible in the returned `CollectionOutcome.quality` report and are not silently discarded.

The collector defaults to a 120-second stale threshold and 5-second future tolerance; both can be configured at construction. Staleness remains a warning rather than a hard rejection because the public recent-trades endpoint is event-driven and may legitimately return older last trades during quiet periods. Strategy and backtest admission must apply their own stricter freshness requirements.

Non-finite Decimal values are rejected explicitly so NaN/Infinity cannot bypass numeric comparisons or poison later calculations.
