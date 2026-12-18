# SJ Trader Windows release

## Build locally

From the repository root in PowerShell:

Set-ExecutionPolicy -Scope Process Bypass
choco install innosetup --yes
& .\domains\crypto-trading\reference-implementation\scripts\build_windows_installer.ps1

The installer output is written to domains/crypto-trading/packaging/windows/Output/SJTrader-Setup-0.1.0.exe.

## Authenticode signing

A genuine Authenticode code-signing certificate with a private key is required. The Windows release workflow can sign only when these protected GitHub repository secrets are configured:
- WINDOWS_SIGNING_PFX_BASE64
- WINDOWS_SIGNING_PFX_PASSWORD

Set repository variable WINDOWS_TIMESTAMP_SERVER to an approved RFC 3161 timestamp endpoint. Protect access to these secrets and restrict who can run release workflows. The workflow imports the certificate into the ephemeral Windows runner's CurrentUser store, signs with SHA-256, verifies using signtool verify /pa /v and publishes a SHA-256 manifest.

Without the certificate secrets, the artifact is explicitly unsigned. Do not distribute it as a trusted signed release or ask users to bypass SmartScreen.

## Important status

The packaging workflow does not prove that the private Nobitex API is integrated, that live trading is safe, or that performance is profitable. Live trading remains disabled.
