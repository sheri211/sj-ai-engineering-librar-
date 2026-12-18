---
name: database-engineering
description: Use when designing schemas, migrations, queries, indexing, backup, synchronization, or data integrity for SQL and embedded databases.
version: 1.0.0
status: draft
---

# Database Engineering

## Purpose
Design durable data models with explicit integrity, migration, performance, and recovery guarantees.

## Workflow
1. Identify database engine and exact version, deployment topology, expected data volume, concurrency, and retention requirements.
2. Model entities, ownership, cardinality, lifecycle, and invariants before writing schema.
3. Use primary keys, foreign keys, unique constraints, checks, and transactions to enforce invariants at the database boundary.
4. Define migration order, compatibility window, rollback or forward-recovery strategy, and backup requirements.
5. Design indexes from measured query patterns; verify plans rather than indexing every column.
6. For offline-first systems, define stable IDs, conflict policy, tombstones, idempotency, retry behavior, and sync cursor semantics.
7. Treat timestamps, time zones, units, currency, and locale as explicit data concerns.
8. Test empty database creation, upgrade from each supported schema version, interrupted migration, duplicate requests, and restore from backup.

## Deliverables
ER model or schema, migration scripts, query/index rationale, data lifecycle policy, and recovery runbook.

## Validation
Run migrations against disposable copies of supported starting versions. Verify constraints, transaction rollback, query plans, backup integrity, and restore procedure.

## Failure modes
Do not edit production data manually without a reviewed plan and verified backup. Avoid destructive migrations without staged rollout. Do not assume client-side validation protects stored data.

## Security
Apply least privilege, parameterized queries, encryption appropriate to the threat model, secret separation, audit logging, and retention minimization. Never commit production dumps or personal data.
