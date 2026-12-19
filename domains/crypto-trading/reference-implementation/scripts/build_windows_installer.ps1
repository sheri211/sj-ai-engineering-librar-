$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $PSScriptRoot
$Packaging = Join-Path (Split-Path -Parent $Here) "packaging\windows"
& (Join-Path $PSScriptRoot "build_windows.ps1")
if ($LASTEXITCODE -ne 0) { throw "Application bundle build failed." }
$Iscc = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if (-not $Iscc) {
    $Candidates = @(
        "$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    $IsccPath = $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
} else { $IsccPath = $Iscc.Source }
if (-not $IsccPath) { throw "Inno Setup 6 ISCC.exe not found. Install Inno Setup 6 first." }
& $IsccPath (Join-Path $Packaging "SJTrader.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed." }
$Installer = Join-Path $Packaging "Output\SJTrader-Setup-0.2.0.exe"
if (-not (Test-Path $Installer)) { throw "Installer output missing." }
Get-FileHash -Algorithm SHA256 -LiteralPath $Installer
Write-Warning "Installer is unsigned unless a separately verified Authenticode signing step has been completed."
