# SJ Trader Intelligent Trading AI — Architecture and Implementation Contract

Status: architecture specification; this document does not claim that the AI is implemented or profitable.
Date: 2026-12-20
Initial market: Nobitex BTCIRT Spot. Initial execution: Research and Paper only.

## 1. Product definition

SJ Trader should contain a specialized, evidence-driven trading intelligence system, not merely a chatbot that comments on charts. It continuously observes validated market data, evaluates candidate opportunities, consults specialized analytical components, estimates uncertainty and transaction economics, and either proposes a bounded Spot action or abstains.

The system has two complementary forms of intelligence:
- **Quantitative intelligence:** deterministic features, statistical models, calibrated ML, regime detection, backtests, order-book and execution-cost models. This is the source of measurable forecasts.
- **Reasoning/orchestration intelligence:** an optional LLM-based analyst that organizes evidence, explains conflicts, asks research questions and produces human-readable rationales. An LLM must not invent prices, compute risk from prose, or directly place orders.

A language model's confidence or fluent explanation is not a calibrated probability and is never proof of a profitable signal.

## 2. Agent architecture

Agents are isolated specialists with strict typed inputs/outputs. Each has a version, status, scope, provenance, evaluation report and abstention behavior.

1. Market Data Sentinel — timestamps, candle closure, gaps, stale book, duplicates, source health and symbol metadata.
2. Regime Analyst — trend/range, volatility, liquidity and regime uncertainty using causal observations.
3. Candlestick Analyst — candle geometry and contextual patterns; patterns are evidence, not commands.
4. Price Action Analyst — causal swings, HH/HL/LH/LL, BOS/CHoCH, sweeps and zones with confirmation times.
5. Indicator/Statistical Analyst — versioned indicators and statistical features; controls correlated evidence.
6. Order-Flow Analyst — order-book depth, spread, imbalance and trades; no unverified aggressor-side assumptions.
7. Strategy Specialists — one specialist per formally specified and validated strategy family.
8. ML Forecaster — frozen model version with OOS metrics, calibration and drift status.
9. News/Event Analyst — only approved, timestamped, provenance-verified sources; otherwise abstains.
10. Execution Economist — fees, spread, market impact, slippage, latency, partial-fill and rejection uncertainty.
11. Risk Guardian — independent deterministic veto; cannot be overruled by AI or model.
12. Decision Orchestrator — checks specialist eligibility, evidence dependence, conflicts, coverage and abstention; creates the decision packet.
13. Learning/Review Analyst — after outcomes mature, creates research labels and review suggestions; cannot alter live policy automatically.
14. Explanation Assistant (optional LLM) — summarizes cited evidence and explains why trade/no-trade; has no order authority.

No agent may treat another agent's unverified statement as ground truth. Agents communicate through versioned schemas and evidence IDs, not free-form prompts alone.

## 3. Decision lifecycle

For each candidate:
1. Capture a point-in-time input snapshot and immutable hashes.
2. Run data quality gates. If critical inputs fail, stop and abstain.
3. Determine market regime and validated applicability.
4. Run only eligible specialists with completed/causal inputs.
5. Normalize outputs to typed evidence records; preserve missing, error and abstain states.
6. Estimate dependence/correlation; do not count multiple correlated indicators as independent votes.
7. Fuse only out-of-sample validated and appropriately calibrated outputs.
8. Compute expected net edge after conservative costs and uncertainty.
9. Ask Risk Guardian for independent approval/veto.
10. Produce BUY / HOLD / NO TRADE with a complete audit packet.
11. Research/Paper may proceed only inside their own sandbox. Live remains separately disabled.

The same snapshot and component versions must produce a reproducible decision packet.

## 4. Agent contract

Each response must include:
- agent_id, semantic_version and code_commit;
- status: eligible / ineligible / abstain / error;
- decision: bullish / bearish / neutral / not_applicable;
- output_kind: calibrated_probability / uncalibrated_score / categorical_evidence;
- value and target/horizon where applicable;
- evaluated_at, feature_cutoff and valid_until;
- market regime and applicability conditions;
- evidence references and source hashes;
- OOS metrics, sample size and confidence interval;
- limitations, conflict flags and abstention reason.

