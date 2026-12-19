# Empirical execution-quality diagnostics

The reference implementation measures two properties from locally captured
public Nobitex order-book observations:

- HTTP request round-trip duration: local request-start to local response-capture
  wall-clock duration, not one-way network latency or exchange processing time.
- Visible top-of-book spread: best persisted bid/ask midpoint spread in basis
  points, excluding empty or crossed books.

## Latency calibration safeguards

The measure_request_latency function reports sample count, minimum, nearest-rank
median, p95, p99 and maximum. It excludes rows with zero, missing or internally
inconsistent timing. Schema-v5 rows migrated to schema v6 were assigned zero
duration because their historical request timing was unknown; they remain
unknown and are not treated as measured zero-latency observations. Genuine
same-millisecond requests are also conservatively excluded.

A profile is marked calibration_sufficient only when the caller's minimum
sample threshold is met (default 30). This is a minimum sample-count gate, not
a statistical guarantee or a calibrated latency distribution. Any latency
scenario grid derived later must use measured distributions only and preserve
the sample window and count.

## Limits

These are forward-collected client observations. They do not measure one-way
network latency, server-side processing, matching-engine arrival, order
acceptance, queue position, actual fills, hidden liquidity or cancellations.
The spread profile is not a fee estimate and does not include fees or slippage.
No strategy PnL or backtest fill assumptions are changed by these diagnostics.
No private API or order endpoint is called.

## Windows collection and reporting

Run the collector from the reference-implementation directory after installing
the project dependencies. The collector is public, read-only and forward-only:

```powershell
python .\scripts\capture_nobitex_orderbook.py --database .\data\nobitex-market.sqlite3 --symbol BTCIRT --duration-seconds 3600 --interval-seconds 10
```

The capture interval must be at least five seconds. The collector reports only
counts and exception types; it does not call private account or order endpoints.
Keep the SQLite database local.

After collection, use the actual UTC Unix-millisecond bounds covering the
capture interval (the query filters local capture timestamps, not exchange
event timestamps):

```powershell
python .\scripts\report_execution_quality.py --database .\data\nobitex-market.sqlite3 --symbol BTCIRT --start-ms <START_UNIX_MS> --end-ms <END_UNIX_MS> --minimum-samples 30
```

Replace the two timestamp placeholders with real integer values. Do not treat
an insufficient-sample profile as calibrated. Save the JSON output with the
collection window and database hash if it will be used in a later research
experiment. No latency scenario values should be inferred from an empty or
insufficient dataset.
