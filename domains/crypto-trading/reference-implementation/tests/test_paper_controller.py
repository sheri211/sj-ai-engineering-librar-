import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from sj_trader.market_data import BookLevel,OrderBook
from sj_trader.paper import PaperTradingEngine,PaperTradingError
from sj_trader.risk import RiskGuard,RiskRejected
from sj_trader.paper_controller import PaperExecutionController

BOOK=OrderBook("BTCIRT",100000,D("100"),
 (BookLevel(D("99"),D("3")),),(BookLevel(D("99.5"),D("3")),))

class ControllerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.engine=PaperTradingEngine(Path(self.tmp.name)/"paper.db",initial_quote="1000000")
  self.risk=RiskGuard()
  self.controller=PaperExecutionController(self.engine,self.risk)
 def tearDown(self):
  self.engine.close();self.tmp.cleanup()
 def test_halted_engine_rejects_order(self):
  with self.assertRaises(RiskRejected):
   self.controller.market_order("buy","0.1",BOOK,now_ms=100000)
  self.assertEqual(self.engine.account("100").fills,())
 def test_confirmed_enable_then_paper_fill(self):
  self.risk.reset(operator_confirmed=True,health_checks_passed=True)
  fill=self.controller.market_order("buy","0.1",BOOK,now_ms=100000)
  self.assertEqual(fill.side,"buy")
  self.assertEqual(self.engine.account("100").base_balance,D("0.1"))
 def test_daily_mark_to_market_loss_trips_paper_kill_switch(self):
  from sj_trader.risk import RiskLimits
  self.controller.risk = RiskGuard(RiskLimits(max_daily_loss_quote=D("0.02")))
  self.controller.risk.reset(operator_confirmed=True,health_checks_passed=True)
  loss_book = OrderBook("BTCIRT",100000,D("100"),
      (BookLevel(D("100"),D("3")),),(BookLevel(D("100.2"),D("3")),))
  self.controller.market_order("buy","0.1",loss_book,now_ms=100000)
  daily_pnl = self.engine.daily_pnl_quote(D("100"),now_ms=100001)
  self.assertLessEqual(daily_pnl,D("-0.02"))
  with self.assertRaises(RiskRejected):
   self.controller.market_order("buy","0.1",loss_book,now_ms=100001)
  self.assertTrue(self.controller.risk.halted)

 def test_risk_limits_reject_float_bool_nan_and_nonpositive_values(self):
  from sj_trader.risk import RiskLimits
  for value in (1.0, True, D("NaN"), D("Infinity"), D("0"), D("-1")):
   with self.subTest(value=value):
    with self.assertRaises(ValueError):
     RiskLimits(max_order_quote=value)

 def test_risk_guard_rejects_non_decimal_and_nonfinite_inputs(self):
  self.risk.reset(operator_confirmed=True,health_checks_passed=True)
  invalid_cases = (
   {"quantity": 0.1},
   {"price": D("NaN")},
   {"current_position_quote": D("Infinity")},
   {"daily_pnl_quote": D("NaN")},
   {"spread_bps": D("Infinity")},
   {"book_age_ms": True},
  )
  base = dict(side="buy", quantity=D("0.1"), price=D("100"),
      current_position_quote=D("0"), daily_pnl_quote=D("0"),
      spread_bps=D("1"), book_age_ms=100)
  for change in invalid_cases:
   with self.subTest(change=change):
    args = dict(base); args.update(change)
    with self.assertRaises(RiskRejected):
     self.risk.validate(**args)

 def test_sized_buy_uses_fee_aware_sizing_and_risk_guard(self):
  self.risk.reset(operator_confirmed=True,health_checks_passed=True)
  result=self.controller.sized_buy(
   BOOK,stop_price=D("99"),risk_fraction=D("0.000001"),
   quantity_step=D("0.001"),min_quantity=D("0.001"),
   min_notional_quote=D("1"),round_trip_cost_bps=D("20"),
   now_ms=100000,client_id="sized-paper-buy-1")
  self.assertGreater(result.sizing.quantity,D("0"))
  self.assertLessEqual(result.sizing.estimated_loss_at_stop_quote,
                       result.sizing.risk_budget_quote)
  self.assertEqual(result.fill.side,"buy")
  self.assertEqual(result.fill.quantity,result.sizing.quantity)
  self.assertEqual(len(self.engine.account("100").fills),1)

 def test_sized_buy_cannot_bypass_halted_risk_guard(self):
  with self.assertRaises(RiskRejected):
   self.controller.sized_buy(
    BOOK,stop_price=D("99"),risk_fraction=D("0.000001"),
    quantity_step=D("0.001"),min_quantity=D("0.001"),
    min_notional_quote=D("1"),round_trip_cost_bps=D("20"),
    now_ms=100000)
  self.assertEqual(self.engine.account("100").fills,())

 def test_kill_switch_blocks_subsequent_order(self):
  self.risk.reset(operator_confirmed=True,health_checks_passed=True)
  self.risk.emergency_stop("test")
  with self.assertRaises(RiskRejected):
   self.controller.market_order("buy","0.1",BOOK,now_ms=100000)
  self.assertEqual(self.engine.account("100").fills,())


if __name__=="__main__":unittest.main()
