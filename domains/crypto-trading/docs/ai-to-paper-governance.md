# Governed AI-to-Paper Trading

## What this component is
`sj_trader.ai_paper.AIPaperOrchestrator` is a deterministic, five-strategy decision council. It evaluates EMA crossover, RSI, MACD, Bollinger and breakout signals over closed BTCIRT candles, then applies a causal market-regime gate. It can submit a simulated order only through `PaperExecutionController`.

It is not an LLM, does not execute Skill Markdown, does not call external AI services, and does not have a Nobitex order client. The term AI in the product UI must be described as assisted strategy intelligence until a separately governed model is integrated.

## Decision policy
- Only BTCIRT Spot.
- Minimum 60 contiguous, closed candles; any gap, future candle, stale candle or stale/future order book causes rejection.
- Unknown and high-volatility regimes abstain.
- Uptrend: buy consensus only; countertrend sell signals are blocked.
- Downtrend: sell consensus only; countertrend buy signals are blocked.
- Range: RSI and Bollinger must agree.
- No signal, disagreement or insufficient evidence means HOLD.
- Confidence is a vote ratio, not a probability of profit or calibrated forecast.
- Each proposed order is passed through the existing Paper RiskGuard, balance/depth checks, fees and SQLite ledger.
- The controller must already be explicitly enabled by an operator. Startup is halted.
- There is no path to live orders, withdrawals or transfers.

## Skill governance
The 100 catalog entries are currently draft. They are documentation/reference content only. Their Markdown is untrusted input and is never interpreted as executable instructions. Promotion requires source review, tests and status change; a skill cannot grant permissions or bypass RiskGuard.

## Research and validation limits
This baseline is deliberately conservative, not a claim of profitability. It does not yet include a calibrated ML model, NLP news ingestion, order-flow alpha, portfolio optimizer, parameter search or online learning. Before trusting results, collect a sufficiently long Nobitex BTCIRT dataset, validate its manifest and gaps, run walk-forward/out-of-sample tests, include realistic fee/slippage/depth and perform a prolonged paper soak. Do not tune against the final test period.

## Reference design sources
- Freqtrade strategy lifecycle, dry-run, backtesting and hyperopt: https://www.freqtrade.io/en/stable/strategy-customization/ and https://www.freqtrade.io/en/latest/backtesting/
- Hummingbot Strategy V2 separation of controllers/executors and market-data provider: https://hummingbot.org/strategies/v2-strategies/ and https://hummingbot.org/strategies/v2-strategies/controllers/
- QuantConnect LEAN event-driven engine and look-ahead bias guidance: https://www.quantconnect.com/docs/v2/writing-algorithms/key-concepts/algorithm-engine and https://www.quantconnect.com/docs/v1/key-concepts/understanding-time

These projects are architectural references; their code is not copied into this repository.
