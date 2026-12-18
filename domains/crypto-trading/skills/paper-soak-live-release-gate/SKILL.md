---
name: paper-soak-live-release-gate
description: Define measurable paper-trading soak tests and independent human approval gates before any live spot release.
version: 1.0.0
status: draft
---
# Paper Soak and Live Release Gate

## Purpose
Prevent premature live deployment by requiring stable forward evidence and independent acceptance.

## Workflow
1. Define minimum paper duration, market coverage, sample trades, uptime and incident-free criteria before starting.
2. Require fresh verified data, reconciled simulated ledger and realistic cost assumptions.
3. Track rejected signals, stale-data events, missed bars, simulated fills and risk-gate activations.
4. Run restart, backup/restore, network outage and kill-switch drills during the soak period.
5. Review performance against Buy & Hold and no-trade with uncertainty; do not use win rate alone.
6. Require independent security, risk, exchange-contract and operational review.
7. Keep Live disabled until an explicit human approval records scope, limits and expiry.
8. Any material code, strategy, data or risk change invalidates relevant prior acceptance evidence.

## Validation
A failed soak, unresolved incident, insufficient sample or missing approval must keep live disabled. CI proves the release gate cannot be bypassed by configuration alone. This skill grants no order authority and cannot enable live trading.
