# Nobitex private API — security review

Review date: 2026-12-19. This document is a design gate, not evidence of a successful authenticated connection.

## Verified public documentation

- Official API base documented in current Nobitex API notices: `https://apiv2.nobitex.ir`.
- Official API-key announcement says keys support per-key permissions, IP allow-listing and expiry. See the official API docs linked by Nobitex: https://apidocs.nobitex.ir/#apikey and https://apidocs.nobitex.ir/api_key/api-key-guide.
- Official REST docs expose account, wallet, order-list/status, create and cancel endpoints. The legacy token examples in the older REST pages are not proof that a modern API-key signature can be replaced with a token header.
- API-key signing, key encoding and exact request canonicalization must be implemented strictly from the current official API-key guide and verified against a read-only endpoint. Do not copy a third-party SDK's assumptions into production code without checking the official guide.

## Least privilege plan

1. First key: `READ` only. No `TRADE`, `WITHDRAW`, transfer, margin or address-book permissions.
2. Restrict key by expiry and IP allow-list wherever available.
3. Only after private read-only account, wallet, open-order and trade-history retrieval is verified may a separate key with `READ,TRADE` be considered.
4. Never request `WITHDRAW`; the product has no withdrawal or transfer feature.
5. The private key is shown once by the exchange; it must never be pasted into chat, Git, settings files, SQLite, logs or crash dumps.

## Local credential storage

`sj_trader.windows_credentials` stores the public/private API key pair in the current user's Windows Credential Manager. It is Windows-only and is not yet wired to an authenticated HTTP client. This module does not validate exchange signatures or make a network request.

## Environment/network restrictions

The current user environment has previously been identified as Germany. Nobitex connectivity, account eligibility, and source-IP restrictions must be verified against current official rules from the user's actual network. SJ Trader must not use a VPN, proxy, relay, or other mechanism to evade a geographic or account restriction. If the exchange rejects the connection from the user's network, private integration remains unavailable; public data errors must be shown honestly.

## Release blockers

- Retrieve and review the current official API-key guide's signing specification and key serialization.
- Add cryptographic signature test vectors from official documentation.
- Implement a GET-only authenticated adapter first.
- Validate API permission denial behavior and redact credentials at transport/log boundaries.
- Reconcile account balances, open orders and fills using independent REST reads before considering any trade permission.
- Keep live order submission disabled pending separate explicit approval and security review.
