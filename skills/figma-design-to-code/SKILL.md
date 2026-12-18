---
name: figma-design-to-code
description: Use when translating a Figma frame, component or prototype into working production code while preserving visual fidelity and project architecture.
version: 1.0.0
status: draft
---

# Figma Design to Code

## Purpose
Translate an approved Figma design into maintainable, accessible and interactive product code without treating generated snippets as production-ready implementation.

## Workflow
1. Confirm the requested direction is Figma-to-code, not code-to-Figma or direct Figma editing. Check whether the required Figma MCP integration is actually connected.
2. Parse the file URL and target node/frame. If the file, node or access is missing, ask for the exact design reference rather than inventing one.
3. Inspect the target repository, framework, routing, styling approach, existing tokens, component library, asset conventions and tests before editing.
4. Use the official Figma design-context workflow when available; obtain structured context and the target screenshot before coding. Do not substitute metadata-only output for full design context.
5. Treat generated code as a reference. Reuse existing project components and Code Connect mappings where available; do not blindly paste absolute-positioned markup or replace the app architecture.
6. Extract and map variables, typography, color, spacing, effects, assets and component variants to project tokens. Preserve source attribution and asset licensing.
7. Implement semantic structure and real interactions, including validation, keyboard support, responsive behavior, loading/error/empty states and RTL/LTR when required.
8. Compare implementation screenshots with the Figma reference at matching viewport and scale. Resolve visual differences systematically; do not hide them by changing the baseline.
9. Run relevant component, integration, accessibility and build checks. Report deviations caused by missing assets, unavailable fonts, platform constraints or ambiguous design intent.

## Validation
Record Figma file/node reference, target commit, framework, viewport, screenshot comparison method, automated checks and manual interaction checks. State whether MCP context was actually retrieved. Do not claim pixel-perfect parity without measured visual comparison.

## Failure modes
Do not claim Figma integration exists when unavailable. Never invent file keys, node IDs or design tokens. Do not overwrite existing components before inspecting them. Figma output is not permission to copy third-party assets without rights.
