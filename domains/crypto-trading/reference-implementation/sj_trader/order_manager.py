"""Persistent order-state journal. This component observes snapshots; it cannot place/cancel orders."""
from __future__ import annotations

import sqlite3
import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from .reconciliation import OrderSnapshot, ReconciliationReport, reconcile_snapshots, BalanceSnapshot


class OrderStateError(RuntimeError):
    pass


@dataclass(frozen=True)
class ObservedOrderEvent:
    event_id: int
    order_id: str
    observed_at_ms: int
    status: str
    filled: Decimal
    fee: Decimal
    snapshot_sha256: str


_ALLOWED = {
    "New": {"New", "Active", "Inactive", "Canceled", "Rejected"},
    "Inactive": {"Inactive", "Active", "Canceled", "Rejected"},
    "Active": {"Active", "Inactive", "PartiallyDone", "Done", "Canceled", "Rejected"},
    "PartiallyDone": {"PartiallyDone", "Done", "Canceled"},
    "Done": {"Done"},
    "Canceled": {"Canceled"},
    "Rejected": {"Rejected"},
}


class OrderManager:
    def __init__(self, database: str | Path):
        self.db = sqlite3.connect(str(database), isolation_level=None, timeout=10)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS observed_orders(
            order_id TEXT PRIMARY KEY, client_order_id TEXT, symbol TEXT NOT NULL,
            side TEXT NOT NULL, status TEXT NOT NULL, amount TEXT NOT NULL,
            filled TEXT NOT NULL, fee TEXT NOT NULL, last_seen_ms INTEGER NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS observed_order_events(
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            observed_at_ms INTEGER NOT NULL,
            status TEXT NOT NULL,
            filled TEXT NOT NULL,
            fee TEXT NOT NULL,
            snapshot_sha256 TEXT NOT NULL,
            UNIQUE(order_id, observed_at_ms, snapshot_sha256))""")
        self.db.execute("""CREATE INDEX IF NOT EXISTS idx_order_events_order_time
            ON observed_order_events(order_id, observed_at_ms, event_id)""")

    def close(self):
        self.db.close()

    def apply_remote_snapshot(self, order: OrderSnapshot, *, observed_at_ms: int):
        if (not isinstance(order, OrderSnapshot)
                or isinstance(observed_at_ms, bool)
                or not isinstance(observed_at_ms, int)
                or observed_at_ms <= 0):
            raise OrderStateError("valid remote order snapshot and integer timestamp required")
        event_payload = {
            "order_id": order.order_id,
            "client_order_id": order.client_order_id,
            "symbol": order.symbol,
            "side": order.side,
            "status": order.status,
            "amount": str(order.amount),
            "filled": str(order.filled),
            "fee": str(order.fee),
            "observed_at_ms": observed_at_ms,
        }
        digest = hashlib.sha256(json.dumps(
            event_payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                "SELECT client_order_id,symbol,side,status,amount,filled,fee,last_seen_ms "
                "FROM observed_orders WHERE order_id=?", (order.order_id,)).fetchone()
            if row is not None:
                old_filled, old_fee, old_seen = Decimal(row[5]), Decimal(row[6]), row[7]
                if observed_at_ms < old_seen:
                    raise OrderStateError("out-of-order remote snapshot timestamp")
                if order.status not in _ALLOWED.get(row[3], set()):
                    raise OrderStateError("invalid remote order status transition")
                if order.filled < old_filled:
                    raise OrderStateError("cumulative filled amount cannot decrease")
                if order.fee < old_fee:
                    raise OrderStateError("cumulative fee cannot decrease")
                if (row[0], row[1], row[2], row[4]) != (
                    order.client_order_id, order.symbol, order.side, str(order.amount)
                ):
                    raise OrderStateError("order identity and original amount cannot change across snapshots")
            self.db.execute("""INSERT INTO observed_orders
                (order_id,client_order_id,symbol,side,status,amount,filled,fee,last_seen_ms)
                VALUES(?,?,?,?,?,?,?,?,?)
                ON CONFLICT(order_id) DO UPDATE SET
                  client_order_id=excluded.client_order_id,status=excluded.status,
                  amount=excluded.amount,filled=excluded.filled,fee=excluded.fee,
                  last_seen_ms=excluded.last_seen_ms""",
                (order.order_id, order.client_order_id, order.symbol, order.side,
                 order.status, str(order.amount), str(order.filled), str(order.fee),
                 observed_at_ms))
            self.db.execute("""INSERT OR IGNORE INTO observed_order_events
                (order_id,observed_at_ms,status,filled,fee,snapshot_sha256)
                VALUES(?,?,?,?,?,?)""",
                (order.order_id, observed_at_ms, order.status, str(order.filled),
                 str(order.fee), digest))
            self.db.execute("COMMIT")
        except Exception:
            self.db.execute("ROLLBACK")
            raise

    def order_events(self, order_id: str | None = None) -> tuple[ObservedOrderEvent, ...]:
        if order_id is not None and (not isinstance(order_id, str) or not order_id):
            raise OrderStateError("order_id must be a non-empty string")
        if order_id is None:
            rows = self.db.execute("""SELECT event_id,order_id,observed_at_ms,status,
                filled,fee,snapshot_sha256 FROM observed_order_events
                ORDER BY observed_at_ms,event_id""").fetchall()
        else:
            rows = self.db.execute("""SELECT event_id,order_id,observed_at_ms,status,
                filled,fee,snapshot_sha256 FROM observed_order_events
                WHERE order_id=? ORDER BY observed_at_ms,event_id""", (order_id,)).fetchall()
        return tuple(ObservedOrderEvent(
            row[0], row[1], row[2], row[3], Decimal(row[4]), Decimal(row[5]), row[6]
        ) for row in rows)

    def observed_orders(self):
        rows = self.db.execute(
            "SELECT order_id,client_order_id,symbol,side,status,amount,filled,fee "
            "FROM observed_orders ORDER BY order_id").fetchall()
        from decimal import Decimal
        return tuple(OrderSnapshot(
            r[0], r[1], r[2], r[3], r[4], Decimal(r[5]), Decimal(r[6]), Decimal(r[7])
        ) for r in rows)

    def reconcile(self, *, local_balances, remote_balances, remote_orders) -> ReconciliationReport:
        return reconcile_snapshots(
            local_balances, remote_balances,
            self.observed_orders(), remote_orders)
