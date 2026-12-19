# SJ Trader — Open-source trading systems benchmark (2026-12-19)

## Executive decision

No reviewed repository provides defensible public evidence of sustainable profitability on Nobitex BTCIRT after fees, spread, slippage, latency, partial fills and changing market regimes. GitHub stars, README ROI claims, paper-trading screenshots and green unit tests are not trading-performance evidence.

Best engineering references by category:
- Freqtrade: strategy research, dry-run, backtesting discipline, look-ahead checks and operator protections.
- Hummingbot: modular execution, order lifecycle tracking, retries, partial fills and connector boundaries.
- NautilusTrader: deterministic event-driven architecture, explicit risk/execution engines and matching-engine simulation.
- Jesse: research workflow, multi-timeframe analysis, rule-significance and Monte Carlo stress testing.
- OctoBot: accessible operator UI and strategy configuration; its current README calls the new interface a beta and warns of incomplete features.
- CCXT: exchange API abstraction library, not a trading bot. No verified Nobitex adapter was found in the reviewed CCXT tree.
- Nobitex-specific repositories: useful only as narrow endpoint/signing references unless independently tested and licensed.

The correct product decision is to keep SJ Trader's BTCIRT Spot-only architecture and adopt isolated, testable design patterns. Do not replace it wholesale with any of these systems.

## Repository evidence

Repository metadata and default-branch source trees were checked on 2026-12-19. Activity and stars are project-health signals only, not a measure of trading returns.

| Repository | Stars at review | Last pushed (UTC) | License | Engineering strength | SJ Trader decision |
|---|---:|---|---|---|---|
| https://github.com/freqtrade/freqtrade | 58,109 | 2026-12-19 | GPL-3.0 | Mature dry-run/backtest/strategy tooling, FreqAI, look-ahead and recursive analysis, protections | Benchmark workflow; no GPL source copied |
| https://github.com/hummingbot/hummingbot | 21,793 | 2026-12-17 | Apache-2.0 | Modular connectors, executors, order tracking, partial-fill and paper workflows | Adopt execution lifecycle patterns; no full dependency |
| https://github.com/nautechsystems/nautilus_trader | 32,461 | 2026-12-19 | LGPL-3.0 | Rust-native deterministic event engine, risk engine, matching engine and backtest/live architecture | Architectural benchmark; no Rust engine transplant |
| https://github.com/jesse-ai/jesse | 8,924 | 2026-12-18 | MIT | Research workflow, multi-timeframe backtests, partial fills, rule significance, Monte Carlo and ML data workflows | Adopt statistical stress-test concepts; original SJ implementation |
| https://github.com/Drakkar-Software/OctoBot | 7,061 | 2026-12-15 | GPL-3.0 | Visual UI, configurable Grid/DCA/TradingView/AI workflows, paper and live modes | UX reference only; no GPL code copied |
| https://github.com/ccxt/ccxt | 45,272 | 2026-12-19 | MIT | Unified REST/WebSocket exchange API across many venues | Do not add as dependency without a verified Nobitex adapter |
| https://github.com/arashjfz/nobitex-mcp | 2 | 2026-11-15 | MIT | Nobitex Ed25519/API endpoint reference, mocked tests, optional live tests | Narrow reference only; broad 80-tool surface includes unsafe operations for SJ |
| https://github.com/heppycat/nobitex | 1 | 2026-10-13 | MIT | Nobitex v2 client, REST/WebSocket, Ed25519 and typed resources | Endpoint reference only; visible signature test is not cryptographic proof |
| https://github.com/arh1018/trading-bot | 0 | 2026-09-06 | No license found | Modular Nobitex IRT trend architecture, WS, risk sizing, paper/shadow tests | Concepts only; no source copying |
| https://github.com/Pouryazv/nobitex-moving-average-trader | 3 | 2025-01-01 | Apache-2.0 | Small SMA/WebSocket/OCO example | Not a production reference; no strategy reuse |
| https://github.com/parhammehrabi23-eng/nobitex-auto-trader | 0 | 2026-12-14 | No license found | Very small repository with README only in reviewed tree | Not enough implementation evidence |
| https://github.com/omidqolamiyan/nobitex_trader | 0 | 2026-12 (repo activity) | No license found | Explicitly paper-only in reviewed code; simple EMA/RSI and float accounting | Reject as a live dependency |
| https://github.com/faryrje/nobitex-ai-trading-bot | 0 | 2026-12 (repo activity) | No license found | Merge-conflict markers and a Binance-client alias presented as Nobitex were found | Reject |

## Additional research and platform projects checked

