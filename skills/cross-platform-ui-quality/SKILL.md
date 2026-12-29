---
name: cross-platform-ui-quality
description: Use for applying Taste Skill, Vercel Web Design Guidelines, TypeUI design references and platform-appropriate browser or native visual QA across SJ applications.
version: 1.0.0
status: draft
---

# Cross-Platform UI Quality

## Purpose
Coordinate a repeatable, evidence-led design and verification workflow across web, PWA, Flutter, desktop Qt and future native applications. The objective is a distinctive and usable product interface, not a decorative redesign or a generic template.

## Canonical methods and references
- Taste Skill: https://github.com/Leonxlnx/taste-skill — critique-first art direction, coherent composition, typography, restrained motion and real-browser finishing. Adapt its website rules to operational product screens; do not impose marketing-page section quotas on dashboards or native apps.
  - Optional Codex installation: `npx skills add Leonxlnx/taste-skill --skill design-taste-frontend --agent codex --global --copy`.
- Web Design Guidelines: https://github.com/vercel/examples/tree/main/.agents/skills/web-design-guidelines and live rules at https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md — semantic controls, keyboard and focus, forms, content, responsive behavior, motion, localization and performance. Fetch current rules before a formal web audit.
- Awesome Design Skills / TypeUI: https://github.com/bergside/awesome-design-skills and https://github.com/bergside/typeui — curated design-system references. Select a suitable style only after inspecting the product; adapt tokens and component behavior to the SJ identity instead of copying demo branding.
- Playwright CLI: https://playwright.dev/docs/getting-started-cli — agent-driven inspection of actual web surfaces, accessibility snapshots, interactions and screenshots. Install with `npm install -g @playwright/cli@latest`; verify using `playwright-cli --help`. For projects already using Playwright 1.59+, `npx playwright cli --help` is also available.

## Workflow
1. Inspect repository instructions, architecture, existing screens, design tokens, user workflows, product risks, target devices and test setup before changing UI.
2. Identify the most important user task and the highest-impact defect. Start with hierarchy, navigation, comprehension, accessibility or interaction problems; do not start with gradients or animation.
3. Write a short design thesis covering product personality, information density, typography, color roles, spacing, layout and one distinctive motif.
4. Compare a small number of relevant references when useful. Record the chosen TypeUI slug and explain the adaptation; never copy another brand's palette or identity blindly.
5. Reuse semantic tokens and existing components. Introduce a new token or component only when its purpose and adoption are clear.
6. Implement all applicable states: default, hover, focus-visible, active, disabled, loading, empty, error, success, offline and permission-denied.
7. Test realistic and adversarial content, including long labels, empty data, Persian/English strings, mixed-direction identifiers, large numbers, dates and currency.
8. Verify actual rendered screens at representative viewport or native window sizes. Source inspection and a successful build do not count as visual verification.
9. Use Playwright CLI for agent-driven browser exploration of web/PWA surfaces. Keep deterministic regression assertions in Playwright Test or the project's existing test runner.
10. For native Flutter, Qt, Android or iOS screens, use native widget/integration/UI automation and screenshot tooling. Never claim Playwright verifies a native surface it cannot access.
11. Fix high-severity findings, rerun affected tests and retain screenshots/traces only from the verified build.
12. Report the exact commit, platform, browser/device, viewport, locale, test commands, pass/fail results and untested areas.

## Validation
- Clear information hierarchy and a recognizable product identity.
- No fake data, nonfunctional controls, invented features or misleading live status.
- Semantic and accessible controls; visible focus for keyboard-capable platforms.
- WCAG 2.2 AA contrast targets for applicable web text and controls; automated checks are supplemented by manual review.
- Touch targets generally at least 44 × 44 CSS px on touch interfaces, unless a documented platform exception applies.
- No unintended horizontal overflow at the smallest supported width; safe areas and software keyboards are handled.
- Reduced-motion preferences are respected; animation is purposeful and interruptible.
- RTL is structural, not just right-aligned text. VINs, URLs, codes, phone numbers, dates and currency remain legible in mixed-direction content.
- Loading, empty, error and offline states explain the current state and next action.
- Screenshot evidence identifies the tested commit, platform, size, locale and theme.
- Native and web checks are reported separately; a passing unit test or screenshot alone does not prove complete UX quality.

## Platform mapping
- Web/PWA: current Vercel guidelines + Playwright CLI for interactive review + Playwright Test or existing E2E suite for deterministic assertions.
- Flutter: Flutter widget/integration tests, semantics and screenshots; Playwright only for an actual Flutter Web build.
- PySide6/Qt: Qt widget tests, keyboard interaction tests and offscreen/native screenshots.
- Android/iOS: platform-native UI automation and real-device/simulator review.
- Factory/HMI/automotive interfaces: add domain-specific safety, status provenance, role authorization and confirmation requirements before visual refinement.

## Failure modes
- Do not use a generic dark dashboard, glass cards, gradients or oversized headings as a substitute for product-specific art direction.
- Do not import TypeUI example tokens without contrast, brand, RTL and platform review.
- Do not treat automated accessibility scans as a WCAG conformance certificate.
- Do not use Playwright CLI as a replacement for deterministic regression tests or native UI tests.
- Do not claim a browser, device, screenshot or test was run unless its output is available and verified.
