---
name: testing-strategy
description: Use when planning or implementing automated tests, regression coverage, acceptance criteria, or release verification.
version: 1.0.0
status: draft
---

# Testing Strategy

## Workflow

1. Convert requirements and bug reports into observable acceptance criteria.
2. Identify risk and choose appropriate unit, integration, contract, end-to-end, performance, and security tests.
3. Keep test data deterministic and synthetic; isolate external services.
4. Test boundary conditions, invalid input, permissions, concurrency, retries, and offline behavior where relevant.
5. Make failures diagnosable with clear assertions and useful logs.
6. Run tests in a clean environment and record exact commands and results.
7. Add regression tests for fixed defects.

## Release evidence

A release report must distinguish tests passed, failed, skipped, and not run. Include environment and version details. Never convert a skipped or unavailable test into a pass.

## Failure modes

Avoid brittle tests tied to implementation details, tests that depend on production data, and mocks that merely restate the implementation rather than verify behavior.

## Purpose

Provide risk-based evidence that software meets its stated acceptance criteria and that regressions are detected.

## Validation

Confirm tests are repeatable, isolated from production data, and cover representative success, boundary, and failure cases. Report passed, failed, skipped, and not-run tests separately.
