---
name: performance-attribution
description: Attribute strategy returns to market exposure, timing, costs, regime, sizing and execution assumptions.
version: 1.0.0
status: draft
---
# Performance Attribution

## Purpose
Explain why a strategy's reported result occurred and distinguish genuine signal contribution from passive market exposure or cost assumptions.

## Workflow
1. Decompose total PnL into realized, unrealized, fees and slippage.
2. Compare with cash/no-trade and matched Buy & Hold over the same dates.
3. Attribute return by trade, time period, market regime and exposure level.
4. Report time in market, turnover, average holding period and concentration of gains/losses.
5. Separate gross alpha-like contribution from execution and cost drag.
6. Include rejected signals and periods when the strategy abstained.
7. Preserve benchmark and portfolio configuration hashes.

## Validation
Attribution components reconcile exactly to total equity change within Decimal arithmetic. Tests cover no-trade, buy-and-hold-only and fee-only cases. This skill grants no order authority and cannot enable live trading.
