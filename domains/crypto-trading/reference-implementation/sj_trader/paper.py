"""Independent local paper execution; this module has no exchange/order API."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_DOWN
from pathlib import Path
from typing import Literal
from uuid import uuid4

from .market_data import OrderBook


class PaperTradingError(RuntimeError):
    pass


def _d(value: Decimal | str | int, field: str) -> Decimal:
    if isinstance(value, (bool, float)):
        raise PaperTradingError(f"{field} must be Decimal/string/integer")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise PaperTradingError(f"{field} is invalid") from exc
    if not result.is_finite():
        raise PaperTradingError(f"{field} must be finite")
    return result


@dataclass(frozen=True)
class PaperFill:
    order_id: str
    side: str
    quantity: Decimal
    average_price: Decimal
    fee_quote: Decimal
    quote_delta: Decimal
    base_delta: Decimal
    timestamp_ms: int


@dataclass(frozen=True)
class PaperAccount:
    quote_balance: Decimal
    base_balance: Decimal
    equity_quote: Decimal
    mark_price: Decimal
    fills: tuple[PaperFill, ...]


class PaperTradingEngine:
    """A local ledger that cannot route requests to Nobitex.

    Market orders sweep only the supplied validated order-book snapshot.
    The account starts with explicitly configured virtual balances. Every
    mutation is committed in one SQLite transaction and idempotent by client id.
    """
    def __init__(self, database: str | Path, *, initial_quote: Decimal | str,
                 initial_base: Decimal | str = "0", fee_bps: Decimal | str = "10",
                 max_order_quote: Decimal | str = "1000000",
                 max_book_age_ms: int = 15000) -> None:
        self.quote = _d(initial_quote, "initial_quote")
        self.base = _d(initial_base, "initial_base")
        self.fee_bps = _d(fee_bps, "fee_bps")
        self.max_order_quote = _d(max_order_quote, "max_order_quote")
        if self.quote < 0 or self.base < 0 or not (0 <= self.fee_bps <= 10000):
            raise PaperTradingError("invalid initial balance or fee")
        if self.max_order_quote <= 0 or max_book_age_ms <= 0:
            raise PaperTradingError("invalid order/risk limits")
        self.max_book_age_ms = max_book_age_ms
        self.db = sqlite3.connect(str(database), isolation_level=None, timeout=10)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS paper_meta(
            id INTEGER PRIMARY KEY CHECK(id=1), quote TEXT NOT NULL, base TEXT NOT NULL,
            initial_quote TEXT, initial_base TEXT)""")
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(paper_meta)")}
        if "initial_quote" not in columns:
            self.db.execute("ALTER TABLE paper_meta ADD COLUMN initial_quote TEXT")
        if "initial_base" not in columns:
            self.db.execute("ALTER TABLE paper_meta ADD COLUMN initial_base TEXT")
        self.db.execute("""CREATE TABLE IF NOT EXISTS paper_daily_baselines(
            day_utc TEXT PRIMARY KEY, equity TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS paper_fills(
            client_id TEXT PRIMARY KEY, order_id TEXT NOT NULL, side TEXT NOT NULL,
            quantity TEXT NOT NULL, average_price TEXT NOT NULL, fee_quote TEXT NOT NULL,
            quote_delta TEXT NOT NULL, base_delta TEXT NOT NULL, timestamp_ms INTEGER NOT NULL,
            snapshot_sha256 TEXT NOT NULL)""")
        self.db.execute("""INSERT OR IGNORE INTO paper_meta
            (id,quote,base,initial_quote,initial_base) VALUES(1,?,?,?,?)""",
            (str(self.quote), str(self.base), str(self.quote), str(self.base)))
        self.db.execute("""UPDATE paper_meta SET
            initial_quote=COALESCE(initial_quote,quote),
            initial_base=COALESCE(initial_base,base) WHERE id=1""")
        row = self.db.execute("SELECT quote,base FROM paper_meta WHERE id=1").fetchone()
        self.quote, self.base = Decimal(row[0]), Decimal(row[1])

    def close(self) -> None:
        self.db.close()

    def balances(self) -> tuple[Decimal, Decimal]:
        """Return persisted virtual quote/base balances without mark-to-market."""
        return self._balances()

    def _balances(self) -> tuple[Decimal, Decimal]:
        row = self.db.execute("SELECT quote,base FROM paper_meta WHERE id=1").fetchone()
        return Decimal(row[0]), Decimal(row[1])

    def market_order(self, side: Literal["buy", "sell"], quantity: Decimal | str,
                     book: OrderBook, *, client_id: str | None = None,
                     now_ms: int | None = None) -> PaperFill:
        if side not in ("buy", "sell"):
            raise PaperTradingError("only spot buy/sell are supported")
        qty = _d(quantity, "quantity")
        if qty <= 0 or not isinstance(book, OrderBook) or book.symbol != "BTCIRT":
            raise PaperTradingError("positive quantity and BTCIRT order book required")
        now = int(time.time() * 1000) if now_ms is None else now_ms
        age = now - book.last_update_ms
        if age < -5000 or age > self.max_book_age_ms:
            raise PaperTradingError("order book is stale or timestamp is invalid")
        cid = client_id or str(uuid4())
        if not cid or len(cid) > 100:
            raise PaperTradingError("invalid client_id")

        # Serialize idempotency lookup, balance check and ledger mutation.
        # This prevents concurrent Paper sessions from overspending the same balance.
        self.db.execute("BEGIN IMMEDIATE")
        try:
            existing = self.db.execute(
                "SELECT order_id,side,quantity,average_price,fee_quote,quote_delta,base_delta,timestamp_ms "
                "FROM paper_fills WHERE client_id=?", (cid,)).fetchone()
            if existing:
                if existing[1] != side or Decimal(existing[2]) != qty:
                    raise PaperTradingError("client_id was already used for a different order")
                result = PaperFill(existing[0], existing[1],
                    *(Decimal(x) for x in existing[2:7]), existing[7])
                self.db.execute("COMMIT")
                return result

            levels = book.asks if side == "buy" else book.bids
            remaining, spent = qty, Decimal(0)
            for level in levels:
                take = min(remaining, level.quantity)
                spent += take * level.price
                remaining -= take
                if remaining == 0:
                    break
            if remaining > 0:
                raise PaperTradingError("insufficient visible order-book depth; no fill recorded")
            avg = spent / qty
            fee = spent * self.fee_bps / Decimal(10000)
            if spent > self.max_order_quote:
                raise PaperTradingError("paper order exceeds configured quote notional limit")
            quote, base = self._balances()
            if side == "buy":
                total = spent + fee
                if total > quote:
                    raise PaperTradingError("insufficient paper quote balance")
                qdelta, bdelta = -total, qty
            else:
                if qty > base:
                    raise PaperTradingError("insufficient paper base balance")
                qdelta, bdelta = spent - fee, -qty
            snapshot = json.dumps({
                "symbol": book.symbol, "time": book.last_update_ms,
                "bids": [[str(x.price), str(x.quantity)] for x in book.bids],
                "asks": [[str(x.price), str(x.quantity)] for x in book.asks],
            }, sort_keys=True, separators=(",", ":")).encode()
            digest = hashlib.sha256(snapshot).hexdigest()
            oid, ts = f"PAPER-{uuid4().hex}", now
            self.db.execute("INSERT INTO paper_fills VALUES(?,?,?,?,?,?,?,?,?,?)",
                (cid, oid, side, str(qty), str(avg), str(fee), str(qdelta),
                 str(bdelta), ts, digest))
            self.db.execute("UPDATE paper_meta SET quote=?,base=? WHERE id=1",
                            (str(quote + qdelta), str(base + bdelta)))
            self.db.execute("COMMIT")
            return PaperFill(oid, side, qty, avg, fee, qdelta, bdelta, ts)
        except Exception:
            self.db.execute("ROLLBACK")
            raise

    def daily_pnl_quote(self, mark_price: Decimal | str, *, now_ms: int | None = None) -> Decimal:
        """Return UTC-day mark-to-market PnL against the first observed equity that day."""
        mark = _d(mark_price, "mark_price")
        if mark <= 0:
            raise PaperTradingError("mark price must be positive")
        import datetime
        timestamp = int(time.time() * 1000) if now_ms is None else now_ms
        day = datetime.datetime.fromtimestamp(timestamp / 1000, datetime.timezone.utc).date().isoformat()
        quote, base = self._balances()
        equity = quote + base * mark
        self.db.execute("INSERT OR IGNORE INTO paper_daily_baselines(day_utc,equity) VALUES(?,?)",
                        (day, str(equity)))
        baseline = self.db.execute(
            "SELECT equity FROM paper_daily_baselines WHERE day_utc=?", (day,)
        ).fetchone()
        return equity - Decimal(baseline[0])

    def account(self, mark_price: Decimal | str) -> PaperAccount:
        mark = _d(mark_price, "mark_price")
        if mark <= 0:
            raise PaperTradingError("mark price must be positive")
        quote, base = self._balances()
        rows = self.db.execute("SELECT order_id,side,quantity,average_price,fee_quote,quote_delta,base_delta,timestamp_ms FROM paper_fills ORDER BY timestamp_ms,rowid").fetchall()
        fills = tuple(PaperFill(r[0], r[1], *(Decimal(x) for x in r[2:7]), r[7]) for r in rows)
        return PaperAccount(quote, base, quote + base * mark, mark, fills)
