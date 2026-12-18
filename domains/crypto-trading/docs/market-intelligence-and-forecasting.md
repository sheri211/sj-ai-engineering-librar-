# Market Intelligence, News, Technical Analysis & Forecasting

## Product requirement

SJ Trader must operate as a research-driven decision system, not as a price-guessing script. It should combine market microstructure, technical indicators, market/news context, event risk, and portfolio constraints. It must be able to conclude **NO TRADE** when evidence is weak, contradictory, stale, or outside the validated operating domain.

The requested 70% prediction accuracy is a **research target, never a promise or a live-trading guarantee**. No model can know every market rule or reliably predict every move. The system must report measured performance with uncertainty and must not manufacture a forecast to satisfy a target.

## Intelligence layers

### 1. Market data and microstructure
- Best bid/ask, spread, depth at multiple levels, imbalance, estimated executable price, slippage and liquidity.
- Trades: aggressor-side inference only when the exchange data supports it; otherwise label side as unknown.
- Price/volume bars at configurable intervals, with exchange event time and local receive time stored separately.
- Volatility, realized range, volume anomalies, gaps, stale feeds, exchange status and cross-source consistency.
- Never treat a single last-trade price as an executable price.

### 2. Technical analysis
Implement indicators as deterministic, tested calculations with explicit lookback and warm-up rules:
- Trend: SMA/EMA, ADX, market structure and multi-timeframe trend alignment.
- Momentum: RSI, MACD, rate of change and stochastic measures.
- Volatility: ATR, Bollinger Bands, realized volatility and volatility regime.
- Volume/flow: volume profile where sufficient data exists, VWAP, relative volume and order-book imbalance.
- Support/resistance and breakout/retest detection with objective rules; avoid subjective chart annotations.
- Candlestick patterns may be features, never standalone trade signals.
- Every feature must define its formula, input timeframe, missing-data behavior and test cases.

### 3. News and event intelligence
- Ingest only permitted, attributable sources; record publisher, canonical URL, publication time, retrieval time, language, and content hash.
- Deduplicate syndicated/reposted stories and detect stale or updated articles.
- Classify topics: exchange operations, regulation, monetary policy, macroeconomics, security incidents, asset-specific events and market structure.
- Estimate sentiment and event relevance separately. Sentiment is not a trade instruction.
- Detect conflicting reports and low-confidence claims; require corroboration for high-impact events.
- Use source reliability and freshness weighting. Do not scrape sources where terms or access rules prohibit it.
- Store concise extracted facts and provenance; do not silently treat generated summaries as verified facts.
- News unavailable, delayed, or contradictory => raise an uncertainty flag and reduce or block exposure according to policy.

### 4. Fundamental and macro context
- Track only measurable, sourced inputs: policy/rate announcements, inflation and employment releases, regulatory changes, exchange notices, asset supply/issuance data where applicable, and documented project events.
- Distinguish confirmed facts, estimates, commentary and rumors.
- Include event calendars and pre/post-event volatility analysis.
- Do not infer fundamentals from unsupported social-media claims.

### 5. Regime detection
Classify conditions such as trending, ranging, high/low volatility, thin liquidity, event-driven and abnormal/exchange-disrupted markets. Regime labels must be probabilistic, calibrated, and allowed to be unknown. Strategies are enabled only in regimes where they have passed validation.

### 6. Forecasting
- Forecast explicit horizons (for example 5m, 15m, 1h, 4h and 1d) and explicit outcomes (direction, return range, volatility or probability of crossing a threshold).
- Return calibrated probabilities, expected return after estimated fees/slippage, uncertainty, data freshness, model version and feature attribution.
- Separate model training, validation, paper trading and live inference.
- Use time-ordered train/validation/test splits; prevent look-ahead, survivorship and data leakage.
- Use walk-forward evaluation, purged/embargoed splits where labels overlap, and a final untouched holdout.
- Compare against simple baselines (no-change, moving-average and naive momentum); a complex model must demonstrate incremental value.
- Ensemble models only when out-of-sample evidence supports it. Avoid unvalidated model stacking.
- Monitor drift and automatically disable a degraded model pending review.

