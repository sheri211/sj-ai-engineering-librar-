---
name: accessibility-wcag-engineering
description: Use when designing, implementing or auditing accessible web and application interfaces against WCAG, keyboard, screen reader, contrast and inclusive interaction requirements.
version: 1.0.0
status: draft
---

# Accessibility and WCAG Engineering

## Purpose
Make accessibility a design and engineering requirement throughout the interface lifecycle, with verifiable evidence and explicit conformance scope.

## Workflow
1. Identify applicable platform standards and target conformance level; use the current official WCAG and platform documentation.
2. Structure content semantically before adding ARIA. Prefer native controls and landmarks over custom widgets.
3. Define keyboard interaction, logical focus order, visible focus, focus restoration, skip navigation and escape behavior for overlays.
4. Provide accessible names, roles, states, instructions and error associations; announce meaningful asynchronous updates without excessive interruption.
5. Verify text and non-text contrast, zoom/reflow, text resizing, target size, spacing and non-color status indicators.
6. Support screen readers, reduced motion, captions/transcripts where relevant, and accessible authentication and validation flows.
7. Test forms, menus, dialogs, tables, charts, navigation, loading states and custom components with keyboard-only and representative assistive technology.
8. Run automated checks as a supplement; manually inspect issues automation cannot reliably determine.
9. Record each finding with impact, affected component, reproduction steps, evidence, remediation and retest result.

## Validation
Report the tested build, routes, viewports, browsers, assistive technologies, WCAG version and level, automated tools, manual checks and known exceptions. Never claim conformance from an automated score alone.

## Failure modes
Do not use ARIA to compensate for incorrect semantics. Do not remove focus outlines without an equivalent. Avoid inaccessible custom dropdowns, hover-only actions, color-only meaning and motion that cannot be reduced.
