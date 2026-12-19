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
