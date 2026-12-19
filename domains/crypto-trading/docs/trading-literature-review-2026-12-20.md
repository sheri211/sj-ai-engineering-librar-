# Trading Literature Review and Study Plan

Date: 2026-12-20  
Scope: spot crypto execution and systematic trading, with SJ Trader initially limited to Nobitex BTCIRT.  
Status: curated literature map and engineering interpretation; not a claim that every book has been read cover-to-cover or that any strategy is profitable.

## How to use this review

Study original sources and reproduce claims. Do not copy a chart pattern, indicator, or strategy into production because a book describes it. For each claim, record:
- exact market/instrument and sample period;
- data frequency and source;
- whether the result is gross or net of costs;
- whether it is in-sample, out-of-sample, or live;
- execution assumptions;
- statistical uncertainty and multiple-testing exposure;
- what would falsify the claim on BTCIRT.

Copyright note: this document provides short bibliographic descriptions and independent summaries, not copied book chapters or articles.

## Core book syllabus

### 1. Market structure and execution
**Larry Harris — Trading and Exchanges: Market Microstructure for Practitioners (Oxford University Press, 2002).**
Why study it: the mechanics of markets, traders, order types, price/time priority, liquidity suppliers, volatility, and market structure. It is the foundational text for understanding why bid/ask, queue priority, and execution costs matter.
SJ Trader application: model orders and order states explicitly; do not assume a limit order fills just because price touched it.
Publisher: https://academic.oup.com/book/52292

**Joel Hasbrouck — Empirical Market Microstructure (Oxford University Press, 2007).**
Why study it: empirical methods for trading mechanisms, information asymmetry, inventory, time-series analysis of trades and quotes, and transaction costs.
SJ Trader application: measure spread, price impact, and quote/trade dynamics from time-stamped data; distinguish measured effects from inferred ones.
Publisher: https://academic.oup.com/book/52241

**Anatoly B. Schmidt — Financial Markets and Trading: An Introduction to Market Microstructure and Trading Strategies (Wiley, 2011).**
Why study it: bridges market microstructure, return distributions, technical/statistical-arbitrage strategies, backtesting, and execution scheduling.
SJ Trader application: use it as a bridge from market mechanics to systematic strategy research.
Publisher: https://www.wiley.com/en-us/financial-markets-and-trading-an-introduction-to-market-microstructure-and-trading-strategies-p-9780470924129

### 2. Technical analysis and price action
**John J. Murphy — Technical Analysis of the Financial Markets (New York Institute of Finance, 1999 edition).**
Why study it: broad reference for chart construction, trends, support/resistance, chart patterns, moving averages, oscillators, volume, and intermarket context.
Caution: it is a descriptive reference, not proof that each pattern has a durable net edge.
SJ Trader application: translate subjective chart language into explicit, causal, testable definitions.

**Steve Nison — Japanese Candlestick Charting Techniques (2nd edition, 2001).**
Why study it: candle terminology, body/wick geometry, and traditional interpretations.
Caution: traditional names such as hammer or shooting star require location and prior-trend context; candle shape alone is not a trade signal.
SJ Trader application: retain raw geometry (body/range, wick ratios, close location) and test context interactions separately.

**Perry J. Kaufman — Trading Systems and Methods (6th edition, 2013).**
Why study it: systematic indicators, trend and countertrend systems, volatility, seasonality, system design, and evaluation.
Caution: large strategy catalogs increase multiple-testing and selection-bias risk.
SJ Trader application: treat each rule as a hypothesis and record every tested variant.

### 3. Quantitative and algorithmic trading
**Ernest P. Chan — Quantitative Trading: How to Build Your Own Algorithmic Trading Business (2nd edition, 2013).**
Why study it: practical strategy research, data, backtesting, execution, and operational considerations.
Caution: examples are not turnkey BTCIRT strategies; market and venue assumptions differ.
SJ Trader application: research workflow and experiment discipline.

**Ernest P. Chan — Algorithmic Trading: Winning Strategies and Their Rationale (2013).**
Why study it: mean reversion, momentum, statistical methods, and implementation examples.
Caution: published examples can decay, be crowded, or fail after costs and venue changes.
SJ Trader application: reproduce hypotheses under current BTCIRT data, with conservative execution.

