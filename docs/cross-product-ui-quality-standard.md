# Cross-Product UI Quality Standard

**Applies to:** SJ Maintenance / Garage, SJ Building, SJ Trader, SJ Factory and VIP when their repositories become available.
**Effective date:** 2026-12-29
**Status:** Required engineering baseline; product-specific implementation and test evidence must be recorded separately.

## 1. Design approach

Use the following sources as complementary methods, not as interchangeable templates:

- **Taste Skill** — distinctive art direction, critique-first redesign, typography, composition, motion restraint and real-browser finishing. Adapt its website/marketing-page rules to operational products; do not impose landing-page section quotas on application screens.
  - Upstream: https://github.com/Leonxlnx/taste-skill
  - Skill: https://github.com/Leonxlnx/taste-skill/tree/main/skills/taste-skill
- **Web Design Guidelines** — semantic controls, keyboard/focus behavior, forms, content handling, motion, responsive layout, localization and performance. Apply web-specific rules only to web surfaces; map equivalent requirements to native controls on native platforms.
  - Upstream skill: https://github.com/vercel/examples/tree/main/.agents/skills/web-design-guidelines
  - Live rules: https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
- **Awesome Design Skills / TypeUI** — use its curated design-system references to inform visual direction, then adapt tokens to SJ brand, users, content and platform. Do not copy a theme's demo brand palette blindly.
  - Browse styles: `npx typeui.sh list`; pull an approved style into a project with `npx typeui.sh pull <slug>` after documenting the adaptation.
  - Registry: https://github.com/bergside/awesome-design-skills
  - TypeUI CLI: https://github.com/bergside/typeui
- **Playwright CLI** — agent-driven inspection of actual web pages, accessibility snapshots, responsive states, screenshots and interaction checks.
  - Official guide: https://playwright.dev/docs/getting-started-cli
  - Install: `npm install -g @playwright/cli@latest`
  - Verify: `playwright-cli --help`
  - For a project with Playwright 1.59+: `npx playwright cli --help`

The SJ Engineering Library remains the operational source for reusable internal practices:
`cross-platform-ui-quality`, `frontend-art-direction`, `visual-ui-ux-engineering`, `design-system-governance`, `responsive-rtl-engineering`, `accessibility-wcag-engineering`, and `visual-regression-qa`.
These internal skills are draft until their own behavioral evaluation gates are passed; use them as guidance, not as proof of conformance.

## 2. Required workflow for every UI change

1. Inspect the existing product, source code, design tokens, target users, current tests and platform limits before editing.
2. State the task being optimized and the design thesis. Identify what must remain recognizable from the existing SJ identity.
3. Audit the current screen first. Fix the highest-impact hierarchy, navigation, comprehension, accessibility or interaction defect before decorative refinement.
4. Use a TypeUI reference only as a starting point. Record the chosen slug and explain the adaptation; preserve product-specific colors, typography, RTL behavior and information density.
5. Define or reuse semantic tokens before adding component-specific values. Avoid one-off hard-coded colors, spacing and typography.
6. Implement all relevant states: default, hover/focus, active, disabled, loading, empty, error, success, offline and permission-denied.
7. Test realistic Persian and English content, long labels, identifiers, VINs, dates, currency, large numbers and empty datasets.
8. Verify rendered screens at the target platform sizes. Do not accept source inspection alone as visual verification.
9. Run the platform-appropriate automated tests and report exactly what ran, what passed, what failed and what was not tested.
10. Record screenshots and findings against the tested commit. Never update a screenshot baseline merely to hide an unexplained difference.

## 3. Shared acceptance criteria

