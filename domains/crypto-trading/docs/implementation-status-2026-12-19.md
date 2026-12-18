# SJ Trader — implementation status (2026-12-19)

This document distinguishes code that exists from release-ready integration. A successful CI run is not proof of exchange access, profitability, or production readiness.

## Verified baseline
- Latest desktop/skill Markdown CI run before this milestone: `50382957504`, conclusion `success`.
- Public Nobitex market adapter and historical OHLC adapter are read-only.
- Historical fetcher enforces bounded 500-candle pages, rate spacing, Decimal parsing and provenance output. Dataset completeness is not assumed.
- Existing backtest and walk-forward engines are reference modules; the desktop page has not yet been connected to them.
- No authenticated account API, real order endpoint, withdrawals or transfers are present.

## New isolated components
- `sj_trader.paper.PaperTradingEngine`: independent SQLite paper ledger; sweeps supplied order-book depth, applies fee, enforces available quote/base, rejects stale books and insufficient depth, idempotent client IDs, persists fills and balances. It has no network client and cannot send an exchange order.
- `sj_trader.risk.RiskGuard`: starts halted, supports explicit operator-confirmed reset, position/notional/spread/data-age/daily-loss checks and an emergency stop.
- Unit tests cover the above. Paper balances are virtual and must never be confused with exchange balances.

## Requested milestone status
1. Live feed + chart UI: **partial** — manual public order-book refresh exists; streaming chart and candle aggregation UI remain.
2. Historical BTCIRT dataset management: **partial** — read-only paginated fetch and local storage primitives exist; desktop dataset manager, resumable coverage repair and completeness verification remain.
3. GUI backtest: **not integrated** — backtest engine exists; GUI execution, parameter form, result visualization and manifest gate remain.
4. Independent paper trading: **engine implemented, GUI integration pending** — no network path exists in the engine.
5. Private Nobitex API + secure key storage: **not implemented** — no credentials should be supplied yet. API permissions, account endpoints, signing, Windows Credential Manager/DPAPI and security review are blockers.
6. Orders, balances, fees and reconciliation: **not implemented for exchange** — paper ledger tracks virtual balances/fills only. Exchange order lifecycle and reconciliation require verified official endpoint contracts and private read-only integration first.
7. Risk and kill switch: **core guard implemented, not connected to any order router** — live trading remains disabled.
8. Windows installer and signing: **not released** — installer build/signing requires a Windows release runner and an organization-controlled code-signing certificate. Never claim an unsigned package is signed.

## Release gates
- Verify official Nobitex private API contracts and account permission model.
- Implement secure secret storage; never persist API secrets in SQLite, settings, logs, Git, crash dumps or chat.
- Build a private read-only account adapter and reconcile balances/open orders before any execution capability.
- Add GUI tests for dataset/backtest/paper workflows, including failure and stale-data paths.
- Perform threat modeling, dependency/license audit, reproducible Windows build, installer smoke tests and signing verification.
- Keep live disabled until separately reviewed, explicitly approved and tested. No performance target or win rate is guaranteed.
