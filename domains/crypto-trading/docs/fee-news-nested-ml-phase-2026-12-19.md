# SJ Trader — Fee Accounting, News Ingestion and Nested ML Phase

Date: 2026-12-19  
Scope: BTCIRT Spot research and account-control components. No live execution changes.

## 1. Fill-level fee currency and asset movements

Added `reference-implementation/sj_trader/fill_accounting.py`.

- A fill must carry an explicit `fee_currency`; a numeric fee alone is not enough.
- Buy/sell settlement legs are computed separately for BTC and RLS.
- Fees charged in BTC or RLS are netted into that asset's movement.
- A fee charged in a third asset is emitted as a separate debit.
- `verify_fill_movements` compares the expected per-asset deltas with independently imported movement records and reports missing/extra/incorrect currency legs.
- Decimal arithmetic only; binary floats and negative tolerance are rejected.

Tests cover BTC-denominated buy fees, RLS-denominated sell fees, third-asset fees, missing fee denomination and missing fee movement.

**Integration boundary:** this new typed fill-accounting module is not yet wired into `LocalAccountLedger.import_bundle`, the Workbench, or Nobitex's private API parser. The existing remote normalization still does not establish fee denomination. Until a documented Nobitex fill field or independent transaction statement proves the fee asset, affected fills remain unverified and must not clear reconciliation or safety halts. Do not populate `fee_currency` by assumption.

## 2. News source ingestion

Added:
- `reference-implementation/sj_trader/news_sources.py`
- `reference-implementation/sj_trader/news_pipeline.py`

The collector supports bounded HTTPS RSS/Atom ingestion, publisher-host redirect checks, size/time limits, timezone-aware publication dates, canonical URLs, content hashes and persistent SQLite deduplication. Feed errors are recorded rather than silently treated as an empty market-news result. The pipeline passes only accepted items into the existing exact-domain and timestamp-gated analyzer. It explicitly returns `trading_authorized=False`.

Default configured feeds:
- CoinDesk
- Cointelegraph
- Decrypt
- Bitcoin Magazine
- Bitcoin Core project feed

Publisher credibility weights are conservative configuration heuristics, not proof of truth, independence or editorial quality. Two outlets repeating the same wire story are not two independent confirmations. RSS publication timestamps are publisher-supplied metadata; they are not cryptographically authenticated. The current lexical sentiment scorer is still a transparent baseline, not a semantic fact-checker or event-impact model.

**Integration boundary:** the collector and pipeline are implemented, but no live feed probe, source uptime measurement, correction/retraction handling, cross-outlet event clustering, claim-level corroboration, Persian-language coverage or licensed real-time news SLA has been completed. Do not describe News Agent as a real-time verified intelligence service yet.

## 3. Nested chronological ML model selection

Added `reference-implementation/sj_trader/ml_model_selection.py`.

- Each outer fold is strictly later than its training window.
- Six softmax/logistic configurations are scored on an inner chronological validation slice contained entirely inside the outer training window.
- Candidate selection uses inner balanced accuracy, with inner log-loss as a tie-breaker.
- The selected model is evaluated only on the untouched outer test block.
- The outer test block is never used for parameter selection.
- Baselines are always-flat, training-window majority class and a causal 3-candle momentum rule.
- Eligibility is blocked unless selected performance beats the strongest aggregate baseline and at least 60% (minimum two) outer folds beat all fold-specific baselines.

**Important:** this is a nested research evaluator, not yet integrated into `run_real_btcirt_validation.py`, Workbench, Paper decisions or model promotion. It currently compares a grid of regularized softmax configurations plus three strong baselines; it does not yet include tree ensembles, calibrated gradient boosting or a separately implemented probabilistic model family. No new real-data score is claimed in this phase. The previous real BTCIRT result (45.24% accuracy; 36.21% balanced accuracy; majority baseline 43.48%) remains the only measured real-data result and is not promotion eligible.

## 4. Verification status

New unit tests:
- `tests/test_fill_accounting.py`
- `tests/test_news_sources.py`
- `tests/test_news_pipeline.py`
- `tests/test_ml_model_selection.py`

GitHub Actions is the execution authority for these tests. A file being committed or fetched back from GitHub is not evidence that its tests passed. Record the final workflow conclusion and inspect Windows and Ubuntu matrix jobs before calling this phase verified.

## 5. Still required before any live trading

1. Confirm fee asset from official Nobitex documentation and a genuine account statement/export; add fee-currency storage and migrations to the local ledger.
2. Connect fee-aware movement calculation atomically to the local ledger import and reconciliation report. Reconcile all asset deltas, not just BTC/RLS trade value.
3. Probe each RSS endpoint live with TLS verification, monitor freshness and availability, add source health history, event clustering, retractions/corrections and independent-source corroboration.
4. Integrate nested ML evaluation into the real BTCIRT validation script, run it against a newly hash-pinned dataset and report every outer fold plus fees/slippage-aware strategy metrics.
5. Add genuinely different model families (for example a regularized logistic model and a tree-based model) with inner-only tuning, calibration, uncertainty intervals and a locked final holdout.
6. Keep Paper and Live isolated. None of these commits creates or enables a live order route.

No profitability, accuracy target, or production-readiness claim is made.
