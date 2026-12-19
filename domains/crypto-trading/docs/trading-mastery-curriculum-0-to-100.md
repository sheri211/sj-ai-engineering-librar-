# Trading Mastery Curriculum: 0 to 100

Date: 2026-12-20  
Application target: SJ Trader, Nobitex BTCIRT, Spot only.  
Purpose: establish a rigorous learning and engineering standard before promoting any strategy into Paper or Live execution.

> This curriculum is an engineering and education framework, not a promise of profit or a recommendation to trade.

## Operating principles

- A signal is a hypothesis, not an instruction to place an order.
- Risk and execution constraints are evaluated before any strategy output can become an order intent.
- Research, backtest, paper, and live are distinct permission domains.
- Every metric must identify its data source, time interval, sample count, assumptions, and limitations.
- No look-ahead, fabricated fills, invented historical data, or unverified exchange semantics.
- Spot BTCIRT only in the initial release. No leverage, margin, shorting, borrowing, withdrawal, or transfer.
- Live order placement remains disabled until independent account, order lifecycle, fee, recovery, and reconciliation evidence is complete.

## Competency map (0–100)

### Level 1 — Market foundations (0–10)
1. What a market is: participants, matching engine, bids, asks, trades.
2. Base/quote assets; BTCIRT means BTC quoted in Iranian toman/rial convention as defined by the exchange API. Never mix toman and rial.
3. Price, quantity, notional, tick size, lot/minimum size, precision.
4. Last price versus best bid/ask versus midpoint.
5. Spread, depth, liquidity, volatility, volume.
6. Spot versus margin, futures, perpetuals; understand but do not enable excluded products.
7. Trading sessions and 24/7 crypto market behavior.
8. Fees and fee tiers; maker/taker classification must follow exchange documentation.
9. Custody, API key permissions, account security, exchange/counterparty risk.
10. Difference between investing, speculation, market making, arbitrage, and execution.

Checkpoint: explain a BTCIRT quote and calculate spread, midpoint, notional, and round-trip cost without confusing IRR/IRT.

### Level 2 — Orders and execution (10–20)
1. Market order: execution priority, uncertain price, depth sweep.
2. Limit order: price protection, non-fill and partial-fill risk.
3. Stop and stop-limit concepts; verify whether the venue supports each order type before use.
4. Time-in-force concepts: GTC, IOC, FOK, post-only; do not assume Nobitex supports them.
5. Maker/taker and queue priority.
6. Partial fills, cancel/replace, rejected orders, expired orders.
7. Slippage and implementation shortfall.
8. Spread crossing and market impact.
9. Latency: signal time, client submit, exchange arrival, acknowledgement, fill time.
10. Idempotency, client order IDs, duplicate submit protection, timeout recovery.

Checkpoint: construct a complete order-state diagram and demonstrate why a timeout is not proof that an order failed.

### Level 3 — Charts and data literacy (20–30)
1. OHLCV definitions and candle interval start/close semantics.
2. Candle is not available until its close boundary.
3. Gaps, duplicates, out-of-order events, timezone, Unix seconds versus milliseconds.
4. Volume and quote/base volume distinctions.
5. Log and linear scales.
6. Returns: arithmetic, log, cumulative.
7. Realized volatility and range.
8. Data quality: missingness, stale observations, outliers, schema changes.
9. Raw payload retention, hashes, parser versions, source provenance.
10. Historical candle endpoint versus recent-trades feed versus order-book snapshots.

Checkpoint: audit one BTCIRT dataset and produce a manifest with exact time range, expected/observed bars, gaps, duplicates, timestamp semantics, and SHA-256.

### Level 4 — Technical analysis and price action (30–40)
1. Trend and range regimes.
2. Swing highs/lows; confirmation delay and causal pivots.
3. HH, HL, LH, LL.
4. Support/resistance as zones, not exact magic prices.
5. Break of Structure and Change of Character with close confirmation.
6. Liquidity sweep versus genuine breakout; wick and close behavior.
7. Candle anatomy: body, upper/lower wick, range, close location.
8. Doji, engulfing, inside/outside bar, expansion bars; geometry is not a standalone signal.
9. Multi-timeframe alignment and incomplete higher-timeframe bars.
10. Context: volatility, volume, liquidity, location, and regime.

