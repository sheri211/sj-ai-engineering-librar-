"""Deterministic, fee-aware long-only spot position sizing.

This is a pure calculation component. It does not submit orders and must be
followed by the independent RiskGuard immediately before execution.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_FLOOR


class PositionSizingError(ValueError):
    """Raised when sizing inputs are invalid or constraints cannot be met."""


@dataclass(frozen=True)
class SpotPositionSize:
    quantity: Decimal
    entry_price: Decimal
    stop_price: Decimal
    notional_quote: Decimal
    estimated_loss_at_stop_quote: Decimal
    risk_budget_quote: Decimal
    quantity_step: Decimal


def _decimal(name: str, value: Decimal) -> Decimal:
    if isinstance(value, (bool, float)):
        raise PositionSizingError(f"{name} must be supplied as Decimal or decimal text")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PositionSizingError(f"{name} is invalid") from None
    if not result.is_finite():
        raise PositionSizingError(f"{name} must be finite")
    return result


def _floor_to_step(quantity: Decimal, step: Decimal) -> Decimal:
    units = (quantity / step).to_integral_value(rounding=ROUND_FLOOR)
    return units * step


def size_long_spot_position(
    *,
    equity_quote: Decimal,
    available_quote: Decimal,
    entry_price: Decimal,
    stop_price: Decimal,
    risk_fraction: Decimal,
    max_position_quote: Decimal,
    quantity_step: Decimal,
    min_quantity: Decimal,
    min_notional_quote: Decimal,
    round_trip_cost_bps: Decimal,
    entry_cost_bps: Decimal = Decimal("0"),
) -> SpotPositionSize:
    """Return a conservative BTC-like long Spot quantity rounded down to lot step.

    Risk budget is equity * risk_fraction. Per-unit stop loss includes the
    entry-to-stop distance plus round-trip cost reserve. Capital and exposure
    caps are applied independently; the tightest cap wins.
    """
    names = (
        "equity_quote", "available_quote", "entry_price", "stop_price",
        "risk_fraction", "max_position_quote", "quantity_step",
        "min_quantity", "min_notional_quote", "round_trip_cost_bps",
        "entry_cost_bps",
    )
    raw_values = (
        equity_quote, available_quote, entry_price, stop_price, risk_fraction,
        max_position_quote, quantity_step, min_quantity, min_notional_quote,
        round_trip_cost_bps, entry_cost_bps,
    )
    values = {name: _decimal(name, value) for name, value in zip(names, raw_values)}
    equity = values["equity_quote"]
    cash = values["available_quote"]
    entry = values["entry_price"]
    stop = values["stop_price"]
    fraction = values["risk_fraction"]
    max_position = values["max_position_quote"]
    step = values["quantity_step"]
    min_qty = values["min_quantity"]
    min_notional = values["min_notional_quote"]
    round_trip_bps = values["round_trip_cost_bps"]
    entry_bps = values["entry_cost_bps"]

    if equity <= 0 or cash < 0 or entry <= 0 or stop <= 0 or stop >= entry:
        raise PositionSizingError("require positive equity/entry/stop, non-negative cash and stop below entry")
    if not (Decimal("0") < fraction <= Decimal("1")):
        raise PositionSizingError("risk_fraction must be in (0, 1]")
    if max_position <= 0 or step <= 0 or min_qty <= 0 or min_notional <= 0:
        raise PositionSizingError("position, lot-step and minimum constraints must be positive")
    if round_trip_bps < 0 or entry_bps < 0 or entry_bps >= Decimal("10000"):
        raise PositionSizingError("cost assumptions are invalid")

    risk_budget = equity * fraction
    cost_per_unit = entry * round_trip_bps / Decimal("10000")
    loss_per_unit = (entry - stop) + cost_per_unit
    if loss_per_unit <= 0:
        raise PositionSizingError("per-unit risk must be positive")

    risk_cap_qty = risk_budget / loss_per_unit
    exposure_cap_qty = max_position / entry
    cash_cap_qty = cash / (entry * (Decimal("1") + entry_bps / Decimal("10000")))
    raw_qty = min(risk_cap_qty, exposure_cap_qty, cash_cap_qty)
    quantity = _floor_to_step(raw_qty, step)
    notional = quantity * entry

    if quantity < min_qty:
        raise PositionSizingError("risk and capital constraints produce less than minimum quantity")
    if notional < min_notional:
        raise PositionSizingError("sized order is below exchange minimum notional")

    estimated_loss = quantity * loss_per_unit
    if estimated_loss > risk_budget:
        raise PositionSizingError("rounded quantity exceeds risk budget")

    return SpotPositionSize(
        quantity=quantity,
        entry_price=entry,
        stop_price=stop,
        notional_quote=notional,
        estimated_loss_at_stop_quote=estimated_loss,
        risk_budget_quote=risk_budget,
        quantity_step=step,
    )
