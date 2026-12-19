import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from sj_trader.market_data import BookLevel, OrderBook
from sj_trader.paper import PaperTradingEngine, PaperTradingError
from sj_trader.risk import RiskGuard, RiskRejected


BOOK = OrderBook("BTCIRT", 100000, D("100"), 
    (BookLevel(D("99"),D("3")),BookLevel(D("98"),D("5"))),
    (BookLevel(D("101"),D("2")),BookLevel(D("102"),D("4"))))


class PaperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = PaperTradingEngine(Path(self.tmp.name)/"paper.db",
            initial_quote="10000", fee_bps="10", max_order_quote="5000")
    def tearDown(self):
        self.engine.close()
        self.tmp.cleanup()

    def test_buy_sweeps_ask_depth_and_charges_fee(self):
        fill=self.engine.market_order("buy","3",BOOK,client_id="once",now_ms=100000)
        self.assertEqual(fill.average_price,D("101.3333333333333333333333333"))
        self.assertEqual(fill.fee_quote,D("0.304"))
        self.assertEqual(self.engine.account("100").base_balance,D("3"))
    def test_idempotent_client_id(self):
        a=self.engine.market_order("buy","1",BOOK,client_id="same",now_ms=100000)
        b=self.engine.market_order("buy","1",BOOK,client_id="same",now_ms=100000)
        self.assertEqual(a,b)
        self.assertEqual(self.engine.account("100").base_balance,D("1"))
    def test_client_id_cannot_be_reused_for_different_order(self):
        self.engine.market_order("buy","1",BOOK,client_id="same-id",now_ms=100000)
        with self.assertRaises(PaperTradingError):
            self.engine.market_order("buy","2",BOOK,client_id="same-id",now_ms=100000)
        self.assertEqual(self.engine.account("100").base_balance,D("1"))

    def test_sell_cannot_short(self):
        with self.assertRaises(PaperTradingError):
            self.engine.market_order("sell","1",BOOK,now_ms=100000)
    def test_stale_book_rejected(self):
        with self.assertRaises(PaperTradingError):
            self.engine.market_order("buy","1",BOOK,now_ms=200000)
    def test_insufficient_depth_does_not_create_fill(self):
        with self.assertRaises(PaperTradingError):
            self.engine.market_order("buy","99",BOOK,now_ms=100000)
        self.assertEqual(self.engine.account("100").fills,())
    def test_database_restart_restores_balances(self):
        self.engine.market_order("buy","1",BOOK,client_id="restart",now_ms=100000)
        path=self.engine.db.execute("PRAGMA database_list").fetchone()[2]
        self.engine.close()
        self.engine=PaperTradingEngine(path,initial_quote="1")
        self.assertEqual(self.engine.account("100").base_balance,D("1"))


class RiskTests(unittest.TestCase):
    def test_starts_halted_and_requires_confirmed_reset(self):
        guard=RiskGuard()
        with self.assertRaises(RiskRejected): guard.validate(side="buy",quantity=D("1"),price=D("10"),current_position_quote=D("0"),daily_pnl_quote=D("0"),spread_bps=D("1"),book_age_ms=1)
        with self.assertRaises(RiskRejected): guard.reset(operator_confirmed=False,health_checks_passed=True)
        guard.reset(operator_confirmed=True,health_checks_passed=True)
        guard.validate(side="buy",quantity=D("1"),price=D("10"),current_position_quote=D("0"),daily_pnl_quote=D("0"),spread_bps=D("1"),book_age_ms=1)

    def test_kill_switch_survives_restart(self):
        tmp=tempfile.TemporaryDirectory()
        path=Path(tmp.name)/"risk.sqlite"
        guard=RiskGuard(database=path)
        guard.emergency_stop("reconciliation_mismatch")
        guard.close()
        restored=RiskGuard(database=path)
        self.assertTrue(restored.halted)
        self.assertEqual(restored.halt_reason,"reconciliation_mismatch")
        with self.assertRaises(RiskRejected):
            restored.reset(operator_confirmed=False,health_checks_passed=True)
        restored.reset(operator_confirmed=True,health_checks_passed=True)
        restored.close()
        again=RiskGuard(database=path)
        self.assertFalse(again.halted)
        again.close()
        tmp.cleanup()

    def test_daily_loss_trips_emergency_stop(self):
        guard=RiskGuard(); guard.reset(operator_confirmed=True,health_checks_passed=True)
        with self.assertRaises(RiskRejected):
            guard.validate(side="buy",quantity=D("1"),price=D("10"),current_position_quote=D("0"),daily_pnl_quote=D("-100000"),spread_bps=D("1"),book_age_ms=1)
        self.assertTrue(guard.halted)


if __name__ == "__main__":
    unittest.main()
