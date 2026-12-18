# SJ AI Engineering Library — Operating Model

## Goal
Use one maintained engineering knowledge base across ChatGPT and Codex without assuming that a GitHub repository automatically installs skills into every product surface.

## Canonical layout
- `skills/<skill-id>/SKILL.md`: canonical skill packages and supporting resources.
- `.agents/skills`: repository-local discovery path for Codex, linked to the canonical catalog.
- `AGENTS.md`: repository-wide operating contract for Codex-compatible agents.
- `docs/`: architecture, routing, safety, quality and usage guidance.
- `evals/`: machine-readable behavioral evaluation cases.
- `scripts/`: deterministic local validation utilities.
- `.github/workflows/`: continuous validation.

## ChatGPT and Codex
Codex can discover repository-local skills under `.agents/skills` and repository instructions from `AGENTS.md`. ChatGPT skill availability depends on the active ChatGPT surface and its installed/imported skills or plugin distribution. A GitHub commit alone does not inject a skill into every ordinary ChatGPT conversation. For ChatGPT use, import the relevant skill package where Skills are supported, invoke the available skill explicitly, or distribute it through an approved plugin package.

## Autonomy levels
The default SJ preference is high autonomy for reversible engineering work:
- Proceed with routine inspection, research, implementation, tests, documentation and non-destructive commits when tool permissions allow.
- Ask before destructive changes, external publication, paid resources, production data changes, access-control changes or irreversible actions.
- Missing credentials, signing certificates, physical devices or platform accounts are blockers to the corresponding final verification, not reasons to fabricate success.

## Status vocabulary
- Draft: authored but not behaviorally evaluated.
- Reviewed: inspected by a human, with review evidence.
- Validated: passed defined behavioral evaluations in a named environment.
- Stable: validated and maintained through a documented review cycle.
- Deprecated: no longer recommended; migration path documented.

## Truthful delivery states
Report each independently: implemented, automated-tested, manually-tested, built, signed, published, and install-verified.
