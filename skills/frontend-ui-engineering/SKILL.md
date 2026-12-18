---
name: frontend-ui-engineering
description: Use when designing or implementing responsive, accessible, production-grade web or mobile user interfaces and design systems.
version: 1.0.0
status: draft
---

# Frontend UI Engineering

## Purpose

Build coherent interfaces grounded in real product workflows, accessibility, and the existing design system.

## Workflow

1. Inspect current screens, routes, components, tokens, assets, and responsive breakpoints.
2. Identify user roles, primary tasks, empty/error/loading states, and navigation hierarchy.
3. Define design tokens for color, typography, spacing, elevation, borders, and motion before adding one-off styles.
4. Use semantic components and consistent interaction patterns.
5. Support keyboard navigation, visible focus, sufficient contrast, labels, and reduced motion.
6. Design responsive behavior for narrow mobile, tablet, and desktop widths.
7. Connect controls to real state and real APIs; never present inert controls as functional.
8. Add visual and interaction tests where supported.

## Visual quality

Use clear hierarchy, restrained color, consistent spacing, deliberate typography, and purposeful density. Avoid gratuitous gradients, excessive glass effects, random radii, and decorative elements that reduce clarity.

## Deliverables

Screen flow, reusable components, tokens, responsive states, accessibility notes, and test evidence.

## Validation

Check representative viewport sizes, keyboard-only navigation, focus states, contrast, loading/error/empty states, and actual interaction outcomes.

## Failure modes

Do not invent backend data or claim a button works without an implemented action. Do not use image mockups as substitutes for required editable UI or functioning application code.
