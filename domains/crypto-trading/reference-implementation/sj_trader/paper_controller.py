"""Paper-only controller that gates every simulated order through RiskGuard."""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
from .paper import PaperTradingEngine, PaperTradingError
from .risk import RiskGuard, RiskRejected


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