| Repository | Stars at review | Last pushed (UTC) | License | What it is | Decision |
|---|---:|---|---|---|---|
| https://github.com/QuantConnect/Lean | 23,097 | 2026-12-18 | Apache-2.0 | Multi-asset algorithmic trading engine in C#/Python with research, backtest and live brokerage adapters | Strong event-engine reference; too broad for a Nobitex-only replacement |
| https://github.com/Superalgos/Superalgos | 5,862 | 2026-12-16 | Apache-2.0 | Visual crypto trading platform with data mining, backtesting, paper trading and distributed deployment | UX/workflow reference; not imported |
| https://github.com/polakowo/vectorbt | 10,230 | 2026-11-28 | NOASSERTION / Fair-Code terms shown in README | High-throughput vectorized research and strategy comparison | Useful research benchmark; do not copy or add dependency until exact license terms are reviewed |
| https://github.com/kernc/backtesting.py | 9,434 | 2026-08-05 | AGPL-3.0 | Lightweight Python backtesting library | Reference only; no AGPL code copied |
| https://github.com/mementum/backtrader | 23,949 | 2024-08-19 | GPL-3.0 | Python backtesting library | Mature historical reference, but activity is substantially older than the other active projects |
| https://github.com/microsoft/qlib | 51,212 | 2026-12-09 | MIT | AI-oriented quantitative investment research platform, factor/model workflows and R&D agents | Research pipeline reference; not an exchange execution bot |
| https://github.com/AI4Finance-Foundation/FinRL | 17,353 | 2026-12-15 | MIT | Financial reinforcement-learning research framework; README points to FinRL-X as its next-generation direction | Research-only reference; no RL strategy adopted without rigorous OOS evidence |
| https://github.com/freqtrade/freqtrade-strategies | 5,733 | 2026-12-05 | GPL-3.0 | Community strategy examples for Freqtrade | Its own README says examples are starting points, not ready-to-use strategies; do not port blindly |
| https://github.com/AI4Finance-Foundation/FinRobot | 8,613 | 2026-12-15 | Apache-2.0 | LLM-based financial research agent platform | Research-agent reference only, not a trading execution authority |

## What the strongest projects contribute

### Freqtrade — research workflow and anti-overfitting
Verified mechanisms include separate backtesting, hyperopt, dry-run and live modes; SQLite-backed persistence; explicit look-ahead analysis; recursive-indicator analysis; protections such as StoplossGuard, MaxDrawdown, LowProfitPairs and CooldownPeriod; and entry/exit-tag performance analysis with fees on both sides.

SJ Trader already has chronological and nested Walk-Forward, OOS model selection, fee/spread/slippage sensitivity, persistent Paper and fail-closed RiskGuard. Remaining useful adaptations are a perturbation-based look-ahead audit and additional outcome-based protections, built around SJ's own independently recorded fills.

### Hummingbot — execution lifecycle
Verified mechanisms include strategy/connector separation, dedicated order executors, retry and shutdown handling, active/cached/lost/partially-filled/canceled/failed order tracking, retention of orders for late fill updates, encrypted local key storage and paper trading against public market data.

SJ Trader already has a persistent OrderManager, explicit order-state transitions, idempotent Paper fills, partial-fill matching, SQLite ledger and Windows Credential Manager. SJ now adds a durable append-only observed-order event journal with snapshot hashes, idempotent duplicate suppression, monotonic cumulative-fill checks and late fill updates after cancellation. It is still an observed-snapshot journal, not a live execution event stream; exchange-specific event ordering must be verified before live use.

### NautilusTrader — deterministic engine boundaries
Verified mechanisms include one event-driven architecture for research, simulation and live operation; an explicit risk engine before execution; matching-engine fill models; and clear documentation that live venue, transport, timing, persistence and reconciliation differ from simulation.

SJ Trader already has point-in-time Order Book replay, execution-latency scenarios, depth-aware cost diagnostics and a separate Paper-only controller. Those diagnostics remain hypothetical: they do not reproduce queue priority, hidden liquidity or venue-side order state.

### Jesse — statistical research
Verified mechanisms include multiple timeframes, partial fills, rule-significance tests, Monte Carlo simulations that shuffle trade order or simulate candle paths, and ML training data collected from backtests.

SJ Trader already has nested Walk-Forward selection and paired moving-block bootstrap for model-selection eligibility. This benchmark adds an original moving-block bootstrap of equity returns to stress terminal return and drawdown paths. It is not a Jesse code port and does not establish a future edge.

