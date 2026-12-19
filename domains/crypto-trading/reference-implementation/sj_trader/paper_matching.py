"""Latency-aware, participation-capped marketable-limit Paper matching.

This is a conservative visible-liquidity model, not an exchange queue simulator.
It has no network or private exchange client.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from .market_data import BookLevel, OrderBook
from .paper_controller import PaperExecutionController
from .paper import PaperTradingError


class PaperMatchingError(RuntimeError):
    pass


@dataclass(frozen=True)
class SimulatedOrder:
    order_id: str
    client_id: str
    side: str
    quantity: Decimal
    limit_price: Decimal
    filled: Decimal
    status: str
    submitted_at_ms: int
    eligible_at_ms: int


class PaperMatchingEngine:
    def __init__(self, database: str | Path, execution: PaperExecutionController, *,
                 latency_ms: int = 250, participation_rate: Decimal | str = "0.20",
                 max_book_age_ms: int = 15000):
        self.execution = execution
        self.latency_ms = latency_ms
        self.participation_rate = Decimal(str(participation_rate))
        self.max_book_age_ms = max_book_age_ms
        if not 0 <= latency_ms <= 60000 or not self.participation_rate.is_finite() or not 0 < self.participation_rate <= 1:
            raise ValueError("invalid simulated latency or participation rate")
        if max_book_age_ms <= 0:
            raise ValueError("max_book_age_ms must be positive")
        self.db = sqlite3.connect(str(database), isolation_level=None, timeout=10)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS paper_limit_orders(
            order_id TEXT PRIMARY KEY, client_id TEXT UNIQUE NOT NULL, side TEXT NOT NULL,
            quantity TEXT NOT NULL, limit_price TEXT NOT NULL, filled TEXT NOT NULL,
            status TEXT NOT NULL, submitted_at_ms INTEGER NOT NULL,
            eligible_at_ms INTEGER NOT NULL, fill_count INTEGER NOT NULL DEFAULT 0)""")
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(paper_limit_orders)")}
        if "last_book_update_ms" not in columns:
            self.db.execute("ALTER TABLE paper_limit_orders ADD COLUMN last_book_update_ms INTEGER NOT NULL DEFAULT 0")

    def close(self):
        self.db.close()

    def submit_limit(self, side: str, quantity: Decimal | str, limit_price: Decimal | str,
                     *, now_ms: int, client_id: str | None = None) -> SimulatedOrder:
        try:
            qty, price = Decimal(str(quantity)), Decimal(str(limit_price))
        except Exception as exc:
            raise PaperMatchingError("quantity and limit price must be decimal values") from exc
        if side not in {"buy", "sell"} or not qty.is_finite() or not price.is_finite() or qty <= 0 or price <= 0:
            raise PaperMatchingError("invalid BTCIRT spot limit order")
        if now_ms <= 0:
            raise PaperMatchingError("now_ms must be positive")
        cid = client_id or str(uuid4())
        if not cid or len(cid) > 100:
            raise PaperMatchingError("invalid client_id")
        existing = self.db.execute("SELECT order_id FROM paper_limit_orders WHERE client_id=?", (cid,)).fetchone()
        if existing:
            return self.get(existing[0])
        oid = "SIM-" + uuid4().hex
        eligible = now_ms + self.latency_ms
        self.db.execute("""INSERT INTO paper_limit_orders
            (order_id,client_id,side,quantity,limit_price,filled,status,submitted_at_ms,eligible_at_ms)
            VALUES(?,?,?,?,?,'0','NEW',?,?)""",
            (oid,cid,side,str(qty),str(price),now_ms,eligible))
        return self.get(oid)

    def get(self, order_id: str) -> SimulatedOrder:
        row = self.db.execute("""SELECT order_id,client_id,side,quantity,limit_price,
            filled,status,submitted_at_ms,eligible_at_ms
            FROM paper_limit_orders WHERE order_id=?""",(order_id,)).fetchone()
        if row is None:
            raise PaperMatchingError("simulated order not found")
        return SimulatedOrder(row[0],row[1],row[2],Decimal(row[3]),Decimal(row[4]),
                              Decimal(row[5]),row[6],row[7],row[8])

    def process(self, order_id: str, book: OrderBook, *, now_ms: int) -> SimulatedOrder:
        order = self.get(order_id)
        if order.status == "FILLED":
            return order
        if now_ms < order.eligible_at_ms:
            return order
        if not isinstance(book, OrderBook) or book.symbol != "BTCIRT":
            raise PaperMatchingError("fresh BTCIRT order book required")
        age = now_ms - book.last_update_ms
        if age < 0 or age > self.max_book_age_ms:
            raise PaperMatchingError("stale or future order book")
        last_book = self.db.execute(
            "SELECT last_book_update_ms FROM paper_limit_orders WHERE order_id=?",
            (order.order_id,)).fetchone()[0]
        if book.last_update_ms <= last_book:
            # A single displayed snapshot cannot be consumed repeatedly.
            return order
        self.db.execute("UPDATE paper_limit_orders SET last_book_update_ms=? WHERE order_id=?",
                        (book.last_update_ms, order.order_id))
        levels = book.asks if order.side == "buy" else book.bids
        eligible = [x for x in levels if (x.price <= order.limit_price if order.side == "buy"
                                           else x.price >= order.limit_price)]
        if not eligible:
            return order
        scaled = tuple(BookLevel(x.price, x.quantity * self.participation_rate) for x in eligible)
        capacity = sum((x.quantity for x in scaled), Decimal(0))
        remaining = order.quantity - order.filled
        fill_qty = min(remaining, capacity)
        if fill_qty <= 0:
            return order
        # Hide all liquidity outside the limit and cap each level by the participation rate.
        sim_book = OrderBook(book.symbol, book.last_update_ms, book.last_trade_price,
            book.bids if order.side == "buy" else scaled,
            scaled if order.side == "buy" else book.asks)
        fill = self.execution.market_order(order.side, fill_qty, sim_book,
            client_id=f"matching:{order.order_id}:{self._fill_count(order.order_id)}",
            now_ms=now_ms)
        new_filled = order.filled + fill.quantity
        status = "FILLED" if new_filled >= order.quantity else "PARTIALLY_FILLED"
        self.db.execute("""UPDATE paper_limit_orders SET filled=?,status=?,fill_count=fill_count+1
            WHERE order_id=?""",(str(new_filled),status,order.order_id))
        return self.get(order.order_id)

    def _fill_count(self, order_id: str) -> int:
        row = self.db.execute("SELECT fill_count FROM paper_limit_orders WHERE order_id=?",
                              (order_id,)).fetchone()
        return int(row[0])
