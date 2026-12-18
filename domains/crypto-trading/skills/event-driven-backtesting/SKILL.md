---
name: event-driven-backtesting
description: Design deterministic event-driven spot backtests with explicit timing, order lifecycle, balances, fees and reproducible replay.
version: 1.0.0
status: draft
---
# Event-Driven Backtesting

## Purpose
Define a causally correct simulator for spot strategies, separating signal generation, order intent, execution simulation and portfolio accounting.

## Workflow
1. Define event schemas for market data, strategy decisions, order intents, fills, fees, balances and clock events.
2. Use a single deterministic event ordering rule and monotonic event-time processing.
3. Make strategies consume only events available at the decision timestamp.
4. Persist intent before simulated submission and model accepted, rejected, partial, canceled and unknown states.
5. Model next executable price, spread, fees, slippage, minimum notional, precision and available depth.
6. Maintain quote/base ledgers with Decimal; reserve funds for open orders and prevent double spending.
7. Replay identical event streams with fixed configuration and assert byte-stable result fingerprints.
8. Compare against cash/no-trade and Buy & Hold under identical window and cost assumptions.

## Validation
- Tests prove no same-close lookahead, no future event access and deterministic replay.
- Scenarios cover partial fills, rejection, insufficient balance, cancel races and process restart.
- Accounting invariants reconcile starting equity, cash, inventory, fees and marked equity.
- A backtest must never call exchange endpoints or create real orders.


This skill grants no order authority and cannot enable live trading.
