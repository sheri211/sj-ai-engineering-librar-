param(
    [Parameter(Mandatory=$true)][string]$BackupPath,
    [string]$DataDirectory = (Join-Path $env:APPDATA "SJTrader")
)
$ErrorActionPreference = "Stop"
if (Get-Process -Name "SJTrader" -ErrorAction SilentlyContinue) {
    throw "Close SJ Trader completely before running this data operation."
}

$manifestPath = Join-Path $BackupPath "manifest.json"
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw "Backup manifest missing." }
$manifest = @(Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json)
if ($manifest.Count -lt 1) { throw "Backup manifest is empty." }

$backupRoot = [IO.Path]::GetFullPath($BackupPath).TrimEnd('\') + '\'
$seen = @{}
$validated = @()
foreach ($item in $manifest) {
    $relativePath = [string]$item.Path
    $hash = [string]$item.SHA256
    if ([string]::IsNullOrWhiteSpace($relativePath) -or [IO.Path]::IsPathRooted($relativePath)) {
        throw "Backup manifest contains an unsafe relative path."
    }
    $segments = $relativePath -split '[\\/]'
    if (($segments -contains '..') -or ($segments -contains '.')) {
        throw "Backup manifest contains an unsafe path segment."
    }
    if ($hash -notmatch '^[A-Fa-f0-9]{64}$') { throw "Backup manifest contains an invalid SHA-256 hash." }
    [long]$length = 0
    if (-not [long]::TryParse([string]$item.Length, [ref]$length) -or $length -lt 0) {
        throw "Backup manifest contains an invalid file length."
    }
    $relative = $relativePath.Replace('/', '\')
    if ($seen.ContainsKey($relative)) { throw "Backup manifest contains duplicate paths." }
    $seen[$relative] = $true

    $source = [IO.Path]::GetFullPath((Join-Path $BackupPath $relative))
    if (-not $source.StartsWith($backupRoot, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Backup manifest path escapes the backup directory."
    }
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Backup file missing: $relative" }
    $actual = Get-FileHash -Algorithm SHA256 -LiteralPath $source
    if ($actual.Hash -ne $hash) { throw "Backup hash mismatch: $relative" }
    if ((Get-Item -LiteralPath $source).Length -ne $length) { throw "Backup length mismatch: $relative" }
    $validated += [pscustomobject]@{ RelativePath = $relative; SourcePath = $source }
}

if (Test-Path -LiteralPath $DataDirectory) {
    $safety = "$DataDirectory.pre-restore-$(Get-Date -Format yyyyMMdd-HHmmss)"
    Copy-Item -LiteralPath $DataDirectory -Destination $safety -Recurse
    Write-Host "Current data preserved at: $safety"
}
New-Item -ItemType Directory -Force -Path $DataDirectory | Out-Null
foreach ($item in $validated) {
    $target = Join-Path $DataDirectory $item.RelativePath
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    Copy-Item -LiteralPath $item.SourcePath -Destination $target -Force
}
Write-Host "Restore completed. Reopen SJ Trader and verify data before deleting the safety copy."
