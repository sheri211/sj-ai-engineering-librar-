"""Read-only reconciliation of remote exchange snapshots against a local order journal."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable


class ReconciliationError(ValueError):
    pass


def _money(value, field):
    if isinstance(value, (bool, float)):
        raise ReconciliationError(field + " must be a decimal string or Decimal")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ReconciliationError(field + " is invalid") from exc
    if not result.is_finite():
        raise ReconciliationError(field + " must be finite")
    return result


@dataclass(frozen=True)
class BalanceSnapshot:
    currency: str
    available: Decimal
    locked: Decimal

    def __post_init__(self):
        if not self.currency or len(self.currency) > 20:
            raise ReconciliationError("invalid currency")
        available, locked = _money(self.available, "available"), _money(self.locked, "locked")
        if available < 0 or locked < 0:
            raise ReconciliationError("balances cannot be negative")
        object.__setattr__(self, "available", available)
        object.__setattr__(self, "locked", locked)


@dataclass(frozen=True)
class OrderSnapshot:
    order_id: str
    client_order_id: str | None
    symbol: str
    side: str
    status: str
    amount: Decimal
    filled: Decimal
    fee: Decimal

    def __post_init__(self):
        if not self.order_id or self.symbol != "BTCIRT" or self.side not in {"buy", "sell"}:
            raise ReconciliationError("invalid order identity, symbol or side")
        if self.status not in {"New", "Active", "Inactive", "Done", "Canceled", "PartiallyDone", "Rejected"}:
            raise ReconciliationError("unknown remote order status")
        amount, filled, fee = (_money(self.amount, "amount"),
                               _money(self.filled, "filled"),
                               _money(self.fee, "fee"))
        if amount <= 0 or filled < 0 or filled > amount or fee < 0:
            raise ReconciliationError("invalid order quantities or fee")
        object.__setattr__(self, "amount", amount)
        object.__setattr__(self, "filled", filled)
        object.__setattr__(self, "fee", fee)


@dataclass(frozen=True)
class TradeSnapshot:
    trade_id: str
    order_id: str
    symbol: str
    side: str
    quantity: Decimal
    price: Decimal
    fee: Decimal
    timestamp_ms: int

    def __post_init__(self):
        if not self.trade_id or not self.order_id or self.symbol != "BTCIRT" or self.side not in {"buy", "sell"}:
            raise ReconciliationError("invalid trade identity, symbol or side")
        quantity, price, fee = (_money(self.quantity, "trade_quantity"),
                                _money(self.price, "trade_price"),
                                _money(self.fee, "trade_fee"))
        if (quantity <= 0 or price <= 0 or fee < 0
                or isinstance(self.timestamp_ms, bool)
                or not isinstance(self.timestamp_ms, int) or self.timestamp_ms <= 0):
            raise ReconciliationError("invalid trade quantity, price, fee or timestamp")
        object.__setattr__(self, "quantity", quantity)
        object.__setattr__(self, "price", price)
        object.__setattr__(self, "fee", fee)


@dataclass(frozen=True)
class ReconciliationDifference:
    category: str
    identity: str
    local_value: str
    remote_value: str
    severity: str


@dataclass(frozen=True)
class ReconciliationReport:
    consistent: bool
    differences: tuple[ReconciliationDifference, ...]
    checked_balances: int
    checked_orders: int
    checked_trades: int = 0


def reconcile_snapshots(
    local_balances: Iterable[BalanceSnapshot],
    remote_balances: Iterable[BalanceSnapshot],
    local_orders: Iterable[OrderSnapshot],
    remote_orders: Iterable[OrderSnapshot],
    *,
    local_trades: Iterable[TradeSnapshot] = (),
    remote_trades: Iterable[TradeSnapshot] = (),
    balance_tolerance: Decimal = Decimal("0"),
) -> ReconciliationReport:
    """Compare independent snapshots; never mutates balances or submits orders."""
    tolerance = _money(balance_tolerance, "balance_tolerance")
    if tolerance < 0:
        raise ReconciliationError("balance_tolerance cannot be negative")
    lb, rb = {}, {}
    for item in local_balances:
        if item.currency in lb:
            raise ReconciliationError("duplicate local balance currency")
        lb[item.currency] = item
    for item in remote_balances:
        if item.currency in rb:
            raise ReconciliationError("duplicate remote balance currency")
        rb[item.currency] = item
    lt, rt = {}, {}
    for item in local_trades:
        if item.trade_id in lt:
            raise ReconciliationError("duplicate local trade id")
        lt[item.trade_id] = item
    for item in remote_trades:
        if item.trade_id in rt:
            raise ReconciliationError("duplicate remote trade id")
        rt[item.trade_id] = item
    lo, ro = {}, {}
    for item in local_orders:
        if item.order_id in lo:
            raise ReconciliationError("duplicate local order id")
        lo[item.order_id] = item
    for item in remote_orders:
        if item.order_id in ro:
            raise ReconciliationError("duplicate remote order id")
        ro[item.order_id] = item

    diffs = []
    for currency in sorted(set(lb) | set(rb)):
        local, remote = lb.get(currency), rb.get(currency)
        if local is None or remote is None:
            diffs.append(ReconciliationDifference(
                "balance_missing", currency, str(local), str(remote), "critical"))
            continue
        for field in ("available", "locked"):
            lv, rv = getattr(local, field), getattr(remote, field)
            if abs(lv - rv) > tolerance:
                diffs.append(ReconciliationDifference(
                    "balance_" + field, currency, str(lv), str(rv), "critical"))

    for order_id in sorted(set(lo) | set(ro)):
        local, remote = lo.get(order_id), ro.get(order_id)
        if local is None or remote is None:
            diffs.append(ReconciliationDifference(
                "order_missing", order_id, str(local), str(remote), "critical"))
            continue
        for field in ("client_order_id", "symbol", "side", "status", "amount", "filled", "fee"):
            lv, rv = getattr(local, field), getattr(remote, field)
            if lv != rv:
                diffs.append(ReconciliationDifference(
                    "order_" + field, order_id, str(lv), str(rv), "high"))

    for trade_id in sorted(set(lt) | set(rt)):
        local, remote = lt.get(trade_id), rt.get(trade_id)
        if local is None or remote is None:
            diffs.append(ReconciliationDifference(
                "trade_missing", trade_id, str(local), str(remote), "critical"))
            continue
        for field in ("order_id", "symbol", "side", "quantity", "price", "fee", "timestamp_ms"):
            lv, rv = getattr(local, field), getattr(remote, field)
            if lv != rv:
                severity = "critical" if field in {"order_id", "quantity", "fee"} else "high"
                diffs.append(ReconciliationDifference(
                    "trade_" + field, trade_id, str(lv), str(rv), severity))

    return ReconciliationReport(not diffs, tuple(diffs), len(set(lb) | set(rb)),
                                len(set(lo) | set(ro)), len(set(lt) | set(rt)))
