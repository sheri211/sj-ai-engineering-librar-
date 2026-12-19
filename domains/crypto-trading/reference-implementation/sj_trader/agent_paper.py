"""Explicit bridge from specialist-agent evidence to the Paper-only execution boundary."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from .meta_agent import AgentEvidence, MetaAgent, MetaDecision
from .paper_controller import PaperExecutionController
from .market_data import OrderBook


@dataclass(frozen=True)
class AgentPaperResult:
    council: MetaDecision
    paper_fill: object | None
    executed: bool


class AgentPaperBridge:
    """No data fetching and no live execution: caller supplies timestamped evidence."""
    def __init__(self, council: MetaAgent, paper: PaperExecutionController,
                 *, quantity: Decimal | str = "0.0001"):
        self.council = council
        self.paper = paper
        self.quantity = Decimal(str(quantity))
        if not self.quantity.is_finite() or self.quantity <= 0:
            raise ValueError("quantity must be finite and positive")

    def evaluate(self, evidence: list[AgentEvidence], book: OrderBook, *,
                 now_ms: int, execute: bool = False) -> AgentPaperResult:
        if not isinstance(book, OrderBook) or book.symbol != "BTCIRT":
            raise ValueError("only a BTCIRT order book is accepted")
        if now_ms <= 0 or book.last_update_ms > now_ms:
            raise ValueError("invalid evaluation timestamp or future order book")
        decision = self.council.evaluate(evidence, now_ms=now_ms)
        fill = None
        if execute and decision.action in {"BULLISH_BIAS", "BEARISH_BIAS"}:
            side = "buy" if decision.action == "BULLISH_BIAS" else "sell"
            fill = self.paper.market_order(side, self.quantity, book, now_ms=now_ms)
        return AgentPaperResult(decision, fill, fill is not None)
