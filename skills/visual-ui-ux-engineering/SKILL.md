---
name: visual-ui-ux-engineering
description: Use when designing or implementing polished application interfaces, design systems, responsive layouts, accessibility, localization, or RTL experiences.
version: 1.0.0
status: draft
---

# Visual UI/UX Engineering

## Purpose
Produce coherent, accessible, production-oriented interfaces rather than disconnected attractive mockups.

## Workflow
1. Inspect product users, tasks, brand constraints, existing UI and target devices.
2. Define information architecture, navigation model and page hierarchy.
3. Establish design tokens: semantic colors, typography scale, spacing, radii, elevation, borders, motion and states.
4. Define reusable components and variants before duplicating patterns.
5. Design loading, empty, error, success, disabled, permission-denied and offline states.
6. Implement responsive behavior at real breakpoints; avoid fixed-width assumptions.
7. Support keyboard navigation, visible focus, contrast, semantic labels, screen readers and reduced motion.
8. Support RTL and LTR as layout directions, not merely text alignment; verify mixed-direction numbers, identifiers and icons.
9. Use real content lengths and realistic datasets. Avoid lorem ipsum and fake live data in production screens.
10. Review screenshots at representative viewport sizes and test critical interaction paths.

## Visual quality checklist
- Clear hierarchy and consistent spacing.
- Strong contrast and readable typography.
- Consistent icon family and stroke weight.
- Predictable component states and interactions.
- No decorative controls that appear functional but do nothing.
- No unnecessary gradients, glass effects, shadows or accent colors.
- Brand identity is consistent across app icon, splash, navigation and product surfaces.

## Deliverables
Information architecture, token specification, component inventory, responsive screen implementation, accessibility notes and visual QA evidence.

## Validation
Run component/unit tests where available; verify keyboard/focus behavior, color contrast, RTL/LTR, responsive overflow and screenshots on agreed viewports. State which checks were automated and which were manual.

## Failure modes
Do not claim a Figma file exists unless created. Do not invent design references or accessibility conformance. Never treat a screenshot or static mockup as proof that the interface is implemented.
