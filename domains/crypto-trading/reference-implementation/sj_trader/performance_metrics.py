"""Risk and execution metrics for deterministic spot backtest results.

Metrics are descriptive only. They do not establish live-market profitability.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from math import sqrt

from .backtest import BacktestError, BacktestResult, SignalSide


@dataclass(frozen=True)
class PerformanceMetrics:
    total_fees_quote: Decimal
    gross_turnover_quote: Decimal
    turnover_over_initial_equity: Decimal
    fill_ratio: Decimal
    average_marked_exposure: Decimal
    annualized_volatility: Decimal
    sharpe_ratio: Decimal | None
    sortino_ratio: Decimal | None
    periods_observed: int


def calculate_performance_metrics(
    result: BacktestResult, *, periods_per_year: int
) -> PerformanceMetrics:
    """Calculate metrics from the supplied equity curve and recorded fills.

    Sharpe/Sortino use simple close-to-close equity returns, zero risk-free
    rate, population standard deviation, and caller-supplied annualization.
    Exposure is the time-sampled mean of marked base notional / equity.
    """
    if not isinstance(result, BacktestResult):
        raise BacktestError("result must be BacktestResult")
    if isinstance(periods_per_year, bool) or not isinstance(periods_per_year, int) or periods_per_year <= 0:
        raise BacktestError("periods_per_year must be a positive integer")
    if not result.equity_curve:
        raise BacktestError("equity curve must not be empty")
    if result.initial_equity <= 0:
        raise BacktestError("initial equity must be positive")

    fees = sum((fill.fee_quote for fill in result.fills), Decimal(0))
    turnover = sum((fill.quantity * fill.execution_price for fill in result.fills), Decimal(0))
    signal_count = len(result.fills) + len(result.rejections)
    fill_ratio = Decimal(len(result.fills)) / Decimal(signal_count) if signal_count else Decimal(0)

    exposures = []
    for point in result.equity_curve:
        if point.equity <= 0:
            raise BacktestError("equity must remain positive to calculate exposure")
        marked = point.base_quantity * point.mark_price
        exposures.append(max(Decimal(0), min(Decimal(1), marked / point.equity)))
    average_exposure = sum(exposures, Decimal(0)) / Decimal(len(exposures))

    returns = []
    previous = result.initial_equity
    for point in result.equity_curve:
        if previous <= 0:
            raise BacktestError("prior equity must be positive")
        returns.append(point.equity / previous - Decimal(1))
        previous = point.equity

    if len(returns) < 2:
        volatility = Decimal(0)
        sharpe = None
        sortino = None
    else:
        mean = sum(returns, Decimal(0)) / Decimal(len(returns))
        variance = sum(((value - mean) ** 2 for value in returns), Decimal(0)) / Decimal(len(returns))
        volatility = Decimal(str(sqrt(float(variance) * periods_per_year)))
        std = Decimal(str(sqrt(float(variance))))
        sharpe = (mean / std) * Decimal(str(sqrt(periods_per_year))) if std > 0 else None
        downside = [min(value, Decimal(0)) for value in returns]
        downside_variance = sum((value ** 2 for value in downside), Decimal(0)) / Decimal(len(downside))
        downside_std = Decimal(str(sqrt(float(downside_variance))))
        sortino = (mean / downside_std) * Decimal(str(sqrt(periods_per_year))) if downside_std > 0 else None

    return PerformanceMetrics(
        total_fees_quote=fees,
        gross_turnover_quote=turnover,
        turnover_over_initial_equity=turnover / result.initial_equity,
        fill_ratio=fill_ratio,
        average_marked_exposure=average_exposure,
        annualized_volatility=volatility,
        sharpe_ratio=sharpe,
        sortino_ratio=sortino,
        periods_observed=len(returns),
    )
