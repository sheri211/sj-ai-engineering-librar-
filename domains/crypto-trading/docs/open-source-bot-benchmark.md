# Open-Source Trading Framework Benchmark

Reviewed 2026-12-18. This is a shortlist for architectural learning, not an instruction to copy or install whole repositories. Exchange support for Nobitex is **not assumed**.

| Project | Strong areas | Potential fit | Risks / review required |
|---|---|---|---|
| [Freqtrade](https://github.com/freqtrade/freqtrade) | Spot bot lifecycle, dry-run, strategy interface, protections, hyperopt, reporting | Strategy research patterns and operational safeguards | Check current license, dependencies, exchange adapter coverage, and whether its execution assumptions fit Nobitex |
| [Hummingbot](https://github.com/hummingbot/hummingbot) | Connector architecture, market making, arbitrage, order lifecycle, paper mode | Connector patterns and execution algorithms | Market-making strategies require deep liquidity/queue modeling; review connector support and current license |
| [Jesse](https://github.com/jesse-ai/jesse) | Research/backtest workflow, multi-timeframe strategies, optimization | Strategy experimentation and reporting | Validate current maintenance, license, exchange support and realism of fill models |
| [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) | Deterministic event-driven architecture, simulation/live engine, order/risk modeling | Long-term engine architecture reference | More complex stack; verify Python/Rust compatibility and license before adoption |
| [QuantConnect LEAN](https://github.com/QuantConnect/Lean) | Multi-asset algorithm engine, data and brokerage abstractions | General architecture and research workflows | Large platform; licensing and infrastructure fit need review |
| [OctoBot](https://github.com/Drakkar-Software/OctoBot) | Modular bot and strategy ecosystem | Feature taxonomy and UX ideas | Some adjacent repositories are archived; verify active status and license of each component |
| [backtesting.py](https://github.com/kernc/backtesting.py) | Lightweight Python backtesting | Small research experiments | AGPL-3.0 implications require legal review before distribution |
| [vectorbt](https://github.com/polakowo/vectorbt) | Vectorized portfolio research and parameter exploration | Research analytics | Review license edition and suitability; vectorized results do not replace event-driven execution tests |

## Selection policy
- Do not choose a framework based on stars or marketing claims alone.
- Verify latest release, commit activity, open security issues, license, dependency health and test quality.
- Never assume an exchange connector supports Nobitex without finding its implementation and contract tests.
- Prefer borrowing documented design patterns over vendoring full frameworks.
- Maintain a source manifest with pinned commit/tag, retrieval date, license and imported file list.
