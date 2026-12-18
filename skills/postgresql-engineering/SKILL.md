---
name: postgresql-engineering
description: Use for PostgreSQL schema design, SQL, transactions, indexes, access control, migrations, backup, and performance.
version: 1.0.0
status: draft
---

# PostgreSQL Engineering

## Purpose
Design PostgreSQL data systems with enforceable integrity, safe concurrency, measurable performance, and tested recovery.

## Workflow
1. Record supported PostgreSQL major versions, extensions, hosting model, workload, data size, availability, RPO, and RTO.
2. Model tenant/owner boundaries, entity lifecycle, cardinality, and invariants before writing DDL.
3. Enforce data rules with NOT NULL, CHECK, UNIQUE, foreign keys, exclusion constraints, and transactions where appropriate.
4. Use parameterized queries. Grant application roles only the privileges required; separate migration/owner roles from runtime roles.
5. For multi-tenant data, design tenant scoping at the database and application layers. Consider Row-Level Security, test policy bypass/owner behavior, and never rely on RLS without correct role configuration.
6. Define migration compatibility, lock impact, backfill strategy, rollback/forward-fix, and deploy ordering. For large tables, evaluate NOT VALID then VALIDATE CONSTRAINT and concurrent index operations where supported.
7. Choose indexes from real query patterns and EXPLAIN (ANALYZE, BUFFERS) on representative data. Account for write amplification and index maintenance.
8. Define transaction isolation and retry handling for serialization failures/deadlocks.
9. Automate backups and periodically perform isolated restore drills; a successful backup job alone does not prove recoverability.
10. Test migrations from every supported prior schema, concurrent writes, tenant isolation, restore, and query performance.

## Deliverables
ER/schema, migration plan, role and RLS matrix, query/index evidence, backup policy, and restore runbook.

## Validation
Run schema/migration tests on supported major versions. Verify constraints, query plans, concurrent transaction behavior, backup integrity, and an actual restore to an isolated instance.

## Failure modes
Do not add indexes without query evidence, perform unreviewed production DDL, assume RLS protects superusers/table owners, or equate backup completion with tested recovery.

## Security
Use least-privilege roles, TLS where appropriate, secret rotation, audited administrative access, safe connection pooling, and tenant-isolation tests.

## Sources
- PostgreSQL documentation: https://www.postgresql.org/docs/current/
- Constraints and CREATE TABLE: https://www.postgresql.org/docs/current/sql-createtable.html
- Concurrency control: https://www.postgresql.org/docs/current/mvcc.html
- SQL and row security: https://www.postgresql.org/docs/current/sql.html
