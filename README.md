# SJ AI Engineering Library

A version-controlled engineering knowledge base for reusable agent skills, software delivery standards, and domain-specific workflows across SJ projects.

## Mission

Provide reliable, auditable, reusable instructions for engineering work. This repository is a library of skills and standards; it is **not** an executable AI assistant, model, or application.

## Principles

- Evidence over assumptions; label unknowns and uncertainty.
- Production honesty: never claim an integration, test, or feature works unless verified.
- Security and privacy by default; never commit secrets, credentials, personal data, or production dumps.
- Traceability: record sources, versions, licenses, and applicability for external material.
- Small, composable skills with explicit inputs, outputs, constraints, and validation.
- Human review for safety-critical, financial, legal, automotive-control, and destructive operations.
- Prefer maintainable, documented solutions over unnecessary complexity.

## Repository map

- `skills/`: reusable agent skill packages.
- `docs/`: architecture, authoring, quality, security, and contribution policies.
- `schemas/`: machine-readable metadata contracts.
- `.github/workflows/`: automated validation.

## Skill package convention

Each skill lives in its own directory and contains a `SKILL.md` with frontmatter:

```yaml
---
name: skill-id
description: A concise statement of when this skill should be used.
version: 1.0.0
status: draft
---
```

A skill must state purpose, when to use it, required context, workflow, deliverables, validation, failure modes, and safety boundaries. See [the authoring guide](docs/skill-authoring.md).

## Initial skill domains

- Software architecture and engineering
- TypeScript and frontend engineering
- UI/UX design systems
- Backend APIs and data engineering
- Python engineering
- Testing and code review
- Application security
- Git and GitHub automation
- Automotive diagnostics and technical data
- Industrial inventory and operations

## Quality status

Initial skills are marked **draft** until reviewed and tested against real tasks. A passing format check does not prove technical correctness or production readiness.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md), [quality gates](docs/quality-gates.md), and [security policy](SECURITY.md) before proposing changes.

## License

No license has been selected yet. Unless and until a license is added, all rights are reserved by the copyright holder. Do not assume this repository is open for reuse or redistribution.
