---
name: api-contract-engineering
description: Use when designing or integrating HTTP, REST, GraphQL, or event-driven APIs and their schemas, authentication, errors, and compatibility.
version: 1.0.0
status: draft
---

# API Contract Engineering

## Purpose
Create explicit, versionable API contracts that remain secure and predictable for clients and services.

## Workflow
1. Identify consumers, trust boundaries, transport, authentication model, expected load, and compatibility requirements.
2. Define request/response schemas, required versus optional fields, units, pagination, filtering, and error envelope.
3. Specify authorization per operation and per resource; never rely only on hidden UI controls.
4. Define idempotency for retryable writes, concurrency behavior, rate limits, and timeout budgets.
5. Validate input at runtime and normalize errors without leaking stack traces or internal secrets.
6. Version breaking changes and document deprecation and migration windows.
7. Generate or validate OpenAPI/schema artifacts where applicable; keep implementation and contract synchronized.
8. Test unauthorized access, invalid payloads, boundary values, duplicate requests, pagination edges, and backwards compatibility.

## Deliverables
API specification, auth matrix, error model, compatibility policy, contract tests, and integration notes.

## Validation
Run schema validation and consumer/provider contract tests. Verify real endpoints in the target environment before describing integration as operational.

## Failure modes
Do not invent endpoints or response fields. Do not return success for unpersisted operations. Avoid ambiguous null/empty semantics and silent breaking changes.

## Security
Apply object-level authorization, secure session/token handling, input limits, rate limiting, TLS, and safe logging. Treat client-supplied identifiers as untrusted.
