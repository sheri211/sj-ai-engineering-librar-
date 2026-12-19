# SJ Quant Trading Domain

> **Current status (2026-12-19):** The baseline product-completion audit scores 43/100 for the goal of an autonomous live trading bot; see [audit-0-100-2026-12-19.md](docs/audit-0-100-2026-12-19.md). The expanded [open-source trading-system benchmark](docs/open-source-trading-benchmark-2026-12-19.md) reviews Freqtrade, Hummingbot, NautilusTrader, Jesse, OctoBot, CCXT, QuantConnect LEAN, Superalgos, Qlib, FinRL, VectorBT and Nobitex-specific projects. Selected original patterns have been added: moving-block Monte Carlo stress on chronological OOS equity curves and a durable, idempotent observed-order event journal. The private Nobitex client is read-only (account/history and read-only order-status lookup); there is still no order-placement/cancellation route. Real read-only account verification, forward order-book capture, end-to-end OOS Monte Carlo report validation, Windows installer smoke tests and any live execution approval remain outstanding.

Reusable engineering, research and operational knowledge for **SJ Autonomous Crypto Trader**, initially targeting Nobitex spot markets.



## Candlestick and price-action research

- Added `skills/candlestick-price-action/SKILL.md` and the deterministic morphology module `reference-implementation/sj_trader/candlestick_patterns.py`.
- Current implemented shapes: doji, hammer geometry, inverted-hammer/shooting-star geometry, bullish/bearish engulfing, inside/outside bars and bullish/bearish marubozu.
- These are morphology observations only. Trend context, confirmed market structure, support/resistance zones, volume confirmation and multi-timeframe alignment remain separate research layers; no pattern independently creates an order.
- See [Candlestick and Price Action Skill](skills/candlestick-price-action/SKILL.md) and [Professional Strategy Playbook](docs/professional-strategy-playbook.md).

## In-app Academy and co-learning

- Product acceptance specification: [In-app Academy and Co-Learning System](docs/in-app-academy-co-learning-spec.md). It defines the embedded curriculum, strategy school, source-grounded code walkthroughs, persistent learner progress, quizzes, offline behavior, privacy gates and acceptance tests. The specification is not a claim that the full feature is already implemented.

## Product baseline
- Exchange: Nobitex through documented official APIs only.
- Initial instrument: BTCIRT, subject to symbol/market metadata verification.
- Spot-only: no margin, leverage, futures, borrowing or withdrawals.
- User-stated initial capital context: 1,000,000 toman. This is not a recommendation or authorization to risk the full amount.
- Windows-first, Persian RTL, local-first.
- Modes: Research, Backtest, Paper, Live. Live is disabled by default.
- No guaranteed returns, win rate or monthly profit claims.

## Folder map
- `skills/`: reusable, testable agent skills.
- `docs/`: architecture, strategy taxonomy, requirements, bot benchmark, API notes, testing and operations.
- `sources/`: source registry and adoption policy.
- `evaluations/`: future behavioral test cases.
- `schemas/`: future typed strategy/risk contracts.

## Current deliverables
- Architecture and risk policy.
- 102-skill coverage catalog.
- Strategy/bot taxonomy.
- Open-source framework benchmark.
- Nobitex API integration notes.
- Engineering requirements and test matrix.
- 102 authored skills currently exist under `skills/` (all draft): API contract, quant research, bot taxonomy, order execution safety, portfolio risk, market-data quality, strategy validation, credential security, professional strategy research, candlestick price action, microstructure, order-book analysis, event-driven backtesting, anti-overfitting, execution-cost modeling, position sizing, spot ledger, order reconciliation, paper operations, Nobitex rate-limit resilience, news governance, ML governance, Windows release, observability/incident response, supply-chain security configuration validation, Nobitex WebSocket streaming, market metadata, private API permission boundaries, daily-loss circuit breakers, tail-risk stress testing, regime-conditioned evaluation, point-in-time provenance, dataset audit, Persian RTL desktop UX, backup/recovery, clock synchronization, network hardening, paper-soak release gates and performance attribution. See [audited skill coverage](docs/skill-coverage.md).

