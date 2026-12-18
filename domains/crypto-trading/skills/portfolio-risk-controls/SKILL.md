---
name: portfolio-risk-controls
description: Specify portfolio-level and order-level risk controls for spot crypto trading systems.
---

# Portfolio Risk Controls

## Inputs
Balances, positions, open orders, market price/depth, fee schedule, data freshness, strategy proposal, configured limits and current daily PnL.

## Pre-trade gates
- Correct mode and explicit live authorization.
- Healthy exchange adapter and fresh market data.
- Valid market, price/quantity precision and minimum notional.
- Sufficient free balance after fees.
- Per-order notional and total exposure limits.
- Maximum open orders and concentration limits.
- Spread/depth and volatility filters.
- Daily loss and drawdown circuit breakers.
- No unresolved reconciliation incident.

## Portfolio controls
Use cash-aware spot accounting. Avoid double-counting reserved funds in open orders. Track gross/net exposure, concentration, realized/unrealized PnL, fees and slippage. Stress test gap moves and liquidity evaporation.

## Fail-safe behavior
Any missing critical input means reject, not assume safe. Kill switch blocks new orders. Cancellation of open orders is a separately defined and audited action.

## Acceptance
Tests cover boundary values, fee reserve, locked balance, multiple open orders, partial fills, daily reset timezone and restart persistence.
