"""Durable reconciliation evidence and fail-closed mismatch latch."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from .reconciliation import ReconciliationReport


class ReconciliationStoreError(RuntimeError):
    pass


class ReconciliationStore:
    def __init__(self, database: str | Path):
        self.db = sqlite3.connect(str(database), isolation_level=None, timeout=10)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS reconciliation_runs(
            run_id INTEGER PRIMARY KEY AUTOINCREMENT,
            observed_at_ms INTEGER NOT NULL,
            consistent INTEGER NOT NULL,
            checked_balances INTEGER NOT NULL,
            checked_orders INTEGER NOT NULL,
            differences_json TEXT NOT NULL)""")
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(reconciliation_runs)")}
        if "checked_trades" not in columns:
            self.db.execute("ALTER TABLE reconciliation_runs ADD COLUMN checked_trades INTEGER NOT NULL DEFAULT 0")
        for name, declaration in (
            ("fee_audit_complete", "INTEGER NOT NULL DEFAULT 0"),
            ("fee_audit_total_fills", "INTEGER NOT NULL DEFAULT 0"),
            ("fee_audit_checked_fills", "INTEGER NOT NULL DEFAULT 0"),
            ("fee_audit_unresolved_fills", "INTEGER NOT NULL DEFAULT 0"),
            ("fee_currency_remote_verified", "INTEGER NOT NULL DEFAULT 0"),
        ):
            if name not in columns:
                self.db.execute(f"ALTER TABLE reconciliation_runs ADD COLUMN {name} {declaration}")
        self.db.execute("""CREATE TABLE IF NOT EXISTS reconciliation_latch(
            singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            halted INTEGER NOT NULL,
            reason TEXT NOT NULL,
            last_run_id INTEGER,
            updated_at_ms INTEGER NOT NULL)""")
        self.db.execute("""INSERT OR IGNORE INTO reconciliation_latch
            (singleton,halted,reason,last_run_id,updated_at_ms) VALUES(1,1,'startup_locked',NULL,0)""")

    def close(self):
        self.db.close()

    @property
    def halted(self) -> bool:
        row = self.db.execute(
            "SELECT halted FROM reconciliation_latch WHERE singleton=1").fetchone()
        return bool(row[0])

    @property
    def halt_reason(self) -> str:
        row = self.db.execute(
            "SELECT reason FROM reconciliation_latch WHERE singleton=1").fetchone()
        return str(row[0])

    def record(self, report: ReconciliationReport, *, observed_at_ms: int,
               risk_guard=None, fee_audit: dict | None = None) -> int:
        if not isinstance(report, ReconciliationReport) or observed_at_ms <= 0:
            raise ReconciliationStoreError("valid reconciliation report and timestamp required")
        differences = [
            {"category": d.category, "identity": d.identity,
             "local_value": d.local_value, "remote_value": d.remote_value,
             "severity": d.severity}
            for d in report.differences
        ]
        mismatch = not report.consistent
        audit = fee_audit if fee_audit is not None else {}
        if not isinstance(audit, dict):
            raise ReconciliationStoreError("fee audit must be a mapping")
        raw_complete = audit.get("complete", False)
        if not isinstance(raw_complete, bool):
            raise ReconciliationStoreError("fee-audit complete flag must be boolean")
        raw_total = audit.get("total_fills", 0)
        raw_checked = audit.get("checked_fills", 0)
        if (isinstance(raw_total, bool) or not isinstance(raw_total, int)
                or isinstance(raw_checked, bool) or not isinstance(raw_checked, int)):
            raise ReconciliationStoreError("fee-audit counts must be integers")
        audit_total, audit_checked = raw_total, raw_checked
        issue_fields = (
            "unresolved_fee_currency_trade_ids",
            "zero_fee_missing_currency_trade_ids",
            "unmatched_asset_movement_trade_ids",
        )
        issue_ids = []
        for field in issue_fields:
            values = audit.get(field, ())
            if isinstance(values, (str, bytes)) or not isinstance(values, (tuple, list)):
                raise ReconciliationStoreError("fee-audit issue IDs must be lists or tuples")
            if any(not isinstance(value, str) or not value.strip() for value in values):
                raise ReconciliationStoreError("fee-audit issue IDs must be non-empty strings")
            if len(values) != len(set(values)):
                raise ReconciliationStoreError("duplicate fee-audit issue ID")
            issue_ids.extend(values)
        if len(issue_ids) != len(set(issue_ids)):
            raise ReconciliationStoreError("a trade cannot be counted in multiple unresolved fee-audit groups")
        unresolved = len(issue_ids)
        if audit_total < 0 or audit_checked < 0 or audit_checked > audit_total:
            raise ReconciliationStoreError("invalid fee-audit counts")
        derived_complete = audit_total > 0 and audit_checked == audit_total and unresolved == 0
        if raw_complete != derived_complete:
            raise ReconciliationStoreError("fee-audit complete flag conflicts with its fill counts or unresolved IDs")
        if audit.get("exchange_fee_currency_independently_verified", False) is not False:
            raise ReconciliationStoreError("local fee audit cannot claim independent exchange fee-currency verification")
        audit_complete = derived_complete
        with self.db:
            cur = self.db.execute("""INSERT INTO reconciliation_runs
                (observed_at_ms,consistent,checked_balances,checked_orders,differences_json,
                 checked_trades,fee_audit_complete,fee_audit_total_fills,
                 fee_audit_checked_fills,fee_audit_unresolved_fills,fee_currency_remote_verified)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (observed_at_ms, int(report.consistent), report.checked_balances,
                 report.checked_orders, json.dumps(differences, sort_keys=True), report.checked_trades,
                 int(audit_complete), audit_total, audit_checked, unresolved, 0))
            run_id = int(cur.lastrowid)
            if mismatch:
                reason = "reconciliation_mismatch"
                self.db.execute("""UPDATE reconciliation_latch SET halted=1,reason=?,
                    last_run_id=?,updated_at_ms=? WHERE singleton=1""",
                    (reason, run_id, observed_at_ms))
            else:
                self.db.execute("""UPDATE reconciliation_latch SET last_run_id=?,
                    updated_at_ms=? WHERE singleton=1""", (run_id, observed_at_ms))
        # RiskGuard may share this SQLite file through a separate connection;
        # call it only after the reconciliation transaction has committed.
        if mismatch and risk_guard is not None:
            risk_guard.emergency_stop("reconciliation_mismatch")
        return run_id

    def reset(self, *, operator_confirmed: bool, health_checks_passed: bool,
              history_coverage_attested: bool = False):
        row = self.db.execute("""SELECT consistent,checked_balances,checked_orders,checked_trades,
            fee_audit_complete,fee_audit_total_fills,fee_audit_checked_fills,fee_audit_unresolved_fills
            FROM reconciliation_runs ORDER BY run_id DESC LIMIT 1""").fetchone()
        # A balance-only comparison, or an empty-vs-empty order/trade comparison,
        # is not sufficient evidence to release the durable safety latch.
        if (not operator_confirmed or not health_checks_passed or not history_coverage_attested
                or row is None or not row[0] or row[1] < 1 or row[2] < 1 or row[3] < 1
                or not row[4] or row[5] < 1 or row[6] != row[5] or row[7] != 0):
            raise ReconciliationStoreError(
                "reset requires operator confirmation, passed runtime checks, explicit history-coverage attestation, consistent balances/orders/trades, and complete fee-currency plus asset-movement audit for every local fill")
        self.db.execute("""UPDATE reconciliation_latch SET halted=0,reason='',
            updated_at_ms=CAST(strftime('%s','now') AS INTEGER)*1000 WHERE singleton=1""")

    def latest(self) -> dict | None:
        row = self.db.execute("""SELECT run_id,observed_at_ms,consistent,
            checked_balances,checked_orders,differences_json,checked_trades,
            fee_audit_complete,fee_audit_total_fills,fee_audit_checked_fills,fee_audit_unresolved_fills,
            fee_currency_remote_verified
            FROM reconciliation_runs ORDER BY run_id DESC LIMIT 1""").fetchone()
        if row is None:
            return None
        return {"run_id": row[0], "observed_at_ms": row[1],
                "consistent": bool(row[2]), "checked_balances": row[3],
                "checked_orders": row[4], "differences": json.loads(row[5]), "checked_trades": row[6],
                "fee_audit_complete": bool(row[7]), "fee_audit_total_fills": row[8],
                "fee_audit_checked_fills": row[9], "fee_audit_unresolved_fills": row[10],
                "exchange_fee_currency_independently_verified": bool(row[11])}
