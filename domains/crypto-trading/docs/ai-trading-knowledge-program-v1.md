# SJ Trader AI Trading Knowledge Program — Version 1

Date: 2026-12-20
Status: curated curriculum and machine-usable knowledge contract. It is not evidence that a foundation model has been fine-tuned or that any strategy is profitable.
Scope: Nobitex BTCIRT Spot; research and paper execution.

## 0. What it means to teach the AI

This program separates four things that must never be confused:
1. **Knowledge acquisition:** sourced concepts, definitions, equations, strategy hypotheses, market rules and limitations stored in versioned documents.
2. **Operational capability:** deterministic code that computes features, validates data, simulates execution and applies risk controls.
3. **Learned predictive behavior:** model parameters fitted from properly labelled historical data and evaluated out of sample.
4. **Reasoning/explanation:** an optional language model that retrieves the approved knowledge and explains computed evidence.

Adding documents to GitHub does not change the weights of an existing language model. Initially, the reliable path is a versioned knowledge base + retrieval + tested tools + measured ML models. Fine-tuning, if ever justified, is a separate later experiment and cannot replace market-data validation or OOS testing.

## 1. Competency map

The AI must demonstrate each competency with an executable test, a source-grounded explanation and an abstention condition. Reading a lesson is not mastery.

### A. Market mechanics
- Participants and roles: liquidity demander/supplier, market maker, arbitrageur, informed/noise trader.
- Central limit order book: bid, ask, price-time priority, spread, midpoint, depth, queue, cancellation and matching.
- Base/quote, price, quantity, notional, tick/lot size, precision, minimum notional.
- Last trade vs best bid/ask vs midpoint; mark/index prices are distinct concepts and must not be conflated.
- Spot ownership and settlement vs margin/futures/perpetual mechanics.
- Maker/taker fees, fee currency, tier, rebates and exchange-specific semantics.
- BTCIRT units: normalize IRT/IRR explicitly from verified API metadata; never infer a factor from a display label.

**Required calculations:** spread_bps = (ask-bid)/mid × 10,000; midpoint=(ask+bid)/2; notional=price×quantity; round-trip cost includes entry/exit fee, spread crossing, impact and slippage.

**Failure checks:** crossed/locked/stale book, zero or negative prices, unit mismatch, precision violation, stale symbol metadata.

### B. Orders and execution
- Market order: immediate liquidity consumption; price is not guaranteed.
- Limit order: price constraint, uncertain fill, queue priority, partial fills and non-fill risk.
- Stop/stop-limit, IOC/FOK/GTC/post-only are concepts only; enable only if official Nobitex contract confirms support.
- Order lifecycle: intent → validated → submitted → acknowledged/open → partial → filled/canceled/rejected/expired/unknown.
- A network timeout means state is unknown, not necessarily failed; reconcile before retry.
- Idempotency, duplicate-submit protection, cancel/replace, exchange/client IDs.
- Latency components: local decision, request, exchange arrival, acknowledgement, fill; do not treat round-trip latency as one-way latency.
- Implementation shortfall, market impact, adverse selection and queue position.

**Required test:** simulate timeout after exchange acceptance and prove the client does not submit a duplicate until remote state is reconciled.

### C. Data engineering and causal time
- OHLCV semantics, candle start/end, timezone and exchange timestamp.
- A candle is incomplete until its close boundary; incomplete bars cannot be used as completed-bar signals.
- Event time vs receive time vs processing time.
- Duplicate, missing, delayed, out-of-order and corrected events.
- Base volume vs quote volume; trade count vs volume.
- Raw immutable payload, hash, parser version, source, retrieval time and schema.
- Point-in-time joins; no future information, no revised future data in historical decisions.
- Missingness is not zero; stale data is not current data.
- Dataset manifests and reproducible snapshot identifiers.

**Required test:** replay identical source events and obtain identical stored rows and decisions; inject delayed/out-of-order events and verify deterministic handling.