Checkpoint: explain a chart setup using only information available at that timestamp; identify what is still unknown.

### Level 5 — Indicators and quantitative features (40–50)
1. Moving averages: SMA, EMA, lag and warm-up.
2. RSI: calculation, lookback, interpretation limits.
3. MACD: components and parameter sensitivity.
4. ATR and volatility-normalized sizing.
5. Bollinger Bands and rolling statistics.
6. Momentum, rate of change, trend slope.
7. Volume features and robust normalization.
8. Feature scaling fit only on training data.
9. Correlated indicators and redundant evidence.
10. Indicator stability across assets, regimes, and timeframes.

Checkpoint: implement features causally and prove that appending future candles cannot change historical feature values.

### Level 6 — Market microstructure (50–60)
1. Limit order book structure and price-time priority.
2. Bid/ask depth and quote notional.
3. Spread and depth imbalance.
4. Microprice and its assumptions.
5. Depth concentration and liquidity holes.
6. Order-book snapshots are observations, not a full event-by-event book history.
7. Snapshot age, exchange timestamp, local capture time.
8. Trade aggressor-side inference only when venue semantics are documented.
9. Queue position, hidden liquidity, cancellations, and market impact.
10. Execution quality: arrival price, VWAP, implementation shortfall, fill ratio.

Checkpoint: replay a stored book as-of execution arrival, report full/partial/missing depth, and never label a hypothetical sweep as an actual fill.

### Level 7 — Strategy design (60–70)
1. Write a falsifiable hypothesis before coding.
2. Define entry, exit, invalidation, sizing, cooldown, and no-trade conditions.
3. Trend following, momentum, mean reversion, breakout, range trading.
4. Regime filters and regime-specific failure modes.
5. Multi-timeframe features without future leakage.
6. Position sizing: fixed notional, volatility targeting, risk-budget approaches.
7. Portfolio exposure and correlated positions.
8. Parameter simplicity and avoiding curve fitting.
9. Benchmark against Always Flat, Buy & Hold, and a simple momentum baseline.
10. Record every experiment, including failed variants.

Checkpoint: a strategy specification must be deterministic, testable, and independent of UI behavior.

### Level 8 — Risk management (70–80)
1. Risk of ruin and why win rate alone is insufficient.
2. Expectancy: win probability, average win, average loss, costs.
3. Risk per trade and maximum exposure.
4. Stop distance versus position size.
5. Maximum daily loss and drawdown controls.
6. Volatility spikes, gaps, and stop execution risk.
7. Correlation and concentration.
8. Kill switch, cooldown, stale-data halt, loss-streak halt.
9. Capital and fee-asset accounting.
10. Restart-safe risk state and operator-controlled reset.

Checkpoint: prove risk limits cannot be bypassed by UI, AI agents, restarts, duplicate events, or partial failures.

### Level 9 — Backtesting and statistical validation (80–90)
1. Event-time and point-in-time correctness.
2. Chronological train/validation/test splits.
3. Walk-forward and expanding-window validation.
4. Purging and embargo for overlapping labels/horizons.
5. Look-ahead, survivorship, selection, and data-snooping bias.
6. Nested model/parameter selection.
7. Fees, spread, slippage, latency, rejections, partial fills, and liquidity constraints.
8. Net returns, drawdown, turnover, exposure, Sharpe/Sortino caveats, tail risk.
9. Confidence intervals, block bootstrap, multiple comparisons, out-of-sample stability.
10. Regime analysis and untouched final holdout.

Checkpoint: no promotion unless all baselines, costs, data manifests, folds, and uncertainty estimates are reproducible.

