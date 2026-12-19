"""Comparable buy-and-hold spot benchmark."""
from dataclasses import dataclass
from decimal import Decimal

from .backtest import (
    BacktestConfig, BacktestFill, BacktestResult, EquityPoint,
    SignalSide, BacktestError,
)
from .indicators import Candle


def run_buy_and_hold(candles, config):
    if not isinstance(config, BacktestConfig):
        raise BacktestError("BacktestConfig required")
    if len(candles) < 2 or any(not isinstance(c, Candle) for c in candles):
        raise BacktestError("at least two Candle records required")
    if any(b.timestamp_ms - a.timestamp_ms != config.interval_ms
           for a, b in zip(candles, candles[1:])):
        raise BacktestError("gap-free candles required")
    if any(c.timestamp_ms % config.interval_ms for c in candles):
        raise BacktestError("timestamps must align")

    fee = config.fee_bps / Decimal(10000)
    slip = config.slippage_bps / Decimal(10000)
    half_spread = config.spread_bps / Decimal(20000)
    price = candles[1].open * (Decimal(1) + slip + half_spread)
    qty = config.initial_quote_balance / (price * (Decimal(1) + fee))
    cost = qty * price
    buy_fee = cost * fee
    cash = config.initial_quote_balance - cost - buy_fee
    fill = BacktestFill(
        candles[0].timestamp_ms + config.interval_ms,
        candles[1].timestamp_ms, SignalSide.BUY, qty, price, buy_fee,
    )

    curve = [EquityPoint(
        candles[0].timestamp_ms + config.interval_ms,
        config.initial_quote_balance, Decimal(0), candles[0].close,
        config.initial_quote_balance,
    )]
    peak = config.initial_quote_balance
    drawdown = Decimal(0)
    for candle in candles[1:]:
        equity = cash + qty * candle.close
        curve.append(EquityPoint(
            candle.timestamp_ms + config.interval_ms,
            cash, qty, candle.close, equity,
        ))
        peak = max(peak, equity)
        drawdown = max(
            drawdown,
            (peak - equity) / peak if peak > 0 else Decimal(0),
        )

    final = curve[-1].equity
    return BacktestResult(
        (fill,), (), tuple(curve), config.initial_quote_balance, final,
        final / config.initial_quote_balance - Decimal(1), drawdown,
    )


@dataclass(frozen=True)
class BenchmarkComparison:
    strategy_return: Decimal
    buy_and_hold_return: Decimal
    excess_return: Decimal
    strategy_max_drawdown: Decimal
    buy_and_hold_max_drawdown: Decimal
    drawdown_improvement: Decimal
    strategy_final_equity: Decimal
    buy_and_hold_final_equity: Decimal


def compare_to_buy_and_hold(candles, strategy_result, config):
    """Compare only identical timestamped equity samples and initial capital."""
    if not isinstance(strategy_result, BacktestResult):
        raise BacktestError("strategy_result must be BacktestResult")
    baseline = run_buy_and_hold(candles, config)
    if strategy_result.initial_equity != baseline.initial_equity:
        raise BacktestError("initial equity mismatch")
    if not strategy_result.equity_curve:
        raise BacktestError("strategy equity curve must not be empty")
    strategy_times = tuple(point.timestamp_ms for point in strategy_result.equity_curve)
    baseline_times = tuple(point.timestamp_ms for point in baseline.equity_curve)
    if strategy_times != baseline_times:
        raise BacktestError("equity curve timestamps do not match benchmark span")
    return BenchmarkComparison(
        strategy_result.total_return, baseline.total_return,
        strategy_result.total_return - baseline.total_return,
        strategy_result.max_drawdown, baseline.max_drawdown,
        baseline.max_drawdown - strategy_result.max_drawdown,
        strategy_result.final_equity, baseline.final_equity,
    )
