---
name: supply-chain-security
description: Use when reviewing dependencies, lockfiles, build provenance, CI permissions, software bills of materials, package integrity or release artifact security.
version: 1.0.0
status: draft
---

# Software Supply-Chain Security

## Purpose
Reduce dependency, build-system and release pipeline risk without making unsupported claims that a project is vulnerability-free.

## Workflow
1. Inventory package manifests, lockfiles, direct/transitive dependencies, build actions, containers and release artifacts.
2. Preserve reproducible lockfiles; do not upgrade broad dependency ranges blindly.
3. Check package advisories, maintenance status, provenance, license compatibility and known compromise signals using authoritative sources.
4. Pin CI actions to immutable commit SHAs where practical and document the reviewed upstream version.
5. Grant workflows minimum permissions; separate untrusted pull-request validation from privileged publishing workflows.
6. Never expose secrets to untrusted fork code or execute untrusted scripts with privileged tokens.
7. Generate an SBOM in a standard format when appropriate and retain it with release artifacts.
8. Verify artifact checksums and signing provenance; distinguish unsigned, signed, attested and reproducibly built artifacts.
9. Review transitive changes and test compatibility before merging updates.
10. Record findings, severity, affected versions, mitigations and residual risk.

## Validation
Run the repository's package audit and static security checks, inspect CI permissions and action pins, validate SBOM output, and verify artifact checksums. Treat scanner output as evidence requiring triage, not proof of exploitability or safety.

## Safety
Do not publish secrets, private SBOM details or internal infrastructure metadata. Do not automatically apply breaking or destructive dependency updates to production.

## Sources
- https://docs.github.com/en/code-security/supply-chain-security
- https://owasp.org/www-project-software-component-verification-standard/
- https://slsa.dev/
