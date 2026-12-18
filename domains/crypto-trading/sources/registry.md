# Source Registry

Review status is explicit: **Primary** means authoritative for that subject; **Candidate** means useful but requires a security, maintenance, compatibility and license review before adoption. Access date: 2026-12-18.

| Source | Role | License/status | Use and caveats |
|---|---|---|---|
| [Nobitex API docs](https://apidocs.nobitex.ir/) | Exchange contract | Official documentation | Primary authority for endpoints, authentication, limits, symbols and order behavior. Re-check before each release. |
| [nobitex/docs-api](https://github.com/nobitex/docs-api) | Versioned official docs | Apache-2.0 shown by GitHub | Mirror/reference source; pin reviewed commit and retain attribution. |
| [ML4T Agent Skills](https://github.com/ml4t/skills) | Quant research skills | Apache-2.0 | Strong candidate for leakage-safe ML, validation, backtesting, risk metrics and agent governance. Review each skill; do not blindly import all. |
| [Algo-Trading-Skills](https://github.com/HimanshuJ16/Algo-Trading-Skills) | Broad skill catalog | Apache-2.0 claimed upstream | Candidate only: very large community catalog; independently inspect code, tests, provenance, dependencies and claims before adopting. |
| [backtesting.py](https://github.com/kernc/backtesting.py) | Backtest engine | AGPL-3.0 | Useful research reference; AGPL obligations may be incompatible with a proprietary distributed app. Do not copy/adopt without license review. |
| [Jesse](https://github.com/jesse-ai/jesse) | Crypto research/backtest/live framework | Verify current license and exchange support before use | Candidate architecture/reference; not assumed to support Nobitex. |
| [Freqtrade](https://github.com/freqtrade/freqtrade) | Crypto bot/backtesting/optimization | Verify current license and compatibility | Candidate reference; exchange support must not be assumed. |
| [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) | Application security controls | OWASP project | Security verification baseline; map applicable controls to desktop/local service. |
| [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) | Credential handling | OWASP project | Secret lifecycle, storage, rotation and exposure response. |
| [Python documentation](https://docs.python.org/3/) | Runtime contracts | PSF license | Pin supported Python version; use official docs. |
| [SQLite documentation](https://www.sqlite.org/docs.html) | Local persistence | SQLite public domain | Transactions, locking, backup and migration design. |

## Adoption rules
1. Record exact upstream URL, commit/tag, retrieval date, license and files imported.
2. Prefer official exchange docs and standards over blog posts or generated summaries.
3. Never vendor a repository wholesale without reviewing its license, dependencies, security posture and relevance.
4. Skills imported into this library must have local acceptance tests and explicit "when not to use" boundaries.
5. No strategy performance claim is accepted without reproducible data, methodology, costs and out-of-sample evidence.
