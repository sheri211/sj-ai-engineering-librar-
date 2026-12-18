# Windows packaging

The reference build script creates an **unsigned PyInstaller application bundle**.

From the repository root in PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\domains\crypto-trading\reference-implementation\scripts\build_windows.ps1
```

Output: `domains/crypto-trading/reference-implementation/dist/SJTrader/`.

This is not yet a signed installer. An Inno Setup installer can be layered over the bundle after GUI/data workflows pass release acceptance. Code signing requires a genuine organization-controlled Authenticode certificate (PFX or hardware-backed key), timestamp service, protected CI secret and signature verification with `signtool verify /pa /v`. Never commit certificates, private keys or passwords. Do not disable SmartScreen or instruct users to bypass Windows security warnings.

A production release remains blocked until the application is built and smoke-tested on a clean Windows runner, the installer is signed, the signature chain/timestamp is verified, and the published SHA-256 is independently checked.
