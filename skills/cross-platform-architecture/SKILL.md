---
name: cross-platform-architecture
description: Use when selecting architecture and implementation strategy for products targeting web, Windows, macOS, Android, and iOS.
version: 1.0.0
status: draft
---

# Cross-Platform Architecture

## Purpose
Choose a maintainable platform strategy based on product requirements, native capabilities, team constraints and release realities.

## Workflow
1. Build a platform capability matrix: required features, hardware access, background execution, offline support, accessibility, distribution and minimum OS versions.
2. Compare viable approaches (native, shared UI, web/PWA, desktop shell, or hybrid) against the matrix.
3. Identify native-only features such as Bluetooth/USB/serial, secure enclave/keystore, push, background services, camera, file access and platform signing.
4. Separate shared domain logic from platform adapters and presentation where appropriate.
5. Define platform-specific persistence, permissions, deep links, notifications, update and backup behavior.
6. Document build machines, SDKs, certificates, app-store accounts and signing constraints.
7. Prototype the riskiest native integration before committing to a broad architecture.
8. Maintain a support matrix and test each platform independently.

## Platform truth
- Windows installers and macOS packages require platform-specific packaging and signing decisions.
- iOS distribution requires Apple tooling, signing and an appropriate distribution channel; a generated IPA alone does not guarantee public installability.
- Android APK/AAB artifacts require a reproducible Android build and signing configuration.
- A PWA is not equivalent to a native application where native APIs or store distribution are required.

## Deliverables
Decision record, platform capability matrix, module boundaries, adapter contracts, build prerequisites and per-platform acceptance criteria.

## Validation
Demonstrate the riskiest platform capability with a real device/emulator or a reproducible integration test. Confirm each claimed artifact was produced by the actual build pipeline.

## Failure modes
Do not promise every platform from a single codebase without evidence. Do not label an unbuilt target as supported.
