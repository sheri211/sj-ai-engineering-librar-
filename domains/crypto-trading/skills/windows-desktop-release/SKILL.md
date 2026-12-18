---
name: windows-desktop-release
description: Package, sign, update and release the SJ Trader Windows desktop application with reproducible builds and rollback.
version: 1.0.0
status: draft
---
# Windows Desktop Release

## Purpose
Define a secure and reproducible Windows-first release process for a Persian RTL desktop trading application.

## Workflow
1. Pin Python/runtime and dependency versions; generate an SBOM and lockfile.
2. Build in a clean CI environment and record source commit, toolchain and artifact hashes.
3. Sign distributables with a protected code-signing key when available; never store signing secrets in source control.
4. Verify installer integrity, upgrade path, uninstall behavior and data-preservation policy.
5. Store user data and encrypted credentials outside the installation directory.
6. Use authenticated update metadata and verify signatures before applying updates.
7. Provide rollback and recovery instructions for interrupted updates.
8. Test Windows Defender/SmartScreen behavior and least-privilege installation.
9. Release only after Windows tests, security scans and explicit release approval.

## Validation
- Rebuilds from the same commit are compared for reproducibility where toolchain permits.
- Tampered artifacts and unsigned update metadata are rejected.
- Upgrade/rollback tests preserve user data and do not expose secrets.
- Release notes state limitations and never claim unsupported live functionality.
