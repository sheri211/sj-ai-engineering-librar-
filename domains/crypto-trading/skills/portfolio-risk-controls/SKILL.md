---
name: portfolio-risk-controls
description: Specify portfolio-level and order-level risk controls for spot crypto trading systems.
version: 1.0.0
status: draft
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


## Purpose
Reject spot intents that exceed configured capital, exposure, loss, liquidity or operational limits.

## Workflow
Fail closed when balances, prices, fees, precision, freshness, reconciliation or mode authorization are missing. Keep risk independent from strategy and execution transport.

## Validation
Boundary and fault tests cover fees, reserved funds, daily loss, drawdown, stale prices and persistent kill-switch state.

This skill grants no order authority and cannot enable live trading.
