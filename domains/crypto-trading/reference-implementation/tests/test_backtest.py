import unittest
from decimal import Decimal as D

from sj_trader.indicators import Candle
from sj_trader.backtest import (
    BacktestConfig, BacktestError, BacktestSignal, SignalSide, run_backtest,
)


def bars(opens, closes=None, starts=None):
    closes=closes or opens
    starts=starts or [1000*(i+1) for i in range(len(opens))]
    return [
        Candle.from_values(ts,op,max(op,cl)+D("1"),min(op,cl)-D("1"),cl,1)
        for ts,op,cl in zip(starts,opens,closes)
    ]


class BacktestTests(unittest.TestCase):
    def config(self, **kwargs):
        values={"initial_quote_balance":D("1000"),"interval_ms":1000,
                "fee_bps":D("0"),"slippage_bps":D("0")}
        values.update(kwargs)
        return BacktestConfig(**values)

    def test_decision_executes_at_next_open_and_not_in_previous_equity(self):
        candles=bars([D("100"),D("110"),D("120")],
                     [D("100"),D("115"),D("125")])
        signal=BacktestSignal(2000,SignalSide.BUY,D("1"))
        result=run_backtest(candles,[signal],self.config())
        self.assertEqual(len(result.fills),1)
        self.assertEqual(result.fills[0].execution_time_ms,2000)
        self.assertEqual(result.fills[0].execution_price,D("110"))
        self.assertEqual(result.equity_curve[0].equity,D("1000"))
        self.assertEqual(result.equity_curve[1].base_quantity,D("1"))
        self.assertEqual(result.equity_curve[1].equity,D("1005"))

    def test_fee_and_adverse_slippage_are_applied(self):
        candles=bars([D("100"),D("100")],[D("100"),D("100")])
        signal=BacktestSignal(2000,SignalSide.BUY,D("1"))
        cfg=self.config(fee_bps=D("100"),slippage_bps=D("100"))
        result=run_backtest(candles,[signal],cfg)
        fill=result.fills[0]
        self.assertEqual(fill.execution_price,D("101"))
        self.assertEqual(fill.fee_quote,D("1.01"))
        self.assertEqual(result.equity_curve[1].quote_balance,D("897.99"))

    def test_bid_ask_spread_is_applied_as_half_spread_adverse_cost(self):
        candles=bars([D("100"),D("100")],[D("100"),D("100")])
        signal=BacktestSignal(2000,SignalSide.BUY,D("1"))
        result=run_backtest(candles,[signal],self.config(spread_bps=D("200")))
        self.assertEqual(result.fills[0].execution_price,D("101"))

    def test_buy_and_sell_spot_round_trip(self):
        candles=bars([D("100"),D("100"),D("120")],
                     [D("100"),D("110"),D("120")])
        signals=[
            BacktestSignal(2000,SignalSide.BUY,D("2")),
            BacktestSignal(3000,SignalSide.SELL,D("2")),
        ]
        result=run_backtest(candles,signals,self.config())
        self.assertEqual(len(result.fills),2)
        self.assertEqual(result.final_equity,D("1040"))
        self.assertEqual(result.total_return,D("0.04"))
        self.assertEqual(result.equity_curve[-1].base_quantity,D("0"))

    def test_insufficient_quote_balance_rejects_buy(self):
        candles=bars([D("100"),D("200")])
        signal=BacktestSignal(2000,SignalSide.BUY,D("6"))
        result=run_backtest(candles,[signal],self.config())
        self.assertEqual(result.fills,())
        rejected=result.rejections[0]
        self.assertEqual(rejected.reason,"insufficient_quote_balance")
        self.assertEqual(rejected.side,SignalSide.BUY)
        self.assertEqual(rejected.quantity,D("6"))
        self.assertEqual(rejected.execution_time_ms,2000)
        self.assertEqual(rejected.stage,"execution")

    def test_insufficient_base_quantity_rejects_sell(self):
        candles=bars([D("100"),D("100")])
        signal=BacktestSignal(2000,SignalSide.SELL,D("1"))
        result=run_backtest(candles,[signal],self.config())
        rejected=result.rejections[0]
        self.assertEqual(rejected.reason,"insufficient_base_quantity")
        self.assertEqual(rejected.side,SignalSide.SELL)
        self.assertEqual(rejected.quantity,D("1"))
        self.assertEqual(rejected.execution_time_ms,2000)

    def test_gap_between_candles_rejects_signal_instead_of_late_fill(self):
        candles=bars([D("100"),D("120")],starts=[1000,3000])
        signal=BacktestSignal(2000,SignalSide.BUY,D("1"))
        result=run_backtest(candles,[signal],self.config())
        self.assertEqual(result.fills,())
        self.assertEqual(result.rejections[0].reason,"next_candle_gap")
        self.assertEqual(result.rejections[0].side,SignalSide.BUY)
        self.assertEqual(result.rejections[0].quantity,D("1"))
        self.assertIsNone(result.rejections[0].execution_time_ms)

    def test_signal_without_following_candle_is_rejected(self):
        candles=bars([D("100"),D("110")])
        signal=BacktestSignal(3000,SignalSide.BUY,D("1"))
        result=run_backtest(candles,[signal],self.config())
        self.assertEqual(result.rejections[0].reason,"no_next_candle")
        self.assertEqual(result.rejections[0].side,SignalSide.BUY)
        self.assertEqual(result.rejections[0].quantity,D("1"))
        self.assertIsNone(result.rejections[0].execution_time_ms)

    def test_unknown_decision_time_is_rejected(self):
        with self.assertRaises(BacktestError):
            run_backtest(bars([D("100"),D("110")]),
                         [BacktestSignal(2500,SignalSide.BUY,D("1"))],self.config())

    def test_duplicate_signals_at_same_close_are_rejected(self):
        candles=bars([D("100"),D("110")])
        signals=[BacktestSignal(2000,SignalSide.BUY,D("1")),
                 BacktestSignal(2000,SignalSide.BUY,D("1"))]
        with self.assertRaises(BacktestError):
            run_backtest(candles,signals,self.config())

    def test_drawdown_is_marked_from_peak_equity(self):
        candles=bars([D("100"),D("100")],[D("100"),D("80")])
        signal=BacktestSignal(2000,SignalSide.BUY,D("5"))
        result=run_backtest(candles,[signal],self.config())
        self.assertEqual(result.max_drawdown,D("0.1"))

    def test_signal_input_order_does_not_change_results(self):
        candles=bars([D("100"),D("100"),D("120"),D("110")],
                     [D("100"),D("110"),D("120"),D("110")])
        buy=BacktestSignal(2000,SignalSide.BUY,D("2"))
        sell=BacktestSignal(3000,SignalSide.SELL,D("1"))
        a=run_backtest(candles,[buy,sell],self.config())
        b=run_backtest(candles,[sell,buy],self.config())
        self.assertEqual(a,b)
    def test_invalid_config_and_signal_are_rejected(self):
        with self.assertRaises(BacktestError):
            self.config(fee_bps=D("-1"))
        with self.assertRaises(BacktestError):
            self.config(slippage_bps=D("9000"),spread_bps=D("2000"))
        with self.assertRaises(BacktestError):
            BacktestSignal(1000,SignalSide.BUY,D("0"))

    def test_candle_order_and_interval_alignment_are_validated(self):
        out_of_order=bars([D("100"),D("110")],starts=[2000,1000])
        with self.assertRaises(BacktestError):
            run_backtest(out_of_order,[],self.config())
        unaligned=bars([D("100")],starts=[1001])
        with self.assertRaises(BacktestError):
            run_backtest(unaligned,[],self.config())


if __name__=="__main__":
    unittest.main()
