# Agent Skill Routing

This document defines how an assistant or engineering agent should select skills for a task. Routing selects guidance; it does not grant tool permissions or authorize actions.

## Routing procedure
1. Parse the requested outcome, platform, language/framework, domain, and risk level.
2. For end-to-end product work, select `autonomous-product-engineering` as the coordinator.
3. Select one primary specialist skill matching the implementation surface.
4. Add only the supporting skills needed for data, security, testing, UI, release, or domain constraints.
5. Read the selected `SKILL.md` files before planning or editing.
6. Resolve conflicts in this order: repository-specific constraints, explicit user requirements, security/safety requirements, platform documentation, then general conventions.
7. If required context is missing, ask one focused question or state a clearly bounded assumption.
8. Validate the final work against each selected skill and report unverified items.

## Routing map

| Task signal | Primary skill | Common supporting skills |
|---|---|---|
| End-to-end new product or major feature | autonomous-product-engineering | software-architecture, ui-design-systems, testing-strategy, application-security, github-engineering, release-engineering |
| Architecture, module boundaries | software-architecture | testing-strategy, application-security |
| TypeScript or JavaScript | typescript-engineering | testing-strategy, application-security |
| React Native, Expo, mobile build | react-native-expo | typescript-engineering, release-engineering |
| Vue, Vite, PWA | vue-vite-engineering | ui-design-systems, database-engineering |
| UI/UX, tokens, accessibility, RTL | ui-design-systems | frontend-ui-engineering, testing-strategy |
| API contract or integration | api-contract-engineering | backend-api-engineering, application-security |
| SQL, schema, migration, sync | database-engineering | backend-api-engineering, testing-strategy |
| AI agents, RAG, tools | ai-agent-rag-engineering | application-security, testing-strategy |
| Windows setup and scripts | windows-powershell-engineering | release-engineering |
| Build, signing, distribution | release-engineering | application-security, testing-strategy |
| Vehicle diagnostics and technical data | automotive-engineering | application-security, database-engineering |
| Warehouse and inventory workflows | industrial-inventory-engineering | database-engineering, testing-strategy |

## Risk escalation
- Low: reversible documentation or isolated UI change.
- Medium: data model, authentication, deployment configuration, or broad refactor.
- High: destructive data operation, financial transaction, production release, vehicle actuation/coding, safety-related procedure, or sensitive personal data.

For high-risk work, require explicit scope, backup or recovery plan, independent verification, and human confirmation before consequential actions. A skill is not a substitute for tool authorization.
