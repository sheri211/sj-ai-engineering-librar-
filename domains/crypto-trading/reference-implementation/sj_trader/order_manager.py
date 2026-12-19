"""Persistent order-state journal. This component observes snapshots; it cannot place/cancel orders."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from .reconciliation import OrderSnapshot, ReconciliationReport, reconcile_snapshots, BalanceSnapshot


class OrderStateError(RuntimeError):
    pass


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

    def close(self):
        self.db.close()

    def apply_remote_snapshot(self, order: OrderSnapshot, *, observed_at_ms: int):
        if not isinstance(order, OrderSnapshot) or observed_at_ms <= 0:
            raise OrderStateError("valid remote order snapshot and timestamp required")
        row = self.db.execute(
            "SELECT client_order_id,symbol,side,status,amount,filled,fee,last_seen_ms "
            "FROM observed_orders WHERE order_id=?", (order.order_id,)).fetchone()
        if row is not None:
            old_status, old_filled, old_seen = row[3], __import__("decimal").Decimal(row[5]), row[7]
            if observed_at_ms < old_seen:
                raise OrderStateError("out-of-order remote snapshot timestamp")
            if order.status not in _ALLOWED.get(old_status, set()):
                raise OrderStateError("invalid remote order status transition")
            if order.filled < old_filled:
                raise OrderStateError("cumulative filled amount cannot decrease")
            if (row[1], row[2]) != (order.symbol, order.side):
                raise OrderStateError("order identity cannot change across snapshots")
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
