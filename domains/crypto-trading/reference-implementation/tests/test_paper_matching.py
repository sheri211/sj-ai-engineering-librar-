import tempfile
import unittest
from pathlib import Path
from decimal import Decimal as D

from sj_trader.market_data import BookLevel, OrderBook
from sj_trader.paper import PaperTradingEngine
from sj_trader.paper_controller import PaperExecutionController
from sj_trader.paper_matching import PaperMatchingEngine, PaperMatchingError
from sj_trader.risk import RiskGuard


class PaperMatchingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = PaperTradingEngine(Path(self.tmp.name)/"paper.sqlite",
                                         initial_quote="1000000")
        self.risk = RiskGuard()
        self.risk.reset(operator_confirmed=True,health_checks_passed=True)
        self.controller = PaperExecutionController(self.engine,self.risk)
        self.matcher = PaperMatchingEngine(Path(self.tmp.name)/"matching.sqlite",
            self.controller,latency_ms=500,participation_rate="0.20")
        self.now = 1700000000000

    def tearDown(self):
        self.matcher.close()
        self.engine.close()
        self.tmp.cleanup()

    def book(self, stamp):
        return OrderBook("BTCIRT",stamp,D("100"),
            (BookLevel(D("99.9"),D("10")),),
            (BookLevel(D("100.1"),D("10")),))

    def test_order_waits_for_configured_latency(self):
        order = self.matcher.submit_limit("buy","3","100.1",now_ms=self.now)
        early = self.matcher.process(order.order_id,self.book(self.now+100),now_ms=self.now+100)
        self.assertEqual(early.status,"NEW")
        self.assertEqual(self.engine.account("100").fills,())

    def test_visible_liquidity_participation_causes_partial_fills(self):
        order = self.matcher.submit_limit("buy","3","100.1",now_ms=self.now)
        first = self.matcher.process(order.order_id,self.book(self.now+500),
                                     now_ms=self.now+500)
        self.assertEqual(first.status,"PARTIALLY_FILLED")
        self.assertEqual(first.filled,D("2.00"))
        second = self.matcher.process(order.order_id,self.book(self.now+600),
                                      now_ms=self.now+600)
        self.assertEqual(second.status,"FILLED")
        self.assertEqual(second.filled,D("3.00"))
        self.assertEqual(self.engine.account("100").base_balance,D("3.00"))

    def test_same_book_snapshot_cannot_be_consumed_twice(self):
        order = self.matcher.submit_limit("buy","3","100.1",now_ms=self.now)
        first = self.matcher.process(order.order_id,self.book(self.now+500),
                                     now_ms=self.now+500)
        self.assertEqual(first.filled,D("2.00"))
        repeated = self.matcher.process(order.order_id,self.book(self.now+500),
                                        now_ms=self.now+600)
        self.assertEqual(repeated.filled,D("2.00"))
        self.assertEqual(repeated.status,"PARTIALLY_FILLED")

    def test_2000_order_dual_database_restart_soak(self):
        self.matcher.close()
        self.engine.close()
        self.engine = PaperTradingEngine(Path(self.tmp.name)/"soak-paper.sqlite",
                                         initial_quote="1000000000")
        self.controller = PaperExecutionController(self.engine,self.risk)
        self.matcher = PaperMatchingEngine(Path(self.tmp.name)/"soak-matching.sqlite",
            self.controller,latency_ms=0,participation_rate="1.0")
        for index in range(2000):
            stamp = self.now + index + 1
            order = self.matcher.submit_limit("buy","0.01","100.1",
                now_ms=stamp,client_id=f"soak-{index}")
            result = self.matcher.process(order.order_id,self.book(stamp),
                now_ms=stamp)
            self.assertEqual(result.status,"FILLED")
            # Restart the matcher periodically to exercise SQLite recovery.
            if index % 100 == 99:
                self.matcher.close()
                self.engine.close()
                self.engine = PaperTradingEngine(Path(self.tmp.name)/"soak-paper.sqlite",
                                                 initial_quote="1000000000")
                self.controller = PaperExecutionController(self.engine,self.risk)
                self.matcher = PaperMatchingEngine(Path(self.tmp.name)/"soak-matching.sqlite",
                    self.controller,latency_ms=0,participation_rate="1.0")
                self.assertEqual(self.matcher.get(order.order_id).status,"FILLED")
        account = self.engine.account("100.1")
        self.assertEqual(len(account.fills),2000)
        self.assertEqual(account.base_balance,D("20.00"))
        self.assertEqual(len({fill.order_id for fill in account.fills}),2000)

    def test_limit_price_prevents_execution_through_worse_ask(self):
        order = self.matcher.submit_limit("buy","1","100",now_ms=self.now)
        result = self.matcher.process(order.order_id,self.book(self.now+500),
                                      now_ms=self.now+500)
        self.assertEqual(result.status,"NEW")
        self.assertEqual(result.filled,D("0"))

    def test_duplicate_client_id_is_idempotent(self):
        a = self.matcher.submit_limit("buy","1","100.1",now_ms=self.now,client_id="same")
        b = self.matcher.submit_limit("buy","1","100.1",now_ms=self.now,client_id="same")
        self.assertEqual(a.order_id,b.order_id)


if __name__ == "__main__":
    unittest.main()
