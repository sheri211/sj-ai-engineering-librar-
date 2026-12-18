---
name: secure-exchange-credentials
description: Design least-privilege exchange API credential storage, rotation, auditing and exposure response on Windows.
version: 1.0.0
status: draft
---

# Secure Exchange Credentials

## Requirements
- Prefer a dedicated API key with minimum scopes and no withdrawal permission.
- Use Windows Credential Manager or DPAPI-backed storage; never plaintext config, source control, environment dumps or logs.
- Do not collect exchange password or TOTP seed for ordinary API-key integration.
- Restrict IPs and set expiry when exchange supports these controls and deployment networking is stable.
- Separate read-only research credentials from trade-enabled credentials where possible.
- Redact headers, tokens, signatures and account identifiers from logs and telemetry.
- Provide revoke/rotate instructions and detect missing/expired/permission-denied credentials.
- Do not bypass exchange geo, identity, network or security controls.

## Incident response
If a secret is committed or exposed: revoke immediately, issue a replacement with minimum scope, inspect audit history, purge exposure where feasible and record the incident. Deleting the Git commit alone does not revoke a credential.

## Acceptance
Secret scanners run in CI; tests verify logs and exceptions do not include secret values; credential storage is protected by OS facilities.


## Purpose
Protect Nobitex credentials and account access using least privilege and Windows OS-backed secret storage.

## Workflow
Use Windows Credential Manager or DPAPI; redact secrets; avoid collecting passwords/TOTP; rotate exposed keys and never bypass exchange security or geographic controls.

## Validation
Secret canary tests prove values never enter logs, crash reports, repository files or telemetry. No withdrawal permission is requested.

This skill grants no order authority and cannot enable live trading.
