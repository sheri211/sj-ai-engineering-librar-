[CmdletBinding()]
param(
    [string]$Database = "data/nobitex_market.sqlite3",
    [int]$Years = 2,
    [string]$Python = "py"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "== SJ Trader: Nobitex BTCIRT read-only research pipeline ==" -ForegroundColor Cyan
Write-Host "Database: $((Join-Path $Root $Database))"
Write-Host "Range: approximately $Years years; resolution: 1 hour"
Write-Host "This downloads public OHLC only. It cannot place orders."

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & $Python -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create Python 3.11 virtual environment." }
}
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $VenvPython -m pip install -e .
if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }

$IntervalSeconds = 3600
$NowSeconds = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$ToSeconds = [int64]([math]::Floor($NowSeconds / $IntervalSeconds) * $IntervalSeconds)
$FromSeconds = [int64]([math]::Floor(([DateTimeOffset]::UtcNow.AddYears(-$Years).ToUnixTimeSeconds()) / $IntervalSeconds) * $IntervalSeconds)
$FromMs = $FromSeconds * 1000
$ToMs = $ToSeconds * 1000

Write-Host "Downloading official Nobitex BTCIRT 1h OHLC history..."
& $VenvPython "scripts\backfill_nobitex_btcirt.py" --from $FromSeconds --to $ToSeconds --resolution 60 --database $Database --max-pages 100
if ($LASTEXITCODE -ne 0) { throw "Backfill failed or pagination did not prove completion. Do not run ranking on an incomplete download." }

Write-Host "Running out-of-sample strategy ranking against the downloaded SQLite dataset..."
& $VenvPython "scripts\run_nobitex_btcirt_research.py" --database $Database --from-ms $FromMs --to-ms $ToMs --interval-ms 3600000 --initial-irt 1000000 --quantity-btc 0.00005 --training-bars 500 --test-bars 168 --step-bars 168 --minimum-coverage 0.95 --output "reports\btcirt_strategy_ranking"
if ($LASTEXITCODE -ne 0) { throw "Research failed. Review data coverage and gap diagnostics." }

Write-Host ""
Write-Host "Pipeline finished. Reports:" -ForegroundColor Green
Write-Host (Join-Path $Root "reports\btcirt_strategy_ranking.json")
Write-Host (Join-Path $Root "reports\btcirt_strategy_ranking.csv")
Write-Host "Review completeness, coverage, gaps, rejections and eligibility before interpreting ranks."
