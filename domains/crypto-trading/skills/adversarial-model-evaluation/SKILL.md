---
name: adversarial-model-evaluation
description: Apply adversarial model evaluation practices to SJ Trader with deterministic inputs, auditable outputs and fail-closed handling.
version: 1.0.0
status: draft
---

# Adversarial Model Evaluation

## Purpose
Apply adversarial model evaluation practices to SJ Trader with deterministic inputs, auditable outputs and fail-closed handling.

## Scope
AI/ML governance for SJ Trader, initially Nobitex BTCIRT spot. This document defines engineering requirements; it does not claim production implementation.

## Required inputs
- Versioned, provenance-tracked data and current code revision.
- Explicit schema, units, timestamps and operating mode.
- Security, privacy and risk policies applicable to the component.

## Workflow
1. Confirm scope and authoritative requirements.
2. Validate schema, versions, provenance and permissions.
3. Preserve raw evidence, hashes and deterministic identifiers.
4. Apply this control: Validate schema, provenance and permissions; preserve audit records; use deterministic processing and stop on ambiguity rather than guessing.
5. Emit structured outcomes, warnings and audit metadata.
6. Verify recovery, rollback and compatibility before release.

## Failure handling
- Invalid, stale or ambiguous inputs return a typed error and fail closed.
- Do not silently coerce data, expose secrets or invent successful operations.
- Recovery must be tested for interrupted writes, restart and rollback.

## Validation
- Test normal, boundary, negative, permission-denial and recovery behavior.
- Use deterministic fixtures and sanitized data; CI never submits real orders.
- Assert observable state and side effects, not only successful return values.
- Structural catalog checks do not prove application readiness.

## Sources and evidence
- Python documentation: https://docs.python.org/3/
- SQLite documentation: https://www.sqlite.org/docs.html
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/
- Official Nobitex documentation for exchange-specific behavior: https://apidocs.nobitex.ir/
- Independent review must record exact source section, retrieval date, version/commit, license and test evidence.

## Safety boundary
This skill grants no order authority and cannot enable Live. AI and strategy code may propose only. Paper mode must be technically unable to call private order endpoints. Spot-only scope excludes margin, leverage, futures, shorting, borrowing, withdrawal and transfer.