## Defining the 70% target honestly

“70% correct” is undefined unless the outcome, horizon, signal threshold, sample and costs are specified. The system must report at least:
- Directional hit rate on issued forecasts, with number of observations and a confidence interval.
- Precision, recall, balanced accuracy and confusion matrix for directional classes.
- Brier score and calibration curve for probability forecasts.
- Net expectancy after fees, spread and estimated slippage; profit factor and maximum drawdown for strategy evaluation.
- Coverage: fraction of eligible market intervals on which the model actually issued a forecast/trade.
- Performance by horizon, regime, volatility bucket and market; never hide weak segments in an aggregate.

A 70% target may be considered achieved only when a pre-registered evaluation protocol is met on unseen, time-separated data and then sustained in paper trading. The report must disclose sample size, uncertainty, coverage, costs, baseline comparison and all excluded periods. A 70% hit rate with tiny sample size, selective reporting, zero-cost assumptions, or a strategy that loses more on wrong calls is **not** success.

Suggested initial research gate (to be finalized before evaluation):
1. At least 500 independent out-of-sample forecast observations per horizon being claimed; account for overlapping labels and dependence.
2. The lower bound of a 95% confidence interval for directional hit rate should exceed the selected baseline, not merely the point estimate.
3. Net expectancy after realistic fees and slippage must be positive, with drawdown and tail risk inside approved limits.
4. Probability calibration must be acceptable; abstentions and forecast coverage must be disclosed.
5. The result must persist across multiple walk-forward windows and paper-trading conditions.

These are proposed engineering gates, not evidence that the target is currently attainable.

## Signal decision contract

Every candidate signal must contain:
- symbol, side, horizon, creation time and expiry;
- model/strategy version and regime;
- forecast probability and calibrated uncertainty;
- supporting technical, microstructure, news and macro features;
- data timestamps, freshness and quality flags;
- expected entry/exit assumptions, fees, spread and slippage;
- invalidation conditions and risk/reward estimate;
- decision: BUY / SELL / HOLD / NO TRADE, with reason codes.

The intelligence layer does not place orders. It emits a structured decision for the independent risk engine. The risk engine may reject any signal. A forecast must never bypass allowlists, limits, kill switch, balance checks or live authorization.

## Safety and governance
- Research, backtest, paper and live environments remain isolated.
- Live trading remains disabled by default and requires explicit user authorization after validation.
- Spot-only policy remains in force: no leverage, margin, futures, shorting, borrowing, withdrawals or transfers.
- No trade is preferable to a low-confidence trade.
- Never claim guaranteed returns or guaranteed 70% accuracy.
- Do not use VPN/proxy to evade exchange eligibility or geographic restrictions.
- Never place API keys, credentials, private account data or raw authorization headers in datasets, logs, model prompts or Git.

## Implementation sequence
1. Data-quality and historical storage foundation.
2. Deterministic indicator library with unit/property tests.
3. News/event ingestion with source registry, deduplication and provenance.
4. Feature store and regime classification.
5. Baseline forecasts and leakage-resistant evaluation harness.
6. Walk-forward model experiments and calibration.
7. Paper-trading integration with realistic fees, spread and slippage.
8. Monitoring, drift detection and model rollback.
9. Only after independent acceptance: review live-readiness; no automatic enablement.

## Acceptance criteria
- Every feature and forecast is reproducible from versioned inputs and code.
- Missing, stale, malformed or conflicting data produces explicit quality flags and safe abstention.
- Backtests are deterministic and include transaction costs and realistic execution assumptions.
- Tests cover look-ahead leakage, timestamp alignment, duplicate news, revised articles, missing candles, regime transitions and model drift.
- Reports disclose all metrics, sample counts, confidence intervals, coverage and costs.
- No live order can be emitted by the intelligence module.