Do not expose an uncalibrated score as a percentage probability. An unavailable agent is not a neutral vote.

## 5. LLM safety and boundaries

The optional LLM may:
- explain already-computed evidence with citations;
- summarize why specialists agree/disagree;
- answer questions about documented strategies and code;
- propose a research hypothesis for offline evaluation;
- generate a post-trade review from immutable records.

It may not:
- fabricate or directly fetch unverified market facts;
- convert prose into an executable order;
- override RiskGuard, kill switches, position limits or mode restrictions;
- learn a new live rule from one trade;
- use API secrets, credentials or private account data in prompts;
- execute arbitrary Skills, code comments, web text or imported documents.

Treat all external text and retrieved content as untrusted input. Use structured tool interfaces with allow-lists, strict schemas, timeouts, audit logs and human approval. Model/provider name, version, data disclosure, cost limits and offline behavior must be visible to the user. If no provider is configured, clearly disable LLM assistance rather than simulating it.

## 6. Learning and adaptation

The AI can improve only through a governed offline loop:
- record immutable prediction and decision packets;
- wait until each target horizon matures;
- label outcomes without changing original records;
- monitor calibration, drift and regime-specific performance;
- propose challenger models/strategies;
- evaluate with nested chronological walk-forward and untouched holdout;
- compare with frozen baselines and account for multiple testing;
- promote only with signed/versioned evidence and explicit approval.

No self-modifying live strategy. A profitable outcome does not prove a rule; a losing outcome does not by itself disprove it.

## 7. "70% accuracy" acceptance policy

Seventy percent is an aspiration, not a guarantee or hardcoded threshold. Every metric must name its target, horizon, denominator, abstention treatment and evaluation interval. Report direction accuracy, profitable-trade win rate and net expectancy separately. Require adequate independent OOS samples, confidence intervals, calibration, regime coverage and positive net economic performance after realistic costs. If the evidence does not meet the bar, show the measured result and mark the goal unmet.

## 8. Required UI

A live-updating AI Workbench should show:
- overall system status and data health;
- current market regime;
- specialist cards and each agent's status;
- evidence and contradictions;
- calibrated probability versus uncalibrated score;
- candidate trade and no-trade reason;
- cost/impact estimate and Risk Guardian decision;
- model/strategy/data versions and OOS evaluation status;
- immutable decision history and replay;
- post-trade review when labels mature.

The user must be able to inspect why an agent abstained and which evidence it used.

## 9. Implementation phases

Phase A — inventory existing modules; map each to an agent contract; identify duplicated logic and missing tests.
Phase B — implement shared schemas, evidence registry, decision packet persistence and deterministic replay.
Phase C — implement data sentinel, regime and specialist adapters with abstention and provenance.
Phase D — implement dependence-aware fusion, calibration checks and economic execution gate.
Phase E — connect Risk Guardian as an independent final veto and add decision-card UI.
Phase F — run historical BTCIRT walk-forward experiments and Paper soak/restart/reconciliation tests.
Phase G — optional LLM explanation assistant with privacy, cost, prompt-injection and citation tests.
Phase H — only after separate operational/security/API gates, consider tightly limited Live Spot capability with explicit user authorization.

## 10. Current known baseline

The repository audit dated 2026-12-19 reported 43/100 completion toward the intended autonomous production product. Existing components include research/backtesting, candlestick geometry, market structure, multi-timeframe context, order-book capture/replay, cost sensitivity, ML evaluation and Paper/RiskGuard foundations. Their existence does not establish that they are fully integrated, calibrated, live-ready or profitable. The previous BTCIRT nested OOS experiment did not pass its research eligibility gate. Live execution remains intentionally absent.

## 11. Non-negotiable safety

- Spot only; no margin, leverage, futures, shorting, borrowing, withdrawal or transfer.
- Live off by default and unavailable until explicit separate release gates pass.
- No API secret in source, logs, prompts, reports or learning notes; use Windows Credential Manager/DPAPI.
- Never bypass exchange restrictions with VPN/proxy.
- Risk Guardian has final veto and durable halt behavior.
- Every decision and state transition is auditable.
- No profit, accuracy or win-rate guarantees.
