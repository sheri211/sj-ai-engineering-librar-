# SJ Quant Trading Domain

This domain is the reusable engineering and research foundation for **SJ Autonomous Crypto Trader**, targeting Nobitex spot markets.

## Product constraints carried forward
- Initial exchange: Nobitex; market-data and trading access only through documented official API.
- Initial market: BTCIRT (configurable after validation).
- Spot only. No margin, leverage, futures, borrowing, or withdrawals.
- Initial capital previously specified: 1,000,000 toman. This is a user-provided test constraint, not a recommendation or promise of returns.
- Modes must be isolated: research, backtest, paper, and live.
- Live trading remains disabled until explicit configuration, credential validation, risk checks, and operational readiness gates pass.
- Persian-first Windows desktop UX; local-first operation.
- No profit, win-rate, or monthly-return guarantees.

## Domain map
- `skills/`: individual agent skills.
- `docs/`: architecture, trading policy, threat model, research protocol, operations.
- `sources/`: primary references, upstream repositories, licenses, review status.
- `evaluations/`: skill test cases and acceptance criteria.
- `schemas/`: machine-readable strategy and risk contracts.

## Status
Foundation and source register are being established. This folder is **not a trading application** and does not place orders. Skills are not considered production-ready until their tests and evidence checks pass.
