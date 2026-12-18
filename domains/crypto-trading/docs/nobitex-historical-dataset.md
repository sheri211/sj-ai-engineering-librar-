# Nobitex BTCIRT historical dataset manifest

The reference implementation now builds a deterministic manifest from observed, closed candles for BTCIRT. It records the requested interval/range, source endpoint, collection batch count, observed closed-candle count, expected time slots, coverage ratio, contiguous missing-slot ranges and SHA-256 hash of canonical candle values.

Important interpretation:

- This is an **observed partial stream**, not an exchange-certified complete historical dataset.
- The collector polls Nobitex recent trades; polling may miss trades between requests, and a quiet market can legitimately have no trade in a candle slot.
- Missing slots are reported as absent observations, not synthesized as zero-volume candles.
- Open/incomplete candles are excluded from the dataset hash and observed closed-candle count.
- Coverage ratio is a structural slot ratio only. It must not be interpreted as probability of completeness or data accuracy.
- Backtests must disclose the manifest and reject datasets below an explicitly configured coverage threshold. A high ratio alone does not establish historical completeness.
- The manifest is limited to Nobitex BTCIRT in this initial implementation. No API credentials or order execution are involved.

## SQLite persistence

The local market store schema is version 2. Migration 2 adds `dataset_manifests` and its range index inside a transaction; existing version-1 databases are upgraded without rebuilding raw batches, trades, candles, ingestion runs or gap records.

The store can build a manifest from persisted candles for a requested BTCIRT range, count matching raw collection batches for the source endpoint, persist the manifest atomically, and load it back with Decimal coverage and typed gap ranges. Re-saving the same venue/symbol/interval/range and dataset fingerprint is idempotent.

The stored manifest is a snapshot of the candles present when it is built. If candles are later corrected or added, build a new manifest; the SHA-256 fingerprint distinguishes the changed dataset. The manifest does not prove that the polling collector observed every exchange trade.
