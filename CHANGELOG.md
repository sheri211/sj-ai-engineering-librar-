# Changelog

## 2026-12-18 — Engineering library expansion

### Added
- Source-backed React, Node.js, PostgreSQL, DevOps/supply-chain, and expanded software architecture guidance.
- Dedicated SJ Maintenance, SJ Building, and SJ Factory domain skills.
- Official-source provenance registry with publisher, source type, supported skills, and licensing/applicability notes.
- Deterministic task router that reports primary, supporting, excluded skills, evidence terms, and clarification requirements.
- Quality, routing, and security acceptance tests.
- Secret-pattern scanning and workflow-action SHA pin validation.
- Dependabot configuration for weekly GitHub Actions dependency update proposals.

### Changed
- Both GitHub Actions workflows now use full commit SHA references and read-only contents permissions.
- Skill catalog, routing guide, source policy, and architecture documentation expanded.

### Verification
- 25 skill files and local Markdown links validated.
- Skill metadata, routing, and security-control tests passed.
- Routing acceptance checks passed, including ambiguous task handling and domain collision regression.
- Configured secret-pattern and unpinned-action checks passed.

### Limitations
- Skills remain in draft status.
- The router is deterministic keyword matching, not an LLM classifier or authorization layer.
- This repository has no third-party Python runtime dependencies. Dependabot currently monitors GitHub Actions only.
- Basic secret-pattern scanning does not replace GitHub secret scanning, push protection, CodeQL, or dedicated dependency scanning in application repositories.