**Marcos López de Prado — Advances in Financial Machine Learning (2018).**
Why study it: financial labels, leakage-aware validation, sample weights, feature importance, meta-labeling, and backtest overfitting.
Caution: advanced methods do not compensate for poor data or a weak economic hypothesis.
SJ Trader application: purging/embargo where labels overlap, nested selection, robust uncertainty, and strict out-of-sample discipline.

**Peng Liu — Quantitative Trading Strategies Using Python: Technical Analysis, Statistical Testing, and Machine Learning (Springer, 2023).**
Why study it: an applied Python-oriented introduction connecting technical features, statistical tests, risk, optimization, and ML.
Caution: implementation examples require independent review, leakage checks, and cost-aware testing.
Publisher: https://link.springer.com/book/10.1007/978-1-4842-9675-2

## Primary research papers

### Technical rules and chart patterns
**Brock, Lakonishok & LeBaron (1992), “Simple Technical Trading Rules and the Stochastic Properties of Stock Returns,” Journal of Finance 47(5), 1731–1764.**
Contribution: studies moving-average and trading-range-break rules on long historical Dow Jones data, using bootstrap methods against several null models.
Interpretation: important evidence that simple technical rules can contain conditional information in a specific historical sample. It does not prove a current BTCIRT strategy remains profitable after modern fees, spread, slippage, and selection effects.
DOI: https://doi.org/10.1111/j.1540-6261.1992.tb04681.x

**Lo, Mamaysky & Wang (2000), “Foundations of Technical Analysis: Computational Algorithms, Statistical Inference, and Empirical Implementation,” Journal of Finance 55(4), 1705–1765.**
Contribution: formalizes chart-pattern recognition with nonparametric methods and tests conditional return distributions.
Interpretation: supports systematic, reproducible pattern definitions rather than subjective visual labeling. The sample is U.S. equities, not BTCIRT.
NBER: https://www.nber.org/papers/w7613

### Backtest overfitting and selection bias
**Bailey, Borwein, López de Prado & Zhu (2015), “The Probability of Backtest Overfitting,” Journal of Computational Finance.**
Contribution: proposes combinatorially symmetric cross-validation to estimate the probability that a selected backtest is overfit.
Interpretation: a single holdout is not always enough after many strategy/parameter trials. Keep a complete experiment ledger and account for the number of trials.
SSRN: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326253

**Bailey & López de Prado (2014), “The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality,” Journal of Portfolio Management 40(5), 94–107.**
Contribution: adjusts Sharpe-ratio interpretation for selection bias, non-normal returns, and multiple trials.
Interpretation: do not rank hundreds of strategy variants by raw Sharpe and report the winner as genuine edge.
Paper: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551

### Execution and market impact
**Almgren & Chriss (2001), “Optimal Execution of Portfolio Transactions,” Journal of Risk 3(2), 5–39.**
Contribution: formalizes the trade-off between market impact and timing risk when executing a parent order over time.
Interpretation: execution is an optimization problem; urgent execution can cost more, while waiting increases price risk.
SJ Trader application: separate signal quality from execution quality and evaluate both.
Reference: https://www.math.nyu.edu/faculty/chriss/optliq_f.pdf

## Technical-analysis evidence: balanced interpretation

The literature does not support a universal statement that technical analysis always works or never works. Results depend on:
- market and venue;
- sample period and regime;
- rule definition and parameter selection;
- data quality and timestamp conventions;
- transaction costs and liquidity;
- multiple testing and publication/selection bias;
- whether the strategy was evaluated out of sample.

A valid SJ Trader conclusion must be specific: for example, “this fully specified BTCIRT rule had this net result over these exact unseen periods under these stated execution assumptions.” Avoid claims such as “engulfing works” without a falsifiable definition and evidence.

## Strategy families to study and test

For each family, build a baseline, define a hypothesis, and test it separately before combining signals.

