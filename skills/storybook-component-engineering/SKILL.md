---
name: storybook-component-engineering
description: Use when building, documenting, testing or governing reusable UI components and their stories in Storybook or a similar component workbench.
version: 1.0.0
status: draft
---

# Storybook and Component Engineering

## Purpose
Make reusable UI components discoverable, consistent, accessible and testable through executable examples and clear component contracts.

## Workflow
1. Inspect the project's existing component library, Storybook version, framework integration, conventions and current stories before creating new components.
2. Define component purpose, API, controlled/uncontrolled behavior, variants, slots, events, design tokens and supported platforms.
3. Reuse existing components when they meet the requirement; avoid parallel implementations and one-off variants.
4. Create stories for default, variants, sizes, interactive states, edge cases, long content, empty/error states, RTL and responsive behavior as relevant.
5. Document usage guidance, do/don't examples, accessibility semantics, keyboard behavior and known limitations.
6. Add interaction and accessibility tests for behavior that matters; use visual tests for appearance and regression, not as a substitute for functional tests.
7. Keep stories deterministic with fixtures and controlled time/network. Never connect story examples to production data or secrets.
8. Integrate component checks into CI where the project supports it; make failures actionable and baselines reviewable.
9. Update component docs and stories whenever public props, tokens or behavior changes.

## Validation
Run Storybook build, story rendering, interaction tests, accessibility checks and visual regression checks when configured. Report framework, Storybook version, stories covered and any tests not available. Verify documented props against actual component types.

## Failure modes
Do not invent component props or claim a Storybook instance exists without checking. Avoid stories that merely render static screenshots. Do not use stories as a substitute for end-to-end testing.
