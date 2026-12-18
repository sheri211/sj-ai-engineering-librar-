---
name: react-native-expo
description: Use when building, debugging, testing, or releasing React Native applications with Expo and Expo Router.
version: 1.0.0
status: draft
---

# React Native and Expo Engineering

## Purpose
Build reliable cross-platform mobile applications using the repository's installed Expo SDK and React Native versions.

## When to use
Use for Expo projects, navigation, native modules, permissions, EAS configuration, app icons, deep links, and Android or iOS build failures.

## Workflow
1. Inspect `package.json`, lockfile, app config, Expo SDK, React Native version, router layout, and native dependencies.
2. Confirm whether the project uses managed Expo, prebuild, or a maintained native directory; do not assume.
3. Reproduce the issue on the target platform and capture the exact error.
4. Check package compatibility against the installed Expo SDK before adding or upgrading dependencies.
5. Keep platform-specific behavior explicit. Handle permission denial, unavailable hardware, offline state, and lifecycle changes.
6. For native features, identify the actual module, required config plugin, platform permissions, and build path.
7. Test navigation, cold start, background/foreground transitions, and error states.
8. Produce release builds only after signing, package identity, versioning, and installation upgrade behavior are checked.

## Deliverables
A minimal implementation, platform/configuration notes, tests, and exact build/install verification steps.

## Validation
Run the project's lint, typecheck, tests, and Expo diagnostics where configured. Verify Android and iOS separately when both are claimed. Confirm the installed artifact's package identifier and version.

## Failure modes
Do not claim a browser preview proves native behavior. Do not mix incompatible native package versions or silently delete native project changes. Diagnose package-signature and application-ID conflicts instead of suggesting random uninstall steps.

## Security
Request only necessary permissions. Keep signing keys and service credentials out of source control. Validate deep-link inputs and avoid exposing sensitive data in logs.
