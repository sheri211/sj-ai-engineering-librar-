---
name: typescript-engineering
description: Use when implementing, refactoring, debugging, or reviewing TypeScript and JavaScript applications and libraries.
version: 1.0.0
status: draft
---

# TypeScript Engineering

## Purpose

Deliver maintainable, type-safe TypeScript code that matches the repository's actual framework and runtime.

## Workflow

1. Inspect package manifests, lockfile, compiler settings, framework version, and existing conventions.
2. Reproduce the issue or define acceptance criteria before editing.
3. Prefer strict types, discriminated unions, and explicit boundary validation over `any` and unsafe casts.
4. Keep modules cohesive; separate UI, domain logic, persistence, and transport concerns.
5. Handle asynchronous errors, cancellation, loading, empty, and retry states explicitly.
6. Avoid fabricated endpoints, mocked production behavior, placeholder success, and hard-coded secrets.
7. Add or update unit, integration, and type-level tests as appropriate.
8. Run the repository's actual lint, typecheck, test, and build commands.

## Deliverables

Focused code changes, tests, migration notes where needed, and a concise report of commands run and their actual results.

## Validation

Verify typecheck, lint, tests, and production build. If a command cannot run, state why and do not claim it passed.

## Failure modes

Do not suppress compiler errors broadly, weaken strictness to make a build pass, or rewrite unrelated files. Avoid dependency upgrades without compatibility review.

## Security

Validate untrusted input at runtime. Treat browser storage and client-side role checks as untrusted; enforce authorization on the server.
