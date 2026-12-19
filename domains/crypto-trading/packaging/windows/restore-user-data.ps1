param(
    [Parameter(Mandatory=$true)][string]$BackupPath,
    [string]$DataDirectory = (Join-Path $env:APPDATA "SJTrader")
)
$ErrorActionPreference = "Stop"
if (Get-Process -Name "SJTrader" -ErrorAction SilentlyContinue) { throw "Close SJ Trader completely before running this data operation." }
$manifestPath = Join-Path $BackupPath "manifest.json"
if (-not (Test-Path -LiteralPath $manifestPath)) { throw "Backup manifest missing." }
$manifest = @(Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json)
$backupRoot = [IO.Path]::GetFullPath($BackupPath).TrimEnd('\') + '\'
$seen = @{}
foreach ($item in $manifest) {
    if (-not ($item.Path -is [string]) -or [string]::IsNullOrWhiteSpace($item.Path) -or
        [IO.Path]::IsPathRooted($item.Path) -or $item.Path.Split('\','/') -contains '..') {
        throw "Backup manifest contains an unsafe relative path."
    }
    if ($item.SHA256 -notmatch '^[A-Fa-f0-9]{64}if (Test-Path -LiteralPath $DataDirectory) {
    $safety = "$DataDirectory.pre-restore-$(Get-Date -Format yyyyMMdd-HHmmss)"
    Copy-Item -LiteralPath $DataDirectory -Destination $safety -Recurse
    Write-Host "Current data preserved at: $safety"
}
New-Item -ItemType Directory -Force -Path $DataDirectory | Out-Null
foreach ($item in $manifest) {
    $relative = $item.Path.Replace('/', '\\')
    $target = Join-Path $DataDirectory $relative
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    Copy-Item -LiteralPath (Join-Path $BackupPath $relative) -Destination $target -Force
}
Write-Host "Restore completed. Reopen SJ Trader and verify data before deleting the safety copy."
 -or
        $item.Length -isnot [long] -and $item.Length -isnot [int] -or $item.Length -lt 0) {
        throw "Backup manifest contains an invalid hash or file length."
    }
    $relative = $item.Path.Replace('/', '\')
    if ($seen.ContainsKey($relative)) { throw "Backup manifest contains duplicate paths." }
    $seen[$relative] = $true
    $source = [IO.Path]::GetFullPath((Join-Path $BackupPath $relative))
    if (-not $source.StartsWith($backupRoot, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Backup manifest path escapes the backup directory."
    }
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Backup file missing: $relative" }
    $actual = Get-FileHash -Algorithm SHA256 -LiteralPath $source
    if ($actual.Hash -ne $item.SHA256) { throw "Backup hash mismatch: $relative" }
    if ((Get-Item -LiteralPath $source).Length -ne $item.Length) { throw "Backup length mismatch: $relative" }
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
