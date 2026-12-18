# SJ Trader — Nobitex read-only integration

## Scope

This integration is deliberately limited to account observation. It does not expose
order creation, cancellation, withdrawals, transfers, margin, futures, or borrowing.

Allowed routes:
- `GET /users/profile`
- `GET /users/wallets/list`
- `GET /market/orders/list` filtered to BTC/IRT open Spot orders
- `GET /market/trades/list` filtered to BTC/IRT user trades

The client hard-codes `https://apiv2.nobitex.ir`, applies an endpoint allow-list,
uses a finite timeout, validates JSON/status and response collection shapes, and
never logs credentials or response bodies in its error messages.

## Authentication

The client uses the Nobitex API-key header scheme:
- `Nobitex-Key`
- `Nobitex-Signature`
- `Nobitex-Timestamp`

The signature primitive is Ed25519 over the timestamp, uppercase HTTP method,
request path (including query string when present), and exact raw request body.
The private seed is expected to be URL-safe base64 encoding of 32 bytes. Unknown
formats fail closed. No credentials are embedded in source, SQLite, or logs.

The GUI stores both values in the current Windows user's Credential Manager.
The private field is masked and cleared after saving. The application never asks
the user to paste a key into ChatGPT or GitHub.

## Required API permissions

Create a dedicated key with READ-only permission. Do not grant TRADE, WITHDRAW,
DEPOSIT, WALLET_TRANSFER, or any other mutation permission. If the panel offers
IP allow-listing, restrict the key to the trusted machine/network egress address.
Do not use a proxy or VPN to bypass exchange network restrictions.

## Operational constraints

- API requests are read-only; no order router is present in this client.
- API-key format/signature must be verified against Nobitex's current guide and
  an actual READ-only account response before considering the integration
  production-validated.
- A successful mocked test does not prove that the user's key is valid, that the
  API permission is correct, or that the user's network location is accepted.
- The API key guide and exchange policy may change; verify against the official
  documentation before deployment.
- No account balance is copied into the Paper ledger. Paper balances remain
  virtual and independent.
- Remote open orders are recorded in the observed-order journal. A journal
  snapshot alone is not proof of full account reconciliation; full balance
  reconciliation needs a durable baseline and a policy for external account
  activity.

## AI / Skills boundary

The 100 Skill documents are reference guidance, not executable agents. The
current skill registry performs lexical lookup and reads Markdown; it does not
run an LLM, execute arbitrary instructions, or automatically convert skill
text into trading decisions. The current Paper controller requires an explicit
operator enable and routes every simulated order through RiskGuard. Automated
strategy-to-Paper execution and an evaluated AI model remain separate work.

## Validation performed

Unit tests use an injected fake HTTP transport and verify:
- only the four allow-listed GET routes are requested;
- BTC/IRT Spot filters are enforced;
- malformed API responses fail closed;
- no order-mutation endpoint is callable through this client.

These tests do not contact Nobitex. A live read-only integration test must be
performed by the user locally after installing the application and entering
credentials into the GUI. Never share the secret in a chat, issue, or log.
