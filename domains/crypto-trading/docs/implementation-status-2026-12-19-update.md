# SJ Trader — historical implementation status update (2026-12-19)

> **Superseded snapshot:** This document records an earlier implementation stage and contains statements that no longer match the current code. Use [the end-to-end audit](audit-0-100-2026-12-19.md) as the current status source. The read-only Ed25519 client, Credential Manager UI and Workbench integration now exist, but are mocked-only and have not been verified against a real Nobitex account. Full reconciliation, live order routing and signed release remain incomplete.

This status reflects code committed after the initial desktop shell. A successful CI run is evidence only for tested code paths; it is not evidence of live exchange connectivity, market-data completeness, profitability or production readiness.

## Implemented and committed

### 1. Public market chart and SQLite
- A Persian RTL workbench was added at sj_trader.workbench_app.
- Public recent BTCIRT trades are polled every five seconds by a background worker.
- Raw payloads and parsed trades are persisted in SQLite with SHA-256 provenance.
- A sampled trade-price chart and public Order Book values are displayed.
- Order Book payloads are also retained locally.
- This is polling, not a guaranteed complete trade tape or a lossless WebSocket stream.

### 2. Historical BTCIRT dataset management
- SQLite schema v3 persists historical download job progress.
- HistoricalDatasetManager stores each OHLC page before requesting the next one.
- Re-running the same range resumes at the stored next page after interruption.
- Dataset manifests include coverage, missing slots, source endpoint and deterministic hash.
- The manifest remains observed_partial_stream; a gap-free response is not proof of total exchange completeness.

### 3. Backtest and Walk-Forward GUI
- The workbench runs the existing deterministic spot backtest against locally stored closed candles.
- Strategy selection includes EMA crossover, RSI, MACD, Bollinger and Breakout.
- Fee and slippage are explicit inputs.
- Walk-Forward is attempted when sufficient candles exist; gap or validation failures are shown separately while preserving the backtest result.
- No strategy ranking is published from incomplete/gapped datasets.

### 4. Paper account and RiskGuard
- Paper account remains an isolated SQLite virtual ledger with no network/order client.
- Workbench exposes Paper enable confirmation, simulated market orders and emergency stop.
- Every simulated order passes through RiskGuard.
- Risk checks include order notional, position, spread, data age and persisted UTC-day mark-to-market PnL.
- Paper starts halted; the kill switch blocks further Paper orders.
- Paper execution is not an exchange fill simulation with queue position or guaranteed real-world execution equivalence.

### 5. Private API and secure credential storage
- Windows Credential Manager storage primitives are committed.
- No authenticated API-key signing client is wired yet.
- The exact current official API-key signature/key serialization contract must be verified with official test vectors before implementation.
- No key entry form is exposed; do not enter or paste credentials into this build.

### 6. Order Manager and reconciliation
- A persistent observed-order state journal has been added.
- It validates monotonic cumulative fills and legal remote status transitions.
- A deterministic reconciliation core compares local/remote balance and order snapshots and reports critical/high differences.
- These components do not fetch private account data themselves and do not place, cancel or amend exchange orders.

### 7. Kill Switch
- The Paper order path is connected to RiskGuard.
- There is currently no live order router to guard; Live remains disabled.
- A future live path must be impossible to instantiate without the same fail-closed risk gateway and an explicit release gate.

### 8. Windows installer and signing
- PyInstaller application entry point targets the new workbench.
- Inno Setup installer definition and Windows build script are committed.
- GitHub Actions release workflow supports optional Authenticode signing when protected PFX secrets and a timestamp server are configured.
- No genuine signing certificate has been supplied or installed in this project; therefore no signed installer is claimed or published.
- The installer build has not yet been verified on a clean Windows runner.

## Current CI evidence

- Reference suite at commit 36cf6fd9ae4a9a8e8772cc3f0aad6fc12e810c36 completed successfully across Windows and Ubuntu, Python 3.11 and 3.12, including Paper daily-loss circuit-breaker and order-idempotency tests.
- The functional workbench smoke test is included in the Qt desktop CI job from commit 30c820250c69d2946423878ef307bcf2c4f823b3; all jobs in that run completed successfully.
- Order Manager and reconciliation reference tests completed successfully in CI at commit 1cce982aaf38f6eef4cc7913df092ec86796a00e. The later UI request-throttle and worker-shutdown changes are covered by the still-running CI run at the time of this update.

## Remaining release blockers

1. Verify and implement official Nobitex API-key signing using official current documentation and test vectors.
2. Connect a GET-only authenticated adapter for profile, balances, open orders, order status and trade history.
3. Validate source network eligibility and any exchange IP restrictions without proxy/VPN circumvention.
4. Integrate the remote snapshots with OrderManager and Reconciliation, with a hard halt on any unexplained difference.
5. Add independent order-event/fill reconciliation tests and a long-duration Paper soak test.
6. Build and smoke-test the installer on a clean Windows runner.
7. Obtain an organization-controlled Authenticode code-signing certificate, configure protected release secrets and verify the signed artifact.
8. Keep live trading disabled until all above gates pass and the user explicitly approves a separate release.
