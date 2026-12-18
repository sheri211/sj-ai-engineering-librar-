# SJ Trader — Multi-agent ML research and promotion controls

## Scope and safety boundary

This phase adds research components for Nobitex BTCIRT Spot. None of these modules
can submit exchange orders. Live trading remains disabled. Paper promotion is a
separate decision and is fail-closed. No win-rate or profitability claim is made.

## 1. Expanding-window ML Walk-Forward

`reference-implementation/sj_trader/ml_walk_forward.py` fits sequential expanding
prefixes and evaluates non-overlapping future blocks. Each fit delegates to the
existing chronological model, which purges training rows whose target horizon
crosses its inner split. Outer test candles are strictly later than the fit prefix.
The training path uses a deterministic, evenly spaced chronological cap of 10,000 rows to bound CPU cost on year-scale data (no random shuffle). The report includes fold ranges, train/test counts, accuracy, balanced accuracy,
always-flat baseline, multiclass Brier score, log-loss and a SHA-256 hash over
the complete OHLCV input.

This is not nested hyperparameter optimization. Parameters must be frozen before
looking at outer test results; repeated tuning against the same folds invalidates
their status as untouched evidence.

## 2. Model Drift

`model_drift.py` compares a frozen labelled reference window with later labelled
observations. It monitors rolling accuracy drop, Brier score and feature Population
Stability Index (PSI). It requires timestamp-ordered observations and valid class
probabilities. Alerts do not retrain the model, alter weights or place orders.
Ground-truth labels arrive only after the configured forecast horizon has elapsed;
unlabelled predictions must not be counted as correct or incorrect.

## 3. Order Flow Agent

`order_flow_agent.py` computes buy/sell-side-labelled trade volume imbalance, trade VWAP,
top-of-book and multi-level depth imbalance, microprice and spread. It rejects
stale/future books and stale/future trades. A BUY_PRESSURE/SELL_PRESSURE result is
an observation, not an instruction. Whether the public trade-side label represents the aggressor or maker side must be checked against Nobitex public
trade documentation and should be re-verified against raw payloads before promotion.
No true VPIN/toxicity estimate is claimed.

## 4. News Intelligence Agent

`news_agent.py` accepts timestamped records only from an exact-host allowlist
configured by the operator. It checks HTTPS, domain, publication/fetch timestamps,
freshness, duplicates, content bounds and records a SHA-256 hash. Source weights
are configuration inputs, not an automatic proof of editorial credibility.
Its current sentiment is a transparent keyword baseline, not semantic analysis;
it can miss negation, sarcasm, context, Persian language and market-specific meaning.
The module does not scrape websites, call an LLM or verify the publisher identity
cryptographically. A production news feed needs licensed providers, canonical
publisher metadata, correction handling and source-specific timestamp semantics.

## 5. Meta-Agent

`agent_adapters.py` converts Order Flow, News and ML outputs into the common typed evidence contract; conflicts and insufficient news are explicitly marked unavailable. Reliability must be supplied by configuration/evidence and is never invented by the adapter. `meta_agent.py` combines named agent evidence using configured base weights,
reliability factors, freshness and evidence counts. It abstains on stale, missing,
low-confidence or conflicting evidence. Its confidence is a weighted score, not
a calibrated probability. The risk guardian must remain independent and have veto
authority; the Meta-Agent cannot override risk controls.

## 6. Paper promotion

`paper_promotion.py` is a fail-closed evidence checklist only; it does not call the
Paper controller. It currently requires at least five outer folds, 500 out-of-sample
predictions, beating the always-flat baseline, balanced accuracy above chance,
Brier <= 0.60, no current drift alert, at least 100 labelled drift observations,
verified Nobitex data/manifest, independent agent tests, immutable CI evidence,
30 days of observation and at least three observed regimes.

These thresholds are conservative engineering gates, not guarantees. They should
be pre-registered before evaluating a final holdout. Passing them would only allow
a separately reviewed Paper-shadow integration; it never enables Live trading.
Human confirmation and the existing Paper RiskGuard remain mandatory.

## 7. Long real-data experiment

First obtain a local OHLC dataset from the official read-only Nobitex history API.
The backfill script stores candles and a provenance manifest in SQLite. On Windows,
from the reference implementation directory:

```powershell
python -m pip install -e .
python scripts/backfill_nobitex_btcirt.py --from <UNIX_SECONDS_START> --to <UNIX_SECONDS_END> --resolution 5 --max-pages 300 --database data/nobitex_market.sqlite3
python scripts/run_ml_btcirt_experiment.py --database data/nobitex_market.sqlite3 --resolution 5 --folds 5 --min-train-candles 350 --test-block-candles 1728 --horizon 3 --epochs 80 --output reports/btcirt-ml-walk-forward.json
```

At 5-minute resolution, 1,728 candles represent six days; five sequential outer test blocks therefore cover about 30 days of out-of-sample observations. The runner reports the exact out-of-sample duration and distinct rule-based regimes observed in that test period. The experiment runner never downloads data itself and never executes Paper/Live
orders. A return code of 2 means the research eligibility checks did not pass.
The current data manifest can legitimately say observed_partial_stream; this must
not be described as complete exchange history. For a meaningful long experiment,
use multiple resolutions and a sufficiently long range, retain raw API payloads,
check gaps/coverage, and reserve the latest chronological segment as a final holdout.

## What is not yet complete

- The live news-provider integration and licensed feed are not implemented.
- Order-flow features are not yet integrated into the Meta-Agent UI or Paper flow.
- The persistent prediction ledger and drift reconstruction service are implemented;
  a production scheduler and live forecast-to-ledger integration remain outstanding.
- The Meta-Agent has unit-level contracts but no independent real-market calibration.
- Paper promotion is deliberately not wired to an execution controller yet.
- A long BTCIRT experiment cannot be claimed until the user runs backfill locally;
  this repository session cannot see the local SQLite dataset.

## Validation policy

Every research report must include the exact dataset hash, timeframe, resolution,
feature/model version, parameter set, fold boundaries, costs and manifest quality.
No test set may be reused for tuning. Any code, data or parameter change requires
a new experiment identity and a new report.