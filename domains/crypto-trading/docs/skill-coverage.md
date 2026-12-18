# SJ Trader Skill Coverage Audit

Audit date: 2026-12-18  
Scope: `domains/crypto-trading/skills/` in this repository.

## Honest status

The earlier 0–100 roadmap was a plan, not 100 completed skills. This audit found **39 authored skill files** after the current expansion. They are all marked `draft`: presence is not the same as source review, behavioral evaluation, implementation, or production readiness.

- Authored skill files: 39
- Reviewed/validated/stable skills: 0
- Remaining roadmap slots: 61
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
