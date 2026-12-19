param(
    [string]$DataDirectory = (Join-Path $env:APPDATA "SJ\SJTrader"),
    [string]$BackupDirectory = (Join-Path $env:USERPROFILE "Documents\SJTrader-Backups")
)
$ErrorActionPreference = "Stop"
if (Get-Process -Name "SJTrader" -ErrorAction SilentlyContinue) { throw "Close SJ Trader completely before running this data operation." }
if (-not (Test-Path -LiteralPath $DataDirectory)) { throw "SJ Trader data directory not found: $DataDirectory" }
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$destination = Join-Path $BackupDirectory "SJTrader-$stamp"
New-Item -ItemType Directory -Force -Path $destination | Out-Null
$files = Get-ChildItem -LiteralPath $DataDirectory -File -Recurse
foreach ($file in $files) {
    $relative = $file.FullName.Substring($DataDirectory.TrimEnd('\').Length).TrimStart('\')
    $target = Join-Path $destination $relative
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    Copy-Item -LiteralPath $file.FullName -Destination $target
}
$manifest = foreach ($file in Get-ChildItem -LiteralPath $destination -File -Recurse) {
    [pscustomobject]@{
        Path = $file.FullName.Substring($destination.TrimEnd('\').Length).TrimStart('\')
        Length = $file.Length
        SHA256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash
    }
}
$manifest | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $destination "manifest.json") -Encoding UTF8
Write-Host "Backup created: $destination"
Write-Warning "Close SJ Trader before backup. This file copy is not an online SQLite backup."
