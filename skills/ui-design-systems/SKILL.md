---
name: ui-design-systems
description: Use when defining product visual language, design tokens, component libraries, responsive layouts, accessibility, and interaction standards.
version: 1.0.0
status: draft
---

# UI Design Systems

## Purpose
Create coherent, accessible interfaces that are implementable, testable, and consistent across product surfaces.

## Workflow
1. Identify users, primary tasks, platform constraints, localization, RTL/LTR needs, accessibility requirements, and brand constraints.
2. Audit existing screens and components before proposing a new visual system.
3. Define semantic color, typography, spacing, radius, elevation, motion, and state tokens; avoid arbitrary one-off values.
4. Establish component contracts for variants, sizes, states, keyboard behavior, and responsive behavior.
5. Design complete states: loading, empty, error, disabled, focus, hover, selected, offline, and permission denied.
6. Validate contrast, text scaling, touch targets, focus order, screen-reader labels, and reduced-motion behavior.
7. Check long translated strings, RTL mirroring, mixed-direction content, and numeric/unit formatting.
8. Map design decisions to reusable components and measurable acceptance criteria.

## Deliverables
Design principles, token definitions, component inventory, interaction specifications, responsive rules, and accessibility checklist.

## Validation
Review representative flows at target breakpoints and locales. Run automated accessibility checks and manual keyboard/screen-reader checks where supported.

## Failure modes
Do not equate visual polish with usability. Avoid color-only status communication, inaccessible custom controls, inconsistent spacing, and decorative animation that blocks tasks.

## Security and privacy
Do not expose private user data in screenshots or analytics. Sensitive actions require clear confirmation and understandable consequences.
