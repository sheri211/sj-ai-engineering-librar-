"""Research runner using locally stored BTCIRT candles only."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from .indicators import Candle
from .backtest import BacktestConfig, BacktestResult, BacktestSignal, SignalSide, run_backtest
from .walk_forward import evaluate_walk_forward, StrategyDecision, WalkForwardResult, WalkForwardError
from .strategies import (EmaCrossoverStrategy, RsiStrategy, MacdStrategy,
                         BollingerStrategy, BreakoutStrategy)


STRATEGIES = {
    "EMA crossover": EmaCrossoverStrategy,
    "RSI": RsiStrategy,
    "MACD": MacdStrategy,
    "Bollinger": BollingerStrategy,
    "Breakout": BreakoutStrategy,
}


@dataclass(frozen=True)
class ResearchOutput:
    candle_count: int
    strategy_name: str
    backtest: BacktestResult
    walk_forward: WalkForwardResult | None
    manifest_completeness: str
    gaps: tuple
    walk_forward_error: str | None = None


def load_candles(store, *, interval_ms: int):
    rows = store.candle_rows("BTCIRT", interval_ms)
    return tuple(Candle.from_values(
        int(row["start_ms"]), row["open"], row["high"], row["low"],
        row["close"], row["volume"]) for row in rows if bool(row["is_closed"]))


def run_research(store, *, interval_ms: int, strategy_name: str,
                 initial_quote: Decimal, fee_bps: Decimal,
                 slippage_bps: Decimal, quantity: Decimal,
                 training_bars: int = 500, test_bars: int = 100):
    if strategy_name not in STRATEGIES:
        raise ValueError("unsupported strategy")
    candles = load_candles(store, interval_ms=interval_ms)
    if len(candles) < 50:
        raise ValueError("at least 50 closed local candles are required")
    strategy = STRATEGIES[strategy_name](quantity=quantity)
    config = BacktestConfig(initial_quote, interval_ms, fee_bps, slippage_bps)
    signals = []
    for index in range(len(candles)-1):
        history = candles[:index+1]
        decision = strategy(history)
        if decision is not None:
            signals.append(BacktestSignal(
                history[-1].timestamp_ms + interval_ms,
                decision.side, decision.quantity))
    backtest = run_backtest(candles, signals, config)
    wf = None
    wf_error = None
    if len(candles) >= training_bars + test_bars + 2:
        def wf_strategy(history):
            return strategy(history)
        try:
            wf = evaluate_walk_forward(
                candles, wf_strategy, config,
                training_bars=training_bars, test_bars=test_bars)
        except WalkForwardError as exc:
            wf_error = "{}: {}".format(type(exc).__name__, exc)
    manifest_rows = store._conn.execute(
        "SELECT manifest_json FROM dataset_manifests WHERE venue='nobitex' AND symbol='BTCIRT' AND interval_ms=? ORDER BY generated_at_ms DESC",
        (interval_ms,)).fetchall()
    completeness = "manifest_missing"
    gaps = ()
    if manifest_rows:
        import json
        latest = json.loads(manifest_rows[0]["manifest_json"])
        completeness = latest.get("completeness", "unknown")
        gaps = tuple(latest.get("gaps", ()))
    return ResearchOutput(len(candles), strategy_name, backtest, wf,
                          completeness, gaps, wf_error)
