---
name: limit-market-order-semantics
description: Apply limit market order semantics practices to SJ Trader with deterministic inputs, auditable outputs and fail-closed handling.
version: 1.0.0
status: draft
---

# Limit Market Order Semantics

## Purpose
Apply limit market order semantics practices to SJ Trader with deterministic inputs, auditable outputs and fail-closed handling.

## Scope
Execution for SJ Trader, initially Nobitex BTCIRT spot. This document defines engineering requirements; it does not claim production implementation.

## Required inputs
- Versioned, provenance-tracked data and official exchange contract where applicable.
- Explicit units, UTC timestamps, typed configuration and current mode.
- Current risk policy, permissions and known limitations.

## Workflow
1. Confirm scope and authoritative inputs.
2. Validate schema, precision, units, timestamps and freshness.
3. Preserve raw evidence and deterministic identifiers.
4. Apply this control: Calculate using explicit assumptions, conservative limits and reconciled portfolio state; report uncertainty and unavailable inputs rather than guessing.
5. Emit structured outcomes, warnings and audit metadata.
6. Route every financial side effect through an independent deterministic risk gateway.

## Failure handling
- Invalid, stale or ambiguous inputs return a typed error or NO_TRADE.
- Do not silently coerce monetary values or invent exchange data.
- Recover idempotently across timeouts, duplicate events and process restarts.

## Validation
- Test normal, boundary, negative, timeout and restart/recovery behavior.
- Use deterministic fixtures and sanitized exchange responses; CI never submits real orders.
- Assert observable state and side effects, not only successful return values.
- Structural catalog checks do not prove application readiness.

## Sources and evidence
- Official Nobitex documentation: https://apidocs.nobitex.ir/
- Python documentation: https://docs.python.org/3/
- SQLite documentation: https://www.sqlite.org/docs.html
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/
- Independent review must record exact source section, retrieval date, version/commit, license and sanitized fixture provenance.

## Safety boundary
This skill grants no order authority and cannot enable Live. AI and strategy code may propose only. Paper mode must be technically unable to call private order endpoints. Spot-only scope excludes margin, leverage, futures, shorting, borrowing, withdrawal and transfer.
