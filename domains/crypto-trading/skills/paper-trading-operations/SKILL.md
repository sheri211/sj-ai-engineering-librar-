---
name: paper-trading-operations
description: Operate a realistic simulated spot trading mode with isolated balances, auditable fills and live-data safety gates.
version: 1.0.0
status: draft
---
# Paper Trading Operations

## Purpose
Provide a safe forward-testing environment that exercises strategy, risk, execution simulation and reporting without exchange order permissions.

## Workflow
1. Use public Nobitex market data only; paper mode must not require private credentials.
2. Maintain a simulated ledger isolated from any real account balance.
3. Simulate spread, fees, slippage, minimums, precision, latency and partial fills conservatively.
4. Label all simulated orders and fills as PAPER in storage, UI, logs and reports.
5. Apply the same pre-trade risk gate intended for live mode.
6. Persist state and recover deterministically after application restart.
7. Compare paper fills to subsequent market observations without rewriting historical fills.
8. Require a defined forward sample, stable uptime, reconciliation and incident-free period before a human may review live eligibility.

## Validation
- Network tests assert no private order endpoint can be called from paper mode.
- Simulated balances never read from or write to real balances.
- Restart and duplicate event tests preserve one ledger outcome.
- UI and exported reports visibly distinguish paper from live.
