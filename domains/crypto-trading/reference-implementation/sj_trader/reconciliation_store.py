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
               risk_guard=None) -> int:
        if not isinstance(report, ReconciliationReport) or observed_at_ms <= 0:
            raise ReconciliationStoreError("valid reconciliation report and timestamp required")
        differences = [
            {"category": d.category, "identity": d.identity,
             "local_value": d.local_value, "remote_value": d.remote_value,
             "severity": d.severity}
            for d in report.differences
        ]
        mismatch = not report.consistent
        with self.db:
            cur = self.db.execute("""INSERT INTO reconciliation_runs
                (observed_at_ms,consistent,checked_balances,checked_orders,differences_json,checked_trades)
                VALUES(?,?,?,?,?,?)""",
                (observed_at_ms, int(report.consistent), report.checked_balances,
                 report.checked_orders, json.dumps(differences, sort_keys=True), report.checked_trades))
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
        row = self.db.execute("""SELECT consistent,checked_balances,checked_orders,checked_trades
            FROM reconciliation_runs ORDER BY run_id DESC LIMIT 1""").fetchone()
        # A balance-only comparison, or an empty-vs-empty order/trade comparison,
        # is not sufficient evidence to release the durable safety latch.
        if (not operator_confirmed or not health_checks_passed or not history_coverage_attested
                or row is None or not row[0] or row[1] < 1 or row[2] < 1 or row[3] < 1):
            raise ReconciliationStoreError(
                "reset requires operator confirmation, passed runtime checks, explicit history-coverage attestation and a consistent report with independently checked balances, orders and trades")
        self.db.execute("""UPDATE reconciliation_latch SET halted=0,reason='',
            updated_at_ms=CAST(strftime('%s','now') AS INTEGER)*1000 WHERE singleton=1""")

    def latest(self) -> dict | None:
        row = self.db.execute("""SELECT run_id,observed_at_ms,consistent,
            checked_balances,checked_orders,differences_json,checked_trades
            FROM reconciliation_runs ORDER BY run_id DESC LIMIT 1""").fetchone()
        if row is None:
            return None
        return {"run_id": row[0], "observed_at_ms": row[1],
                "consistent": bool(row[2]), "checked_balances": row[3],
                "checked_orders": row[4], "differences": json.loads(row[5]), "checked_trades": row[6]}
