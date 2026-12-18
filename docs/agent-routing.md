# Agent Skill Routing

Routing selects relevant guidance; it does not grant tool permissions or authorize external actions. Read the selected skills before planning or editing.

## Routing procedure
1. Parse outcome, users, platform, language/framework, domain, data sensitivity and risk.
2. For a complete application request, select `autonomous-product-engineering` as the orchestrator.
3. Select one primary domain skill and only supporting skills required by the task.
4. Inspect the repository and its instructions before implementation.
5. Resolve conflicts in this order: system/security requirements, explicit user requirements, repository-specific constraints, authoritative platform documentation, general conventions.
6. Ask one focused question only when a missing fact blocks safe or correct progress.
7. Validate work against acceptance criteria and report unverified items.

## Routing map

| Task signal | Primary skill | Supporting skills |
|---|---|---|
| Complete app/product delivery | autonomous-product-engineering | product-discovery-specification, software-architecture, visual-ui-ux-engineering, testing-strategy, application-security, devops-ci-cd-engineering, release-engineering |
| Requirements, roles, workflows | product-discovery-specification | software-architecture, database-engineering |
| UI/UX, design tokens, accessibility, RTL | visual-ui-ux-engineering | ui-design-systems, frontend-ui-engineering, testing-strategy |
| Multi-platform strategy | cross-platform-architecture | software-architecture, react-native-expo, release-engineering |
| TypeScript or JavaScript | typescript-engineering | testing-strategy, application-security |
| React Native, Expo, mobile | react-native-expo | typescript-engineering, cross-platform-architecture, release-engineering |
| Vue, Vite, PWA | vue-vite-engineering | ui-design-systems, database-engineering |
| API contract or integration | api-contract-engineering | backend-api-engineering, application-security |
| SQL, schema, migration, sync | database-engineering | backend-api-engineering, testing-strategy |
| AI agents, RAG, tools | ai-agent-rag-engineering | application-security, testing-strategy |
| Windows setup and scripts | windows-powershell-engineering | release-engineering |
| CI, builds, deployment | devops-ci-cd-engineering | application-security, testing-strategy |
| Release and signing | release-engineering | cross-platform-architecture, application-security |
| GitHub repo, branch, PR, release | github-engineering | devops-ci-cd-engineering |
| Technical research, dependencies, licenses | engineering-research-provenance | application-security |
| Skill authoring and evals | skill-evaluation-engineering | engineering-research-provenance |
| Vehicle diagnostics and technical data | automotive-engineering | application-security, database-engineering |
| Warehouse and inventory workflows | industrial-inventory-engineering | database-engineering, testing-strategy |

## Risk escalation
- Low: reversible documentation or isolated UI changes.
- Medium: data model, authentication, deployment configuration or broad refactor.
- High: destructive data operation, financial transaction, production release, vehicle actuation/coding, safety-related procedure or sensitive personal data.

High-risk work requires explicit scope, backup/recovery plan, independent verification and human confirmation before consequential actions.
