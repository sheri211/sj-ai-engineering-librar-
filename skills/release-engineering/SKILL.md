---
name: release-engineering
description: Use when preparing versioned software releases, signed artifacts, CI/CD pipelines, app distribution, rollback, and release verification.
version: 1.0.0
status: draft
---

# Release Engineering

## Purpose
Produce traceable, reproducible releases with verified artifacts and a safe recovery path.

## Workflow
1. Confirm release scope, supported platforms, versioning policy, changelog, and known issues.
2. Verify a clean working tree and identify the exact commit being released.
3. Run required lint, typecheck, tests, security checks, and production builds.
4. Generate platform artifacts using documented toolchains and pinned dependencies.
5. Protect signing credentials in the CI secret store or secure local key storage; never commit them.
6. Record artifact hashes, build metadata, commit SHA, toolchain versions, and signing identity where applicable.
7. Test installation, upgrade over the previous version, data migration, launch, and uninstall/reinstall behavior.
8. Publish release notes with verified capabilities, limitations, and recovery instructions.

## Deliverables
Versioned artifacts, checksums, release notes, build provenance, and rollback/recovery notes.

## Validation
Download the published artifact independently, verify its hash/signature when available, install it on a clean target, and test upgrade from the supported previous version.

## Failure modes
Do not publish debug builds as production, fabricate download links, claim a build succeeded without logs, or overwrite a known-good release without a recovery plan.

## Security
Use least-privilege CI tokens, protected release branches, dependency review, secret scanning, and signed artifacts where the platform supports them.
