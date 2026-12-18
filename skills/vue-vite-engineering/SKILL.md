---
name: vue-vite-engineering
description: Use when creating, maintaining, debugging, or optimizing Vue applications powered by Vite.
version: 1.0.0
status: draft
---

# Vue and Vite Engineering

## Purpose
Deliver maintainable Vue applications with predictable state, routing, build behavior, and progressive enhancement.

## Workflow
1. Inspect Vue and Vite versions, package scripts, lockfile, router, state management, and existing component conventions.
2. Identify whether the application is Vue 3 and whether it uses Composition API, TypeScript, and a specific UI library.
3. Define user-visible acceptance criteria and reproduce the current behavior before changes.
4. Keep domain logic outside large view components; use composables for reusable stateful logic.
5. Validate forms at the UI boundary and again on trusted server boundaries where applicable.
6. Treat IndexedDB, localStorage, and browser caches as local persistence, not secure identity or cloud synchronization.
7. For PWA work, verify manifest, icons, service-worker lifecycle, cache invalidation, offline fallback, and update prompts on real target browsers.
8. Add tests for loading, empty, error, offline, and data migration states.

## Deliverables
Scoped Vue components/composables, state and persistence changes, tests, and reproducible build instructions.

## Validation
Run lint, typecheck, unit tests, production build, and browser checks. Test installability and offline behavior separately; a successful Vite build alone does not prove PWA correctness.

## Failure modes
Avoid giant single-file components, hidden global mutable state, unbounded caches, and service workers that pin stale application assets. Do not present local-only data as synchronized across devices.

## Security
Never store plaintext passwords or privileged secrets in browser storage. Enforce authorization in a backend, validate imported files, and use safe rendering for untrusted content.
