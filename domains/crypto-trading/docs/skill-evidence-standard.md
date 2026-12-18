# Skill Evidence and Promotion Standard

Version: 1.0.0  
Applies to: every skill under `domains/crypto-trading/skills/`

## Purpose

A skill document is guidance, not executable capability. File presence, a passing Markdown validator, or a successful CI job does not prove that the application implements the behavior, that the behavior is safe, or that a strategy is profitable.

## Required evidence record

Before a skill can move beyond `draft`, maintain a review record containing:

- Skill identifier and semantic version.
- Scope: what the skill covers and explicitly does not cover.
- Primary sources: official documentation or standards, exact page/section, retrieval date, and version/commit where applicable.
- Secondary sources: clearly labeled as corroboration, not authority.
- License and attribution review for any reused code or text.
- Threats, failure modes, and fail-closed behavior where relevant.
- Acceptance cases mapped to observable expected outcomes.
- Automated test paths and the exact CI run/commit that passed.
- Reviewer identity/role and review date.
- Known limitations and next review trigger.

Do not fabricate a source version, commit, test result, reviewer, or production usage.

## Maturity gates

| Status | Minimum evidence | What it does not mean |
|---|---|---|
| draft | Authored scope and workflow | Not reviewed or safe for production |
| reviewed | Source/provenance checked; scope and failure modes reviewed | Not yet behaviorally validated |
| validated | Acceptance tests pass against implementation; negative and recovery cases included | Does not prove profitable trading |
| stable | Versioned component in use, monitored, rollback/recovery tested, maintained | Does not authorize live orders |

Promotion is per-skill and must be supported by evidence in the repository. Never promote the whole catalog because a single workflow passes.

## Test design rules

1. Include positive, negative, boundary, stale-data, timeout, restart, and recovery cases as appropriate.
2. Assert observable state and side effects, not merely that a function returned successfully.
3. Test duplicate requests, partial fills, unknown outcomes, clock drift, and process restart for execution-sensitive components.
4. Use deterministic fixtures and frozen timestamps; preserve raw input fixtures and hashes.
5. Keep paper-mode tests incapable of reaching private order endpoints.
6. Include regression tests for every production incident.
7. For research, enforce chronological splits, point-in-time availability, fees, spread, slippage, and a final untouched holdout.
8. Treat LLM output as untrusted input. It cannot grant permissions, bypass risk controls, or authorize orders.

## Security and live boundary

No skill can enable live mode or grant order authority. Any implementation that could submit an order must be behind explicit mode separation, least-privilege credentials, pre-trade risk checks, persistent circuit breakers, audit logging, reconciliation, and a human-controlled release gate. Withdrawal, transfer, borrowing, leverage, futures, and shorting remain out of scope.

## Current catalog assessment

The dedicated catalog workflow currently checks document structure and routing/safety-case shape. It does not execute a language model against the prompts, test the full application, independently review sources, or establish production readiness. Report those limits accurately.
