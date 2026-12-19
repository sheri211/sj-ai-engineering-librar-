# Nobitex API-key authentication: read-only validation

## What the code proves today

The signer uses Ed25519 over the byte sequence:

    UTF8(timestamp_seconds + uppercase_method + full_path_including_query) + raw_body

The signature is URL-safe Base64 without trailing padding. The current unit tests decode the produced signature and verify it against the public key derived from the same deterministic private seed. This is a local cryptographic consistency test, not an official Nobitex test vector and not proof that the server accepts the exact key serialization or endpoint permission.

The official Nobitex documentation describes API-key headers and endpoints. The official public market-data reference documents GET /v3/orderbook/SYMBOL as unauthenticated and limits public request rates. No official, published Ed25519 signing test vector has been checked into this repository. Therefore the project must not claim official-vector validation until Nobitex publishes or confirms one.

## Operator-run read-only account verification

1. Create a dedicated Nobitex API key with read-only permissions only. Do not grant TRADE, WITHDRAW, transfer, or other write permissions.
2. Store the key through SJ Trader's Windows Credential Manager UI. Do not place it in a command line, environment variable, text file, or Git.
3. Run this from the reference-implementation folder on the Windows machine where the credential is stored:

    .\.venv\Scripts\python.exe scripts\verify_nobitex_readonly.py --confirm-read-only --output .\reports\nobitex-readonly-verification.json

The script reads profile, wallets, BTCIRT spot order history and recent BTCIRT trades using the private client's GET allow-list only. It prints counts and timestamps, not account values, usernames, public keys, or private keys. It has no order/cancel/withdraw/transfer route.

## Geographic and account constraints

Nobitex may restrict API requests by source IP, key permissions, account state, or regional policy. Run only from a network and location permitted by Nobitex. Do not use VPN/proxy routing to evade a restriction. A network/authentication failure is not evidence that signing is correct or incorrect; record only the error class and contact Nobitex support if needed.

A successful read-only account snapshot verifies that this key, this machine/network, these four GET endpoints, and the current response normalizers worked at that moment. It does not prove atomic consistency across the four requests, fee-currency semantics, complete history, future availability, or permission to trade.

## Release gate

- [ ] Official Nobitex Ed25519 test vector or written support confirmation checked against the exact payload bytes.
- [ ] Dedicated read-only key used; no trade/withdraw permission.
- [ ] Operator-run account verification succeeds on an allowed network.
- [ ] Profile/wallet/order/trade response shapes are archived in redacted form.
- [ ] Clock synchronization and timestamp freshness are checked.
- [ ] No credential or private account data is written to logs/artifacts.

Until all applicable checks pass, API authentication remains unverified for production. Live trading remains disabled.
