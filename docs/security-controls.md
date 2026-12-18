# Security Controls for the Skill Library

## Repository baseline
- Least-privilege workflow permissions; read-only by default.
- Pull requests for changes to workflows, routing rules, schemas, and security-sensitive skills.
- No secrets, production records, personal data, or vendor-restricted service material in fixtures.
- Dependabot updates for GitHub Actions and supported package ecosystems.
- Automated checks for malformed skill metadata, broken internal links, obvious secret patterns, and routing regressions.
- Human review remains mandatory for false positives, security decisions, and high-impact operations.

## Dependency review
This repository currently has no third-party runtime dependencies for its Python validation and routing scripts. The workflow itself uses GitHub-hosted actions; action references must be pinned to verified full commit SHAs or governed by an approved immutable dependency lockfile. Dependabot is configured to propose updates. Application repositories using these skills must run their own ecosystem-specific dependency scanners and lockfile audits.

## Secret scanning
The custom scanner is a guardrail, not a substitute for GitHub secret scanning, push protection, or dedicated secret detection. Configure those repository features in GitHub settings where available. Rotate any credential exposed in history; deleting the latest file does not invalidate leaked credentials.

## Vulnerability handling
Triage by exploitability, exposure, affected versions, and business impact. Do not auto-apply dependency updates to production. Record owner, remediation deadline, fix commit, and verification evidence.

## Workflow trust
Never pass secrets to workflows triggered by untrusted fork code. Separate build/test permissions from publish/deploy permissions. Protect release environments and verify artifact provenance before distribution.
