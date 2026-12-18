---
name: backup-recovery-operations
description: Protect local trading research, audit history and settings with verified backups, restore drills and crash recovery.
version: 1.0.0
status: draft
---
# Backup and Recovery Operations

## Purpose
Prevent loss or corruption of local market data, research results, settings and audit records.

## Workflow
1. Define backup scope for SQLite databases, manifests, reports and non-secret settings.
2. Never include plaintext credentials or signing keys in backups.
3. Use SQLite-supported consistent backup procedures; do not copy a live database file blindly while WAL state is active.
4. Encrypt backup archives and restrict access with Windows ACLs.
5. Record backup time, schema version, file hashes and retention policy.
6. Run scheduled integrity checks and restore drills to a separate location.
7. Recover from the latest verified backup and replay only idempotent source events.
8. Preserve incident evidence and never silently reset risk or kill-switch state.

## Validation
Restore drills verify hashes, row counts, manifests and application startup. Corrupt/incomplete backup fixtures are rejected. Secrets remain outside backup artifacts. This skill grants no order authority and cannot enable live trading.
