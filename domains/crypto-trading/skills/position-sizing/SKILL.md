---
name: position-sizing
description: Calculate bounded spot position sizes using available cash, fees, volatility, exposure and drawdown constraints.
version: 1.0.0
status: draft
---
# Spot Position Sizing

## Purpose
Convert a strategy proposal into a bounded BTCIRT spot quantity while preserving cash, exposure and loss constraints.

## Workflow
1. Read only reconciled free quote balance, current positions, open-order reservations and current risk configuration.
2. Calculate quantity using Decimal and current verified market precision/minimum notional.
3. Apply the smallest applicable cap: per-order notional, available cash after fees, total crypto exposure, liquidity capacity and strategy risk budget.
4. Account for fee reserve and existing open orders before approving a buy.
5. For exits, never sell more than reconciled available BTC less reserved quantity.
6. Apply volatility and drawdown reductions; do not increase size to recover losses.
7. Reject if price, fee, precision, balance or exposure data is stale or missing.
8. Emit an explainable sizing record with input snapshot IDs, caps and final quantity.

## Validation
- Property tests prove approved quantity never exceeds any active cap.
- Boundary tests cover zero/negative balance, fee reserve, minimum notional and precision rounding.
- Rounding is always conservative and never rounds a buy upward beyond budget.
- Martingale, loss-chasing and unbounded DCA sizing are rejected.


This skill grants no order authority and cannot enable live trading.
