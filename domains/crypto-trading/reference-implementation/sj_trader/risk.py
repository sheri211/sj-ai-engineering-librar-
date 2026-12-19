"""Fail-closed pre-trade controls shared by research and paper execution."""
from __future__ import annotations
from dataclasses import dataclass
import sqlite3
from pathlib import Path
from decimal import Decimal


class RiskRejected(RuntimeError):
    pass


@dataclass
class RiskLimits:
    max_order_quote: Decimal = Decimal("1000000")
    max_position_quote: Decimal = Decimal("3000000")
    max_daily_loss_quote: Decimal = Decimal("100000")
    max_spread_bps: Decimal = Decimal("100")
    max_book_age_ms: int = 15000


class RiskGuard:
    def __init__(self, limits: RiskLimits | None = None, *, database: str | Path | None = None):
        self.limits = limits or RiskLimits()
        self._db = None
        self._halted = True
        self._halt_reason = "startup_locked"
        if database is not None:
            self._db = sqlite3.connect(str(database), isolation_level=None, timeout=10)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("""CREATE TABLE IF NOT EXISTS risk_latch(
                singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                halted INTEGER NOT NULL, reason TEXT NOT NULL, updated_at_ms INTEGER NOT NULL)""")
            row = self._db.execute(
                "SELECT halted,reason FROM risk_latch WHERE singleton=1").fetchone()
            if row is None:
                self._persist_latch()
            else:
                self._halted, self._halt_reason = bool(row[0]), str(row[1])

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None

    def _persist_latch(self) -> None:
        if self._db is not None:
            import time
            self._db.execute("""INSERT INTO risk_latch(singleton,halted,reason,updated_at_ms)
                VALUES(1,?,?,?) ON CONFLICT(singleton) DO UPDATE SET
                halted=excluded.halted,reason=excluded.reason,updated_at_ms=excluded.updated_at_ms""",
                (int(self._halted), self._halt_reason, int(time.time() * 1000)))

    @property
    def halted(self) -> bool:
        return self._halted

    @property
    def halt_reason(self) -> str:
        return self._halt_reason

    def emergency_stop(self, reason: str = "manual_kill_switch") -> None:
        self._halted = True
        self._halt_reason = reason[:160] or "manual_kill_switch"
        self._persist_latch()

    def reset(self, *, operator_confirmed: bool, health_checks_passed: bool) -> None:
        if not operator_confirmed or not health_checks_passed:
            raise RiskRejected("reset requires explicit operator confirmation and passed health checks")
        self._halted = False
        self._halt_reason = ""
        self._persist_latch()

    def validate(self, *, side: str, quantity: Decimal, price: Decimal,
                 current_position_quote: Decimal, daily_pnl_quote: Decimal,
                 spread_bps: Decimal, book_age_ms: int) -> None:
        if self._halted:
            raise RiskRejected(f"trading halted: {self._halt_reason}")
        if side not in {"buy", "sell"} or min(quantity, price) <= 0:
            raise RiskRejected("invalid spot side, quantity or price")
        notional = quantity * price
        if notional > self.limits.max_order_quote:
            raise RiskRejected("max_order_quote exceeded")
        if daily_pnl_quote <= -self.limits.max_daily_loss_quote:
            self.emergency_stop("daily_loss_limit")
            raise RiskRejected("daily loss limit reached; kill switch engaged")
        projected = current_position_quote + (notional if side == "buy" else -notional)
        if projected < 0 or projected > self.limits.max_position_quote:
            raise RiskRejected("position limit exceeded")
        if spread_bps < 0 or spread_bps > self.limits.max_spread_bps:
            raise RiskRejected("spread limit exceeded")
        if book_age_ms < 0 or book_age_ms > self.limits.max_book_age_ms:
            raise RiskRejected("stale or invalid market data")
