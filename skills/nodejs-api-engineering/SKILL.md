---
name: nodejs-api-engineering
description: Use when implementing Node.js services, REST or RPC APIs, background workers, authentication, validation, observability, or backend integrations.
version: 1.0.0
status: draft
---

# Node.js API Engineering

## Purpose
Design and implement reliable Node.js services using the repository's existing runtime, framework and module system.

## Required inspection
Read package.json and lockfile; establish Node.js version, ESM/CommonJS mode, framework, deployment model, database, authentication and test tooling. Do not introduce a new framework without a documented reason.

## Workflow
1. Define API contracts, resource ownership, status codes, pagination, idempotency and error shapes.
2. Validate all untrusted input at the boundary with schemas; reject unknown or malformed fields where appropriate.
3. Keep handlers thin; place business rules in testable services and persistence behind explicit interfaces.
4. Enforce authentication and object-level authorization on every protected operation.
5. Use parameterized database queries and transaction boundaries for multi-step writes.
6. Apply timeouts, bounded retries with jitter, cancellation and circuit-breaking where justified. Never retry non-idempotent writes blindly.
7. Configure structured logs, correlation/request IDs, metrics and redaction of secrets and personal data.
8. Add rate limits and abuse controls to sensitive endpoints.
9. Handle graceful shutdown, health/readiness probes and background job failure recovery.
10. Document migrations, environment variables, operational dependencies and rollback.

## Validation
Run unit, integration and contract tests; test authorization failures, malformed inputs, duplicate requests, dependency timeouts and database rollback. Run lint, typecheck and production build using repository scripts.

## Security
Use least-privilege service credentials, secure cookie/token settings, secret managers and dependency review. Do not log passwords, tokens, full payment data or sensitive personal information.

## Sources
- https://nodejs.org/docs/latest/api/
- https://expressjs.com/en/advanced/best-practice-security.html
- https://owasp.org/www-project-api-security/
