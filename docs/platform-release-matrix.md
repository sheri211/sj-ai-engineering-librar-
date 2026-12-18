# Cross-Platform Release Matrix

Use this matrix during discovery. Exact requirements vary by framework, OS version and distribution channel; verify them against current vendor documentation before release.

| Target | Typical artifact | Build environment | Release gates |
|---|---|---|---|
| Web | Static bundle or server deployment | Supported CI runner | Tests, security headers, deployment smoke test |
| Windows | MSIX, MSI or EXE | Windows runner/toolchain | Code signing where required, clean-install and upgrade test |
| macOS | DMG or PKG / signed app bundle | macOS runner | Apple signing/notarization as applicable, install/launch test |
| Android | APK for direct install; AAB for Play distribution | Android SDK runner | Release signing, target SDK, install/upgrade/device test |
| iOS | App Store Connect archive / IPA where appropriate | macOS with Xcode | Apple signing, provisioning, entitlement and TestFlight/App Store validation |

## Required reporting
For each target report: supported status, build command, runner/toolchain, artifact URL, signature status, automated tests, manual/device tests and known limitations.

## Do not overclaim
- A web build is not a Windows/macOS native installer.
- A debug APK is not a production-signed release.
- An IPA is not automatically installable by arbitrary users.
- A successful compilation does not prove runtime behavior on real hardware.
