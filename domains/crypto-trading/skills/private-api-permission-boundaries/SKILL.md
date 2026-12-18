---
name: private-api-permission-boundaries
description: Define least-privilege separation for Nobitex private endpoints and prohibit unauthorized account or funds operations.
version: 1.0.0
status: draft
---
# Private API Permission Boundaries

## Purpose
Constrain any future authenticated integration to the minimum Nobitex permissions required for the approved product scope.

## Workflow
1. Map each official private endpoint to required permission scopes and business purpose.
2. Separate read-only account inspection from trading permissions where the exchange supports separate keys/scopes.
3. Explicitly prohibit withdrawal, transfer, borrowing, margin, futures and leverage capabilities.
4. Do not collect exchange password or TOTP seed as a substitute for documented API credentials.
5. Verify permission-denied behavior with safe read-only probes; never test permissions by sending a real order.
6. Redact tokens, signatures, account identifiers and request authorization data.
7. Provide credential revocation and incident response guidance.
8. Re-verify scopes and endpoint behavior before every release.

## Validation
Static and integration tests prove prohibited endpoint paths are unreachable from the application. Missing/ambiguous scopes fail closed. No secret is logged. This skill grants no order authority and cannot enable live trading.
