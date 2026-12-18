# SJ AI Engineering Library

A version-controlled engineering knowledge base for reusable agent skills, product delivery standards and domain-specific workflows across SJ projects.

## Mission
Help ChatGPT and Codex perform repeatable, evidence-based engineering work across SJ products. This repository is a skill and standards library, not a model or autonomous service by itself.

## Operating principles
- Inspect before changing; preserve existing user work.
- Evidence over assumptions; label unknowns and uncertainty.
- Production honesty: never claim an integration, test, build, signature or publication unless verified.
- Security and privacy by default; never commit secrets, credentials or production personal data.
- Traceability for sources, versions, licenses and applicability.
- Small, composable skills with explicit triggers, inputs, outputs, validation and safety boundaries.
- High autonomy for reversible work; human approval for destructive, paid, permission-changing or consequential production actions.

## Repository map
- `skills/`: canonical reusable skill packages.
- `.agents/skills`: Codex repository-local discovery path to the canonical skills.
- `AGENTS.md`: repository-wide agent operating contract.
- `docs/`: architecture, routing, authoring, quality, evaluation, provenance and release policies.
- `schemas/`: machine-readable metadata contracts.
- `docs/skill-evaluation-cases.json`: evaluation scenarios and expected behaviors.
- `scripts/`: deterministic validation utilities.
- `.github/workflows/`: automated validation.

## Use in Codex
Open this repository as the working repository. Codex reads `AGENTS.md` and discovers repository skills under `.agents/skills`. If skills do not appear, refresh/reopen the repository or restart the Codex environment.

## Use in ChatGPT
A GitHub repository alone does not automatically install skills into every ChatGPT conversation. Use the ChatGPT Skills surface where available to import the relevant skill package, invoke the skill explicitly, or package/distribute approved skills through a supported plugin. Availability depends on the ChatGPT product surface and account configuration.

## Validate locally
```powershell
python scripts/validate_skills.py
python scripts/evaluate_skill_catalog.py
```

GitHub Actions runs structural and evaluation-catalog checks on pushes and pull requests. These checks do not prove behavioral correctness; see [skill evaluation](docs/skill-evaluation.md).

## Current scope
The catalog contains 36 skill packages, including 7 specialized UI/UX skills for art direction, UX pattern research, accessibility, responsive RTL, motion, visual QA and platform design-system adaptation. New packages remain draft until behaviorally evaluated. New packages remain draft until behaviorally evaluated.

## License
No license has been selected. Unless and until one is added, all rights are reserved by the copyright holder. Do not assume the repository is open for reuse or redistribution.
