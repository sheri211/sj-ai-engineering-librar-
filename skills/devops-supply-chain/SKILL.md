---
name: devops-supply-chain
description: Use for CI/CD, deployment automation, infrastructure changes, software supply-chain security, observability, and release operations.
version: 1.0.0
status: draft
---

# DevOps and Software Supply Chain

## Purpose
Build repeatable delivery pipelines with least privilege, traceable artifacts, reliable operations, and recoverable deployments.

## Workflow
1. Document environments, owners, trust boundaries, deployment topology, secrets, and rollback targets.
2. Make builds reproducible: lock dependencies, pin toolchains, record commit and artifact digests, and separate build from deployment authority.
3. Keep CI permissions minimal. Pin third-party GitHub Actions to verified full commit SHAs or use an approved immutable workflow dependency lockfile.
4. Do not expose secrets to untrusted pull-request code. Restrict write permissions and deployment environments to protected branches/approvals.
5. Run tests, static analysis, secret scanning, dependency vulnerability checks, license review, and infrastructure checks before release.
6. Generate an SBOM for distributable artifacts and provenance where the platform supports it. Verify provenance before consuming high-trust artifacts.
7. Use staged rollout, health checks, bounded deployment windows, and documented rollback/forward-fix procedures.
8. Monitor service health, latency, errors, capacity, security events, backup status, and business-level indicators.
9. Exercise incident response and restore procedures; record evidence and corrective actions.

## Deliverables
Pipeline design, permission matrix, deployment/rollback runbook, dependency inventory, SBOM/provenance plan, and observability checklist.

## Validation
Test pipeline on pull requests and protected branches. Verify unauthorized workflows cannot publish/deploy, artifacts match source commit, and rollback/restore has been exercised.

## Failure modes
Do not use floating action tags for privileged workflows without a documented exception. Do not publish unverified artifacts or treat a green build as production acceptance.

## Security
Follow GitHub Actions secure-use guidance, OWASP supply-chain guidance, and SLSA provenance concepts. Separate identities and permissions for read, build, publish, and deploy.

## Sources
- GitHub Actions secure use: https://docs.github.com/en/actions/reference/security/secure-use
- OWASP Software Supply Chain Security: https://cheatsheetseries.owasp.org/cheatsheets/Software_Supply_Chain_Security_Cheat_Sheet.html
- OWASP DevSecOps Guideline: https://github.com/OWASP/DevSecOpsGuideline
- SLSA provenance: https://slsa.dev/spec/v1.2/provenance
