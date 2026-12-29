# Agent Skill Routing

Routing selects relevant guidance; it does not grant tool permissions or authorize external actions. Read the selected skills before planning or editing.

## Routing procedure
1. Parse outcome, users, platform, language/framework, domain, data sensitivity and risk.
2. For a complete application request, select `autonomous-product-engineering` as the orchestrator.
3. Select one primary domain skill and only the supporting skills required by the task.
4. Inspect the repository and its instructions before implementation.
5. Resolve conflicts in this order: system/security requirements, explicit user requirements, repository-specific constraints, authoritative platform documentation, general conventions.
6. Ask one focused question only when a missing fact blocks safe or correct progress.
7. Validate work against acceptance criteria and report unverified items.

## Routing map

| Task signal | Primary skill | Supporting skills |
|---|---|---|
| Complete app/product delivery | autonomous-product-engineering | product-discovery-specification, software-architecture, visual-ui-ux-engineering, testing-strategy, application-security, supply-chain-security, devops-ci-cd-engineering, release-engineering |
| Requirements, roles, workflows | product-discovery-specification | software-architecture, database-engineering |
| UI/UX, design tokens, accessibility, RTL, Taste Skill, TypeUI, Playwright CLI | cross-platform-ui-quality | visual-ui-ux-engineering, frontend-art-direction, ux-pattern-research, ui-design-systems, platform-design-system-adaptation, accessibility-wcag-engineering, responsive-rtl-engineering, interaction-motion-design, visual-regression-qa, frontend-ui-engineering, testing-strategy |
| Visual direction, brand styling, typography, composition | frontend-art-direction | ui-design-systems, visual-ui-ux-engineering, ux-pattern-research |
| UX patterns, information architecture, workflow research | ux-pattern-research | product-discovery-specification, visual-ui-ux-engineering, accessibility-wcag-engineering |
| WCAG, keyboard, screen readers, inclusive UI | accessibility-wcag-engineering | ui-design-systems, frontend-ui-engineering, testing-strategy |
| Responsive layouts, RTL, localization, bidi | responsive-rtl-engineering | cross-platform-architecture, ui-design-systems, accessibility-wcag-engineering |
| Motion, gestures, micro-interactions | interaction-motion-design | ui-design-systems, accessibility-wcag-engineering, frontend-ui-engineering |
| Screenshot review, visual defects, UI regression | visual-regression-qa | testing-strategy, frontend-ui-engineering, accessibility-wcag-engineering |
| Apple/Android/Material/Fluent/Carbon/Ant adaptation | platform-design-system-adaptation | ui-design-systems, cross-platform-architecture, responsive-rtl-engineering |
| Figma design implementation | figma-design-to-code | visual-ui-ux-engineering, ui-design-systems, frontend-ui-engineering, visual-regression-qa |
| Analytics dashboards, charts, KPI and data tables | dashboard-data-visualization | visual-ui-ux-engineering, ui-design-systems, accessibility-wcag-engineering, visual-regression-qa |
| Industrial operator panels, SCADA/HMI and alarms | industrial-hmi-design | industrial-inventory-engineering, accessibility-wcag-engineering, interaction-motion-design, testing-strategy |
| Storybook, reusable components and UI documentation | storybook-component-engineering | ui-design-systems, frontend-ui-engineering, accessibility-wcag-engineering, visual-regression-qa |
| Automotive HMI, instrument clusters, vehicle diagnostics UI | automotive-hmi-design | automotive-engineering, dashboard-data-visualization, accessibility-wcag-engineering, responsive-rtl-engineering, visual-regression-qa |
| Interactive 3D, GLB/GLTF, exploded parts views | threejs-3d-interface-engineering | frontend-ui-engineering, visual-regression-qa, performance-engineering, automotive-engineering |
| Shared tokens, themes, multi-product design governance | design-system-governance | ui-design-systems, platform-design-system-adaptation, accessibility-wcag-engineering, responsive-rtl-engineering, storybook-component-engineering |
| Multi-platform strategy | cross-platform-architecture | software-architecture, react-native-expo, release-engineering |
| React web / Next.js App Router | react-nextjs-engineering | typescript-engineering, visual-ui-ux-engineering, testing-strategy, application-security |
| React Native, Expo, mobile | react-native-expo | typescript-engineering, cross-platform-architecture, release-engineering |
| Vue, Vite, PWA | vue-vite-engineering | ui-design-systems, database-engineering |
| Node.js services and APIs | nodejs-api-engineering | api-contract-engineering, backend-api-engineering, application-security |
| API contract or integration | api-contract-engineering | nodejs-api-engineering, backend-api-engineering, application-security |
| SQL, schema, migration, sync | database-engineering | postgresql-engineering, backend-api-engineering, testing-strategy |
| PostgreSQL performance / integrity | postgresql-engineering | database-engineering, backend-api-engineering |
| Dependency, build provenance, SBOM | supply-chain-security | application-security, devops-ci-cd-engineering, release-engineering |
| AI agents, RAG, tools | ai-agent-rag-engineering | application-security, testing-strategy |
| Windows setup and scripts | windows-powershell-engineering | release-engineering |
| CI, builds, deployment | devops-ci-cd-engineering | application-security, supply-chain-security, testing-strategy |
| Release and signing | release-engineering | cross-platform-architecture, supply-chain-security, application-security |
| GitHub repo, branch, PR, release | github-engineering | devops-ci-cd-engineering, supply-chain-security |
| Technical research, dependencies, licenses | engineering-research-provenance | application-security, supply-chain-security |
| Skill authoring and evals | skill-evaluation-engineering | engineering-research-provenance |
| Vehicle diagnostics and technical data | automotive-engineering | application-security, database-engineering |
| Warehouse and inventory workflows | industrial-inventory-engineering | database-engineering, postgresql-engineering, testing-strategy |

## Risk escalation
- Low: reversible documentation or isolated UI changes.
- Medium: data model, authentication, deployment configuration or broad refactor.
- High: destructive data operation, financial transaction, production release, vehicle actuation/coding, safety-related procedure or sensitive personal data.

High-risk work requires explicit scope, backup/recovery plan, independent verification and human confirmation before consequential actions.
