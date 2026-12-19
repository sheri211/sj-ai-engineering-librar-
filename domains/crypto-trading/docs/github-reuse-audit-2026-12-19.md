# GitHub AI / Trading Bot Reuse Audit — 2026-12-19

## Scope and method

This is a focused review of public GitHub projects relevant to a Windows-first, Nobitex-only, BTCIRT Spot trading application. It is not a claim that every GitHub repository was reviewed.

Review dimensions:
- Direct Nobitex endpoint and authentication compatibility.
- Visible implementation, tests, paper/dry-run behavior, and live-trading claims.
- Whether a successful CI or real exchange validation could be independently observed.
- License and integration cost.
- Fit with SJ Trader's strict Spot-only, no-withdrawal, no-margin, fail-closed design.

A README claim, star count, or green unit test is not proof of profitable trading or safe live execution.

## Findings

| Project | What it is | Evidence observed | Decision |
|---|---|---|---|
| `arashjfz/nobitex-mcp` | Nobitex API client + MCP server | MIT license; Ed25519 signer; typed HTTP client; spot/account endpoints; mocked unit tests; opt-in live testnet tests. README says Nobitex testnet is disabled. Paper broker is in-memory and fills at a best bid/ask snapshot; it is not a durable, depth-aware exchange simulator. Server exposes margin, transfers, withdrawals, API-key management and a generic request escape hatch. | Best direct Nobitex API reference. Reuse only narrow, audited patterns; do not expose its full MCP tool surface to SJ Trader. No proof of a real authenticated account run was established in this audit. |
| `heppycat/nobitex` | Python Nobitex API wrapper | MIT; PyPI version 0.1.1; package labels itself Alpha. Supports Ed25519 and many account/trading operations. Its visible API-key test checks that signature headers exist, but does not verify the signature against the public key. | Useful endpoint/API reference only. Do not replace SJ Trader's stricter signer with it. |
| `arh1018/trading-bot` (`nbtrend`) | Nobitex rial-market trend bot | Has a substantial modular codebase: REST/WS, risk sizing, paper broker, order-book execution, shadow-test script, look-ahead tests and unit tests. No LICENSE file was found in the reviewed tree, so code reuse is not cleared. README itself reports +52.4% in rial but -53.9% in USD over its stated test window; its own results warn that rial gains can mask dollar losses. Testnet URL/configuration and live claims require independent verification. | Strong architecture/research reference, not cleared for copying. Adopt concepts only unless the author supplies an explicit compatible license. Do not import its multi-asset or margin path into the BTCIRT Spot product. |
| `freqtrade/freqtrade` | Mature general-purpose crypto bot | GPL-3.0; broad exchange framework, dry-run, backtesting, Web UI/Telegram, FreqAI. Nobitex was not found in the reviewed exchange connector/code search. | Benchmark for backtesting, strategy lifecycle and operator UX. Do not copy GPL code into this product without an explicit licensing decision; no direct Nobitex adapter to reuse. |
| `hummingbot/hummingbot` | Exchange-agnostic execution and strategy framework | Apache-2.0; paper-trade connector, order executors, market-making/arbitrage/TWAP components, and a newer AI harness. No Nobitex connector was found in the reviewed paths/search. | Best conceptual reference for order lifecycle and execution components. A full integration would be a major dependency and still needs a Nobitex adapter. |
| `nautechsystems/nautilus_trader` | Rust-native event-driven trading engine | Supports Windows and Python; same strategy/execution architecture for backtest and live; adapters are modular. No Nobitex adapter was identified in this review. | Architectural reference for deterministic event-driven execution; too large a replacement for the existing SJ Trader engine at this stage. |
| `AI4Finance-Foundation/FinRobot` | Financial AI-agent platform | Apache-2.0; current README distinguishes a production research workstation from an educational older agent implementation. It focuses on financial research/decision support, not Nobitex order execution. | Reference for agent orchestration, structured workflows and provenance only. Do not use its AI output as an order authority. |
| `faryrje/nobitex-ai-trading-bot` | Small project labelled AI Nobitex bot | Visible `main.py` and `strategy/ai_engine.py` contain unresolved Git merge-conflict markers. The visible branch also aliases a Binance client as a Nobitex client. README is a v0.1 roadmap, not a production implementation. | Rejected. Do not install, execute, or copy. |
| `omidqolamiyan/nobitex_trader` | Small Nobitex paper trader | Latest visible `bot.py` explicitly sets `LIVE_TRADING = False`; hard-coded BTCUSDT/ETHUSDT universe; simple EMA/RSI logic and floating-point accounting. README is minimal. No license was identified in the reviewed tree. | Paper experiment only; not a live Nobitex BTCIRT bot. No direct code reuse. |
| `adamvizly/nobitex-trader` | Small legacy bot | README explicitly says it is incomplete and educational. | Rejected for production use. |

## Selected reuse decisions

1. Keep SJ Trader's own narrow, allow-listed Nobitex client. It is safer than importing an 80-tool MCP server that includes withdrawal, margin and arbitrary request tools.
2. Use `arashjfz/nobitex-mcp` as a cross-reference for endpoint method/signing behavior, while independently checking each endpoint against the official Nobitex API documentation.
3. Use Hummingbot/Freqtrade/NautilusTrader as design references only for order lifecycle, backtest-vs-live separation, and operator controls; do not import their full engines.
4. Use FinRobot only as an agent-workflow/provenance reference. AI agents may produce evidence and recommendations; deterministic risk controls remain the only gate to Paper execution.
5. Do not copy `nbtrend` source until its licensing status is resolved. Its reported USD result is a warning, not evidence of a profitable strategy.
6. Do not use repositories containing merge conflicts, incomplete disclaimers, unverified credentials, or no clear license as executable dependencies.

## Implemented from this review

The official Nobitex documentation and the Nobitex MCP reference both identify order-status lookup as a read-only `POST /market/orders/status` operation. SJ Trader's private client previously exposed only GET routes. The following narrow addition was made:

- Added only `POST /market/orders/status` to the read-only allow-list.
- Signs the exact compact UTF-8 JSON request body with the existing Ed25519 signer.
- Requires an order ID or client order ID.
- Rejects any response that is not a BTCIRT Spot order.
- Does not add order placement, cancellation, margin, transfer, or withdrawal capability.

Commits:
- Client: `26a84be674d64921e1f56a2fb81f51d9160c1b77`
- Tests: `a6eef9c8301ecad8343a2c858922054390bd82e0`

CI for these two commits was queued at the time this audit was written. Do not treat the new endpoint as validated until the Windows and Ubuntu test runs complete successfully.

## Remaining proof required before Live

- Official Nobitex API-key test vector or an independently verified real read-only account response.
- A permitted network path to Nobitex; do not bypass IP or regional restrictions with a VPN/proxy.
- At least one hour of forward BTCIRT order-book capture plus integrity/freshness validation.
- Independent local ledger reconciliation against account balances, orders, trades and fee currencies.
- Fee-aware, spread/slippage-aware, latency-stressed OOS economic results on BTCIRT.
- Windows installer build, upgrade/uninstall preservation, recovery test and signing status.
- Separate approval and safety review for any future order-placement capability.

Live trading remains disabled. No profitability claim is made.