### D. Price and return mathematics
- Simple return r_t=P_t/P_(t-1)-1; log return l_t=ln(P_t/P_(t-1)).
- Volatility is dispersion, not direction; estimate with clearly defined windows and annualization assumptions.
- Range measures, true range and ATR; ATR is not a forecast of direction.
- Drawdown from running peak; distinguish peak-to-trough magnitude from duration/recovery time.
- Volume normalization and rolling z-scores; avoid using full-sample mean/variance.
- Autocorrelation, non-stationarity, heavy tails, volatility clustering and regime shifts.
- Sampling frequency and microstructure noise.

### E. Candlesticks
Store geometry before assigning a named pattern:
- range=high-low; body=abs(close-open);
- upper_wick=high-max(open,close);
- lower_wick=min(open,close)-low;
- close_location=(close-low)/range, with explicit zero-range handling;
- body_ratio, wick ratios and gap/overlap features.

Patterns to study: doji, hammer, hanging man, shooting star, inverted hammer, engulfing, harami, piercing/dark-cloud, morning/evening star, marubozu, inside/outside bars and pin bars.

Every pattern definition must specify tolerance, prior trend, location, volatility, volume/liquidity context, confirmation timing and invalidation. A pattern name is descriptive, not a probability. Test geometry and context separately, then interaction effects. Avoid subjective chart labels.

### F. Price action and market structure
- Trend structure: HH/HL and LH/LL with causal swing confirmation.
- Support/resistance as zones with uncertainty, not exact magical lines.
- Breakout, retest, failed breakout and range expansion.
- BOS/CHoCH only after a swing level is confirmed; record the confirmation time and avoid retroactively moving pivots.
- Liquidity sweep is a hypothesis about a level excursion/rejection, not proof of hidden institutional intent.
- Fair-value gaps/order blocks/imbalance terminology must have strict reproducible definitions before testing; do not treat social-media labels as established facts.
- Multi-timeframe analysis: higher-timeframe bars must be closed at the lower-timeframe decision time.
- Every setup needs entry trigger, invalidation, horizon and no-trade condition.

### G. Indicators and feature design
- Trend: SMA/EMA, slope, MACD, ADX; lag and whipsaw risks.
- Momentum: RSI, stochastic, rate of change; bounded oscillators can remain extreme in trends.
- Volatility: ATR, Bollinger bandwidth, realized volatility.
- Volume: rolling relative volume, OBV/VWAP only where input semantics are sound.
- Do not count transformations of the same price series as independent votes.
- Feature warm-up, missing-value policy, scaling fit on training data only, feature versioning and leakage tests.
- Feature selection must be performed inside the training folds, never on the final holdout.

### H. Market microstructure and order flow
- Spread, depth by level, cumulative depth, imbalance and depth-weighted midpoint.
- Order-flow imbalance (OFI) from additions/cancellations/executions only when event data supports it; a periodic snapshot is not a full event stream.
- Market impact depends on order size and available depth; a linear approximation is only a local model.
- Queue priority and fill probability cannot be inferred from candle touch alone.
- Trade-side/aggressor labels require verified exchange semantics. If unknown, mark unknown and abstain from signed-flow conclusions.
- Spoofing/manipulation cannot be inferred from one snapshot or a large visible order.
- Snapshot staleness, capture latency and missing events must be reported.

### I. Strategy families to formalize and test
Each strategy is a falsifiable hypothesis, not a preset truth:
1. Time-series momentum/trend following.
2. Moving-average crossover.
3. Donchian/range breakout.
4. Trend pullback/continuation.
5. Mean reversion (range-filtered).
6. Bollinger/z-score reversion.
7. RSI/momentum reversal (context gated).
8. Volatility breakout/expansion.
9. Support/resistance breakout and retest.
10. Candlestick-context setups.
11. VWAP/volume-based setups (only if data supports valid VWAP).
12. Order-book imbalance/microstructure.
13. Pairs/statistical arbitrage (not initially applicable to single BTCIRT market without a justified second instrument).
14. Market making (not in initial scope; requires queue, inventory and venue-specific modeling).
15. Event/news strategies (disabled until approved reliable timestamped sources exist).

For every candidate record economic rationale, formula, parameters, market regime, horizon, entry/exit/stop/invalidation, costs, failure modes, parameter search budget, OOS results and rejection criteria. Do not deploy a family just because it is famous.

