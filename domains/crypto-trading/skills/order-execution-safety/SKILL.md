---
name: order-execution-safety
description: Design and verify safe exchange order lifecycle handling, retries, partial fills, cancellation and reconciliation.
version: 1.0.0
status: draft
---

# Order Execution Safety

## Required lifecycle
Persist immutable order intent before submission. Track client intent ID, exchange order ID, requested quantity, cumulative fill, remaining quantity, fees, timestamps and status transitions.

## Rules
- Treat timeout after submission as UNKNOWN, not failure.
- Query exchange order state and fills before any retry.
- Process fills idempotently using stable exchange identifiers.
- Handle partial fills and cancel/replace races.
- Never infer fill from HTTP success alone.
- Use Decimal and exchange precision metadata for all order values.
- Reconcile open orders, balances, fills and fees after reconnect and restart.
- If local and exchange ledgers diverge, block new live orders and surface a reconciliation incident.
- Keep strategy logic separate from credentials and order transport.
- Enforce rate limits and bounded exponential backoff for safe read operations; do not blindly retry order creation.

## Acceptance tests
Simulate lost response after accepted order, duplicate WebSocket fill, partial fill then cancel, stale status response, process crash after submit and restart. In every case, prove there is no duplicate order and the ledger converges to exchange truth.


## Purpose
Prevent duplicate, untracked or incorrectly accounted spot orders during failures and recovery.

## Workflow
Persist intent before submission; treat timeout as unknown; reconcile order status and fills before retry; apply fills idempotently; block new activity on ledger divergence.

## Validation
Test lost responses, duplicate fills, partial fills, cancel races, stale status and restart recovery. Prove no duplicate order can result.

This skill grants no order authority and cannot enable live trading.
