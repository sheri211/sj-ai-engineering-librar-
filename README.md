# SJ AI Engineering Library

A version-controlled library of reusable engineering skills, source-backed standards, and conservative task-routing tools for SJ software and domain projects.

## What this repository is
A curated knowledge and workflow library for engineering agents and developers. It is not an AI model, hosted agent, executable product, or guarantee of implementation correctness.

## Contents
- `skills/`: composable skills for software, AI, security, automotive, property management, and industrial inventory.
- `sources/official-sources.json`: source provenance registry.
- `scripts/route_skills.py`: deterministic routing with exclusions and clarification behavior.
- `scripts/validate_skills.py`: metadata and internal-link checks.
- `scripts/security_scan.py`: basic secret-pattern guardrail.
- `catalog/skills.json`: machine-readable skill catalog and lifecycle policy.
- `projects/registry.json`: explicit SJ project context; unknown repositories/stacks remain unset.
- `schemas/task-context.schema.json`: task input contract.
- `scripts/build_execution_plan.py`: non-executing task planner with read-only defaults and approval gates.
- `tests/`: routing, skill-quality, security, and execution-plan acceptance tests.
- `.github/workflows/`: automated validation and security checks.
- `.github/dependabot.yml`: weekly GitHub Actions dependency update proposals.

## Local verification (PowerShell)
```powershell
python scripts/validate_skills.py
python -m unittest discover -s tests -v
python scripts/security_scan.py
python scripts/route_skills.py --task "Build a React form with async validation" --json
python scripts/build_execution_plan.py --task "Create a React form with validation" --json
python scripts/build_execution_plan.py --task "Update SJ Building tenant invoice workflow" --project sj-building --actions read,write --json
```
Python 3.10+ is recommended. Scripts use only the Python standard library.

## Quality policy
All skills are drafts until reviewed and validated with representative real-project tests. Green CI confirms configured checks passed; it does not certify technical accuracy, safety, legal compliance, or production readiness.

## Sources and licenses
Use the [source registry](sources/official-sources.json) and [provenance policy](docs/source-provenance.md). Third-party standards and documentation are linked, not mirrored. No repository-wide open-source license has been selected; all rights are reserved unless a license is explicitly added.

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md), [security controls](docs/security-controls.md), and [skill evaluation cases](docs/skill-evaluation-cases.md).

## Runtime safety boundary
See [runtime execution contract](docs/runtime-execution.md). The task planner only produces a reviewable plan; it never executes tools or changes repositories. Read is the default permission, while writes and external actions require task-scoped approval. Destructive actions require separate confirmation.
