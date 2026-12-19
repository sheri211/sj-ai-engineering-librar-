# SJ Trader — Per-Trade Intelligence and Decision Engine

Status: product/engineering specification; implementation and live-trading readiness are NOT implied.
Date: 2026-12-20
Initial scope: Nobitex BTCIRT Spot; Windows-first; Research/Paper first.

## 1. Product requirement

For every proposed trade, SJ Trader must evaluate all relevant, currently available and validated evidence before it may recommend an action. It must not blindly combine every indicator, pattern, agent or lesson into one score. Evidence is selected by applicability, data quality, causal availability, validation status and market regime. Conflicting or missing evidence must reduce confidence or cause abstention.

The target of 70% is an aspirational acceptance objective, not a promise or a fixed probability. No trade should be forced to reach a target. The system must be allowed to say **NO TRADE**.

## 2. Meaning of "70% accuracy"

The product must never display a bare "70% accurate" claim. Each evaluated model/strategy must declare:
- prediction target (e.g. direction after H bars, net-positive trade after costs, or a specific event);
- horizon and decision timestamp;
- denominator and treatment of abstentions;
- chronological out-of-sample period and number of independent observations;
- accuracy, balanced accuracy, precision/recall per class, Brier score/log loss and calibration;
- confidence interval and comparison with Majority, Momentum, Always Flat and Buy & Hold as appropriate;
- market-regime and walk-forward fold results;
- fees, spread, slippage, latency, partial-fill and rejection assumptions.

Directional prediction accuracy is not the same as profitable-trade win rate, and neither proves positive expectancy. Report all three separately where measurable. A 70% target is accepted only if it is achieved on untouched out-of-sample data with adequate sample size, stable regime coverage, calibrated probabilities and positive net economic results after realistic costs. If not achieved, show the measured result without relabelling it.

## 3. Decision pipeline (per candidate trade)

1. **Market/data health:** verify timestamps, candle closure, gaps, stale order book, duplicate events, source provenance, clock skew and symbol metadata. Fail closed on critical data defects.
2. **Context and regime:** estimate trend/range/volatility/liquidity states using causal features; record uncertainty and regime coverage.
3. **Multi-timeframe structure:** evaluate only completed higher-timeframe bars; causal swings, HH/HL/LH/LL, BOS/CHoCH, zones and sweeps must carry confirmation timestamps. No look-ahead.
4. **Candlestick evidence:** evaluate geometry and context, not pattern names alone; include location, volatility, trend, volume/liquidity and invalidation. A candle pattern is evidence, never a standalone order command.
5. **Indicators and statistical features:** use versioned, warm-up-aware features. Correlated indicators must not be counted as independent votes.
6. **Order-book/microstructure:** assess spread, depth, imbalance, estimated market impact, recent trades and liquidity regime. Do not infer aggressor side unless exchange semantics are verified.
7. **Strategy specialists:** run only strategies eligible for the current market, horizon, regime and data coverage. Each specialist returns a structured hypothesis, direction, entry/exit/invalidation, horizon, probability or score, evidence IDs, version and abstention reason.
8. **ML model:** use only a frozen, versioned model that passed nested walk-forward, calibration, drift and promotion gates. No online self-modification during a live session.
9. **External context/news:** include only timestamped, licensed/approved, provenance-verified sources. Unverified feeds are informational and cannot vote.
10. **Evidence fusion:** combine out-of-sample calibrated outputs with a versioned meta-model. Account for dependence/correlation between signals; do not majority-vote raw indicators. Missing/low-quality/conflicting evidence lowers confidence.
11. **Economic execution check:** estimate net edge after current fee tier, spread, depth impact, slippage, latency and fill uncertainty. Reject if edge does not exceed a conservative cost and uncertainty margin.
12. **RiskGuard:** independently enforce max position, exposure, loss, drawdown, trade frequency, cooldown, concentration and kill-switch limits. Intelligence cannot override risk controls.
13. **Decision and audit record:** output BUY / HOLD / NO TRADE (Spot-only; no short) with calibrated confidence, reasons, contradictory evidence, expected cost range, invalidation, risk sizing proposal and exact data/model/strategy versions.
14. **Execution permission:** Research and Paper may run automatically within their own sandbox. Live remains disabled until separate compliance, API, reconciliation, operational and user-approval gates are satisfied.

## 4. Specialist output contract

Every specialist must return a typed record:
- specialist_id and version;
- status: eligible / ineligible / abstain / error;
- decision: bullish / bearish / neutral;
- calibrated probability only if calibration is proven; otherwise score with no probability label;
- valid_from / evaluated_at / feature_cutoff timestamps;
- regime and applicable horizon;
- evidence references (dataset row IDs, source hashes, chart anchors);
- invalidation and failure conditions;
- OOS metrics, sample count and confidence interval;
- known limitations and abstention reason.

An ineligible or failed specialist is not silently treated as a neutral vote. A missing specialist is not evidence for the opposite direction.

## 5. Evidence registry and knowledge use

