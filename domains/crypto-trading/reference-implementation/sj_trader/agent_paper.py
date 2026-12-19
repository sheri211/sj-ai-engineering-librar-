"""Explicit bridge from specialist-agent evidence to the Paper-only execution boundary."""
from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal
from .meta_agent import AgentEvidence, MetaAgent, MetaDecision
from .paper_controller import PaperExecutionController
from .market_data import OrderBook
from .agent_adapters import (order_flow_evidence, news_evidence, news_pipeline_evidence,
                             unverified_news_evidence, ml_evidence, price_action_evidence)
from .price_action_context import MultiTimeframePriceActionReport
from .news_pipeline import NewsPipelineReport
from .market_state import MarketStateReport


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
                 now_ms: int, execute: bool = False,
                 market_state_report: MarketStateReport | None = None) -> AgentPaperResult:
        if not isinstance(book, OrderBook) or book.symbol != "BTCIRT":
            raise ValueError("only a BTCIRT order book is accepted")
        if now_ms <= 0 or book.last_update_ms > now_ms:
            raise ValueError("invalid evaluation timestamp or future order book")
        decision = self.council.evaluate(evidence, now_ms=now_ms)
        fill = None
        if execute:
            gate_reason = self._market_state_gate_reason(market_state_report, now_ms)
            if gate_reason is not None:
                decision = replace(
                    decision, action="ABSTAIN", confidence=Decimal(0),
                    reasons=tuple(decision.reasons) + (gate_reason,))
        if execute and decision.action in {"BULLISH_BIAS", "BEARISH_BIAS"}:
            side = "buy" if decision.action == "BULLISH_BIAS" else "sell"
            fill = self.paper.market_order(side, self.quantity, book, now_ms=now_ms)
        return AgentPaperResult(decision, fill, fill is not None)

    def evaluate_specialists(self, flow_report, news_report, forecast, book: OrderBook, *,
                             market_state_report: MarketStateReport | None = None,
                             price_action_report: MultiTimeframePriceActionReport | None = None,
                             now_ms: int, reliability: Decimal | str = "0.75",
                             execute: bool = False) -> AgentPaperResult:
        """Adapt specialist reports; displayed-liquidity state is a fail-closed risk gate."""
        evidence = [
            order_flow_evidence(flow_report, reliability=reliability),
            (news_pipeline_evidence(news_report, reliability=reliability)
             if isinstance(news_report, NewsPipelineReport)
             else unverified_news_evidence(news_report, reliability=reliability)),
            ml_evidence(forecast, observed_at_ms=now_ms, reliability=reliability),
        ]
        if price_action_report is not None:
            evidence.append(price_action_evidence(price_action_report))
        return self.evaluate(
            evidence, book, now_ms=now_ms, execute=execute,
            market_state_report=market_state_report)

    def _market_state_gate_reason(self, report: MarketStateReport | None,
                                  now_ms: int) -> str | None:
        if not isinstance(report, MarketStateReport):
            return "market_state_missing_or_unverified"
        if report.symbol != "BTCIRT" or not report.observations:
            return "market_state_symbol_or_history_invalid"
        latest = report.observations[-1]
        if latest.captured_at_ms > now_ms:
            return "market_state_from_future"
        if now_ms - latest.captured_at_ms > self.council.max_age_ms:
            return "market_state_stale"
        if latest.composite_state in {"UNKNOWN", "LIQUIDITY_STRESS",
                                      "INSUFFICIENT_DIRECTIONAL_HISTORY"}:
            return "market_state_risk_gate_abstained"
        if latest.liquidity_regime != "NORMAL":
            return "market_state_liquidity_regime_not_normal"
        return None
