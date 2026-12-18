# 0–100 Skill Roadmap

The number is a coverage index, not a claim that 100 skills are already implemented. Audit on 2026-12-18: 39 skill files are authored; all are draft, none are yet independently reviewed/validated/stable. See [skill coverage audit](skill-coverage.md).

| Range | Domain | Planned skills |
|---|---|---|
| 01–10 | Market foundations | market microstructure; order book; trades/ticks; OHLCV; spread/depth; liquidity; volatility; fees; symbol precision; market regimes |
| 11–20 | Quant research | hypothesis design; technical indicators; feature engineering; time-series statistics; stationarity; regime detection; factor research; benchmark design; experiment tracking; reproducibility |
| 21–30 | Backtesting | event-driven simulation; vectorized research; point-in-time data; no-lookahead; walk-forward; purged CV; overfit diagnostics; fill models; fee/slippage models; robustness analysis |
| 31–40 | Risk & portfolio | position sizing; exposure limits; drawdown; daily loss; VaR/CVaR; volatility targeting; concentration; liquidity risk; stress testing; kill switch |
| 41–50 | Execution | limit/market semantics; order lifecycle; idempotency; partial fills; cancel/replace; timeout recovery; reconciliation; rate limits; retry policy; execution quality |
| 51–60 | Nobitex adapter | auth contract; public REST; private REST; WebSocket; symbol metadata; balances; order placement; order status; trade history; contract conformance |
| 61–70 | Data engineering | ingestion; event timestamps; data quality; gap detection; deduplication; SQLite schema; migrations; retention; backups; replay |
| 71–80 | AI/ML governance | leakage-safe ML; calibration; uncertainty; drift detection; explainability; model registry; agent boundaries; tool contracts; human governance; adversarial evaluation |
| 81–90 | Security & reliability | Windows secret store; least privilege; threat modeling; dependency audit; secure updates; crash recovery; observability; incident response; clock sync; network hardening |
| 91–100 | Product & release | Persian RTL UX; desktop architecture; configuration validation; audit reports; packaging; signing; CI; integration tests; paper soak; live release gate |

## Priority order
Build and test 01–10, 21–30, 31–40, 41–50 and 51–60 before any autonomous live trading. ML/AI is not a substitute for market data quality, a measurable edge, execution correctness or risk controls.

## Implemented skill IDs (authored, draft only)

The current 39 authored skills are:
`nobitex-api-contract`, `quant-research-validation`, `trading-bot-taxonomy`,
`order-execution-safety`, `portfolio-risk-controls`, `market-data-quality`,
`strategy-validation`, `secure-exchange-credentials`, `professional-strategy-research`,
`market-microstructure`, `order-book-analysis`, `event-driven-backtesting`,
`anti-overfitting-validation`, `execution-cost-modeling`, `position-sizing`,
`spot-ledger-accounting`, `order-state-reconciliation`, `paper-trading-operations`,
`nobitex-rate-limit-resilience`, `news-sentiment-governance`, `ml-model-governance`,
`windows-desktop-release`, `observability-incident-response`, `supply-chain-security`,
`configuration-validation`.

Authored does not mean implemented in the application or approved for production. The dedicated workflow `.github/workflows/validate-crypto-skills.yml` validates metadata and required sections only.

The 14 additional skills added in the latest expansion are: `nobitex-websocket-streaming`, `nobitex-market-metadata`, `private-api-permission-boundaries`, `daily-loss-circuit-breakers`, `stress-testing-tail-risk`, `regime-conditioned-evaluation`, `point-in-time-data-provenance`, `dataset-audit-reproducibility`, `persian-rtl-desktop-ux`, `backup-recovery-operations`, `clock-synchronization`, `network-hardening`, `paper-soak-live-release-gate`, `performance-attribution`.
