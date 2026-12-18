$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12 virtual environment creation failed." }
}

& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }

& $Python -m pip install -e ".[desktop]"
if ($LASTEXITCODE -ne 0) { throw "SJ Trader desktop dependencies installation failed." }

& $Python -m sj_trader.workbench_app
if ($LASTEXITCODE -ne 0) { throw "SJ Trader desktop application exited with an error." }
