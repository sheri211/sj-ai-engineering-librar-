# Nobitex Local Market Store

## Scope

The store persists market research data for Nobitex BTCIRT spot. It uses Python's SQLite standard library and has no API credentials, private-account endpoints, order placement, withdrawal or transfer functionality.

## Data model

- `schema_meta`: schema version.
- `raw_batches`: original response bytes, endpoint, symbol, receive time, optional exchange watermark and SHA-256.
- `trades`: normalized records linked to a raw batch; price and volume are TEXT to preserve decimal representation.
- `candles`: OHLCV values as TEXT, interval, event-time bucket, trade count, closure flag and optional source batch.
- `ingestion_runs`: started/success/failed collection attempts and error code.
- `data_gaps`: detected missing intervals and resolution status.

SQLite uses foreign-key enforcement, WAL mode, a busy timeout, explicit write transactions and a schema version. Migration version 1 creates its tables and updates the version in one SQL transaction.

## Idempotency and deduplication boundary

An exact raw response replay is idempotent on (venue, endpoint, symbol, SHA-256). This prevents re-inserting an identical response body.

The current documented recent-trades payload model does not expose a stable unique trade ID. Consequently:
- two different response bodies with overlapping trade windows may contain the same underlying trade;
- the store deliberately does not claim to deduplicate those overlapping rows;
- timestamp + price + volume + side is not a safe unique key because distinct trades can share those values;
- downstream historical candle construction must not blindly sum overlapping batches as if they were disjoint.

Before a continuous historical collector is allowed to create authoritative candles, it needs either a verified exchange trade identifier/cursor or a reconciliation strategy proven against Nobitex's actual endpoint semantics. Until then raw batches are the source of truth and candle aggregation is suitable only for isolated, known non-overlapping input windows.

## Data integrity

- Raw payload is retained as bytes for audit and parser regression tests.
- Decimal financial values are stored as TEXT, never SQLite REAL.
- A transaction inserts a raw batch and all its normalized trades atomically.
- Exact replay returns the original batch ID and inserts no second set of trades.
- Candle writes use a deterministic primary key and transactional upsert.
- Collection attempts and data gaps are recorded separately from successful market observations.

## Limitations

- No collector/scheduler is included yet.
- No live Nobitex request is made by this module.
- No historical backfill guarantee is made.
- WAL mode creates SQLite sidecar files while the database is open; backups must use SQLite's backup API or a coordinated checkpoint/close procedure rather than copying only the main file during active writes.
- Retention, disk quotas, encryption-at-rest and backup/restore automation remain to be implemented.

## Tests added

`tests/test_storage.py` covers schema migration, exact-batch replay, decimal text storage, explicit non-deduplication of overlapping batches, candle upsert, ingestion lifecycle and gap validation. The tests are committed but have not yet been executed in a clean Windows runtime; do not describe them as passing until they are run.

## Next gates

1. Execute all unit tests in a clean Python 3.11+ Windows environment.
2. Verify schema migration and recovery against actual SQLite runtime.
3. Build a Nobitex polling collector with official rate limits and jitter/backoff.
4. Resolve overlapping-trade identity before continuous OHLCV is treated as authoritative.
5. Add gap detection, checkpointing and tested backup/restore.