### Level 10 — Production trading systems (90–100)
1. Market-data adapter and schema versioning.
2. Durable event log and deterministic replay.
3. Strategy process isolated from exchange credentials.
4. Risk gateway between strategy and order router.
5. Narrow exchange endpoint allowlist and request signing.
6. Order lifecycle, idempotency, reconciliation and recovery.
7. Secret storage in Windows Credential Manager/DPAPI.
8. Structured logs, metrics, alerts, health checks, and audit trail.
9. Installer, upgrades, backups, rollback, crash recovery, signed releases.
10. Forward paper soak, operational runbooks, incident response, and staged release gates.

Checkpoint: a Live release requires explicit human approval, least-privilege API key, independent balance/order/trade/fee reconciliation, proven kill switch, and successful forward paper operation. Passing a backtest is not sufficient.

## Mathematical essentials

### Quote and spread
- Midpoint = (best_bid + best_ask) / 2
- Absolute spread = best_ask - best_bid
- Spread bps = (best_ask - best_bid) / midpoint × 10,000

### Notional and cost
- Quote notional = base_quantity × execution_price
- Approximate round-trip friction in bps can be modeled as fees on both sides + spread crossing + slippage on both sides. Exact treatment depends on fee currency and fill prices; calculate per fill, not from a single average when possible.

### Expectancy
- Expectancy per trade = P(win) × average_win − P(loss) × average_loss − all trading costs.
- Win rate alone does not determine expectancy.

### Drawdown
- Drawdown(t) = equity(t) / prior_peak_equity(t) − 1
- Maximum drawdown is the most negative drawdown over the evaluated path.

### Risk-adjusted metrics
- Sharpe and Sortino depend on sampling frequency, return distribution, annualization, and sample size. Always disclose conventions and uncertainty; they are not guarantees.

## Mandatory strategy research template

Every candidate strategy must document:
- hypothesis and market regime;
- instrument, venue, timeframe, and data source;
- signal availability timestamp;
- entry/exit/invalidation rules;
- sizing and portfolio constraints;
- order type and execution assumptions;
- fee, spread, slippage, latency, partial-fill and rejection assumptions;
- training/validation/OOS periods and fold construction;
- baselines and all metrics;
- sensitivity and regime breakdown;
- confidence intervals and multiple-testing controls;
- failure modes and conditions for abstaining;
- reproducible dataset, code, configuration, and report hashes.

## SJ Trader implementation mapping

Already present in the project (must still be verified against current main and actual local runtime):
- candle geometry and market structure;
- multi-timeframe price-action context with closed-bar filtering;
- order-book depth, point-in-time replay, latency scenarios, execution-quality diagnostics;
- cost sensitivity, nested ML selection, walk-forward research;
- persistent local ledger and fee-audit gates;
- paper execution and risk-state persistence;
- read-only Nobitex private client surface.

Known evidence gaps:
- no independently verified real-account API response;
- no continuous local order-book capture/forward soak yet;
- no exchange-verified fee currency for every fill;
- no proven profitable out-of-sample strategy;
- no approved live execution route;
- 102 authored skills remain Draft and are not equivalent to 102 validated competencies.

## Learning and promotion policy

The 0–100 score is a curriculum progression, not a measure of trading skill or probability of profit. Each level must be passed with an artifact, test, or explanation. No level is passed by reading alone. A strategy may be rejected at any level if evidence fails.

## Primary references

- Investor.gov, order types: https://www.investor.gov/introduction-investing/investing-basics/how-stock-markets-work/types-orders
- Investor.gov, stop and stop-limit orders: https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-15
- CFTC, virtual currency risks: https://www.cftc.gov/LearnAndProtect/AdvisoriesAndArticles/understand_risks_of_virtual_currency.html
- Freqtrade, backtesting: https://www.freqtrade.io/en/2026.5/backtesting/
- Freqtrade, lookahead analysis: https://www.freqtrade.io/en/stable/lookahead-analysis/
- Freqtrade, strategy quickstart and dry-run caveats: https://www.freqtrade.io/en/2026.5/strategy-101/
- Nobitex API documentation: https://github.com/nobitex/docs-api
- Hummingbot strategy architecture: https://hummingbot.org/strategies/
- NautilusTrader architecture: https://nautilustrader.io/docs/latest/concepts/overview/