- Clear information hierarchy; the primary task and next action are immediately understandable.
- No decorative controls that appear interactive but do nothing.
- Semantic controls and accessible names; icon-only actions have labels/tooltips appropriate to the platform.
- Keyboard navigation and visible focus for keyboard-capable platforms.
- WCAG 2.2 AA contrast targets for web text and controls where applicable; automated checks are supplemented by manual review.
- Touch targets generally at least 44 × 44 CSS px on touch interfaces, unless platform guidance or a documented exception applies.
- No unintended horizontal overflow at 360 CSS px; dialogs and sheets remain usable with software keyboards and safe areas.
- Reduced-motion preference is respected; animations are purposeful and do not block task completion.
- Long and user-generated text cannot overlap controls or corrupt layout.
- RTL is implemented structurally, not by right-aligning text alone. Mixed-direction values (VINs, URLs, codes, phone numbers and numeric values) remain readable.
- Locale-sensitive dates, numbers and currency use locale-aware formatters; units and currency are explicit.
- Color is never the only way to communicate status.
- Loading, empty, error and offline states explain the current state and the next useful action.
- Performance is measured on representative hardware; large lists are not rendered without bounds or pagination/virtualization where needed.

## 4. Platform-specific verification

| Product / surface | Required browser or native verification |
|---|---|
| SJ Maintenance web/PWA | Playwright CLI for agent-driven browser inspection; existing Chromium end-to-end suite remains the deterministic regression suite. Test RTL/LTR, 360/390/768/1440 widths, keyboard, theme, forms, backup/restore and key garage/workshop flows. |
| SJ Maintenance Android/iOS/desktop | Keep platform build and device/simulator checks. Playwright does not replace Android, iOS or Electron-specific verification. |
| SJ Building Flutter mobile/desktop | Flutter widget and integration tests, semantics checks, multiple logical screen sizes, text scaling, RTL and keyboard navigation. Playwright is applicable only if a Flutter Web build is produced and served. |
| SJ Trader PySide6 desktop | Qt widget tests and offscreen/rendered screenshot review on supported Windows desktop sizes; validate keyboard focus, readable tables, error/loading states and Persian text. Playwright is not a substitute for native Qt testing. |
| SJ Factory / VIP | First inspect the actual stack. Select Playwright only for web surfaces; use native platform test tooling for native screens. |

### Playwright CLI usage for a running web surface

```powershell
npm install -g @playwright/cli@latest
playwright-cli --help
playwright-cli install --skills=agents
playwright-cli open http://127.0.0.1:PORT --headed
playwright-cli snapshot
playwright-cli screenshot
```

Replace `PORT` with the actual port reported by the running application. Do not invent a URL or report a browser test as passed until the page has actually loaded and the relevant interaction has been exercised.

Playwright CLI is an agent-driven browser control tool. Keep deterministic regression assertions in Playwright Test or the project's existing test runner; do not confuse a successful CLI launch with a passing test suite.

## 5. Design direction guardrails for SJ

- Prefer useful, minimal, premium and calm interfaces over generic SaaS dashboards.
- Keep the established graphite/black, silver and restrained accent language where already part of the product identity; do not introduce loud cyan, neon or gratuitous gradients.
- Use the existing licensed/bundled typefaces when suitable; check Persian glyph coverage, font weight availability and license before changing fonts.
- Operational screens prioritize legibility, data provenance, task completion and error prevention over visual novelty.
- Automotive diagnostics, financial controls, building access and money workflows require explicit status, confirmation and auditability. Visual polish must never obscure risk or system state.

## 6. Evidence and reporting

Every completed UI pass must report:
- repository, branch and tested commit;
- screens/routes and user journeys covered;
- browser/device, viewport, locale, theme and text scale;
- test commands and exact pass/fail results;
- screenshots or trace artifacts when produced;
- accessibility checks performed automatically and manually;
- unresolved findings, severity and owner/next action.

A design document, static mockup, successful build or passing unit test alone does not prove that the rendered UI is polished, accessible or production-ready.

## 7. Source and license notes

The Taste Skill repository and Awesome Design Skills registry currently publish MIT licenses. Preserve their copyright/license notices if any substantial upstream text or code is copied. Prefer applying their methods and linking to upstream over copying full packages. The Vercel guidelines are fetched from the live source before each formal web UI review; record the retrieval date and do not assume the rules are static. Verify upstream versions and licenses again before vendoring scripts, assets or additional reference files.
