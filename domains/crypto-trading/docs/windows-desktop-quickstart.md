# SJ Trader Windows Desktop Quick Start

## Current scope

The initial Persian RTL desktop shell is available as a read-only application. It includes:
- Overview and explicit Research mode / Live disabled state.
- Market, strategy, backtest, risk, orders, logs and settings status pages.
- A searchable catalog page that loads all 100 skill documents from the packaged Python distribution.
- No fabricated BTCIRT price, account balance, order history or simulated success state.

This is not yet a production trading terminal. Private Nobitex account access, live market refresh in the desktop shell, paper execution, order management, secure credential storage integration and signed installer are still pending.

## Requirements

- Windows 10/11 x64.
- Python 3.12 available through the Windows Python Launcher (`py -3.12`).
- Internet access for the initial Python dependency installation.

## Run

From the repository root in PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\domains\crypto-trading\reference-implementation\scripts\run_sj_trader.ps1
```

The launcher creates a local `.venv`, installs the package and optional PySide6 desktop dependency, then starts the application. It does not request an API key and does not connect to private account endpoints.

## Verification

- The application title should be `SJ Trader`.
- The sidebar should show Persian navigation and the skill library.
- The skill library should display 100 entries with `DRAFT` status.
- The Market page has a manual public BTCIRT order-book refresh; it requires no API key, enforces at least two seconds between requests and shows data age/stale warnings.
- Private account and order pages remain unavailable until their separate adapters are implemented.
- Orders page must not expose a live order button in this build.

## Security

Never paste API keys, passwords or OTP codes into the app source, GitHub, logs or ChatGPT. Live trading remains disabled. No leverage, futures, margin, shorting, borrowing, withdrawal or transfer is supported.
