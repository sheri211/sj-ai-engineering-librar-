"""Strict conversion of Nobitex read-only BTCIRT account data into reconciliation records."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from datetime import datetime
from .reconciliation import (
    BalanceSnapshot, OrderSnapshot, TradeSnapshot, ReconciliationReport,
    reconcile_snapshots,
)


class AccountSyncError(ValueError):
    pass


def _decimal(row: dict, key: str, *, allow_zero: bool = True) -> Decimal:
    if key not in row or isinstance(row[key], (bool, float)):
        raise AccountSyncError("missing or unsafe decimal field: " + key)
    try:
        value = row[key] if isinstance(row[key], Decimal) else Decimal(str(row[key]))
    except (InvalidOperation, ValueError):
        raise AccountSyncError("invalid decimal field: " + key) from None
    if not value.is_finite() or value < 0 or (not allow_zero and value == 0):
        raise AccountSyncError("out-of-range decimal field: " + key)
    return value


def _identity(row: dict, key: str) -> str:
    value = row.get(key)
    if value is None or isinstance(value, bool) or not str(value).strip():
        raise AccountSyncError("missing stable identity field: " + key)
    return str(value)


def parse_remote_balances(wallets: tuple[dict, ...]) -> tuple[BalanceSnapshot, ...]:
    result = []
    for row in wallets:
        currency = str(row.get("currency", "")).casefold()
        if currency not in {"btc", "rls"}:
            continue
        result.append(BalanceSnapshot(currency, _decimal(row, "activeBalance"),
                                      _decimal(row, "blockedBalance")))
    if not result:
        raise AccountSyncError("BTC/IRT wallet balances are absent")
    return tuple(result)


def parse_remote_orders(rows: tuple[dict, ...]) -> tuple[OrderSnapshot, ...]:
    result = []
    for row in rows:
        status = str(row.get("status", ""))
        side = str(row.get("type", "")).casefold()
        result.append(OrderSnapshot(
            _identity(row, "id"),
            None if row.get("clientOrderId") is None else str(row["clientOrderId"]),
            "BTCIRT", side, status,
            _decimal(row, "amount", allow_zero=False),
            _decimal(row, "matchedAmount"),
            _decimal(row, "fee"),
        ))
    return tuple(result)


def parse_remote_trades(rows: tuple[dict, ...]) -> tuple[TradeSnapshot, ...]:
    result = []
    for row in rows:
        timestamp = row.get("timestamp")
        if not isinstance(timestamp, str):
            raise AccountSyncError("trade timestamp must be an ISO-8601 string")
        try:
            parsed_timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            if parsed_timestamp.tzinfo is None:
                raise ValueError("timezone missing")
            timestamp_ms = int(parsed_timestamp.timestamp() * 1000)
        except (ValueError, OverflowError):
            raise AccountSyncError("trade timestamp is not valid timezone-aware ISO-8601") from None
        if timestamp_ms <= 0:
            raise AccountSyncError("trade timestamp must be positive")
        result.append(TradeSnapshot(
            _identity(row, "id"),
            _identity(row, "orderId") if row.get("orderId") is not None else _identity(row, "order"),
            "BTCIRT", str(row.get("type", "")).casefold(),
            _decimal(row, "amount", allow_zero=False),
            _decimal(row, "price", allow_zero=False),
            _decimal(row, "fee"), timestamp_ms,
        ))
    return tuple(result)


def reconcile_account_snapshot(snapshot, *, local_balances, local_orders, local_trades,
                               balance_tolerance: Decimal = Decimal("0")) -> ReconciliationReport:
    """Compare a single read-only remote snapshot to independently persisted local records."""
    remote_balances = parse_remote_balances(snapshot.wallets)
    local_order_rows = tuple(local_orders)
    # Nobitex's documented trade-history endpoint exposes only a rolling
    # three-day window. Older local fills are outside the remote comparison
    # horizon and must not be reported as missing exchange trades.
    cutoff_ms = snapshot.observed_at_ms - 3 * 24 * 60 * 60 * 1000
    local_trade_rows = tuple(t for t in local_trades
                             if cutoff_ms <= t.timestamp_ms <= snapshot.observed_at_ms)
    # An empty independent local ledger is not evidence that the exchange has
    # zero orders/trades. Skip those dimensions until local records are imported;
    # callers must display the resulting zero checked-count as unverified.
    remote_orders = parse_remote_orders(snapshot.orders) if local_order_rows else ()
    remote_trades = parse_remote_trades(snapshot.recent_trades) if local_trade_rows else ()
    return reconcile_snapshots(
        local_balances, remote_balances, local_order_rows, remote_orders,
        local_trades=local_trade_rows, remote_trades=remote_trades,
        balance_tolerance=balance_tolerance,
    )
