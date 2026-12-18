---
name: react-engineering
description: Use for React application architecture, component design, hooks, state, rendering, performance, and React-specific security.
version: 1.0.0
status: draft
---

# React Engineering

## Purpose
Build React interfaces that are predictable, accessible, maintainable, and aligned with current official React guidance.

## Workflow
1. Inspect the installed React version, framework/bundler, TypeScript setup, router, state libraries, test runner, and existing conventions. Do not assume the newest API is available.
2. Model the screen as components and explicit UI states. Keep component render logic pure and props/state immutable.
3. Derive values instead of duplicating state. Lift state only to the nearest common owner; use a state library only when demonstrated complexity warrants it.
4. Use Effects only to synchronize with external systems. Prefer event handlers for user actions and derived render logic for computed UI.
5. Define stable keys for collections, handle loading/empty/error/offline states, and avoid effects that create feedback loops.
6. Keep server-only secrets and privileged operations outside client bundles. Treat every value crossing server-to-client serialization as public.
7. For untrusted HTML, avoid raw HTML injection; sanitize with a maintained sanitizer and validate URL destinations.
8. Enforce authorization at the API/server boundary; route guards and hidden controls are not access control.
9. Test user-observable behavior, keyboard interaction, async races, and error states with the repository's existing test stack.

## Deliverables
Component/state design, implementation, accessibility behavior, tests, and exact version assumptions.

## Validation
Run typecheck, lint, unit/component tests, production build, and accessibility checks. Verify behavior in the target rendering mode (CSR, SSR, or RSC) rather than assuming one proves the others.

## Failure modes
Avoid premature global state, redundant state, effect-driven derived state, unsafe HTML, unstable list keys, and claiming client-side checks secure backend resources.

## Security
Follow OWASP React guidance. Never put secrets in Vite-exposed variables or client bundles. Validate server functions and API inputs independently.

## Sources
- React Learn: https://react.dev/learn
- Rules of React: https://react.dev/reference/rules
- React security guidance (OWASP): https://cheatsheetseries.owasp.org/cheatsheets/React_Security_Cheat_Sheet.html
