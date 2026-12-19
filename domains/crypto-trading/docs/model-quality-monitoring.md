# SJ Trader — Model quality, regime drift and promotion governance

## Scope and safety
This subsystem is research-only. It does not submit exchange orders, retrain models, alter agent weights, switch the active model, or enable Paper/Live execution. Quality reports are diagnostics, not evidence of profitability.

## Causal regime attribution
Each forecast is tagged with the `RegimePoint` computed from the exact closed-candle history available to that forecast cycle. The classifier is causal: indicators for candle *t* use candles at or before *t*. The stored record contains:
- `regime`: `unknown | trend_up | trend_down | range | high_volatility`
- `regime_config_sha256`: digest of the canonical classifier configuration
- `regime_source`: implementation identifier (`causal_regimes_v1`)

If the EMA/ADX/ATR warm-up is incomplete, `unknown` is persisted rather than inferred. The classifier is not run against future candles.

## SQLite migration and legacy rows
The ledger performs additive `ALTER TABLE` migrations at open. Existing rows and primary keys remain unchanged. The new regime columns are nullable. Legacy rows remain `NULL` and are excluded from per-regime metrics; the application never backfills or guesses their historical regime. The old `record(...)` API remains compatible because regime fields are optional.

## Drift monitoring
Only matured forecasts with resolved labels are evaluated. Overall drift and per-regime drift use independent chronological windows: the frozen baseline is the earliest configured block and the current block is the most recent matured block (intermediate observations are not silently substituted for the current period). Each window must contain at least 20 labelled samples at the drift engine level; the Workbench quality view defaults to 100 samples per window. Missing regime annotations are not interpolated. A regime with incomplete baseline/current evidence is `warming_up`, never healthy.

## Multi-window quality report
The Workbench compares three equal-sized, non-overlapping chronological windows (default 100 matured predictions each). It reports:
- accuracy and balanced accuracy (balanced accuracy is withheld unless all three classes are represented);
- multiclass Brier score and log-loss;
- overall drift status;
- regime-specific drift and sample counts.

Threshold defaults are engineering alert thresholds, not universal statistical significance claims:
- accuracy drop of at least 0.08 from first to last window;
- Brier increase of at least 0.05;
- log-loss increase of at least 0.10.

Insufficient samples, missing regime metadata, or warming-up drift windows are not represented as a clean bill of health.

## Alert and promotion policy
Critical quality alerts and incomplete evidence set the report's `promotion_blocked` flag. `PaperPromotionGate` additionally requires a concrete `PromotionEvidence.quality_report`. Its default is `None`, which blocks promotion. The gate calls `promotion_quality_blockers()` itself; callers cannot replace the report with a boolean assertion. A report containing insufficient evidence, critical alerts, warming-up regimes or incomplete regime metadata blocks eligibility. No scheduler or model cycle calls the promotion gate automatically.

A clear diagnostic report does not by itself establish strategy profitability, execution quality, or eligibility for Live. Existing independent walk-forward, data provenance, duration, regime coverage, test and drift requirements remain in force.

## Workbench use
1. Open **سلامت مدل و Drift**.
2. Select the candle interval matching the frozen model artifact.
3. Run **ارزیابی Drift و مقایسه پنجره‌ها**.
4. Review the three time windows, overall status, regime sample counts and alerts.
5. If the view reports warming-up, missing metadata or any critical alert, do not promote the model.

The check runs in a background `QThread` and reads the local prediction ledger. It does not fetch market data. The separate forecast scheduler must first record new forecasts, and labels become eligible only after their horizon matures.

## Limitations
- Current regime labels use the existing deterministic ADX/EMA/ATR classifier and default configuration; they are not learned labels.
- Alert thresholds require calibration against a larger real Nobitex BTCIRT dataset and should not be treated as calibrated risk probabilities.
- Legacy predictions are intentionally unclassified.
- The model remains research-only; no automated promotion, retraining, or order routing is enabled.
