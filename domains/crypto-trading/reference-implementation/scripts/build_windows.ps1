$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { py -3.12 -m venv .venv; if ($LASTEXITCODE -ne 0) { throw "venv creation failed" } }
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }
& $Python -m pip install -e ".[desktop]" pyinstaller
if ($LASTEXITCODE -ne 0) { throw "dependency installation failed" }
& $Python -m PyInstaller --noconfirm --clean --windowed --name SJTrader --collect-all shiboken6 --collect-data sj_trader --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick --exclude-module PySide6.QtQuickControls2 desktop_app_entry.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
Write-Host "Unsigned application bundle: $Root\dist\SJTrader"
Write-Warning "This output is NOT code-signed and is not an installer. Do not distribute as a trusted production release."
