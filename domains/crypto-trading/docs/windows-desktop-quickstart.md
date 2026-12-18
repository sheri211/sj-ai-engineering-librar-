# SJ Trader Windows Desktop Quick Start

## Current functional scope

The Windows workbench now contains:
- Public BTCIRT recent-trade polling with a sampled-price chart and raw/normalized SQLite persistence.
- Public BTCIRT Order Book refresh for price, bid and ask display.
- Historical OHLC dataset manager with page-by-page persistence and resume state.
- Dataset manifests with coverage, gap ranges and provenance hash. Data is still labelled observed_partial_stream; it is not certified complete.
- GUI Backtest and Walk-Forward execution on locally stored closed candles.
- Independent SQLite Paper account, simulated fills, fee calculation, market-depth checks and a RiskGuard gate.
- Manual Paper kill switch; Paper starts halted and requires operator confirmation.
- 100-skill catalog remains available in the legacy desktop shell.

The workbench does not send exchange orders. Private API authentication, remote Order Manager and account reconciliation are not yet enabled. The installer workflow is prepared but not yet verified as a signed release.

## Requirements

- Windows 10/11 x64.
- Python 3.12 available through the Windows Python Launcher (py -3.12).
- Internet access for dependency installation and public market data.
- Inno Setup 6 only if building the installer locally.

## Run

From the repository root in PowerShell, run:

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\domains\crypto-trading\reference-implementation\scripts\run_sj_trader.ps1

The launcher creates .venv, installs the desktop dependencies and starts sj_trader.workbench_app.

## Data and research workflow

1. Open بازار زنده. Public trades are polled every five seconds and stored locally. The chart is sampled and does not guarantee a complete trade tape.
2. Open تاریخچه BTCIRT. Select resolution and Unix-second range, then start/resume. Each page is stored before the next page is requested.
3. Open Backtest / Walk-Forward. Select a resolution and strategy, set virtual capital, fee, slippage and BTC quantity, then run against local closed candles.
4. Review fills, rejected signals, return, drawdown, Walk-Forward fold count, manifest completeness and gaps. Do not rank strategies using incomplete or gapped datasets.
5. Open Paper و ریسک. Enable Paper only after explicit confirmation. Obtain a current Order Book in the market tab before submitting a simulated order. The emergency stop blocks subsequent Paper orders.

## Security and release

- Do not paste API keys, passwords or OTP codes into Git, logs or ChatGPT.
- Windows Credential Manager storage primitives exist, but the authenticated API client is not yet integrated.
- No live order route exists in the workbench. Live remains disabled.
- No margin, leverage, futures, shorting, borrowing, withdrawal or transfer is supported.
- Installer build script: domains/crypto-trading/reference-implementation/scripts/build_windows_installer.ps1.
- Installer signing requires a genuine code-signing certificate and timestamp service. Without these, the output is unsigned and must not be presented as a trusted release.