## Phase-2 implementation and measured ML result

- Independent local account journal: immutable opening balances, signed asset movements, imported local orders/fills and atomic JSON bundle import. Remote API snapshots are not copied into the local ledger.
- Reconciliation compares independently supplied local records to Nobitex read-only snapshots. Empty local order/trade journals are explicitly unverified, not treated as a successful zero-vs-zero comparison.
- Reconciliation mismatch is persisted and trips the durable RiskGuard. Reset requires a consistent latest report and explicit operator confirmation.
- Workbench Paper Limit Matching uses 350ms simulated latency, 20% visible-liquidity participation, partial fills, per-snapshot consumption protection and SQLite persistence.
- Specialist Agent Bridge connects public Order Flow and a saved ML forecast to the Meta-Agent. A live validated News provider is not configured, so the three-agent gate currently abstains by design.
- Real BTCIRT experiment: 365-day public hourly range, 8,760 candles received, 8,759 closed slots, 100% observed coverage, 5 chronological OOS folds and 2,500 OOS predictions. Accuracy 45.24%, balanced accuracy 36.21%, always-flat baseline 16.12%, majority-class baseline 43.48%, and only 2 of 5 folds beat the majority baseline. Research eligibility is false; Brier 0.6218 and log-loss 1.0219. This is a research classification result, not trading PnL or a profitability claim. Promotion remains blocked by fold robustness and uncertified exchange-history completeness.

## Important status distinction
This is an engineering knowledge base, **not yet a runnable trading bot**. The skill catalog is not 100% complete: all 102 skill slots have authored files, and all 102 remain draft pending source review and behavioral validation. A dedicated CI validator now checks this domain's skill metadata and structure. No live order capability is implemented or enabled by these documents.

## Recommended implementation sequence
1. Freeze official Nobitex endpoint/auth/permission contracts.
2. Build read-only market-data adapter and validate BTCIRT data.
3. Build immutable local data store and market-quality checks.
4. Implement deterministic backtest and paper execution.
5. Implement risk gateway, ledger, reconciliation and kill switch.
6. Build Persian Windows UI and operational monitoring.
7. Only after independent acceptance gates, consider live spot order support.

See [engineering requirements](docs/engineering-requirements.md), [bot catalog](docs/bot-and-strategy-catalog.md), [open-source benchmark](docs/open-source-bot-benchmark.md), [Nobitex integration notes](docs/nobitex-integration-notes.md), and [testing matrix](docs/testing-matrix.md).

- Professional strategy playbook covering trend, breakout, pullback, mean reversion, volatility, order-flow, grid, market-making and arbitrage research.
- Professional strategy research skill with regime-aware selection and anti-overfitting acceptance checks.

## Nobitex-specific implementation status

The reference implementation is scoped to **Nobitex BTCIRT spot**:
- Public Nobitex order-book and recent-trades read adapter.
- Decimal-safe technical indicators (SMA, EMA, RSI, MACD, ATR, ADX, Bollinger Bands).
- Trade-to-OHLCV aggregation with UTC boundaries and incomplete-candle marking.
- Optional authenticated private API is restricted to profile, wallet, order-history, trade-history and read-only order-status lookup; no order placement, cancellation, margin, withdrawal or transfer capability is exposed.

See [Nobitex candle pipeline](docs/nobitex-candle-data-pipeline.md), [technical indicators contract](docs/technical-indicators-engine.md), and [market intelligence requirements](docs/market-intelligence-and-forecasting.md).

The reference suite is continuously tested on Windows and Ubuntu through GitHub Actions, including the Persian desktop UI smoke test. Check the latest workflow run before treating a specific commit as green. Unit tests validate code paths, not live Nobitex data completeness or production trading readiness; exchange payload behavior, rate limits and real-world data continuity still require monitored validation.

