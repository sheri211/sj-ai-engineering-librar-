# Cross-Platform Delivery Matrix

This matrix is a planning and verification contract, not a promise that every product can use one codebase or build environment.

| Target | Typical artifact | Required verification | Common external dependency |
|---|---|---|---|
| Windows | MSIX, MSI, EXE, or portable archive | Clean install, launch, upgrade, uninstall | Windows build/signing environment for some formats |
| macOS | DMG or PKG | Install, launch, permissions, upgrade | macOS/Xcode; Developer ID signing and notarization when distributing broadly |
| Android | APK for direct install; AAB for Play | Install on device/emulator, launch, permissions, upgrade | Android SDK; signing key; Play Console for store release |
| iOS | Device IPA or App Store archive | Signed device build, install/TestFlight or store validation | macOS/Xcode, Apple Developer membership, certificates/profiles |
| Web | Static/server production build | Production build, route checks, browser smoke tests, deployment health | Hosting account/domain only when deployment is requested |

## Selection rules
1. Choose architecture based on product requirements, not a desire to force identical technology everywhere.
2. State platform-specific feature gaps and native integration constraints.
3. Separate compilation, signing, installation, store validation, and public release as different milestones.
4. A simulator-only iOS build does not count as a device-ready iOS artifact.
5. Do not call a build production-ready until tests and installation/runtime checks have passed.

## Handover evidence
For every artifact record platform, format, version, source commit, toolchain, build job URL, SHA-256, signing status, installation test, and known limitations. If an artifact cannot be produced, record the precise blocker and a reproducible next step.
