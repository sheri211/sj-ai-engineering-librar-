from decimal import Decimal

import pytest

from sj_trader.backtest import (
    BacktestConfig, BacktestFill, BacktestResult, EquityPoint,
    RejectedSignal, SignalSide,
)
from sj_trader.performance_metrics import calculate_performance_metrics


def make_result():
    curve = (
        EquityPoint(60_000, Decimal("900"), Decimal("0.01"), Decimal("10000"), Decimal("1000")),
        EquityPoint(120_000, Decimal("900"), Decimal("0.01"), Decimal("11000"), Decimal("1010")),
        EquityPoint(180_000, Decimal("900"), Decimal("0.01"), Decimal("9000"), Decimal("990")),
    )
    fill = BacktestFill(60_000, 120_000, SignalSide.BUY, Decimal("0.01"),
                        Decimal("10000"), Decimal("2"))
    rejected = RejectedSignal(120_000, "insufficient_quote_balance")
    return BacktestResult((fill,), (rejected,), curve, Decimal("1000"),
                          Decimal("990"), Decimal("-0.01"), Decimal("0.02"))


def test_metrics_include_costs_turnover_fill_ratio_and_exposure():
    metrics = calculate_performance_metrics(make_result(), periods_per_year=525600)
    assert metrics.total_fees_quote == Decimal("2")
    assert metrics.gross_turnover_quote == Decimal("100.00")
    assert metrics.turnover_over_initial_equity == Decimal("0.1")
    assert metrics.fill_ratio == Decimal("0.5")
    assert Decimal("0") < metrics.average_marked_exposure < Decimal("1")
    assert metrics.periods_observed == 3
    assert metrics.annualized_volatility > 0


def test_sharpe_and_sortino_are_none_when_denominator_is_zero():
    curve = (
        EquityPoint(60_000, Decimal("1000"), Decimal("0"), Decimal("100"), Decimal("1000")),
        EquityPoint(120_000, Decimal("1000"), Decimal("0"), Decimal("100"), Decimal("1000")),
    )
    result = BacktestResult((), (), curve, Decimal("1000"), Decimal("1000"),
                            Decimal("0"), Decimal("0"))
    metrics = calculate_performance_metrics(result, periods_per_year=525600)
    assert metrics.sharpe_ratio is None
    assert metrics.sortino_ratio is None
    assert metrics.annualized_volatility == 0


@pytest.mark.parametrize("periods", [0, -1, True, 1.5])
def test_invalid_annualization_is_rejected(periods):
    with pytest.raises(ValueError):
        calculate_performance_metrics(make_result(), periods_per_year=periods)
