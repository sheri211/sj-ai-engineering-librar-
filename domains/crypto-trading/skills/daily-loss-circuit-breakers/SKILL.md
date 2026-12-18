---
name: daily-loss-circuit-breakers
description: Specify persistent daily loss, drawdown and emergency-stop controls for a spot-only automated trading system.
version: 1.0.0
status: draft
---
# Daily Loss Circuit Breakers

## Purpose
Stop new risk-taking when configured loss, drawdown or operational thresholds are breached.

## Workflow
1. Define equity and PnL calculations including realized/unrealized PnL, fees and quote-asset valuation.
2. Define the daily reset timezone explicitly and persist the boundary across restarts.
3. Evaluate daily loss, peak-to-trough drawdown, exposure and consecutive operational failures independently.
4. Trigger a persistent lockout when a hard limit is reached; do not auto-reset on process restart.
5. Separate blocking new orders from canceling existing open orders; cancellation is a distinct audited action.
6. Require explicit human review and a documented reset reason.
7. Emit an immutable risk event with input snapshot IDs and threshold values.

## Validation
Boundary tests cover exact threshold, one unit beyond, timezone rollover, restart and clock drift. Missing equity/PnL inputs trigger safe lockout. No strategy can override a circuit breaker. This skill grants no order authority and cannot enable live trading.