### OctoBot — operator experience
Useful UI patterns include configurable strategies, paper/live status, clear control surfaces and mobile/web monitoring. The current README describes the new interface as beta and warns that some features may be incomplete. SJ Trader remains a Windows-first desktop workbench; do not migrate UI before core data/execution correctness is proven.

### Nobitex-specific projects — adapter boundary
The dedicated SJ client remains preferable to a general exchange abstraction because the product is explicitly Nobitex BTCIRT Spot. The MCP project exposes order placement/cancellation, margin, transfers, withdrawals, API-key management and a generic request escape hatch. SJ must not expose those operations by default.

The nbtrend project has an interesting conceptual decomposition of IRT price into global crypto price, FX conversion and local basis. Its README reports +52.4% in Rial but -53.9% in USD for its stated window. This warns that nominal IRT return can mislead. Its repository has no license file in the reviewed tree and its market-unit assumptions are not independently validated; neither code nor strategy is imported. A future SJ implementation must first verify Nobitex's exact IRT/RLS denomination, global reference source and timestamp alignment.

## Implemented in SJ Trader from this benchmark

### Durable observed-order event journal

The OrderManager now persists each accepted remote snapshot as an append-only event in SQLite. Events include observed timestamp, status, cumulative fill, fee and a SHA-256 fingerprint of the full normalized snapshot. Identical observations are idempotent; stale timestamps, decreasing cumulative fills and illegal status transitions are rejected atomically. A canceled order may still receive a later cumulative-fill update while retaining Canceled status.

Commits:
- implementation: 6b4e3e917c953c3ba715eea1dc20f8c94db0bc7e
- tests: 0aab2c595c2b495adf98eed44622c8af8247fbbc

This remains a read-only observation journal. It does not submit, cancel or amend exchange orders, and it does not prove that the remote API's event ordering is complete.

### Moving-block Monte Carlo equity stress test

New original files:
- reference-implementation/sj_trader/monte_carlo.py
- reference-implementation/tests/test_monte_carlo.py

The module resamples contiguous blocks of realized close-to-close equity returns and reports:
- 5th / 50th / 95th percentile terminal return;
- probability of ending at or below initial equity;
- median and 95th-percentile maximum drawdown.

Safety controls:
- deterministic seed for reproducibility;
- finite, bounded iteration count;
- positive equity and strictly increasing timestamp validation;
- validates final equity and total return against the supplied curve;
- report explicitly marks itself hypothetical and live profitability as unverified.

Commits:
- module: d3760d33d69ff8b5b99dc6e70299b5188ff52a8a
- tests: 9d4502459e1df1e5727b7192c6ff0bbc49382567

Limitations:
- Bootstrap assumes sampled blocks are representative of the supplied historical return process.
- It does not model regime shifts, exchange outages, changing spreads, market impact or model-selection bias.
- It should be run on chronological OOS equity curves, not only an in-sample optimized curve.
- A Monte Carlo distribution is a stress diagnostic, not a probability forecast or promise of future returns.

## Licensing and supply-chain policy

No third-party source code was copied in this benchmark implementation. Concepts were independently implemented in SJ Trader.

Before any future code import:
1. Pin an exact upstream commit/tag.
2. Confirm repository and bundled dependency licenses.
3. Record source URL, commit SHA, file path and local modifications.
4. Add attribution and preserve required notices.
5. Run static analysis, dependency/security review and regression tests.
6. Reject unlicensed repositories for copied source.
7. Do not import generic request escape hatches, withdrawal, transfer, margin, futures or leverage surfaces.

## Validation still required

- Run the new Monte Carlo unit tests in Windows and Ubuntu CI.
- Execute the integrated OOS Monte Carlo report on the corrected real BTCIRT dataset and inspect every fold result.
- Implement and test a perturbation-based look-ahead audit for SJ strategy interfaces.
- Verify observed-order event history against a permitted live read-only account, including exchange-side late/duplicate fill behavior.
- Verify Nobitex API key signing with an official test vector and then a real read-only account response from the user's local Windows installation.
- Collect at least one hour of forward BTCIRT order-book data and validate capture quality.
- No live order route until exchange-side order/fill lifecycle, independent fee-currency accounting, kill-switch recovery and installer operations are separately validated.

## Final conclusion

No reviewed repository proves a profitable strategy for SJ Trader's exact BTCIRT Spot market. Freqtrade, Hummingbot, NautilusTrader and Jesse are the best engineering references in their respective areas, not ready-made profitable bots for Nobitex. SJ Trader should selectively adopt their testing, execution lifecycle, event determinism and statistical validation patterns while retaining its narrow Nobitex adapter and fail-closed Spot-only design.
