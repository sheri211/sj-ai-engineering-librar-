"""Chronological walk-forward evaluation with a strict no-future-data strategy API."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from .backtest import (
    BacktestConfig, BacktestError, BacktestResult, BacktestSignal,
    SignalSide, run_backtest,
)
from .indicators import Candle


class WalkForwardError(ValueError):
    pass


@dataclass(frozen=True)
class StrategyDecision:
    side: SignalSide
    quantity: str


@dataclass(frozen=True)
class WalkForwardFold:
    fold_number: int
    training_bars_available: int
    test_start_ms: int
    test_last_decision_ms: int
    test_decisions: int
    result: BacktestResult


@dataclass(frozen=True)
class WalkForwardResult:
    folds: tuple[WalkForwardFold, ...]
    requested_training_bars: int
    test_bars_per_fold: int
    step_bars: int


Strategy = Callable[[tuple[Candle, ...]], StrategyDecision | None]


def evaluate_walk_forward(
    candles: Sequence[Candle],
    strategy: Strategy,
    config: BacktestConfig,
    *,
    training_bars: int,
    test_bars: int,
    step_bars: int | None = None,
) -> WalkForwardResult:
    """Evaluate a fixed causal strategy on sequential out-of-sample windows.

    At each test-candle close the strategy receives only the prefix ending at
    that candle. The next candle is reserved as the earliest possible fill.
    Each fold starts with a fresh quote balance; fold returns must not be added
    together as though they represented one continuously compounded account.
    This runner does not fit/tune parameters or execute exchange orders.
    """
    if not isinstance(config, BacktestConfig):
        raise WalkForwardError("config must be BacktestConfig")
    if not callable(strategy):
        raise WalkForwardError("strategy must be callable")
    for name, value in (("training_bars", training_bars), ("test_bars", test_bars)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise WalkForwardError(f"{name} must be a positive integer")
    if step_bars is None:
        step_bars = test_bars
    if isinstance(step_bars, bool) or not isinstance(step_bars, int) or step_bars < 1:
        raise WalkForwardError("step_bars must be a positive integer")
    if len(candles) < training_bars + 2:
        raise WalkForwardError("not enough candles for training, test and next-bar execution")
    if any(not isinstance(item, Candle) for item in candles):
        raise WalkForwardError("all candles must be Candle instances")
    if any(b.timestamp_ms <= a.timestamp_ms for a, b in zip(candles, candles[1:])):
        raise WalkForwardError("candle timestamps must be strictly increasing")
    # Exchanges may anchor intervals to a non-zero UTC phase (e.g. :30).
    # Require one consistent phase, not Unix-epoch alignment.
    phases = {item.timestamp_ms % config.interval_ms for item in candles}
    if len(phases) != 1:
        raise WalkForwardError("candle timestamps must share one configured-interval phase")
    if any(b.timestamp_ms - a.timestamp_ms != config.interval_ms for a, b in zip(candles, candles[1:])):
        raise WalkForwardError("walk-forward input must be gap-free; split around known gaps")

    folds = []
    start = training_bars
    fold_number = 1
    while start < len(candles) - 1:
        stop = min(start + test_bars, len(candles) - 1)
        if stop <= start:
            break
        fold_signals = []
        for index in range(start, stop):
            history = tuple(candles[:index + 1])
            decision = strategy(history)
            if decision is None:
                continue
            if not isinstance(decision, StrategyDecision):
                raise WalkForwardError("strategy must return StrategyDecision or None")
            if not isinstance(decision.side, SignalSide):
                raise WalkForwardError("strategy decision side must be SignalSide")
            try:
                fold_signals.append(BacktestSignal(
                    history[-1].timestamp_ms + config.interval_ms,
                    decision.side,
                    decision.quantity,
                ))
            except BacktestError as exc:
                raise WalkForwardError(f"invalid strategy decision: {exc}") from exc
        # Include one extra candle after the last decision for next-open fills.
        fold_candles = tuple(candles[start:stop + 1])
        try:
            backtest = run_backtest(fold_candles, fold_signals, config)
        except BacktestError as exc:
            raise WalkForwardError(f"fold {fold_number} failed: {exc}") from exc
        folds.append(WalkForwardFold(
            fold_number=fold_number,
            training_bars_available=start,
            test_start_ms=candles[start].timestamp_ms,
            test_last_decision_ms=candles[stop - 1].timestamp_ms + config.interval_ms,
            test_decisions=stop - start,
            result=backtest,
        ))
        start += step_bars
        fold_number += 1
    if not folds:
        raise WalkForwardError("no complete out-of-sample fold could be constructed")
    return WalkForwardResult(tuple(folds), training_bars, test_bars, step_bars)
