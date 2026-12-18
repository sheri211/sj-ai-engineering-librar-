---
name: postgresql-engineering
description: Use when designing PostgreSQL schemas, indexes, constraints, transactions, migrations, query performance, backups, replication or data integrity.
version: 1.0.0
status: draft
---

# PostgreSQL Engineering

## Purpose
Design correct, secure and maintainable PostgreSQL data layers. Confirm the deployed PostgreSQL major version before using version-specific features.

## Workflow
1. Inspect current schema, migrations, extensions, connection pooling and backup/restore strategy.
2. Model entities and relationships with explicit primary keys, foreign keys, uniqueness and check constraints.
3. Choose data types deliberately; use numeric for exact quantities/money and timestamptz for absolute instants.
4. Enforce tenant and ownership boundaries in queries and, where appropriate, row-level security. Never rely only on UI filtering.
5. Design indexes from real query patterns; validate with EXPLAIN (ANALYZE, BUFFERS) on representative data.
6. Use transactions and appropriate isolation for invariants; understand lock scope and deadlock risks.
7. Make migrations repeatable, reviewable and compatible with rolling deployment where required. Avoid long blocking table rewrites on large production tables.
8. Define retention, archival, privacy deletion and audit requirements.
9. Test restore procedures; a backup that has not been restored in a test is not verified.
10. Monitor slow queries, connection saturation, replication lag, disk growth and vacuum health.

## Validation
Test constraints, concurrent updates, transaction rollback, migration from the previous schema and restore to an isolated environment. Benchmark representative queries rather than relying on synthetic tiny tables.

## Safety
Never run destructive migrations or production data transformations without explicit approval, a verified backup and a rollback/recovery plan.

## Sources
- https://www.postgresql.org/docs/current/
- https://www.postgresql.org/docs/current/ddl-constraints.html
- https://www.postgresql.org/docs/current/using-explain.html
