param(
    [Parameter(Mandatory=$true)][string]$BackupPath,
    [string]$DataDirectory = (Join-Path $env:APPDATA "SJ\SJTrader")
)
$ErrorActionPreference = "Stop"
if (Get-Process -Name "SJTrader" -ErrorAction SilentlyContinue) { throw "Close SJ Trader completely before running this data operation." }
$manifestPath = Join-Path $BackupPath "manifest.json"
if (-not (Test-Path -LiteralPath $manifestPath)) { throw "Backup manifest missing." }
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
foreach ($item in $manifest) {
    $source = Join-Path $BackupPath $item.Path
    if (-not (Test-Path -LiteralPath $source)) { throw "Backup file missing: $($item.Path)" }
    $actual = Get-FileHash -Algorithm SHA256 -LiteralPath $source
    if ($actual.Hash -ne $item.SHA256) { throw "Backup hash mismatch: $($item.Path)" }
    if ((Get-Item -LiteralPath $source).Length -ne $item.Length) { throw "Backup length mismatch: $($item.Path)" }
}
if (Test-Path -LiteralPath $DataDirectory) {
    $safety = "$DataDirectory.pre-restore-$(Get-Date -Format yyyyMMdd-HHmmss)"
    Copy-Item -LiteralPath $DataDirectory -Destination $safety -Recurse
    Write-Host "Current data preserved at: $safety"
}
New-Item -ItemType Directory -Force -Path $DataDirectory | Out-Null
foreach ($item in $manifest) {
    $target = Join-Path $DataDirectory $item.Path
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    Copy-Item -LiteralPath (Join-Path $BackupPath $item.Path) -Destination $target -Force
}
Write-Host "Restore completed. Reopen SJ Trader and verify data before deleting the safety copy."
