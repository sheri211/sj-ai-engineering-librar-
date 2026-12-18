---
name: sj-factory-inventory-domain
description: Use for SJ Factory multi-warehouse inventory, raw materials, work in progress, finished goods, traceability, stock movements, and production planning.
version: 1.0.0
status: draft
---

# SJ Factory and Inventory Domain Engineering

## Purpose
Design traceable, multi-warehouse inventory and production workflows with reliable quantities, valuation, and movement history.

## Workflow
1. Model company, site, warehouse, location/bin, item/SKU, unit of measure, lot/serial, supplier, production order, and stock status distinctly.
2. Represent raw material, work-in-progress, finished components, and finished goods as explicit classifications and workflow states; do not infer stock readiness from item names.
3. Record stock as immutable movement events (receipt, issue, transfer, production consumption, output, adjustment, return, reservation, shipment) with source document and actor.
4. Use transaction-safe posting and idempotency to prevent duplicate receipts, transfers, or production confirmations.
5. Define unit conversions with exact rational/decimal factors, rounding policy, and dimensional compatibility. Track base and transaction units.
6. Enforce non-negative stock only where the business rule requires it; model backorders, reservations, quarantine, and in-transit stock explicitly.
7. Track lot/serial provenance, supplier batch, expiry/quality status, and genealogy from consumed inputs to produced outputs where required.
8. Separate physical quantity, available quantity, reserved quantity, and accounting valuation. Define costing method and period-close policy with finance stakeholders.
9. Design transfers as paired source/destination events with an in-transit state and reconciliation.
10. Test concurrent picks, partial receipts, reversals, unit conversion, negative-stock policy, production scrap/by-products, and stocktake reconciliation.

## Deliverables
Warehouse topology, item/UOM model, movement ledger, reservation rules, lot genealogy, costing policy, and operational reports.

## Validation
Run invariant tests that sum movements to on-hand balances, verify transfer conservation, prevent duplicate posting, and reconcile lot/serial genealogy. Load-test hot SKUs and concurrent inventory updates.

## Failure modes
Do not overwrite stock balances without an adjustment event, treat a transfer request as a completed transfer, or mix physical quantity with financial valuation.

## Security and audit
Restrict adjustment/posting privileges, require reason codes and approvals for sensitive movements, and preserve immutable audit history.

## Sources
- PostgreSQL concurrency: https://www.postgresql.org/docs/current/mvcc.html
- PostgreSQL constraints: https://www.postgresql.org/docs/current/sql-createtable.html
- OWASP secure application development: https://cheatsheetseries.owasp.org/cheatsheets/Secure_Application_Development_Cheat_Sheet.html