### J. Risk and portfolio control
- Expected value and expectancy; payoff ratio and win rate must be considered together.
- Position sizing from risk budget and invalidation distance, bounded by liquidity and exchange limits.
- Maximum notional/exposure, concentration, daily loss, drawdown, trade frequency and cooldown.
- Correlated positions and common-factor risk.
- Gap/flash-move risk; stops are not guaranteed execution prices.
- Risk of ruin and loss streaks; avoid martingale, grid averaging without bounded exposure, and loss-chasing.
- Risk engine is a separate deterministic veto, never an LLM decision.

### K. Research statistics and ML
- Chronological train/validation/test; nested walk-forward for model/parameter selection.
- Purge/embargo overlapping labels where required; prevent leakage across horizons.
- Class imbalance: accuracy alone is misleading; report balanced accuracy, per-class precision/recall, confusion matrix.
- Probabilities: Brier score, log loss, reliability/calibration curve and calibration drift.
- Economic evaluation: net expectancy, return distribution, max drawdown, turnover, exposure, risk-adjusted metrics and confidence intervals.
- Baselines: majority class, always flat, simple momentum and buy-and-hold as appropriate.
- Multiple testing: report all trials; use PBO/CSCV or Deflated Sharpe where assumptions and data permit.
- Bootstrap confidence intervals must respect serial dependence (e.g. block/bootstrap design); naive IID resampling may mislead.
- Regime-wise and fold-wise stability; untouched final holdout.
- Monitor concept drift and data drift; disable or abstain when evidence leaves validated scope.
- Do not use online learning to mutate live behavior.

### L. Trading psychology translated into system controls
Human biases to guard against: FOMO, revenge trading, confirmation bias, overconfidence, anchoring, recency bias, loss aversion and outcome bias.
System equivalents: entry cooldown, no chase after missed move, independent counter-evidence, calibrated uncertainty, predeclared invalidation, fixed risk limits, complete experiment logs and no promotion from one outcome.

### M. Operational security and exchange integration
- Read official Nobitex API documentation before every contract assumption.
- Use least-privilege API key; read-only until private integration is verified.
- Store secrets in Windows Credential Manager/DPAPI; never in source, logs, prompts or reports.
- Respect exchange rate limits and geographic/terms restrictions; no proxy/VPN circumvention.
- Validate signatures against official test vectors and a real read-only response before trusting private endpoints.
- Reconcile local orders, fills, fees and balances independently.
- Durable kill switch, restart recovery, idempotency, audit log and signed release.
- No withdrawal, transfer, margin, futures, leverage or short selling.

## 2. Strategy research template

For each candidate, complete this record before implementation:
- ID/name/version and author/source.
- Economic hypothesis and why it could exist.
- Exact mathematical signal and all thresholds.
- Information available at decision timestamp.
- Asset, venue, interval, horizon and regime.
- Long-only Spot entry, exit, invalidation and no-trade rules.
- Position sizing and risk boundary.
- Data quality/warm-up and minimum sample size.
- Pre-registered parameter search space and total number of trials.
- Train/validation/OOS dates and untouched holdout.
- Execution assumptions: fee tier, fee currency, spread, impact, slippage, latency, partial fills, rejection.
- Benchmarks and metrics.
- Fold/regime confidence intervals and sensitivity.
- Failure modes and kill criteria.
- Decision: reject / research-only / paper-eligible / approved (never infer Live permission).

## 3. Decision-quality rules

- Every claim has provenance: source_fact, code_fact, measured_result, inference or open_question.
- Every signal records feature_cutoff and evaluated_at.
- Unknown is not false; missing is not neutral; stale is not current.
- Conflicting agents reduce confidence or cause abstention; raw majority vote is prohibited.
- A calibrated probability is allowed only after out-of-sample calibration for the named target/horizon.
- 70% is an aspiration, not a guarantee. Report measured performance and uncertainty honestly.
- No trade is a valid and often optimal output.
- A strategy with positive gross return but non-positive net edge is rejected.
- No agent can override RiskGuard or execution-mode boundaries.

