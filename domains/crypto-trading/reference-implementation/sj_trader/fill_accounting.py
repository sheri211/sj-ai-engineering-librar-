"""Fee-currency-aware BTCIRT fill accounting and asset-movement verification.

This module deliberately refuses to infer the fee asset from a numeric fee.
A fill is accepted for balance reconciliation only when its fee currency is
explicitly supplied by an independently sourced fill/transaction record.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable


class FillAccountingError(ValueError):
    pass


def _amount(value, field: str) -> Decimal:
    if isinstance(value, (bool, float)):
        raise FillAccountingError(f"{field} must be a decimal string, integer or Decimal")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise FillAccountingError(f"{field} is invalid") from None
    if not result.is_finite():
        raise FillAccountingError(f"{field} must be finite")
    return result


@dataclass(frozen=True)
class FeeAwareFill:
    trade_id: str
    order_id: str
    side: str
    quantity: Decimal
    price: Decimal
    fee_amount: Decimal
    fee_currency: str
    timestamp_ms: int
    source_ref: str

    def __post_init__(self):
        if not self.trade_id or not self.order_id or not self.source_ref:
            raise FillAccountingError("stable trade/order/source identities are required")
        if self.side not in {"buy", "sell"}:
            raise FillAccountingError("side must be buy or sell")
        quantity, price, fee = (_amount(self.quantity, "quantity"),
                                _amount(self.price, "price"),
                                _amount(self.fee_amount, "fee_amount"))
        if quantity <= 0 or price <= 0 or fee < 0:
            raise FillAccountingError("quantity and price must be positive; fee cannot be negative")
        currency = self.fee_currency.strip().lower() if isinstance(self.fee_currency, str) else ""
        if not currency or len(currency) > 20 or not currency.isalnum():
            raise FillAccountingError("explicit valid fee_currency is required; it is never guessed")
        if isinstance(self.timestamp_ms, bool) or not isinstance(self.timestamp_ms, int) or self.timestamp_ms <= 0:
            raise FillAccountingError("timestamp_ms must be a positive integer")
        object.__setattr__(self, "quantity", quantity)
        object.__setattr__(self, "price", price)
        object.__setattr__(self, "fee_amount", fee)
        object.__setattr__(self, "fee_currency", currency)


@dataclass(frozen=True)
class AssetDelta:
    currency: str
    delta: Decimal
    reason: str


@dataclass(frozen=True)
class FillAccountingResult:
    trade_id: str
    expected_deltas: tuple[AssetDelta, ...]
    observed_deltas: tuple[AssetDelta, ...]
    matched: bool
    discrepancies: tuple[str, ...]


def expected_fill_deltas(fill: FeeAwareFill) -> tuple[AssetDelta, ...]:
    """Return BTC, RLS and explicitly denominated fee asset movements.

    A fee charged in BTC or RLS is netted into that asset's one movement.
    A fee in a third token is emitted as a separate debit.
    """
    quote = fill.quantity * fill.price
    base_delta = fill.quantity if fill.side == "buy" else -fill.quantity
    quote_delta = -quote if fill.side == "buy" else quote
    values = {"btc": base_delta, "rls": quote_delta}
    values[fill.fee_currency] = values.get(fill.fee_currency, Decimal(0)) - fill.fee_amount
    return tuple(AssetDelta(currency, delta, "fill_and_fee")
                 for currency, delta in sorted(values.items()) if delta != 0)


def verify_fill_movements(fill: FeeAwareFill, observed: Iterable[AssetDelta], *,
                          tolerance: Decimal = Decimal("0")) -> FillAccountingResult:
    tol = _amount(tolerance, "tolerance")
    if tol < 0:
        raise FillAccountingError("tolerance cannot be negative")
    expected = expected_fill_deltas(fill)
    observed_rows = tuple(observed)
    totals: dict[str, Decimal] = {}
    for row in observed_rows:
        if not isinstance(row, AssetDelta) or not row.currency:
            raise FillAccountingError("observed movements must be AssetDelta records")
        totals[row.currency.lower()] = totals.get(row.currency.lower(), Decimal(0)) + _amount(row.delta, "observed_delta")
    expected_totals = {row.currency: row.delta for row in expected}
    discrepancies = []
    for currency in sorted(set(expected_totals) | set(totals)):
        left, right = expected_totals.get(currency, Decimal(0)), totals.get(currency, Decimal(0))
        if abs(left - right) > tol:
            discrepancies.append(f"{currency}: expected {left}, observed {right}")
    return FillAccountingResult(fill.trade_id, expected, observed_rows,
                                not discrepancies, tuple(discrepancies))