The Academy's lessons, books, papers and Skills provide definitions, hypotheses and candidate methods. They do not automatically become trading signals. The decision engine may use a method only after:
1. its exact rule is formalized;
2. implementation is reviewed and unit-tested;
3. look-ahead, leakage and survivorship checks pass;
4. chronological OOS experiments pass;
5. cost and execution sensitivity is measured;
6. its scope and regime applicability are recorded;
7. a versioned approval record exists.

Skill states are Draft / Reviewed / Validated / Stable. Draft content cannot vote. Source citations and license/provenance remain attached. The model must not claim to have read or operationalized a book merely because its title appears in the library.

## 6. Strategy research protocol

For every strategy family:
- write a falsifiable economic hypothesis before coding;
- define exact entry, exit, stop/invalidation, no-trade and sizing rules;
- specify bar interval, horizon, warm-up and data requirements;
- pre-register parameter ranges and search budget;
- use chronological train/validation/OOS and nested selection where tuning occurs;
- preserve an untouched final holdout;
- test across volatility/trend/liquidity regimes;
- include realistic fees, spread, slippage, latency, partial fills, rejected orders and market impact;
- compare with simple baselines;
- report net expectancy, win rate, profit factor, drawdown, turnover, exposure, Sharpe/Sortino with caveats, confidence intervals and fold stability;
- reject strategies whose edge disappears after costs or is not robust to small parameter changes.

## 7. Confidence and abstention

Confidence must be empirically calibrated, not an arbitrary weighted score. Use reliability diagrams, Brier/log loss and calibration error on OOS data. Define a minimum edge threshold and uncertainty margin before testing. Abstain when:
- data is stale, incomplete or contradictory;
- regime is outside validated coverage;
- model drift or calibration failure is active;
- expected net edge is not positive after conservative costs;
- specialists strongly conflict;
- sample size is insufficient;
- RiskGuard blocks the candidate.

The system must not increase trade frequency to compensate for abstentions.

## 8. Learning loop — controlled, not self-training on outcomes

After each Paper or approved Live trade, store an immutable decision packet:
- input data snapshot hashes and timestamps;
- features and feature code version;
- each specialist's output;
- fusion/model version;
- risk checks and rejection reasons;
- order intent, execution events and fees;
- final outcome at predefined horizons.

Only after labels mature may outcomes enter research datasets. New models/strategies are trained offline, evaluated against frozen baselines and promoted through explicit gates. A losing trade does not automatically rewrite rules; a winning trade does not validate them. No model changes its own live policy.

## 9. User interface

For every candidate trade, show an explainable **Trade Decision Card**:
- action: BUY / HOLD / NO TRADE;
- probability only when calibrated; otherwise "score";
- target/horizon and evidence coverage;
- market regime and multi-timeframe summary;
- candle/price-action findings;
- indicator and microstructure findings;
- strategy specialist table with eligibility and reasons;
- ML output and calibration status;
- estimated fees/spread/slippage/impact and net edge;
- RiskGuard result and proposed risk amount;
- contradictory signals, missing data and invalidation;
- dataset, source, code, strategy and model versions.

Provide a "why not trade?" explanation. Do not present a single opaque confidence gauge as certainty.

## 10. Validation gates before any Live consideration

- real read-only Nobitex API contract and account response verified;
- complete independent order/fill/balance reconciliation and durable mismatch halt;
- official market precision/fee metadata and account fee tier verified;
- order state machine, idempotency, timeout/retry and partial-fill handling tested;
- crash/restart/recovery and long Paper soak tests passed;
- no unresolved critical/high security findings;
- signed, reproducible Windows release and rollback verified;
- user explicitly enables Live and confirms each required safety disclosure.

Until then, the supported operating mode is Research/Paper. This specification does not authorize real orders.

## 11. Acceptance criteria

- Every candidate decision has a reproducible immutable evidence packet.
- No feature uses data unavailable at its decision timestamp.
- Every specialist has explicit eligibility and abstention behavior.
- Fusion accounts for dependence and is calibrated OOS.
- All economic metrics are net of declared costs and tested under sensitivity scenarios.
- A strategy can be rejected automatically by predeclared statistical/economic gates.
- Decision engine cannot bypass RiskGuard or switch execution mode.
- 70% is reported only for a precisely defined target with adequate OOS evidence; otherwise the actual measured result is shown.
- Replay of the same input snapshot and versions produces the same decision packet.

## 12. Current baseline and next implementation order

The repository audit dated 2026-12-19 rated product completion 43/100 for a production autonomous bot. Existing research, price-action, ML, order-book, cost-sensitivity and Paper components are useful foundations, but no validated 70% edge or production Live execution has been established.

Implementation sequence:
1. inspect and inventory existing specialist modules and unify their output contracts;
2. add a decision-evidence schema and immutable per-candidate packet store;
3. implement eligibility/abstention and regime coverage gates;
4. build replayable evidence fusion baseline with dependence controls;
5. add calibrated OOS probability evaluation and confidence intervals;
6. integrate cost/impact gate and RiskGuard as independent final veto;
7. expose Trade Decision Card in Workbench;
8. run real BTCIRT experiments and publish measured results;
9. keep Live disabled until all section 10 gates pass.
