---
name: design-system-governance
description: Use when establishing or governing shared design tokens, component foundations, themes and versioned UI standards across multiple products, platforms or brands.
version: 1.0.0
status: draft
---

# Design System Governance

## Purpose
Create a governed, reusable design system that keeps multiple applications visually consistent while allowing documented product and platform differences.

## Workflow
1. Inventory existing UI implementations, design files, component libraries, themes, brand constraints, accessibility requirements and platform targets before proposing a new foundation.
2. Separate token layers: raw primitives, semantic roles and component-specific tokens. Prefer semantic names such as surface.canvas, text.primary and status.warning over values embedded in component code.
3. Use the current Design Tokens Community Group (DTCG) format when interoperability is required. Validate syntax and token types against the adopted specification version; do not assume every tool supports every token type.
4. Define naming, units, alias/reference rules, fallback behavior, deprecation policy and ownership. Prevent cyclic references and ambiguous names.
5. Map tokens to platform outputs deliberately: CSS custom properties, native iOS/Android resources, Tailwind themes or other target formats. Preserve a single source of truth while acknowledging platform-specific capabilities.
6. Define themes and brand variants through controlled token overrides. Do not fork whole component systems for minor brand differences.
7. Specify component contracts: purpose, anatomy, variants, states, interaction behavior, responsive rules, accessibility semantics, content guidance and do/don't examples.
8. Establish contribution governance: proposal, design review, engineering review, accessibility review, visual regression, release notes, semantic versioning and migration guidance.
9. Measure adoption and drift with token coverage, deprecated-token usage, duplicate component count, accessibility defects and visual regression results.
10. Publish a changelog and migration path for breaking changes. Provide codemods or automated checks only when tested against representative consumers.

## Validation
Validate token files against the chosen schema/spec version; detect unresolved aliases, cycles, duplicate identifiers and hardcoded-value drift. Run component visual regression across themes, locales, RTL/LTR and target breakpoints. Confirm platform outputs are reproducible and that a consuming app can upgrade and roll back using documented steps.

## Governance and safety
Do not claim W3C standardization beyond the DTCG group's actual specification status. Pin toolchain versions and record conversion behavior. Never silently change semantic meaning of a token across products. Keep accessibility requirements in shared foundations, but test them in each consuming platform and context. A design system is a product contract, not merely a color palette.
