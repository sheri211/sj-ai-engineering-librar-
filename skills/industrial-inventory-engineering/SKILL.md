---
name: industrial-inventory-engineering
description: Use when designing or reviewing inventory, warehouse, traceability, stock movement, and industrial material management systems.
version: 1.0.0
status: draft
---

# Industrial Inventory Engineering

## Workflow

1. Map facilities, warehouses, zones, bins, material classes, and ownership boundaries.
2. Model distinct stock states such as raw material, work-in-progress, finished components, and finished goods.
3. Define item identity, units of measure, lot/serial/batch tracking, expiry, quality status, and valuation policy.
4. Model every stock change as an auditable transaction with source, destination, actor, timestamp, and reason.
5. Enforce authorization, approval limits, negative-stock policy, and separation of duties.
6. Support receiving, put-away, transfer, picking, issue, production consumption, returns, adjustments, and cycle counts.
7. Design concurrency-safe reservations and transactional updates to prevent double allocation.
8. Define reconciliation, backup, restore, reporting, and integration behavior.
9. Test multi-warehouse transfers, partial quantities, unit conversion, duplicate scans, offline conflicts, and permission failures.

## Deliverables

Warehouse process map, data model, transaction rules, role matrix, reports, integration contracts, and acceptance tests.

## Controls

Never silently overwrite stock balances. Corrections must be traceable adjustments. Inventory valuation and accounting rules must be confirmed with the business owner rather than inferred.

## Purpose

Design auditable, concurrency-safe inventory processes that preserve stock traceability across multiple warehouses and material states.

## Validation

Reconcile transaction totals against stock balances and test transfers, partial quantities, duplicate requests, unit conversions, authorization failures, and concurrent reservations.
