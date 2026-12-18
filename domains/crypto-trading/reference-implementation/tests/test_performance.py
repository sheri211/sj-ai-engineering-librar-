import unittest
from dataclasses import replace
from decimal import Decimal as D
from sj_trader.backtest import BacktestFill, BacktestResult, EquityPoint, SignalSide
from sj_trader.performance import calculate_performance

def result(fills, cash, base, mark, initial=D("1000")):
    equity = cash + base * mark
    point = EquityPoint(2000, cash, base, mark, equity)
    return BacktestResult(tuple(fills), (), (point,), initial, equity,
                          (equity-initial)/initial, D("0"))

def fill(side, qty, price, fee=0, ts=1000):
    return BacktestFill(ts, ts, side, D(str(qty)), D(str(price)), D(str(fee)))

class PerformanceTests(unittest.TestCase):
    def test_fifo_multiple_lots_partial_sell(self):
        fills=[fill(SignalSide.BUY,2,100),fill(SignalSide.BUY,2,120),fill(SignalSide.SELL,1,130)]
        r=calculate_performance(result(fills,D("690"),D("3"),D("130")))
        self.assertEqual(r.closed_trades[0].cost_basis,D("100"))
        self.assertEqual(r.realized_pnl,D("30"))
        self.assertEqual(r.remaining_cost_basis,D("340"))
        self.assertEqual(r.unrealized_pnl,D("50"))
        self.assertEqual(r.final_equity,D("1080"))
    def test_sell_spans_multiple_fifo_lots_as_one_event(self):
        fills=[fill(SignalSide.BUY,1,100),fill(SignalSide.BUY,1,120),fill(SignalSide.SELL,1.5,130)]
        r=calculate_performance(result(fills,D("975"),D("0.5"),D("130")))
        self.assertEqual(r.closed_sell_events,1)
        self.assertEqual(r.closed_trades[0].cost_basis,D("160"))
        self.assertEqual(r.realized_pnl,D("35"))
    def test_fees_included_once(self):
        fills=[fill(SignalSide.BUY,1,100,1),fill(SignalSide.SELL,1,110,1.1)]
        r=calculate_performance(result(fills,D("1007.9"),D("0"),D("110")))
        self.assertEqual(r.fees_total,D("2.1"))
        self.assertEqual(r.realized_pnl,D("7.9"))
    def test_open_inventory_is_unrealized(self):
        r=calculate_performance(result([fill(SignalSide.BUY,2,100,2)],D("798"),D("2"),D("110")))
        self.assertEqual(r.realized_pnl,D("0"))
        self.assertEqual(r.unrealized_pnl,D("18"))
        self.assertIsNone(r.win_rate)
    def test_profit_factor_none_without_losses(self):
        fills=[fill(SignalSide.BUY,1,100),fill(SignalSide.SELL,1,110)]
        r=calculate_performance(result(fills,D("1010"),D("0"),D("110")))
        self.assertIsNone(r.profit_factor)
        self.assertEqual(r.win_rate,D("1"))
        self.assertEqual(r.gross_profit,D("10"))
    def test_profit_factor_win_rate_expectancy(self):
        fills=[fill(SignalSide.BUY,1,100,ts=1),fill(SignalSide.SELL,1,120,ts=2),
               fill(SignalSide.BUY,1,100,ts=3),fill(SignalSide.SELL,1,90,ts=4)]
        r=calculate_performance(result(fills,D("1010"),D("0"),D("90")))
        self.assertEqual(r.gross_profit,D("20"))
        self.assertEqual(r.gross_loss,D("10"))
        self.assertEqual(r.profit_factor,D("2"))
        self.assertEqual(r.win_rate,D("0.5"))
        self.assertEqual(r.expectancy_per_sell,D("5"))
    def test_rejects_sell_without_inventory(self):
        with self.assertRaises(ValueError):
            calculate_performance(result([fill(SignalSide.SELL,1,110)],D("1110"),D("0"),D("110")))
    def test_detects_equity_reconciliation_error(self):
        good=result([fill(SignalSide.BUY,1,100)],D("900"),D("1"),D("110"))
        bad=replace(good, final_equity=good.final_equity + D("1"))
        with self.assertRaises(ValueError):
            calculate_performance(bad)

if __name__ == "__main__":
    unittest.main()
