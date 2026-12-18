---
name: trading-bot-taxonomy
description: Classify trading bot and strategy designs, determine required market evidence, risks, and suitability before implementation.
version: 1.0.0
status: draft
---

# Trading Bot Taxonomy

## Workflow
1. Identify venue, instrument, spot/derivatives permissions, quote asset, timeframe and deployment constraints.
2. Classify the request: directional, mean-reversion, grid/DCA, market-making, arbitrage, execution, portfolio allocation, event-driven or ML-assisted.
3. For each candidate, state its economic hypothesis and the source of expected edge.
4. List required data: trades, candles, order book depth, fees, funding, borrow, news, on-chain, or cross-venue feeds.
5. Reject strategies whose data is unavailable or whose execution requirements exceed venue capabilities.
6. Model inventory, spread, adverse selection, queue position, fees, latency and market impact where relevant.
7. Define regime assumptions, failure modes, risk controls and kill criteria.
8. Evaluate using leakage-safe out-of-sample tests and conservative costs.
9. Record why a strategy is accepted, rejected or research-only.

## Hard rules
- A grid or DCA schedule is not inherently profitable.
- Market making is not risk-free spread capture; inventory and adverse selection can dominate.
- Arbitrage is not guaranteed; transfer, execution, fee and settlement risks matter.
- Reinforcement learning and LLM-generated signals are research candidates, not privileged execution authorities.
- Do not recommend leverage or derivatives when the product scope is spot-only.

## Acceptance
Every catalogued strategy has a strategy card with hypothesis, data contract, costs, risks, test plan and explicit deployment status.


## Purpose
Classify strategy and automation families by their required data, execution assumptions, economic hypothesis and failure modes.

## Validation
Every strategy card states spot-only compatibility, data requirements, costs, risks, test plan and deployment status. Leverage, futures, borrowing and withdrawal capabilities are out of scope.

This skill grants no order authority and cannot enable live trading.