1. Trend following: moving-average cross/slope, channel breakout, market-structure trend.
2. Momentum: time-series momentum, rate-of-change, RSI/MACD as features.
3. Mean reversion: rolling z-score, Bollinger deviation, short-horizon reversal; only when spread/depth permit.
4. Breakout: range expansion and close-confirmed level break; test false-break and retest variants separately.
5. Volatility regime: ATR/realized-volatility filters and volatility targeting.
6. Volume/flow: volume surprise and trade-flow features only when exchange-side semantics are verified.
7. Order-book features: spread, depth, imbalance, microprice, depth contraction; snapshots are not full event streams.
8. Multi-timeframe context: only closed higher-timeframe bars available at decision time.
9. Statistical arbitrage: pairs/cointegration only if instrument availability, stable relationship, and shorting/borrow constraints are compatible; not assumed for the initial Spot-only product.
10. Execution strategies: passive limit versus aggressive limit/marketable limit, with fill probability and adverse selection measured.

## Required experimental design for every strategy

1. State a falsifiable economic hypothesis.
2. Specify symbol, venue, timeframe, decision timestamp, and data source.
3. Define signal, entry, exit, stop/invalidation, sizing, cooldown, and no-trade conditions.
4. Freeze the raw dataset and manifest; validate gaps, duplicates, timezone, candle close, and hashes.
5. Split chronologically; use walk-forward and nested selection. Purge/embargo overlapping labels when needed.
6. Fit feature transforms and thresholds only inside training data.
7. Compare identical timestamps and initial equity against Always Flat, Buy & Hold, and a simple momentum baseline.
8. Simulate fees, spread, slippage, latency, depth, partial fills, rejections, and cancellations. Label assumptions as assumptions unless exchange-verified.
9. Report net return, maximum drawdown, turnover, exposure, fees by asset, fill ratio, rejection rate, Sharpe/Sortino with caveats, and regime-level results.
10. Use uncertainty intervals and multiple-testing controls; preserve all trials, including failed ones.
11. Run forward Paper; reconcile orders, fills, balances, and fees independently.
12. Reject the strategy if its edge disappears under plausible costs, fails out-of-sample, or cannot be reproduced.

## Nobitex-specific data facts and caveats

Official API documentation describes:
- Order book: `GET /v3/orderbook/SYMBOL`, with bids, asks, last update and last trade price; public endpoint, no token.
- Recent trades: `GET /v2/trades/SYMBOL`, public endpoint; sample rows include time, price, volume and type. Do not assume `type` is aggressor-side semantics unless explicitly documented.
- OHLC history: `GET /market/udf/history`, with resolution and Unix-second from/to parameters; validate returned timestamps and interval phase.
- The API docs' examples show BTCIRT and use RLS/IRT conventions in different endpoints. Normalize currency units explicitly; never assume that a field named RLS is already toman.

Reference: https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md

## Study order and deliverables

Phase A — Foundations:
- Read Harris chapters on market structure, orders, liquidity and price priority.
- Produce a BTCIRT order-book worksheet: midpoint, spread bps, cumulative depth, quote notional, and sweep cost.
- Explain market, limit, maker/taker, partial fill, cancel, reject, and timeout recovery.

Phase B — Charts and price action:
- Use Murphy and Nison for terminology, then Lo et al. for objective pattern definition.
- Implement causal definitions and test confirmation time, gaps, and higher-timeframe closure.
- Deliver a pattern report with conditional outcome distributions, not subjective win claims.

Phase C — Systematic strategies:
- Use Kaufman and Chan to build a small, pre-registered strategy set.
- Keep parameter counts low; log every experiment.
- Compare each candidate to simple baselines.

Phase D — Quantitative validation:
- Study López de Prado, Bailey et al., and Schmidt.
- Add nested walk-forward, cost sensitivity, uncertainty and multiple-testing controls.
- Preserve a final untouched holdout.

Phase E — Execution and operations:
- Study Harris, Hasbrouck, and Almgren–Chriss.
- Validate order-state recovery, depth-aware paper fills, and independent ledger reconciliation.
- Run a forward paper soak before considering any live path.

## Current SJ Trader boundaries

- Initial venue/instrument: Nobitex BTCIRT Spot.
- No margin, leverage, short, borrowing, withdrawal, transfer, or arbitrary API escape hatch.
- Private API verification remains read-only until independently proven.
- Live order placement remains disabled.
- A 70% accuracy target is not evidence of profitability. Economic expectancy after costs, drawdown, and uncertainty matter more.
