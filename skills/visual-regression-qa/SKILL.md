---
name: visual-regression-qa
description: Use when reviewing rendered interfaces, comparing screenshots, finding visual defects, testing responsive states or establishing visual regression checks.
version: 1.0.0
status: draft
---

# Visual Regression and UI Quality Assurance

## Purpose
Verify the interface that actually renders, not only source code or design intentions, and produce reproducible evidence for visual defects.

## Workflow
1. Identify critical routes, components, user journeys, supported browsers, viewport sizes, themes and locales.
2. Establish deterministic test data, stable fonts, fixed clocks where needed and controlled network conditions.
3. Capture baseline screenshots only from an approved, known-good implementation; record commit, browser, viewport, device scale and locale.
4. Compare screenshots with appropriate pixel, perceptual or DOM-aware methods; account for intentional dynamic regions explicitly.
5. Inspect hierarchy, spacing, alignment, typography, clipping, overflow, contrast, icon consistency, responsive behavior and component states.
6. Exercise realistic and adversarial content: empty, null, long text, translated strings, huge numbers, dense tables, errors and slow loading.
7. Test actual interactions: navigation, form validation, sorting, filtering, dialogs, menus, keyboard focus, touch targets and recovery.
8. Classify findings by severity, reproducibility and user impact; include route, viewport, steps and screenshot evidence.
9. Fix defects, recapture and compare; do not update baselines merely to silence unexplained diffs.

## Validation
Report routes and states covered, environment, test tool/version, baseline commit, pass/fail counts, known flaky tests and untested areas. Separate screenshot comparison from functional and accessibility testing.

## Failure modes
Do not treat a passing screenshot diff as proof of functional correctness. Do not mask broad regions to hide layout defects. Do not claim browser testing unless a browser actually ran.
