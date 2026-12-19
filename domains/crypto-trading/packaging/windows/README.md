# Windows packaging and data safety

The reference build script creates an unsigned PyInstaller application bundle. The Inno Setup script creates an unsigned installer. Neither is a trusted production release until a genuine Authenticode signature and clean-machine acceptance checks have passed.

## Build

From repository root in PowerShell:

    .\domains\crypto-trading\reference-implementation\scripts\build_windows_installer.ps1

Requires Python 3.12 and Inno Setup 6. Output installer is written under packaging/windows/Output. Verify the SHA-256 printed by the build and keep it with the release record.

## Upgrade and user data

The Inno Setup AppId is stable across versions. Reinstalling a newer build over the existing installation upgrades the application files. User research databases and model snapshots are stored separately under the current Windows user's Qt AppDataLocation (normally under %APPDATA%\SJ\SJTrader) and are not installer payload files. The installer must never delete that user-data directory during upgrade or uninstall.

Close SJ Trader before making a backup or restoring. From repository root:

    .\domains\crypto-trading\packaging\windows\backup-user-data.ps1

Restore a selected verified backup:

    .\domains\crypto-trading\packaging\windows\restore-user-data.ps1 -BackupPath "$env:USERPROFILE\Documents\SJTrader-Backups\SJTrader-YYYYMMDD-HHMMSS"

The restore script verifies every file's SHA-256 and length and preserves the current data directory before overwriting. The backup script is a file-level copy, not a transactional SQLite online backup; close the app first and retain SQLite WAL/SHM files if present.

## Signing

Signing requires a genuine organization-controlled Authenticode certificate, timestamp service, protected signing key, and signature verification with signtool. Never commit certificates, private keys or passwords. Do not disable SmartScreen or instruct users to bypass Windows security warnings.

## Release acceptance still required

- Clean Windows 10/11 VM install, launch, upgrade, rollback, uninstall and reinstall tests.
- Verify user databases and model snapshots survive upgrade and uninstall.
- Backup/restore test with real sample databases and integrity_check.
- Authenticode signature chain and timestamp verification.
- Reproducible artifact hash and published release manifest.
- Windows Defender/SmartScreen reputation and security review.

No signed production installer is claimed by this repository until those checks have passed.
