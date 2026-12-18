---
name: supply-chain-security
description: Secure SJ Trader dependencies, build inputs, CI workflows, provenance and release artifacts against supply-chain compromise.
version: 1.0.0
status: draft
---
# Software Supply Chain Security

## Purpose
Reduce dependency, build, workflow and artifact risks in a Windows desktop financial application.

## Workflow
1. Pin direct and transitive dependencies with hashes where supported.
2. Generate an SBOM for each release and record package licenses.
3. Scan dependencies for known vulnerabilities and define severity-based remediation deadlines.
4. Review package ownership, maintenance health, release provenance and typosquatting risk before adoption.
5. Pin CI actions to immutable commit SHAs for production workflows.
6. Apply least-privilege workflow permissions and protect release signing credentials.
7. Build from reviewed commits in clean environments and attest artifact provenance.
8. Verify installer/update signatures and retain release hashes.
9. Review license compatibility before copying or linking third-party code.

## Validation
- CI fails on unapproved critical vulnerabilities and disallowed licenses according to policy.
- Secret scanning and dependency scanning run on pull requests.
- Tampered dependency or artifact fixtures are rejected.
- Release provenance maps each artifact to a commit and build workflow.


This skill grants no order authority and cannot enable live trading.
