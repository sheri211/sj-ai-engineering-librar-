---
name: order-state-reconciliation
description: Reconcile local order intents with Nobitex orders, fills and balances after timeouts, reconnects and restarts.
version: 1.0.0
status: draft
---
# Order State Reconciliation

## Purpose
Prevent duplicate orders and accounting divergence when exchange responses are delayed, lost or inconsistent.

## Workflow
1. Persist a unique immutable local intent before any future order submission capability.
2. Track local intent ID, exchange order ID, requested amount, cumulative fill, remaining amount, fees and timestamps.
3. Treat timeout or connection loss after submit as UNKNOWN, never as a confirmed rejection.
4. Query documented order status and trade-history endpoints before any retry decision.
5. Deduplicate fills by stable exchange identifiers and apply cumulative quantities monotonically.
6. Handle partial fill/cancel races and stale status responses with explicit state-transition rules.
7. Reconcile open orders, fills and free/locked balances after reconnect and process restart.
8. Freeze new live intents and raise an incident when state cannot be proven consistent.

## Validation
- Fault injection covers accepted-but-response-lost, duplicate fill, partial fill then cancel and crash after submit.
- No scenario may create a second order for the same unresolved intent.
- State transitions reject impossible regressions unless a documented correction event exists.
- Reconciliation reports identify every unresolved discrepancy.
