import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from sj_trader.account_ledger import LocalAccountLedger, LocalLedgerError
from sj_trader.reconciliation import BalanceSnapshot, OrderSnapshot, TradeSnapshot


class LocalAccountLedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "local-ledger.sqlite3"
        self.ledger = LocalAccountLedger(self.path)
        self.ledger.set_opening_balances([
            BalanceSnapshot("btc", D("1"), D("0")),
            BalanceSnapshot("rls", D("100000"), D("0")),
        ], operator_confirmed=True)

    def tearDown(self):
        self.ledger.close()
        self.tmp.cleanup()

    def test_journal_is_independent_and_survives_restart(self):
        self.ledger.post_movement(transaction_id="fill-1", currency="btc",
            bucket="available", delta="0.2", kind="trade_credit",
            source_ref="local-execution-export", created_at_ms=1700000000000)
        self.ledger.post_movement(transaction_id="fill-1", currency="rls",
            bucket="available", delta="-20000", kind="trade_debit",
            source_ref="local-execution-export", created_at_ms=1700000000000)
        self.assertEqual(self.ledger.balances()[0].available, D("1.2"))
        self.ledger.close()
        self.ledger = LocalAccountLedger(self.path)
        self.assertEqual(self.ledger.balances()[0].available, D("1.2"))
        self.assertEqual(self.ledger.balances()[1].available, D("80000"))

    def test_idempotent_movement_and_conflicting_replay(self):
        args = dict(transaction_id="x", currency="btc", bucket="available",
            delta="-0.1", kind="fee", source_ref="fee-currency-btc",
            created_at_ms=1700000000000)
        self.assertTrue(self.ledger.post_movement(**args))
        self.assertFalse(self.ledger.post_movement(**args))
        with self.assertRaises(LocalLedgerError):
            self.ledger.post_movement(**{**args, "delta":"-0.2"})

    def test_no_negative_balance_and_no_implicit_fee_currency(self):
        with self.assertRaises(LocalLedgerError):
            self.ledger.post_movement(transaction_id="overspend", currency="btc",
                bucket="available", delta="-2", kind="trade_debit",
                source_ref="local-import", created_at_ms=1700000000000)
        # Recording a trade does not mutate balances; fee denomination must be
        # explicitly posted as a separate movement by the importer/operator.
        trade = TradeSnapshot("t1","o1","BTCIRT","buy",D("0.1"),D("100"),D("0.01"),1700000000000)
        self.ledger.record_trade(trade, source="signed-local-fill-export")
        self.assertEqual(self.ledger.balances()[0].available, D("1"))
        self.assertEqual(len(self.ledger.trades()), 1)

    def test_opening_balance_cannot_be_overwritten(self):
        with self.assertRaises(LocalLedgerError):
            self.ledger.set_opening_balances([BalanceSnapshot("btc",D("5"),D("0"))],
                operator_confirmed=True)

    def test_local_order_and_trade_identity_are_persisted(self):
        order = OrderSnapshot("o1","c1","BTCIRT","buy","Done",D("0.1"),D("0.1"),D("0.001"))
        trade = TradeSnapshot("t1","o1","BTCIRT","buy",D("0.1"),D("100"),D("0.001"),1700000000000)
        self.ledger.record_order(order, source="local-order-export")
        self.ledger.record_trade(trade, source="local-fill-export")
        self.assertEqual(self.ledger.orders(), (order,))
        self.assertEqual(self.ledger.trades(), (trade,))


if __name__ == "__main__":
    unittest.main()
