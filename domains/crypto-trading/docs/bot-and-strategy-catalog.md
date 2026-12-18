# Algorithmic Trading Bot & Strategy Catalog

This is a research taxonomy, not a recommendation to deploy every strategy. Each strategy requires market-specific evidence, realistic costs, risk approval and a documented stop condition.

## Directional / trend
- Moving-average trend and crossover systems
- Donchian/channel breakout
- Time-series momentum
- Supertrend-style volatility trend
- Multi-timeframe trend confirmation
- Trend pullback / continuation
- Volatility breakout
- Adaptive trend filters

## Mean reversion / statistical
- Bollinger-band reversion
- RSI/stochastic reversion
- Z-score deviation from rolling mean
- Cointegration / pairs trading (requires suitable related instruments)
- OU-process / spread reversion (model assumptions must be tested)
- VWAP deviation reversion (only where volume data supports it)
- Range-bound regime systems

## Execution / liquidity provision
- Grid trading (inventory and trend-risk aware)
- DCA / scheduled accumulation (not inherently an edge)
- TWAP execution
- VWAP execution
- POV / participation-rate execution
- Limit-order placement and queue-aware execution
- Market making / Avellaneda–Stoikov family (requires spread, inventory, adverse-selection and queue models)
- Inventory skew and quote management

## Arbitrage / relative value
- Cross-venue price arbitrage
- Triangular arbitrage
- Spot/perpetual basis (out of initial spot-only scope)
- Funding-rate arbitrage (out of initial scope)
- Statistical pairs / basket relative value
- Latency arbitrage (not a target; requires specialized infrastructure and can be harmful/fragile)

## Event / sentiment / on-chain
- News/event reaction
- Social sentiment signals
- On-chain flow/metrics
- Exchange flow and reserve indicators
- Listing/delisting event filters
- Macro/event calendar filters
All such signals require timestamped provenance, licensing review, manipulation detection and latency-aware evaluation.

## ML / AI-assisted
- Supervised return/risk classification
- Regime classification
- Volatility forecasting
- Anomaly detection
- Bayesian/ensemble uncertainty
- Reinforcement learning (research-only until rigorous offline evaluation and safe action constraints)
- LLM research assistant for summarization and experiment explanation
- LLM strategy planner constrained to structured proposals; never direct order authority

## Portfolio / allocation
- Volatility-targeted allocation
- Risk parity / inverse-volatility
- Momentum ranking / rotation
- Maximum diversification
- Cash-aware allocation
- Drawdown-aware de-risking
- Correlation and concentration constraints

## Bot operating patterns
- Single strategy / single symbol
- Multi-strategy portfolio
- Multi-symbol scanner
- Signal aggregator
- Execution-only scheduler
- Market-data recorder
- Paper-trading simulator
- Reconciliation/monitoring sentinel

## Nobitex initial applicability
Start with spot-only BTCIRT. Grid, market-making, arbitrage and high-frequency approaches are not assumed suitable: validate actual fee schedule, spread, depth, rate limits, minimum order size, latency and available inventory first. Cross-exchange, leverage, futures, margin and withdrawals are explicitly excluded from the first release.


## Professional research playbook
See [Professional Strategy Playbook](professional-strategy-playbook.md) for regime-aware selection, failure modes, evaluation requirements and the initial BTCIRT spot research priority. Use the [professional-strategy-research skill](../skills/professional-strategy-research/SKILL.md) before proposing or validating a strategy. Popularity or backtest ranking is not evidence of a deployable edge.
