---
name: order-execution-safety
description: Design and verify safe exchange order lifecycle handling, retries, partial fills, cancellation and reconciliation.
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
