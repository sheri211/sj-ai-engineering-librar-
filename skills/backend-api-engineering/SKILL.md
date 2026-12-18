---
name: backend-api-engineering
description: Use when designing or implementing backend services, APIs, authentication, authorization, persistence, and integrations.
version: 1.0.0
status: draft
---

# Backend API Engineering

## Workflow

1. Inspect runtime, framework, database, migrations, deployment, and existing API conventions.
2. Define resource models, ownership, validation, error contracts, pagination, and versioning.
3. Enforce authentication and authorization on the server for every protected operation.
4. Validate and normalize all untrusted inputs; use parameterized database operations.
5. Design transactions, idempotency, concurrency handling, and retry behavior.
6. Store secrets in an appropriate secret manager or environment configuration; never commit them.
7. Add structured logs without tokens, passwords, or sensitive personal data.
8. Test success, validation failure, unauthorized access, conflicts, outages, and rollback.
9. Document API contracts and operational requirements.

## Deliverables

API contract, implementation, migrations, tests, configuration example with fake values, and deployment notes.

## Validation

Run migrations against a disposable test database, execute automated tests, inspect authorization boundaries, and verify failure behavior.

## Failure modes

Avoid trusting client-supplied roles, silent data loss, unbounded retries, leaking stack traces, and breaking schema changes without a migration plan.

## Purpose

Design backend interfaces and data operations that are secure, predictable, observable, and maintainable.
