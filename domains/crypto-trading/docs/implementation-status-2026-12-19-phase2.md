# SJ Trader — implementation phase 2 status (2026-12-19)

This report records the code changes made for the six requested workstreams. It separates code implementation from external validation. Passing unit tests does not establish a successful exchange account connection, complete market data, profitability, or production readiness.

## 1. Meta-Agent evidence provenance and correlated-source control

Implemented:
- AgentEvidence now requires explicit provenance verification, a non-empty independence group, and an evidence fingerprint before a vote can be accepted.
- Defaults are fail-closed: evidence created without those fields is unverified and abstains.
- Only one specialist vote may be counted for an independence group. If two specialists use the same group, all votes in that group are excluded rather than selecting one arbitrarily.
- Reused fingerprints across different source groups are rejected.
- Independence-group IDs must also be present in an explicit Meta-Agent trust allowlist. The Workbench currently has an empty allowlist, so it abstains rather than trusting caller-supplied group names.
- News pipeline evidence can become provenance-verified only when its accepted URLs belong to story lineages with at least two verified independent publisher/wire groups. The fingerprint is derived from the exact accepted canonical URLs.
- ML and Order Flow adapters accept explicit provenance metadata but do not manufacture it. Order Flow remains neutral while the exchange's public trade-side semantics remain unverified.

Commits:
- 3c1677b0f4bae7191463e71fe9830b385a139ae3
- 6df991115de2c63abadbd29d37565c7709777ada
- 271b4fb11346def28b10870bca1eb146c70b159f
- 2ed0c51ecb97472afdb3c40abd4bb208945dd90a
- 58f542838d60ba67c84ab2d44a041013b645a585
- 61e0e4d20dd1d7e91ccbda237fdbfaa00d8aef34
- 28aed320c58bf3c9063cc622db537e3513fa78b7
- 5d73573451ed602b2afc27ea84cdd2aa88d7f90e
- c41535247b181b079b5868e4b1698b3fb67a5a6f
- 356169671ac22b7309ef4daec2d87346b05918da
- c4fa564f3135cac0634a9cba4e34b52b77eda83d

Limitations:
- Publisher ownership/editorial independence entries remain unverified by default. The news agent therefore normally abstains until the registry is populated with evidence.
- Model weights are not statistically calibrated from independent out-of-sample observations.
- This is an application-level trust gate, not a cryptographic signature over immutable dataset/model artifacts. A provenance flag is not a guarantee of statistical independence or predictive value; the registry and fingerprints require controlled governance.

## 2. Forward Order Book collection and validation

Implemented:
- Existing capture script collects public BTCIRT order-book snapshots prospectively, stores raw payloads and normalized levels, and records client request start/capture times.
- Added a capture-quality gate checking minimum sample count, capture gaps, exchange timestamp age, repeated payload ratio, payload hash shape, and measured request round-trip coverage.
- Added a JSON report CLI. It returns exit code 2 when the dataset fails the declared quality gate.
- The report explicitly marks historical backfill and actual execution as unverified.

Files:
- reference-implementation/sj_trader/orderbook_capture_validation.py
- reference-implementation/scripts/validate_orderbook_capture.py
- reference-implementation/tests/test_orderbook_capture_validation.py
- docs/orderbook-capture-quality-gate.md

Commits:
- fe2135cf8b5896035ecbc684942fd07d7e274904
- 8d88fa36eae39778433cb91e6553777ca5520a27
- 250acbc362c19b5150fa03339c202507a3d38be8
- e520c9910c064531c233f32dff17f58b0bb28958

Not yet done:
- A real, long-duration capture has not been run on the operator's Windows machine. No forward dataset has yet passed this gate.
- The public current-book endpoint is not a historical archive. There is no retroactive order-book backfill.
- Request duration is client round-trip time, not one-way network or exchange processing latency.

## 3. Independent account, order, trade and fee reconciliation

Existing local ledger and fee-audit components remain in place. The read-only verification CLI now:
- Loads API credentials only from Windows Credential Manager.
- Calls only the four GET allow-listed private endpoints.
- Reads the existing local-account-ledger.sqlite3 if present.
- Compares remote balances, orders and recent trades against independently imported local ledger records.
- Reports checked counts, discrepancies and local fee-audit completeness without printing account values or credentials.
- Explicitly reports that exchange fee-currency verification and complete history are not independently established.

Commit:
- a60591fb90a5db8177fcc700db5abb2f22120a99
- bd3d95e712d231daa10a2145dd2920d54d583f35

Limitations:
- The local ledger must be populated from an independent operator export/import; remote snapshots are never copied into it as a baseline.
- Nobitex's currently documented recent-trade window is limited; older trades cannot be claimed reconciled by the rolling endpoint.
- Fee currency still requires a separately sourced local record per fill. The remote fee amount alone does not establish the fee asset.
- A successful reconciliation report has not yet been produced against the user's real account.

## 4. Nobitex private API signing and account verification

Implemented:
- Ed25519 signer and GET-only client remain restricted to profile, wallets, order history and trade history.
- Added an operator-run verification CLI. It reads secrets from Windows Credential Manager, makes only those GET requests, emits redacted counts, and optionally runs the independent local-ledger reconciliation.
- Added an explicit validation record distinguishing local cryptographic consistency tests from official exchange test-vector verification.

Files:
- reference-implementation/scripts/verify_nobitex_readonly.py
- docs/nobitex-readonly-auth-validation.md

