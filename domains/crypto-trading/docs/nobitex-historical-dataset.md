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


## Official OHLC historical endpoint

The repository now includes a separate read-only historical candle adapter for the official Nobitex TradingView UDF endpoint:

- `GET /market/udf/history`
- Required query fields: `symbol=BTCIRT`, `resolution`, `to`
- Optional range/page fields: `from`, `page`
- `from` and `to` are Unix seconds; the adapter converts returned `t[]` values to Unix milliseconds.
- Supported documented resolutions: 1, 5, 15, 30 minutes; 60, 180, 240, 360, 720 minutes; D/1D, 2D and 3D.
- At most 500 candles per response; the adapter increments `page` and stops on a short page or `no_data`.
- Requests are throttled to at least 1.05 seconds per client instance, below the documented 60/minute limit.
- OHLC arrays are validated for equal lengths, valid OHLC relationships, strictly increasing timestamps and requested-range boundaries. Decimal parsing is retained rather than converting through binary float.

Raw response pages are stored in SQLite with SHA-256 payload fingerprints, and normalized candles are linked to their source batch. The CLI is:

```powershell
cd <repository>\domains\crypto-trading\reference-implementation
python scripts\backfill_nobitex_btcirt.py --from 1765843200 --to 1765929600 --resolution 1 --database data\nobitex_market.sqlite3
```

Replace the Unix-second range with the period you actually want. The example is illustrative, not a claim that those dates have been fetched. The CLI prints received/closed candle counts, coverage, gaps, manifest ID and dataset fingerprint.

The OHLC endpoint materially improves access to historical bars over polling recent trades, but the code deliberately labels the result `observed_partial_stream`. API availability, pagination termination and gap-free bars are not by themselves proof of exchange-certified completeness. No missing candles are synthesized. The data must pass the configured coverage and gap gates before research; incomplete manifests remain ineligible for a production-grade strategy ranking.
