---
name: technical-indicator-engineering
description: Apply technical indicator engineering practices to SJ Trader with deterministic inputs, explicit assumptions, auditable outputs and fail-closed handling.
version: 1.0.0
status: draft
---

# Technical Indicator Engineering

## Purpose
Apply technical indicator engineering practices to SJ Trader with deterministic inputs, explicit assumptions, auditable outputs and fail-closed handling.

## Scope
Domain: Quant research. This is an engineering skill for the SJ Trader application, initially Nobitex BTCIRT spot. It defines expected engineering behavior; it does not claim that a corresponding production component already exists.

## Required inputs
- Versioned source data and provenance.
- Explicit market, timeframe, units and UTC timestamps where applicable.
- Typed configuration, code revision and operating mode.
- Current risk policy, permission context and known limitations.

## Workflow
1. Confirm the request is within the skill's scope and identify authoritative inputs.
2. Validate schema, units, timestamps, precision and freshness before processing.
3. Preserve raw evidence and attach deterministic identifiers/hashes to derived records.
4. Apply the domain-specific control: Validate source provenance, schema, units, timestamps and freshness. Preserve raw evidence, use deterministic processing, record warnings, and stop on ambiguity rather than inventing or silently coercing data.
5. Emit structured results, warnings, assumptions and reproducibility metadata.
6. Route any financial side effect through an independent deterministic risk gateway.

## Failure handling
- Invalid schema, missing provenance, stale inputs or unknown states must return a typed error or NO_TRADE.
- Do not silently coerce invalid financial values, invent missing exchange data or conceal incomplete evidence.
- Recovery must be idempotent and tested across timeout, process restart and duplicate event scenarios where relevant.

## Validation
- Create unit, boundary, negative, integration and recovery tests for this skill's contract.
- Include deterministic fixtures and sanitized exchange responses; CI must never submit real orders.
- Assert observable state and side effects, not merely a successful function return.
- A passing structural skill validator is not proof that the application behavior exists or is safe.

## Sources and evidence
- Official Nobitex API documentation: https://apidocs.nobitex.ir/ (exchange-specific contract authority).
- Python documentation: https://docs.python.org/3/ (runtime behavior).
- SQLite documentation: https://www.sqlite.org/docs.html (local persistence).
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/ (security guidance).
- Independent review must add exact page/section, retrieval date, version/commit, license and sanitized fixture provenance. Generic references are starting points, not proof of endpoint semantics.

## Safety boundary
This skill grants no order authority and cannot enable live trading. Strategies and AI agents may only propose; a separate risk gateway must validate every financial action. Paper mode must be technically unable to call private order endpoints. Spot-only scope excludes margin, leverage, futures, shorting, borrowing, withdrawal and transfer.
