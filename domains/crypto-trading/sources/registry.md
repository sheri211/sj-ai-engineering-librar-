# Source Registry

Review snapshot: 2026-12-18. **Primary** means authoritative for the stated subject. **Candidate** means architecture/research reference only until current code, release health, security, license and compatibility are independently checked.

| Source | Role | License/status | Adoption notes |
|---|---|---|---|
| [Nobitex API docs](https://apidocs.nobitex.ir/) | Exchange contract | Official | Primary authority. Re-check endpoint, API-key scope, rate limit, symbol rules and WS details before each release. |
| [nobitex/docs-api](https://github.com/nobitex/docs-api) | Versioned official docs | Apache-2.0 in repository | Documentation source; retain attribution. This does not grant exchange/API rights. |
| [Freqtrade](https://github.com/freqtrade/freqtrade) | Spot bot lifecycle, dry-run, strategy protections | Candidate; verify current license and dependencies | Borrow testable patterns; Nobitex connector is not assumed. |
| [Hummingbot](https://github.com/hummingbot/hummingbot) | Connector architecture, market making, arbitrage, executors | Apache-2.0 per repository | Strong execution/connector reference; don't assume market-making suitability or Nobitex support. |
| [Jesse](https://github.com/jesse-ai/jesse) | Crypto research and backtesting | Verify current license | Candidate research reference; validate fill model and exchange support. |
| [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) | Deterministic event-driven research/simulation/live architecture | Verify current license/version | High-quality architecture candidate; heavier stack than initial Windows-first scope. |
| [QuantConnect LEAN](https://github.com/QuantConnect/Lean) | Multi-asset algorithm engine | Verify current license and deployment terms | Reference for engine abstractions and research workflows. |
| [OctoBot](https://github.com/Drakkar-Software/OctoBot) | Modular bot/strategy ecosystem | Verify current repo and component status | Feature taxonomy only until maintenance and license review; related tentacles repo observed archived. |
| [backtesting.py](https://github.com/kernc/backtesting.py) | Lightweight backtesting | AGPL-3.0 | Legal review required before incorporation into a proprietary distributed product. |
| [vectorbt](https://github.com/polakowo/vectorbt) | Vectorized portfolio research | Review edition/license | Useful for research, not a substitute for event-driven execution simulation. |
| [ML4T Agent Skills](https://github.com/ml4t/skills) | Quant research skill patterns | Verify current license and individual skill provenance | Review each skill and tests before importing. |
| [OWASP Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) | Credential lifecycle | OWASP | Primary security guidance for storage, rotation and auditing. |
| [OWASP Software Supply Chain Security](https://cheatsheetseries.owasp.org/cheatsheets/Software_Supply_Chain_Security_Cheat_Sheet.html) | Dependency and build security | OWASP | Use for dependency inventory and release controls. |
| [Python docs](https://docs.python.org/3/) | Runtime contracts | PSF | Pin supported runtime and test on target Windows version. |
| [SQLite docs](https://www.sqlite.org/docs.html) | Local persistence | Public domain | Transactions, backup, WAL and recovery guidance. |

## Adoption rules
1. Record immutable upstream commit/tag, retrieval date, license, files imported and modifications.
2. Review transitive dependencies and security advisories.
3. Do not copy entire repositories merely because they are popular.
4. Keep AGPL/GPL and other reciprocal-license components isolated until legal compatibility is established.
5. Never represent a third-party framework as a Nobitex connector without a verified adapter and contract tests.
6. Strategy performance claims require reproducible data, costs, out-of-sample results and uncertainty reporting.