## 4. Knowledge-to-capability pipeline

1. Ingest a source with title, author, publisher, date, URL/DOI, license/copyright status and retrieval date.
2. Create an independent summary and extract claims; do not reproduce copyrighted chapters.
3. Link each claim to the exact source passage and mark confidence/limitations.
4. Convert actionable claims into formal hypotheses.
5. Create deterministic unit tests for definitions and causal timing.
6. Implement a baseline strategy only after the rule is unambiguous.
7. Run chronological OOS experiments with all costs.
8. Add counterexamples and failure cases to evaluation tests.
9. Promote knowledge/skill status only after human review and passing behavioral tests.
10. Re-evaluate when source, code, dataset, venue contract or market regime changes.

## 5. Initial competency gates

- Foundation: correctly calculate quote, spread, notional, fees and round-trip costs.
- Data: identify incomplete candles, timestamp defects, duplicates and leakage.
- Chart: calculate candle geometry and causal swing confirmation.
- Strategy: formalize and falsify at least one baseline per family.
- Execution: explain partial fills, queue uncertainty, impact and timeout reconciliation.
- Statistics: explain OOS, nested selection, multiple testing, calibration and confidence intervals.
- Risk: show a proposed trade blocked by RiskGuard.
- Operations: recover from restart and reconcile without duplicate order.
- AI: explain a decision using source-linked evidence and abstain when inputs are missing.

## 6. Core references

- Harris, Larry. *Trading and Exchanges: Market Microstructure for Practitioners*. Oxford University Press.
- Hasbrouck, Joel. *Empirical Market Microstructure*. Oxford University Press.
- Murphy, John J. *Technical Analysis of the Financial Markets*.
- Nison, Steve. *Japanese Candlestick Charting Techniques*.
- Kaufman, Perry J. *Trading Systems and Methods*.
- Chan, Ernest P. *Quantitative Trading* and *Algorithmic Trading*.
- López de Prado, Marcos. *Advances in Financial Machine Learning*.
- Cont, Rama; Kukanov, Arseniy; Stoikov, Sasha. “The Price Impact of Order Book Events” (2010), https://arxiv.org/abs/1011.6402.
- Bailey, David H. et al. “The Probability of Backtest Overfitting” (2016), https://escholarship.org/uc/item/4hn4t174.
- Bailey, David H.; López de Prado, Marcos. “The Deflated Sharpe Ratio” (2014), https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551.
- Nobitex API documentation: https://apidocs.nobitex.ir/ (verify endpoint semantics against current official docs).

## 7. Source-grounded research notes

- Cont, Kukanov and Stoikov study short-horizon price impact of order-book events and report a relationship between order-flow imbalance and price changes that depends on market depth. This motivates measuring depth and event flow, not blindly importing a universal coefficient. Source: https://arxiv.org/abs/1011.6402.
- Bailey et al. explain how repeated strategy trials can select noise and inflate in-sample performance; preserve trial counts and use explicit multiple-testing controls. Source: https://escholarship.org/uc/item/4hn4t174.
- Bailey and López de Prado's Deflated Sharpe Ratio addresses selection bias and non-normality; it is a correction under stated assumptions, not a guarantee of future performance. Source: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551.
- Kozhan and Salmon report that order-book variables with in-sample explanatory value did not consistently add out-of-sample economic value in their FX study. This is a warning that predictive significance does not imply tradable edge. Source: https://www.sciencedirect.com/science/article/abs/pii/S1386418111000292.

## 8. Current SJ Trader evidence boundary

Existing repository modules include candle geometry, market structure, multi-timeframe price-action context, indicators, order-book capture/replay, cost sensitivity, ML walk-forward, calibration/drift monitoring, Paper execution and RiskGuard foundations. Their existence is not proof that all skills are validated, the AI has been fine-tuned, or any 70% accuracy/profit target has been achieved.

The previous BTCIRT nested OOS experiment recorded in the project history failed its eligibility gate. Therefore the next teaching objective is not to force a high score; it is to improve the quality of hypotheses, data, execution modeling and evidence until a genuinely robust edge can be demonstrated.
