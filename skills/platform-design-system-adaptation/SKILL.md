---
name: platform-design-system-adaptation
description: Use when adapting an interface to Apple, Android, Material, Fluent, Carbon, Ant, Atlassian or another named platform or enterprise design system.
version: 1.0.0
status: draft
---

# Platform Design System Adaptation

## Purpose
Apply the correct platform or organization design language while preserving usability, accessibility, native expectations and product identity.

## Workflow
1. Confirm the target platform, OS versions, framework, component stack and named design system.
2. Consult current primary documentation and official component libraries first; record version, source URL and license.
3. Extract relevant foundations: color roles, typography, spacing, elevation, shape, iconography, motion, density and accessibility behavior.
4. Map product tasks to native or system components; document where platform conventions differ.
5. Define a token bridge and component mapping instead of copying source implementation code or mixing incompatible systems.
6. Preserve platform-specific navigation, back behavior, menus, keyboard shortcuts, safe areas, focus, touch and windowing conventions.
7. Document intentional deviations required by product workflows, brand identity or cross-platform consistency.
8. Validate on the actual target platform and supported versions; compare against current official guidance.

## Validation
Check component states, accessibility, responsive behavior, platform navigation, typography and visual consistency. Record platform/version coverage and deviations.

## Failure modes
Do not claim official certification or endorsement. Do not mix Apple, Material and Fluent conventions indiscriminately. Respect upstream licenses and trademarks; do not copy proprietary assets or implementation code without permission.
