---
name: secure-exchange-credentials
description: Design least-privilege exchange API credential storage, rotation, auditing and exposure response on Windows.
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
