# 0–100 Skill Roadmap

The number is a coverage index, not a claim that 100 skills are already implemented. Audit on 2026-12-18: all 100 roadmap slots have authored skill files; all are draft, none are yet independently reviewed/validated/stable. See [skill coverage audit](skill-coverage.md).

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

## Complete skill catalog (authored, draft only)

All 100 skill IDs now have a corresponding `SKILL.md` file. The catalog is complete as documentation; it is not equivalent to 100 implemented application features.

1. `adversarial-model-evaluation`
2. `ai-agent-boundaries`
3. `anti-overfitting-validation`
4. `audit-reporting`
5. `backup-recovery-operations`
6. `benchmark-design`
7. `cancel-replace-races`
8. `ci-quality-gates`
9. `clock-synchronization`
10. `configuration-validation`
11. `daily-loss-circuit-breakers`
12. `data-retention`
13. `database-migrations`
14. `dataset-audit-reproducibility`
15. `desktop-app-architecture`
16. `drawdown-controls`
17. `event-driven-backtesting`
18. `execution-cost-modeling`
19. `execution-quality-analysis`
20. `experiment-tracking`
21. `exposure-limits`
22. `factor-research`
23. `feature-engineering`
24. `fee-schedule-modeling`
25. `fill-modeling`
26. `human-approval-governance`
27. `integration-testing`
28. `kill-switch-operations`
29. `limit-market-order-semantics`
30. `liquidity-modeling`
31. `liquidity-risk`
32. `market-data-ingestion`
33. `market-data-quality`
34. `market-microstructure`
35. `ml-model-governance`
36. `model-calibration`
37. `model-drift-detection`
38. `model-explainability`
39. `model-registry`
40. `network-hardening`
41. `news-sentiment-governance`
42. `nobitex-account-balances`
43. `nobitex-api-contract`
44. `nobitex-contract-conformance`
45. `nobitex-market-metadata`
46. `nobitex-order-placement`
47. `nobitex-order-status`
48. `nobitex-private-rest`
49. `nobitex-public-rest`
50. `nobitex-rate-limit-resilience`
51. `nobitex-trade-history`
52. `nobitex-websocket-streaming`
53. `observability-incident-response`
54. `ohlcv-data-contracts`
55. `order-book-analysis`
56. `order-execution-safety`
57. `order-idempotency`
58. `order-state-reconciliation`
59. `overfit-diagnostics`
60. `paper-soak-live-release-gate`
61. `paper-trading-operations`
62. `partial-fill-management`
63. `performance-attribution`
64. `persian-rtl-desktop-ux`
65. `point-in-time-data-provenance`
66. `portfolio-concentration`
67. `portfolio-risk-controls`
68. `position-sizing`
69. `private-api-permission-boundaries`
70. `professional-strategy-research`
71. `purged-cross-validation`
72. `quant-research-validation`
73. `regime-conditioned-evaluation`
74. `research-hypothesis-design`
75. `research-reproducibility`
76. `robustness-analysis`
77. `secure-exchange-credentials`
78. `secure-update-verification`
79. `spot-ledger-accounting`
80. `sqlite-schema-design`
81. `stationarity-testing`
82. `strategy-validation`
83. `stress-testing-tail-risk`
84. `supply-chain-security`
85. `symbol-precision-validation`
86. `technical-indicator-engineering`
87. `time-series-statistics`
88. `timeout-recovery`
89. `tool-contract-design`
90. `trade-tick-data`
91. `trading-bot-taxonomy`
92. `uncertainty-estimation`
93. `var-cvar-risk`
94. `vectorized-backtesting`
95. `volatility-estimation`
96. `volatility-targeting`
97. `walk-forward-splitting`
98. `windows-desktop-release`
99. `windows-packaging-signing`
100. `windows-threat-modeling`

The runtime metadata loader is `reference-implementation/sj_trader/skill_registry.py`. It exposes skill metadata to application services without executing skill instructions or granting order authority. All skills remain draft until source review and behavioral validation.
