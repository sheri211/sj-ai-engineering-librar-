# SJ Trader Skill Coverage Audit

Audit date: 2026-12-18  
Scope: `domains/crypto-trading/skills/` in this repository.

## Honest status

The earlier 0–100 roadmap was a plan, not 100 completed skills. This audit found **102 authored skill files** after the current expansion. They are all marked `draft`: presence is not the same as source review, behavioral evaluation, implementation, or production readiness.

- Authored skill files: 102
- Reviewed/validated/stable skills: 0
- Remaining roadmap slots: 0
- Live trading authorization: disabled; no skill grants order authority.

## Current skill inventory

| Skill | Coverage |
|---|---|
| nobitex-api-contract | Official exchange API contract and safe integration |
| quant-research-validation | Quant hypothesis and time-series validation |
| trading-bot-taxonomy | Bot/strategy classification and suitability |
| order-execution-safety | Order lifecycle safety and duplicate prevention |
| portfolio-risk-controls | Pre-trade and portfolio risk gates |
| market-data-quality | Market-data integrity and freshness |
| strategy-validation | Robustness and performance evidence |
| secure-exchange-credentials | Windows credential security and least privilege |
| professional-strategy-research | Strategy families and regime-aware research |
| candlestick-price-action | Candle anatomy, pattern definitions, context, confirmation and anti-look-ahead rules |
| market-structure-analysis | Confirmed swing structure, BOS/CHoCH, liquidity sweeps and zones |
| market-microstructure | Spread, liquidity, depth and adverse selection |
| order-book-analysis | Causal order-book features |
| event-driven-backtesting | Deterministic event-driven simulator |
| anti-overfitting-validation | Leakage, holdout and multiple-testing controls |
| execution-cost-modeling | Fees, spread, slippage and partial-fill costs |
| position-sizing | Bounded spot position sizing |
| spot-ledger-accounting | Quote/base ledger and fee accounting |
| order-state-reconciliation | Recovery and exchange/local state reconciliation |
| paper-trading-operations | Isolated forward simulation |
| nobitex-rate-limit-resilience | Rate-limit budgets and bounded retry |
| news-sentiment-governance | News provenance and uncertainty controls |
| ml-model-governance | Leakage-safe ML and drift governance |
| windows-desktop-release | Windows packaging, signing and rollback |
| observability-incident-response | Monitoring, fail-closed incidents and audit |
| supply-chain-security | Dependency/build/artifact security |
| configuration-validation | Typed settings and mode isolation |


| nobitex-websocket-streaming | WebSocket lifecycle and recovery |
| nobitex-market-metadata | Market status, precision and minimums |
| private-api-permission-boundaries | Least privilege and prohibited operations |
| daily-loss-circuit-breakers | Persistent loss/drawdown lockouts |
| stress-testing-tail-risk | Gap, liquidity and outage stress |
| regime-conditioned-evaluation | Strategy evidence by regime |
| point-in-time-data-provenance | Historical information availability |
| dataset-audit-reproducibility | Coverage, integrity and fingerprints |
| persian-rtl-desktop-ux | Persian-first Windows UX |
| backup-recovery-operations | SQLite backup and restore |
| clock-synchronization | UTC and clock-drift controls |
| network-hardening | TLS, endpoint allowlist and network policy |
| paper-soak-live-release-gate | Paper soak and human release approval |
| performance-attribution | Explainable PnL and benchmark attribution |

## Application and production integration gaps

The following are implementation gaps in the application, not missing Markdown skill documents. The presence of a corresponding skill does not mean the feature exists in the product.

## Major remaining gaps

The following capabilities are still required before the skill library can be considered comprehensive:

1. **Nobitex private API contract:** endpoint-by-endpoint schemas for profile, balances, open orders, order status, trade history and order placement; verified permissions and Germany-origin connectivity behavior. No undocumented API assumptions.
2. **WebSocket lifecycle:** documented subscriptions, reconnect, heartbeat, sequence recovery, snapshot reconciliation and REST fallback.
3. **Order execution algorithms:** limit/market order semantics, post-only behavior if supported, time-in-force, cancel/replace races, queue/market-impact assumptions and exchange-specific precision.
4. **Risk engine implementation:** explicit approved limits, daily loss timezone, drawdown persistence, concentration, correlated exposure and emergency stop state.
5. **Final holdout and statistical evidence:** untouched BTCIRT holdout, purged/embargo validation where relevant, multiple-testing correction and uncertainty intervals.
6. **Regime-conditioned evaluation:** strategy results by trend/range/high-volatility/unknown regimes with sample adequacy and abstention.
7. **Market intelligence source quality:** official exchange notices, macro/news provenance, event calendar, source conflicts and point-in-time archive. No unsupported 70% prediction claim.
8. **Security testing:** threat model, local database protection, process isolation, Windows ACLs, update-signature verification, SBOM, secret scanning and incident drills.
9. **Windows product engineering:** Persian RTL accessibility, localization, settings migration, crash recovery, installer/update lifecycle and signed release.
10. **Operational acceptance:** long-duration paper soak, clock synchronization, backup/restore drills, reconciliation and independently reviewed live gate.

## Maturity policy

- `draft`: authored, not yet independently reviewed.
- `reviewed`: source references and implementation scope reviewed.
- `validated`: acceptance cases and automated tests pass.
- `stable`: maintained, versioned and used by a production component.
- A skill must not be promoted merely because a Markdown file exists.
- Skill validation checks structure and metadata; it does not prove trading performance or safety.


## Automated catalog checks

The dedicated workflow validates skill metadata/sections and the 18-case routing/safety catalog. These are structural checks only; they do not execute an LLM against the cases or certify strategy profitability. See `scripts/validate_crypto_skills.py`, `scripts/validate_crypto_skill_cases.py` and `docs/skill-evaluation-cases.json`.


## Evidence and contract controls

- `docs/skill-evidence-standard.md` defines source provenance, test evidence, reviewer records and maturity promotion gates.
- `docs/nobitex-contract-verification.md` defines the endpoint-by-endpoint verification record required before any private API integration.
- The evaluation catalog now contains 18 scenarios, including WebSocket sequence gaps, over-privileged API keys, persistent daily-loss lockouts, look-ahead leakage, partial-fill/cancel ambiguity and unknown market regimes.
- These documents and scenarios do not promote any skill automatically. All 39 remain `draft` until evidence and independent review are recorded.


## Complete 102-skill catalog

All 102 roadmap slots now have a corresponding `SKILL.md` file. They remain `draft`; this is catalog completeness, not independent review or application feature completeness.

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
101. `candlestick-price-action`
102. `market-structure-analysis`

## Runtime integration status

A read-only Python catalog loader is available at `reference-implementation/sj_trader/skill_registry.py`. It discovers the repository skill files, validates metadata and exposes entries to application services. It never executes skill instructions and every entry has `grants_order_authority=False`. Automated tests assert exactly 102 entries and reject malformed metadata.

The loader currently depends on the repository skill directory being present. A distributable Windows installer must bundle these skill assets and test their integrity; that packaging step and a production desktop UI are not yet complete.
