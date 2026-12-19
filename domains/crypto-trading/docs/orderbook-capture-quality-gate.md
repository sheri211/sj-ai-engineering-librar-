# Forward Order Book Capture Quality Gate

The public Nobitex order-book endpoint exposes the current aggregated book, not a historical archive. SJ Trader therefore captures observations prospectively and never labels them as historical backfill.

## Capture (Windows PowerShell)

From the repository's domains/crypto-trading/reference-implementation directory:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -e .
    .\.venv\Scripts\python.exe scripts\capture_nobitex_orderbook.py --database .\data\nobitex.sqlite --symbol BTCIRT --duration-seconds 86400 --interval-seconds 10

The public endpoint is read-only. Respect Nobitex's published rate limits and do not reduce the capture interval below the script's five-second safety floor.

## Validate

Use the start timestamp in Unix milliseconds for the beginning of the capture window:

    .\.venv\Scripts\python.exe scripts\validate_orderbook_capture.py --database .\data\nobitex.sqlite --symbol BTCIRT --start-ms 1797700000000 --minimum-snapshots 100 --maximum-gap-ms 30000 --output .\reports\orderbook-quality.json

The gate checks sample count, capture gaps, exchange timestamp age, repeated payload ratio, payload hashes, and measured request round-trip timing. A failed gate returns exit code 2. A pass means only that the local capture meets these declared sampling checks; it does not prove complete exchange coverage, queue position, executable liquidity, actual fills, or profitable strategy performance.

## Current limitations

- No historical order-book backfill is available through the public current-book endpoint.
- Client request duration is a round-trip measurement, not one-way network or exchange processing latency.
- Identical payloads may be legitimate when the book does not change; the duplicate threshold is a conservative data-quality warning.
- Forward capture must be run on the operator's own machine and the resulting dataset must be inspected before use in economic evaluation.
