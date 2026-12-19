"""Paper-only controller that gates every simulated order through RiskGuard."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from .paper import PaperTradingEngine, PaperTradingError, PaperFill
from .risk import RiskGuard, RiskRejected
from .position_sizing import SpotPositionSize, size_long_spot_position, PositionSizingError


@dataclass(frozen=True)
class SizedPaperBuy:
    sizing: SpotPositionSize
    fill: PaperFill


class PaperExecutionController:
    def __init__(self, engine: PaperTradingEngine, risk: RiskGuard):
        self.engine = engine
        self.risk = risk

    def market_order(self, side, quantity, book, *, daily_pnl_quote=None,
                     client_id=None, now_ms=None):
        try:
            qty = Decimal(str(quantity))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise PaperTradingError("quantity is invalid") from exc
        if not qty.is_finite() or qty <= 0:
            raise PaperTradingError("quantity must be finite and positive")
        now = int(__import__("time").time()*1000) if now_ms is None else now_ms
        age = now - book.last_update_ms
        account = self.engine.account(book.last_trade_price)
        position_quote = account.base_balance * book.last_trade_price
        if daily_pnl_quote is None:
            daily_pnl_quote = self.engine.daily_pnl_quote(book.last_trade_price, now_ms=now)
        self.risk.validate(
            side=side, quantity=qty,
            price=book.best_ask if side == "buy" else book.best_bid,
            current_position_quote=position_quote,
            daily_pnl_quote=Decimal(str(daily_pnl_quote)),
            spread_bps=book.spread_bps, book_age_ms=age)
        return self.engine.market_order(
            side, qty, book, client_id=client_id, now_ms=now)

    def sized_buy(self, book, *, stop_price, risk_fraction, quantity_step,
                  min_quantity, min_notional_quote, round_trip_cost_bps,
                  daily_pnl_quote=None, client_id=None, now_ms=None):
        """Size a long-only BTCIRT Paper buy, then pass it through the normal risk gate.

        The sizing ceiling is the tightest of remaining portfolio headroom,
        RiskGuard's per-order cap and the Paper engine's own notional cap.
        Available virtual quote balance and the engine fee are included.
        This method cannot reach any exchange API.
        """
        if getattr(book, "symbol", None) != "BTCIRT":
            raise PaperTradingError("sized buy requires a BTCIRT order book")
        now = int(__import__("time").time()*1000) if now_ms is None else now_ms
        account = self.engine.account(book.last_trade_price)
        quote_balance, _ = self.engine.balances()
        position_headroom = self.risk.limits.max_position_quote - (
            account.base_balance * book.last_trade_price)
        order_ceiling = min(
            self.risk.limits.max_order_quote,
            self.engine.max_order_quote,
            position_headroom,
        )
        if order_ceiling <= 0:
            raise RiskRejected("no remaining position/order capacity")
        if daily_pnl_quote is None:
            daily_pnl_quote = self.engine.daily_pnl_quote(book.last_trade_price, now_ms=now)
        try:
            sizing = size_long_spot_position(
                equity_quote=account.equity_quote,
                available_quote=quote_balance,
                entry_price=book.best_ask,
                stop_price=stop_price,
                risk_fraction=risk_fraction,
                max_position_quote=order_ceiling,
                quantity_step=quantity_step,
                min_quantity=min_quantity,
                min_notional_quote=min_notional_quote,
                round_trip_cost_bps=round_trip_cost_bps,
                entry_cost_bps=self.engine.fee_bps,
            )
        except PositionSizingError as exc:
            raise RiskRejected(f"paper position sizing rejected: {exc}") from exc
        fill = self.market_order(
            "buy", sizing.quantity, book, daily_pnl_quote=daily_pnl_quote,
            client_id=client_id, now_ms=now)
        return SizedPaperBuy(sizing=sizing, fill=fill)