- SQLite local market store for Nobitex raw public payloads, normalized trades, OHLCV candles, ingestion runs and data-gap records. See [Nobitex local market store](docs/nobitex-local-market-store.md).
- Exact response replay is idempotent; overlapping recent-trade windows are not falsely deduplicated because the current parsed contract has no stable trade ID.

- Read-only BTCIRT recent-trades collector with conservative local polling interval, raw-payload retention and ingestion-run tracking. See [Nobitex collector contract and limits](docs/nobitex-collector.md).

- Conservative market-data quality checks for stale/future/out-of-order trade rows, duplicate candidates, candle alignment and timestamp gaps. These checks report anomalies without deleting trades or inventing missing candles. See [Nobitex data quality](docs/nobitex-data-quality.md).


## Historical dataset manifests

The reference implementation includes a provenance-aware BTCIRT dataset manifest with observed candle coverage, missing-slot ranges and a deterministic SHA-256 dataset hash. It explicitly labels polled recent-trade data as an observed partial stream: [Historical dataset design](docs/nobitex-historical-dataset.md).

- Deterministic market regime classifier using Wilder ADX and ATR percentage. High-volatility labeling requires an explicit timeframe-specific threshold; it does not infer trend direction, news shocks or liquidity. See [market regime detection](docs/market-regime-detection.md).

- Deterministic long-only spot backtest baseline: close-time signals execute at the next contiguous candle open, with explicit fees/slippage, cash/asset checks and no-lookahead equity accounting. Research limitations are documented in [backtest engine](docs/backtest-engine.md).

- Causal walk-forward evaluation harness: each strategy decision sees only the candle prefix available at that close, next-open execution is enforced, and data gaps are rejected. Each fold resets its balance; see [walk-forward evaluation](docs/walk-forward-evaluation.md).
- Deterministic EMA crossover example for validating the strategy pipeline; illustrative only, not a profitable or live-ready strategy. See [EMA crossover strategy](docs/ema-crossover-strategy.md).


## Skill catalog runtime

The reference implementation includes a read-only skill loader at `reference-implementation/sj_trader/skill_registry.py` with metadata discovery, safe content retrieval and deterministic lexical lookup. The build process bundles all 102 Markdown assets into the Python wheel, and CI verifies the installed package outside the source checkout. It does not execute arbitrary Markdown, grant permissions or authorize orders. Full desktop UI integration and production product shell remain incomplete; see [skill runtime integration](docs/skill-runtime-integration.md).


## Windows desktop shell

A Persian RTL PySide6 desktop shell is now available in `reference-implementation/sj_trader/desktop_app.py`. It includes a real 102-skill browser, explicit status pages and a manual read-only BTCIRT order-book refresh from Nobitex public REST with a two-second request guard and stale-data warning; it deliberately does not fabricate balances or orders. See [Windows quick start](docs/windows-desktop-quickstart.md). Private account access, paper execution, order management, secure credential integration and signed production installer are not yet complete.


## Functional desktop workbench (2026-12-19)

The runnable Windows workbench entry point is sj_trader.workbench_app and the PowerShell launcher is reference-implementation/scripts/run_sj_trader.ps1.

Current connected local workflows:
- Sampled public BTCIRT trade feed, Order Book display, raw-payload provenance and SQLite storage.
- Resumable paginated historical OHLC downloads with manifest coverage and gap reporting.
- GUI Backtest and Walk-Forward against local closed candles.
- Independent Paper ledger connected to RiskGuard, persisted daily PnL checks and manual emergency stop.
- Read-only order-state journal and reconciliation comparison core.

These are not equivalent to a production exchange-connected trading bot. Private API signing/client, live Order Manager integration, remote balance/order reconciliation, clean Windows installer verification and trusted Authenticode signing remain release blockers. The Windows Credential Manager module is storage infrastructure only; no authenticated API client currently consumes it. Live trading remains disabled.

See [updated implementation status](docs/implementation-status-2026-12-19-update.md), [Windows quick start](docs/windows-desktop-quickstart.md), [private API security review](docs/nobitex-private-api-security-review.md), and [Windows release instructions](docs/windows-release.md).


