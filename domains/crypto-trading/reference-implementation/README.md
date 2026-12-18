# SJ Trader Safety Reference

A small, exchange-independent Python reference package for financial Decimal validation, fail-closed pre-trade checks and order lifecycle transitions.

## Scope and limitations
- No network calls, Nobitex authentication, API Key handling, database, scheduler, UI or live execution.
- It is not a trading bot and cannot place orders.
- Risk checks are a starting point for unit testing, not a complete production risk engine. In particular, sell-side asset inventory, reserved balances, market impact, order-book depth, persistence/idempotency and exchange reconciliation must be implemented before paper/live integration.
- Market rules and limits must come from verified configuration/API metadata, never guessed production defaults.

## Run tests on Windows PowerShell
From the repository root:

```powershell
cd .\domains\crypto-trading\reference-implementation
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -v
```

Expected: 11 tests pass. No API key is needed.
