"""Independent local account journal for exchange reconciliation.

Opening balances and subsequent movements are operator/import supplied evidence.
Remote exchange snapshots are never copied into this ledger.
"""
from __future__ import annotations

import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .reconciliation import BalanceSnapshot, OrderSnapshot, TradeSnapshot


class LocalLedgerError(RuntimeError):
    pass


def _d(value, field):
    if isinstance(value, (bool, float)):
        raise LocalLedgerError(field + " must be Decimal/string/integer")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise LocalLedgerError(field + " is invalid") from None
    if not result.is_finite():
        raise LocalLedgerError(field + " must be finite")
    return result


class LocalAccountLedger:
    """Append-only double-entry-style asset movement journal.

    Each entry is a signed delta in an asset bucket. Fees must be represented
    in their actual currency as separate entries; this module never guesses
    fee currency or derives local state from remote API responses.
    """
    def __init__(self, database: str | Path):
        self.db = sqlite3.connect(str(database), isolation_level=None, timeout=15)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""CREATE TABLE IF NOT EXISTS opening_balances(
            currency TEXT NOT NULL, bucket TEXT NOT NULL,
            amount TEXT NOT NULL, PRIMARY KEY(currency,bucket))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS asset_journal(
            entry_id TEXT PRIMARY KEY, transaction_id TEXT NOT NULL,
            currency TEXT NOT NULL, bucket TEXT NOT NULL,
            delta TEXT NOT NULL, kind TEXT NOT NULL, source_ref TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            UNIQUE(transaction_id,currency,bucket,kind,source_ref))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS local_orders(
            order_id TEXT PRIMARY KEY, client_order_id TEXT, symbol TEXT NOT NULL,
            side TEXT NOT NULL, status TEXT NOT NULL, amount TEXT NOT NULL,
            filled TEXT NOT NULL, fee TEXT NOT NULL, source TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS local_trades(
            trade_id TEXT PRIMARY KEY, order_id TEXT NOT NULL, symbol TEXT NOT NULL,
            side TEXT NOT NULL, quantity TEXT NOT NULL, price TEXT NOT NULL,
            fee TEXT NOT NULL, timestamp_ms INTEGER NOT NULL, source TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS trade_fee_assets(
            trade_id TEXT PRIMARY KEY REFERENCES local_trades(trade_id),
            fee_currency TEXT NOT NULL, source_ref TEXT NOT NULL,
            recorded_at_ms INTEGER NOT NULL)""")

    def close(self):
        self.db.close()

    @property
    def has_opening_balances(self):
        return self.db.execute("SELECT 1 FROM opening_balances LIMIT 1").fetchone() is not None

    def set_opening_balances(self, balances, *, operator_confirmed: bool):
        if not operator_confirmed:
            raise LocalLedgerError("operator confirmation is required")
        rows = []
        seen = set()
        for item in balances:
            if not isinstance(item, BalanceSnapshot):
                raise LocalLedgerError("opening balances must be BalanceSnapshot records")
            for bucket, amount in (("available", item.available), ("locked", item.locked)):
                key = (item.currency, bucket)
                if key in seen:
                    raise LocalLedgerError("duplicate opening balance")
                seen.add(key)
                rows.append((item.currency, bucket, str(amount)))
        if not rows:
            raise LocalLedgerError("at least one opening balance is required")
        with self.db:
            if self.has_opening_balances:
                raise LocalLedgerError("opening balances are immutable; use an audited migration")
            self.db.executemany("INSERT INTO opening_balances VALUES(?,?,?)", rows)

    def post_movement(self, *, transaction_id: str, currency: str, bucket: str,
                      delta, kind: str, source_ref: str, created_at_ms: int):
        amount = _d(delta, "delta")
        if not transaction_id or not currency or bucket not in {"available", "locked"}:
            raise LocalLedgerError("invalid transaction, currency or bucket")
        if (not kind or not source_ref or isinstance(created_at_ms, bool)
                or not isinstance(created_at_ms, int) or created_at_ms <= 0):
            raise LocalLedgerError("kind, source reference and positive integer timestamp are required")
        currency = currency.lower()
        entry_key = "\\0".join((transaction_id, currency, bucket, kind, source_ref))
        import hashlib
        entry_id = hashlib.sha256(entry_key.encode("utf-8")).hexdigest()
        owns_transaction = not self.db.in_transaction
        if owns_transaction:
            self.db.execute("BEGIN IMMEDIATE")
        try:
            existing = self.db.execute("""SELECT delta,created_at_ms FROM asset_journal
                WHERE transaction_id=? AND currency=? AND bucket=? AND kind=? AND source_ref=?""",
                (transaction_id, currency, bucket, kind, source_ref)).fetchone()
            if existing is not None:
                if existing == (str(amount), created_at_ms):
                    if owns_transaction:
                        self.db.execute("COMMIT")
                    return False
                raise LocalLedgerError("conflicting duplicate journal movement")
            opening = self.db.execute("SELECT amount FROM opening_balances WHERE currency=? AND bucket=?",
                                      (currency, bucket)).fetchone()
            if opening is None:
                raise LocalLedgerError("movement references currency/bucket without opening balance")
            prior_rows = self.db.execute("SELECT delta FROM asset_journal WHERE currency=? AND bucket=?",
                                         (currency, bucket)).fetchall()
            prior = sum((Decimal(item[0]) for item in prior_rows), Decimal(0))
            if Decimal(opening[0]) + prior + amount < 0:
                raise LocalLedgerError("journal movement would make a local balance negative")
            self.db.execute("""INSERT INTO asset_journal
                (entry_id,transaction_id,currency,bucket,delta,kind,source_ref,created_at_ms)
                VALUES(?,?,?,?,?,?,?,?)""",
                (entry_id, transaction_id, currency, bucket, str(amount), kind, source_ref, created_at_ms))
            if owns_transaction:
                self.db.execute("COMMIT")
            return True
        except Exception:
            if owns_transaction:
                self.db.execute("ROLLBACK")
            raise

    def import_bundle(self, bundle: dict) -> dict:
        """Atomically import operator-exported local balances, movements, orders and fills.

        Required top-level keys: schema_version, source, exported_at_ms,
        opening_balances, movements, orders, trades. No remote API payload is accepted.
        """
        required = {"schema_version", "source", "exported_at_ms",
                    "opening_balances", "movements", "orders", "trades"}
        if not isinstance(bundle, dict) or set(bundle) != required or bundle.get("schema_version") != 1:
            raise LocalLedgerError("local ledger bundle schema is invalid")
        source = bundle["source"]
        exported_at_ms = bundle["exported_at_ms"]
        if not isinstance(source, str) or not source.strip() or len(source) > 200:
            raise LocalLedgerError("local export source is required")
        if isinstance(exported_at_ms, bool) or not isinstance(exported_at_ms, int) or exported_at_ms <= 0:
            raise LocalLedgerError("exported_at_ms must be a positive integer")
        for key in ("opening_balances", "movements", "orders", "trades"):
            if not isinstance(bundle[key], list):
                raise LocalLedgerError(key + " must be an array")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if bundle["opening_balances"]:
                if self.has_opening_balances:
                    raise LocalLedgerError("opening balances already exist; bundle cannot replace baseline")
                baseline = []
                for row in bundle["opening_balances"]:
                    if not isinstance(row, dict) or set(row) != {"currency", "available", "locked"}:
                        raise LocalLedgerError("invalid opening balance row")
                    baseline.append(BalanceSnapshot(row["currency"],
                        _d(row["available"], "opening_available"),
                        _d(row["locked"], "opening_locked")))
                for item in baseline:
                    self.db.executemany("INSERT INTO opening_balances VALUES(?,?,?)", [
                        (item.currency, "available", str(item.available)),
                        (item.currency, "locked", str(item.locked))])
            if not self.has_opening_balances:
                raise LocalLedgerError("bundle must establish opening balances before movements")
            movement_count = 0
            for row in bundle["movements"]:
                expected = {"transaction_id", "currency", "bucket", "delta",
                            "kind", "source_ref", "created_at_ms"}
                if not isinstance(row, dict) or set(row) != expected:
                    raise LocalLedgerError("invalid local movement row")
                self.post_movement(**row)
                movement_count += 1
            order_count = 0
            for row in bundle["orders"]:
                expected = {"order_id", "client_order_id", "symbol", "side",
                            "status", "amount", "filled", "fee"}
                if not isinstance(row, dict) or set(row) != expected:
                    raise LocalLedgerError("invalid local order row")
                self.record_order(OrderSnapshot(row["order_id"], row["client_order_id"],
                    row["symbol"], row["side"], row["status"],
                    _d(row["amount"], "order_amount"), _d(row["filled"], "order_filled"),
                    _d(row["fee"], "order_fee")), source=source)
                order_count += 1
            trade_count = 0
            for row in bundle["trades"]:
                required_trade = {"trade_id", "order_id", "symbol", "side", "quantity",
                                  "price", "fee", "timestamp_ms"}
                allowed_trade = required_trade | {"fee_currency", "fee_source_ref"}
                if not isinstance(row, dict) or set(row) not in (required_trade, allowed_trade):
                    raise LocalLedgerError("invalid local trade row")
                self.record_trade(TradeSnapshot(row["trade_id"], row["order_id"],
                    row["symbol"], row["side"], _d(row["quantity"], "trade_quantity"),
                    _d(row["price"], "trade_price"), _d(row["fee"], "trade_fee"),
                    row["timestamp_ms"]), source=source,
                    fee_currency=row.get("fee_currency"),
                    fee_source_ref=row.get("fee_source_ref"),
                    fee_recorded_at_ms=exported_at_ms)
                trade_count += 1
            self.balances()  # final invariant check before commit
            self.db.execute("COMMIT")
            return {"movements": movement_count, "orders": order_count, "trades": trade_count}
        except Exception:
            self.db.execute("ROLLBACK")
            raise

    def record_order(self, order: OrderSnapshot, *, source: str):
        if not isinstance(order, OrderSnapshot) or not source:
            raise LocalLedgerError("validated local order and source are required")
        row = (order.order_id, order.client_order_id, order.symbol, order.side,
               order.status, str(order.amount), str(order.filled), str(order.fee), source)
        existing = self.db.execute("SELECT * FROM local_orders WHERE order_id=?", (order.order_id,)).fetchone()
        if existing and existing[1:] != row[1:]:
            raise LocalLedgerError("local order identity already exists with different contents")
        self.db.execute("INSERT OR IGNORE INTO local_orders VALUES(?,?,?,?,?,?,?,?,?)", row)

    def record_trade(self, trade: TradeSnapshot, *, source: str,
                     fee_currency: str | None = None, fee_source_ref: str | None = None,
                     fee_recorded_at_ms: int | None = None):
        if not isinstance(trade, TradeSnapshot) or not source:
            raise LocalLedgerError("validated local trade and source are required")
        fee_row = None
        if fee_currency is not None or fee_source_ref is not None:
            currency = fee_currency.strip().lower() if isinstance(fee_currency, str) else ""
            if not currency or not currency.isalnum() or len(currency) > 20:
                raise LocalLedgerError("explicit valid fee_currency is required")
            if not isinstance(fee_source_ref, str) or not fee_source_ref.strip():
                raise LocalLedgerError("independent fee source reference is required")
            if isinstance(fee_recorded_at_ms, bool) or not isinstance(fee_recorded_at_ms, int) or fee_recorded_at_ms <= 0:
                raise LocalLedgerError("positive fee record timestamp is required")
            fee_row = (trade.trade_id, currency, fee_source_ref, fee_recorded_at_ms)
            previous = self.db.execute("SELECT * FROM trade_fee_assets WHERE trade_id=?", (trade.trade_id,)).fetchone()
            if previous and previous != fee_row:
                raise LocalLedgerError("fee currency identity conflicts with existing record")
        row = (trade.trade_id, trade.order_id, trade.symbol, trade.side,
               str(trade.quantity), str(trade.price), str(trade.fee),
               trade.timestamp_ms, source)
        existing = self.db.execute("SELECT * FROM local_trades WHERE trade_id=?", (trade.trade_id,)).fetchone()
        if existing and existing[1:] != row[1:]:
            raise LocalLedgerError("local trade identity already exists with different contents")
        self.db.execute("INSERT OR IGNORE INTO local_trades VALUES(?,?,?,?,?,?,?,?,?)", row)
        if fee_row is not None:
            self.db.execute("INSERT OR IGNORE INTO trade_fee_assets VALUES(?,?,?,?)", fee_row)

    def fee_currency(self, trade_id: str):
        row = self.db.execute("SELECT fee_currency FROM trade_fee_assets WHERE trade_id=?",
                              (trade_id,)).fetchone()
        return row[0] if row else None

    def trades_missing_fee_currency(self):
        rows = self.db.execute("""SELECT t.trade_id,t.fee FROM local_trades t
            LEFT JOIN trade_fee_assets f ON f.trade_id=t.trade_id
            WHERE f.trade_id IS NULL
            ORDER BY t.timestamp_ms""").fetchall()
        return tuple(trade_id for trade_id, fee in rows if Decimal(fee) > 0)

    def fee_aware_fill(self, trade_id: str):
        """Build a fee-aware fill only from a persisted local trade and sourced fee asset."""
        from .fill_accounting import FeeAwareFill
        row = self.db.execute("""SELECT t.trade_id,t.order_id,t.side,t.quantity,t.price,
            t.fee,t.timestamp_ms,f.fee_currency,f.source_ref
            FROM local_trades t LEFT JOIN trade_fee_assets f ON f.trade_id=t.trade_id
            WHERE t.trade_id=?""", (trade_id,)).fetchone()
        if row is None:
            raise LocalLedgerError("local trade does not exist")
        if Decimal(row[5]) > 0 and (not row[7] or not row[8]):
            raise LocalLedgerError("nonzero trade fee has no independently sourced fee currency")
        if not row[7]:
            raise LocalLedgerError("fee currency must be explicitly recorded before asset reconciliation")
        try:
            return FeeAwareFill(row[0], row[1], row[2], Decimal(row[3]),
                Decimal(row[4]), Decimal(row[5]), row[7], row[6], row[8])
        except Exception as exc:
            raise LocalLedgerError("local trade cannot be converted to fee-aware fill: " + str(exc)) from exc

    def verify_recorded_trade_asset_movements(self, trade_id: str, *,
                                               tolerance=Decimal("0")):
        """Verify statement journal movements against the persisted local fill."""
        fill = self.fee_aware_fill(trade_id)
        return self.verify_fill_asset_movements(fill, tolerance=tolerance)

    def verify_fill_asset_movements(self, fill, *, tolerance=Decimal("0")):
        """Compare a typed fill with independently imported journal movements.

        Journal rows must have been imported from the user's local statement or
        execution export; this method never creates expected movements itself.
        """
        from .fill_accounting import AssetDelta, verify_fill_movements
        if not hasattr(fill, "trade_id"):
            raise LocalLedgerError("typed fee-aware fill is required")
        rows = self.db.execute("""SELECT currency,delta,kind FROM asset_journal
            WHERE transaction_id=? ORDER BY currency,bucket,kind""",
            (fill.trade_id,)).fetchall()
        observed_totals = {}
        for currency, delta, kind in rows:
            observed_totals[currency] = observed_totals.get(currency, Decimal(0)) + Decimal(delta)
        observed = tuple(AssetDelta(currency, delta, "local_statement_journal")
                         for currency, delta in sorted(observed_totals.items()))
        try:
            return verify_fill_movements(fill, observed, tolerance=tolerance)
        except Exception as exc:
            raise LocalLedgerError("fill movement verification failed: " + str(exc)) from exc

    def fee_reconciliation_status(self) -> dict:
        """Audit every persisted fill's fee asset and independent statement movements.

        This is deliberately separate from account snapshot reconciliation:
        it cannot certify exchange-side fee denomination or source completeness.
        """
        rows = self.db.execute(
            "SELECT trade_id,fee FROM local_trades ORDER BY timestamp_ms,trade_id"
        ).fetchall()
        checked = 0
        unresolved_currency = []
        unmatched_movements = []
        zero_fee_without_currency = []
        for trade_id, fee_text in rows:
            fee = Decimal(fee_text)
            if fee == 0 and self.fee_currency(trade_id) is None:
                # A zero fee still needs explicit denomination before it can
                # count as a fully sourced fill in this conservative ledger.
                zero_fee_without_currency.append(trade_id)
                continue
            try:
                self.fee_aware_fill(trade_id)
            except LocalLedgerError:
                unresolved_currency.append(trade_id)
                continue
            checked += 1
            try:
                result = self.verify_recorded_trade_asset_movements(trade_id)
            except LocalLedgerError:
                unmatched_movements.append(trade_id)
                continue
            if not result.matched:
                unmatched_movements.append(trade_id)
        complete = not unresolved_currency and not zero_fee_without_currency and not unmatched_movements
        return {
            "complete": complete,
            "total_fills": len(rows),
            "checked_fills": checked,
            "unresolved_fee_currency_trade_ids": tuple(unresolved_currency),
            "zero_fee_missing_currency_trade_ids": tuple(zero_fee_without_currency),
            "unmatched_asset_movement_trade_ids": tuple(unmatched_movements),
            "exchange_fee_currency_independently_verified": False,
        }

    def balances(self):
        rows = self.db.execute("""SELECT currency,bucket,amount FROM opening_balances
            ORDER BY currency,bucket""").fetchall()
        totals = {(r[0], r[1]): Decimal(r[2]) for r in rows}
        movements = self.db.execute("""SELECT currency,bucket,delta FROM asset_journal
            ORDER BY rowid""").fetchall()
        for currency, bucket, delta in movements:
            key = (currency, bucket)
            if key not in totals:
                raise LocalLedgerError("movement references currency/bucket without opening balance")
            totals[key] += Decimal(delta)
            if totals[key] < 0:
                raise LocalLedgerError("journal movement would make a local balance negative")
        currencies = sorted({key[0] for key in totals})
        return tuple(BalanceSnapshot(c, totals.get((c, "available"), Decimal(0)),
                                     totals.get((c, "locked"), Decimal(0))) for c in currencies)

    def orders(self):
        rows = self.db.execute("SELECT order_id,client_order_id,symbol,side,status,amount,filled,fee FROM local_orders ORDER BY order_id").fetchall()
        return tuple(OrderSnapshot(r[0], r[1], r[2], r[3], r[4],
            Decimal(r[5]), Decimal(r[6]), Decimal(r[7])) for r in rows)

    def trades(self):
        rows = self.db.execute("SELECT trade_id,order_id,symbol,side,quantity,price,fee,timestamp_ms FROM local_trades ORDER BY trade_id").fetchall()
        return tuple(TradeSnapshot(r[0], r[1], r[2], r[3], Decimal(r[4]),
            Decimal(r[5]), Decimal(r[6]), r[7]) for r in rows)
