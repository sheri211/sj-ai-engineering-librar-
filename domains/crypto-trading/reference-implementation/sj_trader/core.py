"""Deterministic, exchange-independent primitives. No network or credentials here."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Optional


class ValidationError(ValueError):
    pass


def dec(value: str | int | Decimal) -> Decimal:
    """Convert financial input without passing through binary float."""
    if isinstance(value, float):
        raise ValidationError("float is forbidden for financial values; use str or Decimal")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError("invalid decimal value") from exc
    if not result.is_finite():
        raise ValidationError("financial value must be finite")
    return result


@dataclass(frozen=True)
class MarketRules:
    symbol: str
    base_currency: str
    quote_currency: str
    price_tick: Decimal
    quantity_step: Decimal
    min_quantity: Decimal
    min_notional: Decimal
    taker_fee_rate: Decimal

    def __post_init__(self) -> None:
        for name in ("price_tick", "quantity_step", "min_quantity", "min_notional"):
            value = dec(getattr(self, name))
            if value <= 0:
                raise ValidationError(f"{name} must be positive")
        fee = dec(self.taker_fee_rate)
        if fee < 0 or fee >= 1:
            raise ValidationError("taker_fee_rate must be in [0, 1)")
        if not self.symbol or not self.base_currency or not self.quote_currency:
            raise ValidationError("market identifiers are required")


@dataclass(frozen=True)
class OrderIntent:
    intent_id: str
    symbol: str
    side: str
    quantity: Decimal
    limit_price: Decimal

    def __post_init__(self) -> None:
        if not self.intent_id:
            raise ValidationError("intent_id is required")
        if self.side not in {"buy", "sell"}:
            raise ValidationError("side must be buy or sell")
        if dec(self.quantity) <= 0 or dec(self.limit_price) <= 0:
            raise ValidationError("quantity and limit_price must be positive")

    @property
    def notional(self) -> Decimal:
        return dec(self.quantity) * dec(self.limit_price)


@dataclass(frozen=True)
class RiskLimits:
    allowed_symbols: frozenset[str]
    max_order_notional: Decimal
    max_total_exposure: Decimal
    max_daily_loss: Decimal
    max_open_orders: int
    min_free_quote_balance: Decimal
    max_spread_bps: Decimal
    max_market_data_age_seconds: int


@dataclass(frozen=True)
class RiskContext:
    mode: str
    live_authorized: bool
    kill_switch_active: bool
    market_data_age_seconds: int
    spread_bps: Decimal
    free_quote_balance: Decimal
    current_exposure: Decimal
    daily_pnl: Decimal
    open_orders: int
    market_status: str


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    reasons: tuple[str, ...]


def evaluate_order(intent: OrderIntent, rules: MarketRules, limits: RiskLimits, ctx: RiskContext) -> RiskDecision:
    """Fail-closed pre-trade gate. Caller must independently enforce persistence/idempotency."""
    reasons: list[str] = []
    if intent.symbol != rules.symbol or intent.symbol not in limits.allowed_symbols:
        reasons.append("symbol_not_allowlisted")
    if ctx.mode not in {"PAPER", "LIVE_SPOT"}:
        reasons.append("mode_cannot_submit_orders")
    if ctx.mode == "LIVE_SPOT" and not ctx.live_authorized:
        reasons.append("live_not_authorized")
    if ctx.kill_switch_active:
        reasons.append("kill_switch_active")
    if ctx.market_status != "active":
        reasons.append("market_not_active")
    if ctx.market_data_age_seconds < 0 or ctx.market_data_age_seconds > limits.max_market_data_age_seconds:
        reasons.append("market_data_stale_or_invalid")
    if dec(ctx.spread_bps) < 0 or dec(ctx.spread_bps) > dec(limits.max_spread_bps):
        reasons.append("spread_out_of_bounds")
    if intent.quantity < rules.min_quantity:
        reasons.append("below_min_quantity")
    if intent.quantity % rules.quantity_step != 0:
        reasons.append("quantity_step_mismatch")
    if intent.limit_price % rules.price_tick != 0:
        reasons.append("price_tick_mismatch")
    if intent.notional < rules.min_notional:
        reasons.append("below_min_notional")
    if intent.notional > dec(limits.max_order_notional):
        reasons.append("order_notional_limit")
    if dec(ctx.current_exposure) + intent.notional > dec(limits.max_total_exposure):
        reasons.append("total_exposure_limit")
    if dec(ctx.daily_pnl) <= -dec(limits.max_daily_loss):
        reasons.append("daily_loss_limit")
    if ctx.open_orders >= limits.max_open_orders:
        reasons.append("open_order_limit")
    estimated_cost = intent.notional * (Decimal("1") + dec(rules.taker_fee_rate)) if intent.side == "buy" else Decimal("0")
    if estimated_cost + dec(limits.min_free_quote_balance) > dec(ctx.free_quote_balance):
        reasons.append("insufficient_free_quote_balance_or_reserve")
    return RiskDecision(not reasons, tuple(reasons))


class OrderState(str, Enum):
    CREATED = "CREATED"
    RISK_APPROVED = "RISK_APPROVED"
    SUBMITTING = "SUBMITTING"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCEL_PENDING = "CANCEL_PENDING"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    UNKNOWN_REQUIRES_RECONCILIATION = "UNKNOWN_REQUIRES_RECONCILIATION"


_ALLOWED: dict[OrderState, set[OrderState]] = {
    OrderState.CREATED: {OrderState.RISK_APPROVED, OrderState.REJECTED},
    OrderState.RISK_APPROVED: {OrderState.SUBMITTING, OrderState.REJECTED},
    OrderState.SUBMITTING: {OrderState.ACKNOWLEDGED, OrderState.REJECTED, OrderState.UNKNOWN_REQUIRES_RECONCILIATION},
    OrderState.ACKNOWLEDGED: {OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.CANCEL_PENDING, OrderState.CANCELED, OrderState.EXPIRED, OrderState.UNKNOWN_REQUIRES_RECONCILIATION},
    OrderState.PARTIALLY_FILLED: {OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.CANCEL_PENDING, OrderState.CANCELED, OrderState.UNKNOWN_REQUIRES_RECONCILIATION},
    OrderState.CANCEL_PENDING: {OrderState.CANCELED, OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.UNKNOWN_REQUIRES_RECONCILIATION},
    OrderState.UNKNOWN_REQUIRES_RECONCILIATION: {OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.CANCELED, OrderState.REJECTED, OrderState.EXPIRED},
    OrderState.FILLED: set(), OrderState.CANCELED: set(), OrderState.REJECTED: set(), OrderState.EXPIRED: set(),
}


@dataclass
class OrderLifecycle:
    intent_id: str
    state: OrderState = OrderState.CREATED

    def transition(self, target: OrderState) -> None:
        if target not in _ALLOWED[self.state]:
            raise ValidationError(f"illegal order transition: {self.state.value} -> {target.value}")
        self.state = target

    def mark_submission_ambiguous(self) -> None:
        """Use after timeout/crash/transport ambiguity; never auto-resubmit."""
        if self.state != OrderState.SUBMITTING:
            raise ValidationError("ambiguous submission only valid from SUBMITTING")
        self.transition(OrderState.UNKNOWN_REQUIRES_RECONCILIATION)
