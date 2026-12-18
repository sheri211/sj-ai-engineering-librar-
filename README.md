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
- Controlled autonomy: proceed on reversible in-scope work; require approval for consequential external actions.
- Prefer maintainable, documented solutions over unnecessary complexity.

## Repository map
- `skills/`: canonical reusable agent skill packages.
- `.agents/skills/`: Codex-discoverable router entry point for this library.
- `docs/`: architecture, routing, authoring, quality, evaluation, provenance, security, and delivery policies.
- `schemas/`: machine-readable metadata contracts.
- `scripts/`: local validation utilities.
- `tests/`: routing and quality evaluation cases.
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

A skill must state purpose, workflow, deliverables, validation, failure modes, and safety boundaries. See [the authoring guide](docs/skill-authoring.md).

## Current catalog
The library currently contains 19 canonical skills across product delivery, architecture, frontend/mobile, UI systems, backend/API, databases, Python, Windows automation, testing, security, AI agents/RAG, release engineering, automotive engineering, and industrial inventory.

See [the full skill catalog](skills/README.md), [agent routing rules](docs/agent-routing.md), and [controlled autonomy policy](docs/controlled-autonomy.md).

## Quality and evaluation
Run locally:

```powershell
python -m pip install PyYAML==6.0.2
python scripts/validate_skills.py
python scripts/validate_evaluation_cases.py
```

GitHub Actions runs structural, local-link, and routing-case validation on pushes and pull requests. Passing CI does not prove technical correctness, current source validity, or production readiness. See [quality gates](docs/quality-gates.md) and [skill evaluation](docs/skill-evaluation.md).

## Contributing
Read [CONTRIBUTING.md](CONTRIBUTING.md), [quality gates](docs/quality-gates.md), [source provenance](docs/source-provenance.md), and [security policy](SECURITY.md) before proposing changes.

## License
No license has been selected yet. Unless and until a license is added, all rights are reserved by the copyright holder. Do not assume this repository is open for reuse or redistribution.