## Nobitex private account connection (read-only)

A first allow-listed private API client and a desktop credential form are now
available. It reads profile, wallets, open BTC/IRT Spot orders and recent BTC/IRT
trades only. Store credentials in Windows Credential Manager and grant the API
key READ permission only. No live order placement or cancellation is implemented.
See [read-only integration security notes](docs/nobitex-readonly-integration.md).
The integration has mocked tests; it is not yet validated against a real account
or the user's network. Skill documents remain reference guidance rather than
executable AI agents.


## Governed AI-to-Paper decision engine

A deterministic five-strategy decision council is now implemented in `reference-implementation/sj_trader/ai_paper.py` and exposed in the Persian workbench as `هوش استراتژی / Paper`. It evaluates EMA, RSI, MACD, Bollinger and Breakout votes with a causal regime gate, requires contiguous fresh BTCIRT candles and a fresh order book, and abstains under unknown/high-volatility regimes. A proposed action can reach only the existing PaperExecutionController after a second evaluation and explicit human confirmation. The strategy confidence display is a vote ratio, not a calibrated probability. The engine is not an LLM and does not execute Skill Markdown; all 102 skills remain draft reference material. See [AI-to-Paper governance](docs/ai-to-paper-governance.md).


## Research-only ML forecaster

A pure-Python three-class softmax baseline for BTCIRT is available at `reference-implementation/sj_trader/ml_forecaster.py`. It uses a chronological train/test split, purges training labels whose forward horizon crosses the split, fits scaling on training data only, fingerprints the input dataset, and reports balanced accuracy, multiclass Brier score and log loss. It has no exchange/order interface and is not connected to Paper execution. See [ML research model and promotion gates](docs/ml-research-model.md).


## Multi-agent ML research (2026-12-19)

Added an expanding-window outer Walk-Forward evaluator, labelled model-drift diagnostics (accuracy/Brier/feature PSI), BTCIRT order-flow analytics, timestamp/provenance-gated news baseline, evidence-weighted Meta-Agent, fail-closed Paper promotion checklist, and a local real-data experiment runner. These modules are research/advisory components; Paper promotion is not wired to an execution controller and Live remains disabled. News currently uses an operator-maintained exact-domain allowlist and transparent keyword sentiment, not a licensed live news feed or semantic AI. Run `scripts/run_ml_btcirt_experiment.py` only after a local Nobitex BTCIRT backfill; see [multi-agent ML research and promotion controls](docs/multi-agent-ml-research-roadmap.md).


### Delayed-label drift monitoring

The research package now includes `sj_trader.prediction_ledger.PredictionLedger` for durable SQLite forecast records and horizon-gated realised labels, plus `sj_trader.drift_service.evaluate_persisted_drift` to rebuild a frozen reference/current window from labelled records. The Meta-Agent emits advisory `BULLISH_BIAS` / `BEARISH_BIAS` / `ABSTAIN` states, never order verbs. Continuous scheduling and live forecast-to-ledger integration are not yet enabled.


## Market structure analysis

- Added `skills/market-structure-analysis/SKILL.md` and `reference-implementation/sj_trader/market_structure.py`.
- The engine timestamps pivots only after right-side confirmation bars close, compares HH/LH/HL/LL, detects close-confirmed BOS/CHoCH, wick-and-close liquidity sweeps, and pivot-centered price zones.
- These are descriptive research features. They do not infer actual institutional intent or independently authorize a trade.
- Unit coverage: `reference-implementation/tests/test_market_structure.py`.


### Point-in-time price-action context

sj_trader.price_action_context combines candlestick morphology and confirmed market structure across explicitly declared timeframes. Candle timestamps are interval starts; each feature becomes available only at start_ms + interval_ms. The engine rejects gaps and excludes unfinished higher-timeframe bars at each as-of timestamp. Walk-forward context snapshots are descriptive OHLCV-derived features only; they are not independent evidence, trade signals, or order permissions.
