---
name: nodejs-engineering
description: Use for Node.js services, runtime configuration, asynchronous I/O, API servers, package management, testing, and production hardening.
version: 1.0.0
status: draft
---

# Node.js Engineering

## Purpose
Deliver robust Node.js services with bounded resource use, explicit runtime support, and safe dependency practices.

## Workflow
1. Inspect Node.js and npm versions, module mode, package manager, lockfile, deployment platform, and supported runtime policy.
2. Use the existing package manager and immutable lockfile. Prefer reproducible clean installs such as npm ci when npm is used.
3. Keep request parsing bounded: body size, upload size, execution time, concurrency, pagination, and rate limits.
4. Avoid blocking the event loop with CPU-heavy work; profile before introducing worker threads or queues.
5. Validate external input with runtime schemas; never trust TypeScript types as runtime validation.
6. Centralize error handling, redact sensitive fields, and avoid returning stack traces or internal details to clients.
7. Use explicit timeouts, cancellation, retry budgets, idempotency, and graceful shutdown for external dependencies.
8. Review dependency provenance, lifecycle scripts, transitive dependencies, lockfile changes, and known vulnerabilities before upgrades.
9. Consider Node's Permission Model only after checking exact runtime support and compatibility; do not assume every deployment supports identical flags.
10. Test integration boundaries, authorization, load limits, failure recovery, and supported Node versions.

## Deliverables
Runtime matrix, service implementation, API/error contract, operational configuration, and test evidence.

## Validation
Run tests on the declared Node versions, clean lockfile install, lint/typecheck, production build, dependency audit, and smoke tests against a real test environment.

## Failure modes
Do not use npm install in CI when a committed lockfile should be authoritative. Do not blindly run npm audit fix or update major versions without reviewing breaking changes.

## Security
Apply OWASP Node.js guidance: request limits, safe error handling, secure headers, least privilege, secret management, dependency monitoring, and protection against prototype pollution and supply-chain attacks.

## Sources
- Node.js Learn: https://nodejs.org/en/learn
- Node.js Security Best Practices: https://nodejs.org/learn/getting-started/security-best-practices
- OWASP Node.js Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Nodejs_Security_Cheat_Sheet.html
