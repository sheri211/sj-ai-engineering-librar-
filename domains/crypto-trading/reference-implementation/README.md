# SJ Trader Research Reference

A Windows-compatible, Decimal-based, read-only Nobitex BTCIRT market-data and quantitative-research package. It includes a local SQLite market store, public market-data adapters, historical OHLC backfill, candle/data-quality utilities, backtesting, walk-forward evaluation, strategy signals, Buy & Hold comparison, market-regime labels and research ranking.

## What this package does

- Fetches public Nobitex market data without an API key.
- Retrieves official historical OHLC candles from `GET /market/udf/history`, with strict response validation, bounded pagination and request throttling.
- Stores raw response pages and normalized candles in SQLite with SHA-256 fingerprints.
- Builds provenance-aware BTCIRT dataset manifests and reports missing candle slots.
- Provides EMA, RSI, MACD, Bollinger and breakout research strategies.
- Evaluates fixed strategies chronologically with next-bar-open fills and fold-local starting balances.
- Compares every out-of-sample fold with a Buy & Hold baseline using matching fee/slippage assumptions.
- Calculates FIFO realized/unrealized P&L, drawdown and related performance statistics.
- Classifies descriptive market regimes using ADX, EMA direction and ATR percentage.

## What it does not do

- No private API authentication or API Key storage.
- No account balance access, order creation, cancellation, withdrawals or transfers.
- No paper or live order execution.
- No promise of profit, win rate or future prediction.
- A successful OHLC fetch does not certify exchange-wide completeness. Manifests intentionally remain `observed_partial_stream`; do not change this label to bypass evidence gates.

## Backfill BTCIRT OHLC on Windows PowerShell

From the repository root:

```powershell
cd .\domains\crypto-trading\reference-implementation
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python scripts\backfill_nobitex_btcirt.py --from 1765843200 --to 1765929600 --resolution 1 --database data\nobitex_market.sqlite3
```

Replace the example Unix-second range with the intended period. Supported resolutions are 1/5/15/30 minutes, 60/180/240/360/720 minutes and D/1D/2D/3D. The script prints candle coverage, gaps, manifest ID and dataset fingerprint. It returns a non-zero status if the configured page limit is reached before a short page proves pagination termination.

The database and raw source payloads are local. Backfill requests are public and read-only; no API key is required.

## Run tests on Windows PowerShell

```powershell
cd .\domains\crypto-trading\reference-implementation
python -m unittest discover -s tests -v
```

Python 3.11+ is required. The GitHub Actions workflow runs the test suite on Windows and Ubuntu across the configured Python versions. Treat the latest successful workflow run as the test evidence; a commit alone is not proof of passing tests.

## Research ranking entry point

The package exposes `sj_trader.research.run_nobitex_btcirt_research`. It loads a requested BTCIRT interval/range from the local SQLite store, builds a manifest, and evaluates the supplied fixed strategy set using Walk-Forward folds. A strategy is marked eligible only when data and minimum evidence gates pass. Current collector/backfill provenance does not constitute exchange-certified complete history, so rankings remain research-only.

## Execution and modeling limitations

The bar simulator does not model queue position, spread changes, order-book depth, partial fills, latency, market impact beyond configured slippage, exact exchange tick/step sizes, fee tiers, outages or tax. Strategy parameters are not automatically optimized. Any parameter selection must use training data only and retain untouched final holdout periods.
