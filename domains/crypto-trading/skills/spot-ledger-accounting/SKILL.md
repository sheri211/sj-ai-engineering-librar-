---
name: spot-ledger-accounting
description: Maintain an auditable double-entry-style quote and base asset ledger for spot balances, reservations, fills and fees.
version: 1.0.0
status: draft
---
# Spot Ledger Accounting

## Purpose
Provide an auditable local accounting model for BTCIRT spot balances and reconcile it to exchange truth.

## Workflow
1. Separate exchange-reported total, free and locked balances from locally calculated available and reserved amounts.
2. Record immutable ledger events for deposits observed, buys, sells, fees, reservations, releases and corrections; never fabricate deposits.
3. Use Decimal quantities and prices with explicit asset denomination.
4. Apply each exchange fill exactly once using stable documented identifiers.
5. Track fee asset separately; do not assume all fees are paid in IRT.
6. Reconcile local balances to exchange snapshots and retain discrepancy records.
7. Block new live activity on unresolved material discrepancy.
8. Produce time-bounded statements and deterministic ledger replay.

## Validation
- Invariants prove assets are not created by trades and fees reduce the correct asset.
- Duplicate fill events are idempotent.
- Partial fills, fee-in-base and fee-in-quote cases reconcile.
- Restart/replay produces identical balances and discrepancy reports.
