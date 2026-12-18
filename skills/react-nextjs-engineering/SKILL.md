---
name: react-nextjs-engineering
description: Use when building or maintaining React applications, Next.js App Router projects, server/client component boundaries, rendering, routing, or frontend data loading.
version: 1.0.0
status: draft
---

# React and Next.js Engineering

## Scope
Build maintainable React interfaces and Next.js applications using supported framework capabilities. Confirm the repository's installed versions before choosing APIs.

## Required inspection
- Read package.json, lockfile, framework config, existing route structure and project instructions.
- Identify React/Next.js versions, router mode, rendering strategy, deployment target and existing conventions.
- Inspect existing components and tests before replacing architecture.

## Engineering procedure
1. Define route, layout, loading, error and not-found states before implementation.
2. Keep components small and cohesive; extract domain logic from presentation.
3. In Next.js App Router, default to Server Components. Add Client Components only for browser state, event handlers or client-only APIs.
4. Keep secrets and privileged data access server-side. Never expose private environment variables to client bundles.
5. Validate route params, query params, form input and server action input at trust boundaries.
6. Use semantic HTML, keyboard support, accessible names, focus management and responsive layouts.
7. Prevent waterfalls with deliberate parallel data loading; cache only when freshness and user isolation are understood.
8. Handle pending, empty, error, unauthorized and offline states explicitly.
9. Use framework-native image, font and navigation facilities where appropriate; verify current version docs before relying on behavior.

## Validation
Run the repository's lint, typecheck, unit, integration and production build scripts. Add tests for route behavior, authorization boundaries, forms and critical UI states. Verify keyboard navigation and responsive breakpoints.

## Security
Do not trust client-side authorization. Enforce access on the server for every protected resource. Avoid unsafe HTML injection, open redirects, leaking stack traces and caching personalized responses across users.

## Sources
- https://react.dev/learn
- https://nextjs.org/docs
- https://nextjs.org/docs/app
