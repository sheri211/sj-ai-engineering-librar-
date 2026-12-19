"""Moving-block bootstrap stress analysis for chronological backtest equity.

Inspired by research workflows in mature open-source trading frameworks.
This module is original SJ Trader code; it does not copy third-party source.
It measures path uncertainty, not future profitability.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING

from .backtest import BacktestError, BacktestResult


@dataclass(frozen=True)
class MonteCarloReport:
    iterations: int
    observations: int
    block_size: int
    seed: int
    terminal_return_p05: Decimal
    terminal_return_median: Decimal
    terminal_return_p95: Decimal
    probability_of_loss: Decimal
    max_drawdown_median: Decimal
    max_drawdown_p95: Decimal
    method: str = "moving_block_bootstrap_of_close_to_close_equity_returns"
    hypothetical_only: bool = True
    live_profitability_verified: bool = False


def _nearest_rank(values: list[Decimal], probability: Decimal) -> Decimal:
    ordered = sorted(values)
    rank = int((probability * Decimal(len(ordered))).to_integral_value(
        rounding=ROUND_CEILING))
    return ordered[max(0, rank - 1)]


def moving_block_bootstrap(
    result: BacktestResult,
    *,
    iterations: int = 2000,
    block_size: int = 24,
    seed: int = 20261219,
) -> MonteCarloReport:
    """Resample contiguous blocks of realized backtest equity returns.

    Blocks preserve some short-range serial dependence. They do not model
    regime changes, exchange outages, liquidity gaps, or model-selection bias.
    """
    if not isinstance(result, BacktestResult):
        raise BacktestError("result must be BacktestResult")
    if isinstance(iterations, bool) or not isinstance(iterations, int) or not 100 <= iterations <= 50000:
        raise BacktestError("iterations must be an integer in [100, 50000]")
    if isinstance(block_size, bool) or not isinstance(block_size, int) or block_size < 1:
        raise BacktestError("block_size must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise BacktestError("seed must be a non-negative integer")
    if result.initial_equity <= 0 or len(result.equity_curve) < 2:
        raise BacktestError("positive initial equity and at least two equity observations are required")

    previous_time = 0
    previous_equity = result.initial_equity
    returns: list[Decimal] = []
    for point in result.equity_curve:
        if point.timestamp_ms <= previous_time:
            raise BacktestError("equity timestamps must be strictly increasing")
        if point.equity <= 0 or previous_equity <= 0:
            raise BacktestError("equity must remain positive")
        returns.append(point.equity / previous_equity - Decimal(1))
        previous_time = point.timestamp_ms
        previous_equity = point.equity

    if block_size > len(returns):
        raise BacktestError("block_size cannot exceed the number of equity returns")
    if result.final_equity != result.equity_curve[-1].equity:
        raise BacktestError("final equity does not match the equity curve")
    if not result.total_return.is_finite() or result.total_return != (
        result.final_equity / result.initial_equity - Decimal(1)
    ):
        raise BacktestError("reported total return does not match the equity curve")

    rng = random.Random(seed)
    n = len(returns)
    max_start = n - block_size
    terminal_returns: list[Decimal] = []
    drawdowns: list[Decimal] = []

    for _ in range(iterations):
        sampled: list[Decimal] = []
        while len(sampled) < n:
            start = rng.randint(0, max_start)
            sampled.extend(returns[start:start + block_size])
        equity = result.initial_equity
        peak = equity
        max_drawdown = Decimal(0)
        for period_return in sampled[:n]:
            factor = Decimal(1) + period_return
            if factor <= 0:
                raise BacktestError("bootstrap produced a non-positive equity factor")
            equity *= factor
            if equity > peak:
                peak = equity
            drawdown = (peak - equity) / peak
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        terminal_returns.append(equity / result.initial_equity - Decimal(1))
        drawdowns.append(max_drawdown)

    losses = sum(1 for value in terminal_returns if value <= 0)
    return MonteCarloReport(
        iterations=iterations,
        observations=n,
        block_size=block_size,
        seed=seed,
        terminal_return_p05=_nearest_rank(terminal_returns, Decimal("0.05")),
        terminal_return_median=_nearest_rank(terminal_returns, Decimal("0.50")),
        terminal_return_p95=_nearest_rank(terminal_returns, Decimal("0.95")),
        probability_of_loss=Decimal(losses) / Decimal(iterations),
        max_drawdown_median=_nearest_rank(drawdowns, Decimal("0.50")),
        max_drawdown_p95=_nearest_rank(drawdowns, Decimal("0.95")),
    )
