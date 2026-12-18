---
name: exposure-limits
description: Enforce spot exposure limits using reconciled balances, pending orders and explicit quote/base units.
version: 1.0.0
status: draft
---

# Exposure Limits

## Purpose
Enforce spot exposure limits using reconciled balances, pending orders and explicit quote/base units.

## Scope
Risk and portfolio controls for SJ Trader BTCIRT spot. This is a specification and testable engineering skill, not evidence that the full risk engine is already integrated.

## Required inputs
- Fresh reconciled balances and open-order state.
- Verified symbol precision and quote/base conversion.
- Configured per-order, per-asset and portfolio limits.
- Current mode, strategy identity and risk-policy version.

## Workflow
1. Reject stale or unreconciled balances and unknown open-order states.
2. Calculate current exposure from available and locked balances using Decimal arithmetic.
3. Reserve worst-case exposure for every pending order and concurrent intent.
4. Calculate proposed post-trade exposure, including fees and conservative price bounds.
5. Reject any intent exceeding hard limits; record the exact rule and inputs.
6. Recalculate after every fill, cancel, reconnect and restart.

## Failure handling
- Missing balance, stale order status, unknown fee or precision metadata returns NO_TRADE.
- Concurrent proposals must use atomic reservations to prevent limit oversubscription.
- Never relax limits automatically to make an order pass.

## Validation
- Test simultaneous order intents, partial fills, locked balances, stale snapshots and process restart.
- Verify concurrent transactions cannot exceed configured exposure.
- Assert every rejected intent is recorded and no exchange transport is called.

## Sources and evidence
- Official Nobitex API documentation: https://apidocs.nobitex.ir/
- Python Decimal documentation: https://docs.python.org/3/library/decimal.html
- SQLite transaction documentation: https://www.sqlite.org/lang_transaction.html

## Safety boundary
This skill grants no order authority and cannot enable live trading. It defines a mandatory pre-trade gate; only a separately reviewed execution service may ever act. Spot-only scope excludes margin, leverage, futures, shorting, borrowing, withdrawal and transfer.
