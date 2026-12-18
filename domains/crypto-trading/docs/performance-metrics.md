# FIFO P&L and Performance Metrics

## Scope
This module analyzes simulated fills from the deterministic spot backtest. It has no Nobitex connectivity, order submission, or fill inference.

## Accounting rules
- BUY fills create FIFO inventory lots; buy fees are included in lot cost.
- SELL fills consume oldest lots first; sell fees reduce net proceeds.
- A sell fill counts as one closed event even if it consumes several buy lots.
- Remaining inventory is marked at the final backtest close and contributes unrealized P&L.
- Fees are reported once and are already embedded in P&L. Do not subtract them again.
- Exact reconciliation is mandatory: initial equity + realized P&L + unrealized P&L = final marked equity.

## Metrics
- Total return and maximum drawdown are taken from the backtest.
- Win rate counts profitable closed sell fills. Breakeven fills remain in the denominator.
- Gross profit/loss and profit factor use closed sell events only.
- Profit factor is null when gross loss is zero, rather than infinity.
- Expectancy is average realized P&L per sell fill, including breakeven fills.
- Open inventory is excluded from closed-trade statistics.

## Limitations
These are fill-level research metrics, not tax or accounting statements. Annualized Sharpe/Sortino are intentionally omitted until sampling frequency, risk-free rate and annualization convention are defined. No benchmark, market-impact calibration, order-book execution, taxes, external cash flows or exchange reconciliation is modeled.
