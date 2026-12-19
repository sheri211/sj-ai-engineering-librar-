# SJ Trader Windows release

## Build locally

From the repository root in PowerShell:

Set-ExecutionPolicy -Scope Process Bypass
choco install innosetup --yes
& .\domains\crypto-trading\reference-implementation\scripts\build_windows_installer.ps1

The installer output is written to domains/crypto-trading/packaging/windows/Output/SJTrader-Setup-0.2.0.exe.

## Authenticode signing

A genuine Authenticode code-signing certificate with a private key is required. The Windows release workflow can sign only when these protected GitHub repository secrets are configured:
- WINDOWS_SIGNING_PFX_BASE64
- WINDOWS_SIGNING_PFX_PASSWORD

Set repository variable WINDOWS_TIMESTAMP_SERVER to an approved RFC 3161 timestamp endpoint. Protect access to these secrets and restrict who can run release workflows. The workflow imports the certificate into the ephemeral Windows runner's CurrentUser store, signs with SHA-256, verifies using signtool verify /pa /v and publishes a SHA-256 manifest.

Without the certificate secrets, the artifact is explicitly unsigned. Do not distribute it as a trusted signed release or ask users to bypass SmartScreen.

## Important status

The packaging workflow does not prove that the private Nobitex API is integrated, that live trading is safe, or that performance is profitable. Live trading remains disabled.


## Upgrade, backup and recovery

The stable Inno Setup AppId supports in-place upgrades. On Windows, Qt AppDataLocation for the configured application name SJTrader is normally %APPDATA%\\SJTrader. The installer prompts before closing the running application and does not own or delete that user-data directory. Use the scripts in packaging/windows to make a pre-upgrade backup and restore a SHA-256-verified copy. Close SJ Trader before file-level backup/restore; the scripts abort if the desktop process is still running.

GitHub Actions now installs the generated installer, runs an in-place upgrade, verifies a user-data sentinel survives, uninstalls the application, and verifies that the user-data directory remains. This is an installer lifecycle smoke test, not a full real-database recovery test.

The artifact remains unsigned unless protected signing secrets and a genuine certificate are configured. A Windows installer build and CI smoke test do not establish production trust or account API eligibility.