Commit:
- 1de3ed8c967cee06326eb6697784d1d5bb8dbbb1
- 6d6c86b4e39a9d068f474f3b46a0d6a81734ce35
- bd3d95e712d231daa10a2145dd2920d54d583f35

Not verified:
- No official Nobitex Ed25519 test vector or written support confirmation has been captured in this repository.
- The existing signer test verifies the signature against the public key derived from the same deterministic seed. This is a local primitive/serialization consistency test, not an official server test.
- No real account response has been captured. The operator must run the CLI with a dedicated READ-only key from a network/location permitted by Nobitex. Do not use a VPN/proxy to bypass regional restrictions.
- No order, cancel, transfer or withdrawal endpoint exists in this client.

## 5. Economic evaluation with costs and latency

Implemented:
- Existing cost sensitivity engine evaluates the same chronological OOS folds over fee, full-spread and slippage grids.
- The default grid has 36 fee/spread/slippage combinations, with Buy & Hold and Always Flat baselines, net return, worst-fold return, drawdown, fills, rejections and a tested-grid break-even point.
- The research CLI now adds per-strategy latency stress replay using 0, 250, 500, 1000 and 2000 ms assumed signal-to-arrival delays against captured order books.
- Latency diagnostics report full/partial/missing/stale/invalid visible-depth estimates, coverage and shortfall statistics.

Commits:
- Existing cost sensitivity implementation: see docs/cost-sensitivity-engine.md and its referenced history.
- 41f7b01aaead34b78a23365af9ff05d1dd00caf7
- 5d02b46834ab87ef89ac26c01868ad608042b9f3
- 8455223414ef22cd4d0f97bc4ed6ee3601309886

Limitations:
- Fee grid values are scenario assumptions, not the user's verified Nobitex fee tier.
- Spread/slippage grid values are scenario assumptions unless backed by captured book data.
- Latency grid values are stress assumptions, not measured one-way network or exchange latency.
- Latency replay is diagnostic only and does not change backtest PnL. It cannot prove order acceptance, queue position or actual fills.
- The first integrated public-data workflow did backfill 8,759 closed hourly BTCIRT candles with 100% observed coverage for its aligned slots. Its nested OOS evaluation reported 39.60% selected accuracy, 36.32% balanced accuracy, versus 40.36% majority and 38.40% Momentum accuracy; nested eligibility was false and promotion eligibility was false. This is a classification evaluation, not a PnL result.
- The first cost-sensitivity attempt stopped before evaluation because the workflow requested UTC-hour boundaries while Nobitex's observed hourly candle phase was :30 UTC. After correcting that phase, the next run hit a transient HTTPS read timeout during historical backfill. The historical client now uses a 15-second timeout and bounded exponential retries (429 remains fail-fast); another rerun is queued. Until it completes, no new real-data cost report or measured break-even threshold is available.
- Do not claim a profitable strategy.

## 6. Windows installer, upgrade, backup and recovery

Implemented:
- Inno Setup version moved to 0.2.0 with stable AppId, application close prompt, and no installer-owned deletion of user AppData.
- Build script checks the expected 0.2.0 installer filename.
- Added file-level backup and SHA-256-verified restore scripts. They require SJ Trader to be closed; restore preserves a copy of the current data directory before overwriting.
- Windows release workflow now installs the generated installer, runs an in-place upgrade, verifies a user-data sentinel survives, uninstalls the app, and verifies user data remains.
- Release documentation now explains backup, restore, upgrade and signing gates.

Commits:
- 0f11f1843dc873f9f71baec3863b3b2d43c54aa9
- c2f8e7ca3b50ca7590bdef83c3a1bf73bb2f1a06
- ffad2dea2677633d0a7b17154c3dcc43c69ea255
- 4472290d6bd481867fd82a0c0f39ca378e2fc9b7
- a23e576949ee64329bcf7d2c7d5e01f1669446e7
- 6510324767ff894a9f59941f2ea2fd800e5ac19d
- 00072e6bdcd246e2bc5d2eed792ce020173bc736
- d6adfce791a38aff78280aa9d8d746ddcfcf39df
- a4120fd877e1566881299ef22e8def1031fe116b

Limitations:
- The backup is a file-level copy, not a transactional online SQLite backup; the app must be closed.
- The workflow's lifecycle smoke test is not a full restore test against production-sized SQLite databases.
- No clean-machine full release acceptance has yet been recorded.
- No genuine Authenticode certificate is configured. Without protected signing secrets and verified signature chain/timestamp, the installer is unsigned and must not be presented as a trusted production release.

## Current release posture

- Research and Paper paths only.
- Private API remains read-only.
- Live order execution remains disabled.
- No profitability claim.
- No signed production installer claim.
- Real-account verification, forward order-book collection, real local-ledger reconciliation, and release signing/acceptance remain operator/external validation gates.


## CI verification snapshot

- Reference test workflow run 50528048234: all five jobs passed, including Persian desktop UI smoke and 391 Python tests across Windows and Ubuntu.
- Windows PowerShell/backup workflow run 50527631244: PowerShell syntax check and backup/restore round-trip with tampered-backup rejection passed; the same run's Windows/Ubuntu unit jobs passed.
- Real BTCIRT economic workflow run 50527969773 is still running at the time of this report. The preceding run failed at the manifest boundary check because its range was aligned to UTC :00 instead of Nobitex's observed :30 candle phase; the workflow and research CLI were corrected and rerun. No result from the rerun is claimed yet.
