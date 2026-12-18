---
name: sj-building-domain
description: Use for SJ Building multi-tenant property management, resident accounts, billing, maintenance tickets, notifications, and reporting.
version: 1.0.0
status: draft
---

# SJ Building Domain Engineering

## Purpose
Build auditable property-management workflows for multi-unit buildings, residents, tenants, managers, accountants, and facilities teams.

## Workflow
1. Model organization, building, unit, person, occupancy/tenancy, role, and effective dates separately. A person may have different roles in different buildings.
2. Enforce tenant/building scoping on every server-side read and write. UI filtering is not authorization.
3. Define billing rules explicitly: fixed, area-based, per-person, share-based, or mixed. Version the rule and preserve the calculation inputs and snapshot used for each issued charge.
4. Store money as integer minor units or exact decimal with currency; never use binary floating-point for accounting. Define rounding and allocation remainder rules.
5. Separate charge, payment, refund, adjustment, receipt, and reconciliation. Use immutable ledger events or an auditable correction trail.
6. Model maintenance tickets with requester, unit, category, priority, status transitions, assignment, attachments, SLA timestamps, and closure evidence.
7. Design notifications as durable queued events with delivery status, retry limits, provider response, and opt-out/preferences where applicable.
8. Support Persian/English/German localization, RTL/LTR, calendar/time-zone rules, and export encoding without corrupting accounting values.
9. Define offline behavior carefully: avoid duplicate payments, use idempotency keys, and reconcile conflicts against server-authoritative financial state.
10. Test access isolation, billing reproducibility, rounding, partial payments, duplicate callbacks, exports, and audit completeness.

## Deliverables
Domain model, permission matrix, billing specification, ledger invariants, ticket lifecycle, notification state model, and test evidence.

## Validation
Use synthetic multi-building tenants to prove cross-building access is denied. Recalculate historical invoices from stored snapshots and compare exact totals. Test duplicate payment webhooks and concurrent ledger updates.

## Failure modes
Do not silently recalculate already-issued charges after rule changes, treat a payment request as a completed payment, or trust client-submitted building IDs.

## Security and privacy
Minimize resident personal data, protect documents and contact details, enforce least privilege, and retain an auditable history for financial and administrative changes.

## Sources
- OWASP Authorization Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html
- PostgreSQL constraints: https://www.postgresql.org/docs/current/sql-createtable.html
- PostgreSQL concurrency: https://www.postgresql.org/docs/current/mvcc.html
