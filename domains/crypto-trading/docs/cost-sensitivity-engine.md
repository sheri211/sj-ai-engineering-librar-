# BTCIRT transaction-cost sensitivity engine

The research runner now evaluates the same chronological out-of-sample windows over a Cartesian grid of fee, full-spread and slippage assumptions.

## Default grid

- Fee per fill: 0, 5, 10, 20 bps
- Full quoted spread: 0, 10, 25 bps
- Slippage per fill: 0, 5, 10 bps
- Total: 36 scenarios per strategy suite

Override with `--fee-grid-bps`, `--spread-grid-bps`, and `--slippage-grid-bps` as comma-separated non-negative decimal values. The engine rejects float/bool inputs and caps a grid at 100 unique scenarios by default to prevent accidental combinatorial runs.

## Accounting and comparisons

- The backtest applies fee to each executed fill, adverse half-spread to each side, and slippage to each side. Returns and drawdown are calculated from marked equity after those costs.
- Buy & Hold is recalculated independently under each scenario's same fee/spread/slippage assumptions and the same OOS fold windows.
- Always Flat is run on the same OOS windows and provides a zero-exposure, zero-turnover reference.
- Reports include median and worst-fold net return, median maximum drawdown, fills, rejections, and median excess return versus both baselines.
- The approximate round-trip friction coordinate is `2 * fee_per_fill + full_spread + 2 * slippage_per_fill` bps. It is a sorting/summary coordinate, not a substitute for the exact fill-level accounting.

## Break-even definition

For each strategy, the report finds the first tested grid point in ascending effective round-trip friction where median OOS excess return versus Buy & Hold is non-positive. This is a grid-based crossing, not a continuous/interpolated threshold. If no crossing occurs, `found=false`; the strategy only remained ahead over the tested grid and no unlimited cost tolerance is implied.

## Evidence and safety limits

- All costs are operator-supplied scenario assumptions. The report explicitly marks exchange fee schedule verification as false; these values must not be described as the user's current Nobitex fee tier.
- Spread and slippage are not estimated from historical order-book depth in this version. They are sensitivity inputs.
- The engine uses the existing walk-forward backtest and the dataset manifest gates. It does not certify the historical feed as complete, estimate live fills, or establish profitability.
- No exchange orders, API credentials or live trading are used.


## Latency stress diagnostics

The research CLI also accepts `--latency-grid-ms` (default 0, 250, 500, 1000, 2000). It replays each strategy's OOS signal intents against the locally captured book at signal time plus each assumed delay. Reports are kept per strategy and include visible-depth full-fill coverage, partial/missing/stale/invalid counts, median shortfall and p95 shortfall.

These are hypothetical signal-to-arrival stress assumptions, not empirically measured one-way network or exchange latency. Client HTTP request round-trip samples are reported separately by the execution-quality tools. The latency stress output does not modify strategy PnL because current historical book snapshots do not establish order acceptance, queue position or actual fills. A measured latency distribution and independently verified execution events are still required before latency can be incorporated into an economic fill model.


## OOS Monte Carlo equity stress

The research CLI now runs a moving-block bootstrap separately on each chronological out-of-sample Walk-Forward fold equity curve. It is inspired by the statistical stress-testing workflows of Jesse, but implemented independently in SJ Trader.

Defaults:
- `--monte-carlo-iterations 1000`
- `--monte-carlo-block-size 24` bars

Example (Windows PowerShell, from the reference-implementation directory):

```powershell
python scripts/run_nobitex_btcirt_research.py --database data/nobitex_market.sqlite3 --from-ms <START_MS> --to-ms <END_MS> --monte-carlo-iterations 2000 --monte-carlo-block-size 24
```

The JSON report adds `oos_monte_carlo_stress`, with per-strategy, per-fold:
- terminal-return 5th / 50th / 95th percentiles;
- probability of ending at or below initial equity;
- median and 95th-percentile maximum drawdown;
- seed, block size, observation count and method metadata.

Each fold is kept separate; the tool does not concatenate independent fold equity curves or invent a continuous account history. Use the stress results alongside the original fold metrics, not instead of them.

Limitations:
- Block bootstrap preserves some local serial dependence but assumes the sampled blocks represent the process being studied.
- It does not model regime changes, exchange outages, changing market impact or strategy-selection bias.
- It is a historical path stress diagnostic, not a probability forecast, strategy promotion gate, or proof of future profitability.
- Only chronological OOS fold results are included by the research runner. In-sample optimization curves must not be presented as OOS evidence.
