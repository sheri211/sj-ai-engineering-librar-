"""Small, deterministic strategy examples; signals are research outputs only."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Sequence

from .indicators import Candle, IndicatorError, ema
from .backtest import SignalSide
from .walk_forward import StrategyDecision


class StrategyError(ValueError):
    pass


@dataclass(frozen=True)
class EmaCrossoverStrategy:
    fast_period: int = 12
    slow_period: int = 26
    quantity: Decimal = Decimal("0.001")

    def __post_init__(self):
        if isinstance(self.fast_period, bool) or not isinstance(self.fast_period, int) or self.fast_period < 1:
            raise StrategyError("fast_period must be a positive integer")
        if isinstance(self.slow_period, bool) or not isinstance(self.slow_period, int) or self.slow_period < 2:
            raise StrategyError("slow_period must be an integer >= 2")
        if self.fast_period >= self.slow_period:
            raise StrategyError("fast_period must be smaller than slow_period")
        if isinstance(self.quantity, (float, bool)):
            raise StrategyError("quantity must be Decimal, string or integer")
        try:
            quantity = self.quantity if isinstance(self.quantity, Decimal) else Decimal(str(self.quantity))
        except (InvalidOperation, ValueError) as exc:
            raise StrategyError("quantity is invalid") from exc
        if not quantity.is_finite() or quantity <= 0:
            raise StrategyError("quantity must be finite and positive")
        object.__setattr__(self, "quantity", quantity)

    def __call__(self, history: tuple[Candle, ...]) -> StrategyDecision | None:
        """Return a crossover decision using only the supplied candle prefix."""
        if len(history) < self.slow_period + 1:
            return None
        if any(not isinstance(item, Candle) for item in history):
            raise StrategyError("history must contain Candle instances")
        if any(b.timestamp_ms <= a.timestamp_ms for a, b in zip(history, history[1:])):
            raise StrategyError("history timestamps must be strictly increasing")
        closes = tuple(item.close for item in history)
        try:
            fast = ema(closes, self.fast_period)
            slow = ema(closes, self.slow_period)
        except IndicatorError as exc:
            raise StrategyError(str(exc)) from exc
        previous_fast, current_fast = fast[-2], fast[-1]
        previous_slow, current_slow = slow[-2], slow[-1]
        if None in (previous_fast, current_fast, previous_slow, current_slow):
            return None
        if previous_fast <= previous_slow and current_fast > current_slow:
            return StrategyDecision(SignalSide.BUY, str(self.quantity))
        if previous_fast >= previous_slow and current_fast < current_slow:
            return StrategyDecision(SignalSide.SELL, str(self.quantity))
        return None
