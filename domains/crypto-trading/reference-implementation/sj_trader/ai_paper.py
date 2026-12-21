"""Governed multi-strategy decision engine that can execute Paper trades only.

This is deterministic quantitative automation, not an LLM and not a prediction guarantee.
Skill Markdown is treated as untrusted reference material and is never executed.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from .backtest import SignalSide
from .indicators import Candle
from .market_data import OrderBook
from .paper_controller import PaperExecutionController
from .regimes import MarketRegime, RegimeConfig, classify_regimes
from .strategies import (
    BollingerStrategy, BreakoutStrategy, EmaCrossoverStrategy,
    MacdStrategy, RsiStrategy,
)


@dataclass(frozen=True)
class StrategyVote:
    strategy: str
    side: str | None
    reason: str


@dataclass(frozen=True)
class AIPaperDecision:
    action: str
    reason: str
    regime: str
    confidence: Decimal
    buy_votes: int
    sell_votes: int
    abstain_votes: int
    candle_count: int
    last_candle_close_ms: int
    votes: tuple[StrategyVote, ...]
    paper_fill: object | None = None


class AIPaperError(ValueError):
    pass


class AIPaperOrchestrator:
    """Five-strategy consensus with regime, data-quality and risk gates.

    It has no exchange client, credentials, LLM tool, or live-order route.
    The only side effect available is the injected PaperExecutionController.
    """

    def __init__(self, paper: PaperExecutionController, *,
                 quantity: Decimal | str = "0.0001",
                 minimum_votes: int = 3,
                 max_candle_lag_intervals: int = 2,
                 regime_config: RegimeConfig | None = None):
        self.paper = paper
        self.quantity = Decimal(str(quantity))
        if not self.quantity.is_finite() or self.quantity <= 0:
            raise AIPaperError("quantity must be finite and positive")
        if isinstance(minimum_votes, bool) or not 1 <= minimum_votes <= 5:
            raise AIPaperError("minimum_votes must be between 1 and 5")
        if isinstance(max_candle_lag_intervals, bool) or max_candle_lag_intervals < 1:
            raise AIPaperError("max_candle_lag_intervals must be positive")
        self.minimum_votes = minimum_votes
        self.max_candle_lag_intervals = max_candle_lag_intervals
        self.regime_config = regime_config or RegimeConfig()

    def evaluate(self, candles: Sequence[Candle], book: OrderBook, *,
                 interval_ms: int, now_ms: int,
                 execute: bool = False,
                 buy_sizing: dict | None = None) -> AIPaperDecision:
        if interval_ms <= 0 or now_ms <= 0:
            raise AIPaperError("valid interval_ms and now_ms are required")
        history = tuple(candles)
        if len(history) < 60:
            raise AIPaperError("at least 60 closed candles are required")
        if any(not isinstance(c, Candle) for c in history):
            raise AIPaperError("history must contain Candle records")
        if any(b.timestamp_ms - a.timestamp_ms != interval_ms
               for a, b in zip(history, history[1:])):
            raise AIPaperError("candle history contains gaps or duplicate intervals")
        close_ms = history[-1].timestamp_ms + interval_ms
        if close_ms > now_ms or now_ms - close_ms > interval_ms * self.max_candle_lag_intervals:
            raise AIPaperError("latest closed candle is stale or from the future")
        if book.symbol != "BTCIRT":
            raise AIPaperError("only BTCIRT is supported")
        if book.last_update_ms > now_ms or now_ms - book.last_update_ms > self.paper.engine.max_book_age_ms:
            raise AIPaperError("order book is stale or from the future")

        regime_point = classify_regimes(history, self.regime_config)[-1]
        strategies = (
            ("EMA", EmaCrossoverStrategy(quantity=self.quantity)),
            ("RSI", RsiStrategy(quantity=self.quantity)),
            ("MACD", MacdStrategy(quantity=self.quantity)),
            ("Bollinger", BollingerStrategy(quantity=self.quantity)),
            ("Breakout", BreakoutStrategy(quantity=self.quantity)),
        )
        votes: list[StrategyVote] = []
        for name, strategy in strategies:
            try:
                decision = strategy(history)
            except Exception as exc:
                votes.append(StrategyVote(name, None, "strategy_error:" + type(exc).__name__))
                continue
            side = None if decision is None else decision.side.value
            votes.append(StrategyVote(name, side, "no_signal" if side is None else "signal"))

        buys = sum(v.side == "buy" for v in votes)
        sells = sum(v.side == "sell" for v in votes)
        abstains = len(votes) - buys - sells
        action, reason = "HOLD", "no_consensus"
        if regime_point.regime in (MarketRegime.UNKNOWN, MarketRegime.HIGH_VOLATILITY):
            reason = "regime_not_tradeable:" + regime_point.regime.value
        elif regime_point.regime == MarketRegime.TREND_UP:
            if buys >= self.minimum_votes:
                action, reason = "BUY", "bullish_consensus_in_uptrend"
            elif sells >= self.minimum_votes:
                reason = "countertrend_sell_blocked"
        elif regime_point.regime == MarketRegime.TREND_DOWN:
            if sells >= self.minimum_votes:
                action, reason = "SELL", "exit_consensus_in_downtrend"
            elif buys >= self.minimum_votes:
                reason = "countertrend_buy_blocked"
        elif regime_point.regime == MarketRegime.RANGE:
            range_votes = {v.strategy: v.side for v in votes}
            if range_votes.get("RSI") == "buy" and range_votes.get("Bollinger") == "buy":
                action, reason = "BUY", "range_reversion_confirmed_by_rsi_and_bollinger"
            elif range_votes.get("RSI") == "sell" and range_votes.get("Bollinger") == "sell":
                action, reason = "SELL", "range_exit_confirmed_by_rsi_and_bollinger"
            else:
                reason = "range_requires_rsi_and_bollinger_agreement"

        supporting = buys if action == "BUY" else sells if action == "SELL" else 0
        confidence = Decimal(supporting) / Decimal(len(votes))
        fill = None
        if execute and action == "BUY":
            # Never turn the council's fixed research quantity into an executable
            # buy. A BUY requires explicit stop/market metadata and fee-aware sizing.
            required_sizing = {
                "stop_price", "risk_fraction", "quantity_step",
                "min_quantity", "min_notional_quote", "round_trip_cost_bps",
            }
            if not isinstance(buy_sizing, dict) or set(buy_sizing) != required_sizing:
                raise AIPaperError(
                    "AI Paper BUY requires explicit stop, risk fraction, "
                    "market quantity rules and round-trip costs"
                )
            try:
                sized = self.paper.sized_buy(book, now_ms=now_ms, **buy_sizing)
            except Exception as exc:
                raise AIPaperError("AI Paper BUY sizing/risk gate rejected: " + str(exc)) from exc
            fill = sized.fill
        elif execute and action == "SELL":
            # Spot-only exit remains bounded by the Paper engine and RiskGuard.
            fill = self.paper.market_order("sell", self.quantity, book, now_ms=now_ms)
        return AIPaperDecision(
            action, reason, regime_point.regime.value, confidence,
            buys, sells, abstains, len(history), close_ms, tuple(votes), fill,
        )
