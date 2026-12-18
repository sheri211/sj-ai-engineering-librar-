# Trading & Risk Policy

This is an engineering control policy, not investment advice.

## Scope
Initial scope is spot-only BTCIRT on Nobitex. No leverage, margin, futures, shorting, borrowing, or withdrawals. Additional markets require symbol metadata, liquidity and fee validation first.

## Hard controls
- Live mode off by default and unavailable until a separate readiness checklist passes.
- Strategy cannot change risk limits or grant itself execution permission.
- Per-order notional cap, total exposure cap, daily loss limit, max drawdown stop, minimum available quote balance, and maximum open-order count are enforced centrally.
- All calculations use decimal arithmetic; fees and minimum order sizes are fetched/validated rather than hard-coded.
- Reject stale market data, crossed/invalid books, excessive spread, abnormal volatility, insufficient balance, unknown symbol precision, and exchange/API health degradation.
- Stop new orders after reconciliation mismatch, clock drift, repeated rejects, data gaps, or uncertain order state.
- Emergency stop must be independent of strategy execution and survive restart.
- Never promise a target monthly profit, signal accuracy, or guaranteed positive expectancy.

## Initial user-specified test envelope
Starting capital previously stated: 1,000,000 toman. This value is not authorization to risk the full amount. A conservative paper-test budget must be configurable and smaller than total available funds. Exact percentages and thresholds must be selected and tested before any live deployment; do not invent defaults that silently authorize risk.

## Strategy research rules
- Define hypothesis before optimization.
- Use chronological train/validation/test splits and walk-forward evaluation.
- Prevent look-ahead, survivorship and data leakage.
- Include fees, spread, slippage, latency, partial fills and rejected orders.
- Compare against buy-and-hold and a no-trade baseline.
- Report net returns, max drawdown, turnover, exposure, Sharpe/Sortino with caveats, tail loss, trade count, and confidence/uncertainty.
- Reject strategies whose edge disappears under modest cost/parameter perturbations or out-of-sample testing.
