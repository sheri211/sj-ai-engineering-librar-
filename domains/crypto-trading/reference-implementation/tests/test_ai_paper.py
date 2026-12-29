import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from sj_trader.ai_paper import AIPaperOrchestrator, AIPaperError
from sj_trader.indicators import Candle
from sj_trader.market_data import BookLevel, OrderBook
from sj_trader.paper import PaperTradingEngine
from sj_trader.paper_controller import PaperExecutionController
from sj_trader.risk import RiskGuard, RiskRejected
from sj_trader.regimes import RegimeConfig


def make_candles(count=90, interval=60000, slope="0.1"):
    rows=[]
    for i in range(count):
        close=D("100") + D(slope)*i
        rows.append(Candle.from_values((i+1)*interval, close-D("0.1"),
            close+D("1"), close-D("1"), close, D("10")))
    return tuple(rows)


class AIPaperTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.engine=PaperTradingEngine(Path(self.tmp.name)/"paper.db", initial_quote="10000000")
        self.risk=RiskGuard()
        self.controller=PaperExecutionController(self.engine,self.risk)
        self.ai=AIPaperOrchestrator(self.controller, quantity="0.0001",
            regime_config=RegimeConfig(adx_period=3,ema_period=3,atr_period=3,
                trend_adx_min=D("10"),high_volatility_atr_pct=D("50")))

    def tearDown(self):
        self.engine.close()
        self.tmp.cleanup()

    def book(self, now):
        return OrderBook("BTCIRT",now,D("110"),
            (BookLevel(D("109.9"),D("2")),),(BookLevel(D("110.1"),D("2")),))

    def test_analysis_only_never_executes(self):
        candles=make_candles()
        now=candles[-1].timestamp_ms+60000
        result=self.ai.evaluate(candles,self.book(now),interval_ms=60000,now_ms=now)
        self.assertIsNone(result.paper_fill)
        self.assertEqual(self.engine.account("110").fills,())

    def test_execution_requires_paper_risk_enablement(self):
        candles=make_candles()
        now=candles[-1].timestamp_ms+60000
        result=self.ai.evaluate(candles,self.book(now),interval_ms=60000,now_ms=now,execute=True)
        if result.action in ("BUY","SELL"):
            self.assertIsNone(result.paper_fill)
            self.assertEqual(self.engine.account("110").fills,())
        else:
            self.assertIsNone(result.paper_fill)

    def test_ai_buy_refuses_fixed_quantity_without_explicit_sizing(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from sj_trader.regimes import MarketRegime, RegimePoint
        from sj_trader.backtest import SignalSide
        candles=make_candles()
        now=candles[-1].timestamp_ms+60000
        point=RegimePoint(candles[-1].timestamp_ms,MarketRegime.TREND_UP,None,None,1)
        vote=SimpleNamespace(side=SignalSide.BUY)
        with patch("sj_trader.ai_paper.classify_regimes", return_value=(point,)*len(candles)), \
             patch("sj_trader.ai_paper.EmaCrossoverStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.RsiStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.MacdStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.BollingerStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.BreakoutStrategy", return_value=lambda _: vote):
            with self.assertRaisesRegex(AIPaperError, "explicit stop"):
                self.ai.evaluate(candles,self.book(now),interval_ms=60000,
                                 now_ms=now,execute=True)
        self.assertEqual(self.engine.account("110").fills,())

    def test_ai_buy_uses_explicit_fee_aware_position_sizing(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from sj_trader.regimes import MarketRegime, RegimePoint
        from sj_trader.backtest import SignalSide
        candles=make_candles()
        now=candles[-1].timestamp_ms+60000
        point=RegimePoint(candles[-1].timestamp_ms,MarketRegime.TREND_UP,None,None,1)
        vote=SimpleNamespace(side=SignalSide.BUY)
        self.risk.reset(operator_confirmed=True,health_checks_passed=True)
        sizing=dict(stop_price=D("100"),risk_fraction=D("0.000001"),
            quantity_step=D("0.001"),min_quantity=D("0.001"),
            min_notional_quote=D("1"),round_trip_cost_bps=D("20"))
        with patch("sj_trader.ai_paper.classify_regimes", return_value=(point,)*len(candles)), \
             patch("sj_trader.ai_paper.EmaCrossoverStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.RsiStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.MacdStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.BollingerStrategy", return_value=lambda _: vote), \
             patch("sj_trader.ai_paper.BreakoutStrategy", return_value=lambda _: vote):
            result=self.ai.evaluate(candles,self.book(now),interval_ms=60000,
                now_ms=now,execute=True,buy_sizing=sizing)
        self.assertIsNotNone(result.paper_fill)
        self.assertEqual(result.paper_fill.side,"buy")
        self.assertEqual(len(self.engine.account("110").fills),1)

    def test_gap_is_rejected(self):
        candles=list(make_candles())
        candles[-2]=Candle.from_values(candles[-2].timestamp_ms-1000,
            candles[-2].open,candles[-2].high,candles[-2].low,candles[-2].close,candles[-2].volume)
        now=candles[-1].timestamp_ms+60000
        with self.assertRaises(AIPaperError):
            self.ai.evaluate(candles,self.book(now),interval_ms=60000,now_ms=now)

    def test_stale_book_is_rejected(self):
        candles=make_candles()
        now=candles[-1].timestamp_ms+60000
        with self.assertRaises(AIPaperError):
            self.ai.evaluate(candles,self.book(now-200000),interval_ms=60000,now_ms=now)

    def test_requires_minimum_history(self):
        candles=make_candles(30)
        now=candles[-1].timestamp_ms+60000
        with self.assertRaises(AIPaperError):
            self.ai.evaluate(candles,self.book(now),interval_ms=60000,now_ms=now)

    def test_risk_halt_blocks_any_ai_paper_execution(self):
        self.risk.reset(operator_confirmed=True,health_checks_passed=True)
        self.risk.emergency_stop("test")
        candles=make_candles()
        now=candles[-1].timestamp_ms+60000
        # The orchestrator may abstain; if it emits a trade, the Paper risk gate must reject it.
        result=self.ai.evaluate(candles,self.book(now),interval_ms=60000,now_ms=now)
        if result.action in ("BUY","SELL"):
            with self.assertRaises(RiskRejected):
                self.ai.evaluate(candles,self.book(now),interval_ms=60000,now_ms=now,execute=True)
        self.assertEqual(self.engine.account("110").fills,())


if __name__=="__main__":
    unittest.main()
