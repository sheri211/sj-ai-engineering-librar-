import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from sj_trader.account_ledger import LocalAccountLedger, LocalLedgerError
from sj_trader.reconciliation import BalanceSnapshot, OrderSnapshot, TradeSnapshot
from sj_trader.fill_accounting import FeeAwareFill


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

    def test_atomic_local_export_bundle_import_and_rollback(self):
        fresh_path = Path(self.tmp.name) / "bundle.sqlite3"
        ledger = LocalAccountLedger(fresh_path)
        base = {
            "schema_version":1,"source":"signed_local_trade_export",
            "exported_at_ms":1700000000000,
            "opening_balances":[
                {"currency":"btc","available":"1","locked":"0"},
                {"currency":"rls","available":"100000","locked":"0"}],
            "movements":[
                {"transaction_id":"trade-1","currency":"btc","bucket":"available","delta":"0.1","kind":"spot_buy","source_ref":"trade-1","created_at_ms":1700000000000},
                {"transaction_id":"trade-1","currency":"rls","bucket":"available","delta":"-20000","kind":"spot_buy","source_ref":"trade-1","created_at_ms":1700000000000}],
            "orders":[{"order_id":"o1","client_order_id":"c1","symbol":"BTCIRT","side":"buy","status":"Done","amount":"0.1","filled":"0.1","fee":"0.001"}],
            "trades":[{"trade_id":"t1","order_id":"o1","symbol":"BTCIRT","side":"buy","quantity":"0.1","price":"200000","fee":"0.001","timestamp_ms":1700000000000,
                "fee_currency":"btc","fee_source_ref":"statement-row-1"}]}
        try:
            invalid = {**base, "movements":base["movements"] + [
                {"transaction_id":"overspend","currency":"rls","bucket":"available","delta":"-999999","kind":"debit","source_ref":"bad","created_at_ms":1700000000001}]}
            with self.assertRaises(LocalLedgerError):
                ledger.import_bundle(invalid)
            self.assertFalse(ledger.has_opening_balances)
            result = ledger.import_bundle(base)
            self.assertEqual(result,{"movements":2,"orders":1,"trades":1})
            self.assertEqual(ledger.balances()[0].available,D("1.1"))
            self.assertEqual(ledger.balances()[1].available,D("80000"))
            self.assertEqual(len(ledger.orders()),1)
            self.assertEqual(len(ledger.trades()),1)
            self.assertEqual(ledger.fee_currency("t1"), "btc")
            self.assertEqual(ledger.trades_missing_fee_currency(), ())
        finally:
            ledger.close()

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


    def test_fill_movements_are_verified_against_independent_journal(self):
        fill = FeeAwareFill("journal-fill", "o1", "buy", D("0.2"),
            D("1000"), D("0.001"), "btc", 1700000000000, "local-fill-export")
        self.ledger.post_movement(transaction_id="journal-fill", currency="btc",
            bucket="available", delta="0.199", kind="net_fill_and_fee",
            source_ref="account-statement-btc", created_at_ms=1700000000000)
        self.ledger.post_movement(transaction_id="journal-fill", currency="rls",
            bucket="available", delta="-200", kind="fill_settlement",
            source_ref="account-statement-rls", created_at_ms=1700000000000)
        report = self.ledger.verify_fill_asset_movements(fill)
        self.assertTrue(report.matched)
        self.ledger.post_movement(transaction_id="journal-fill", currency="rls",
            bucket="available", delta="1", kind="incorrect_extra_credit",
            source_ref="account-statement-adjustment", created_at_ms=1700000001000)
        report = self.ledger.verify_fill_asset_movements(fill)
        self.assertFalse(report.matched)

    def test_fee_currency_is_persisted_with_independent_provenance(self):
        trade = TradeSnapshot("fee-t1", "o1", "BTCIRT", "buy",
            D("0.1"), D("200000"), D("0.0001"), 1700000000000)
        self.ledger.record_trade(trade, source="local-fill-export",
            fee_currency="BTC", fee_source_ref="account-statement-row-77",
            fee_recorded_at_ms=1700000001000)
        self.assertEqual(self.ledger.fee_currency("fee-t1"), "btc")
        self.assertEqual(self.ledger.trades_missing_fee_currency(), ())

    def test_nonzero_fee_without_currency_remains_unresolved(self):
        trade = TradeSnapshot("fee-t2", "o1", "BTCIRT", "buy",
            D("0.1"), D("200000"), D("0.0001"), 1700000000000)
        self.ledger.record_trade(trade, source="legacy-export")
        self.assertEqual(self.ledger.fee_currency("fee-t2"), None)
        self.assertEqual(self.ledger.trades_missing_fee_currency(), ("fee-t2",))

    def test_fee_currency_requires_source_and_rejects_conflicting_replay(self):
        trade = TradeSnapshot("fee-t3", "o1", "BTCIRT", "buy",
            D("0.1"), D("200000"), D("0.0001"), 1700000000000)
        with self.assertRaises(LocalLedgerError):
            self.ledger.record_trade(trade, source="export",
                fee_currency="btc", fee_recorded_at_ms=1700000001000)
        self.assertEqual(self.ledger.trades(), ())
        self.ledger.record_trade(trade, source="export", fee_currency="btc",
            fee_source_ref="statement-1", fee_recorded_at_ms=1700000001000)
        with self.assertRaises(LocalLedgerError):
            self.ledger.record_trade(trade, source="export", fee_currency="rls",
                fee_source_ref="statement-2", fee_recorded_at_ms=1700000002000)

    def test_recorded_trade_builds_fee_aware_fill_and_reconciles_statement(self):
        trade = TradeSnapshot("joined-t1", "joined-o1", "BTCIRT", "buy",
            D("0.2"), D("1000"), D("0.001"), 1700000000000)
        self.ledger.record_trade(trade, source="local-fill-export",
            fee_currency="btc", fee_source_ref="statement-fee-row-1",
            fee_recorded_at_ms=1700000001000)
        self.ledger.post_movement(transaction_id="joined-t1", currency="btc",
            bucket="available", delta="0.199", kind="net_fill_fee",
            source_ref="statement-btc-row", created_at_ms=1700000001000)
        self.ledger.post_movement(transaction_id="joined-t1", currency="rls",
            bucket="available", delta="-200", kind="fill_settlement",
            source_ref="statement-rls-row", created_at_ms=1700000001000)
        fill = self.ledger.fee_aware_fill("joined-t1")
        self.assertEqual(fill.fee_currency, "btc")
        self.assertTrue(self.ledger.verify_recorded_trade_asset_movements("joined-t1").matched)

    def test_unresolved_fee_currency_blocks_recorded_fill_reconciliation(self):
        trade = TradeSnapshot("unresolved-t1", "unresolved-o1", "BTCIRT", "buy",
            D("0.2"), D("1000"), D("0.001"), 1700000000000)
        self.ledger.record_trade(trade, source="legacy-export")
        with self.assertRaises(LocalLedgerError):
            self.ledger.verify_recorded_trade_asset_movements("unresolved-t1")

    def test_fee_reconciliation_status_requires_currency_and_statement_movements(self):
        trade = TradeSnapshot("audit-t1", "audit-o1", "BTCIRT", "buy",
            D("0.1"), D("1000"), D("0.001"), 1700000000000)
        self.ledger.record_trade(trade, source="local-fill-export")
        status = self.ledger.fee_reconciliation_status()
        self.assertFalse(status["complete"])
        self.assertEqual(status["unresolved_fee_currency_trade_ids"], ("audit-t1",))
        self.assertFalse(status["exchange_fee_currency_independently_verified"])

        self.ledger.record_trade(trade, source="local-fill-export",
            fee_currency="btc", fee_source_ref="statement-fee-row",
            fee_recorded_at_ms=1700000001000)
        self.ledger.post_movement(transaction_id="audit-t1", currency="btc",
            bucket="available", delta="0.099", kind="net_fill_fee",
            source_ref="statement-btc-row", created_at_ms=1700000001000)
        self.ledger.post_movement(transaction_id="audit-t1", currency="rls",
            bucket="available", delta="-100", kind="fill_settlement",
            source_ref="statement-rls-row", created_at_ms=1700000001000)
        status = self.ledger.fee_reconciliation_status()
        self.assertTrue(status["complete"])
        self.assertEqual(status["checked_fills"], 1)
        self.assertEqual(status["unmatched_asset_movement_trade_ids"], ())

    def test_fee_reconciliation_status_fails_on_mismatched_asset_flow(self):
        trade = TradeSnapshot("audit-t2", "audit-o2", "BTCIRT", "buy",
            D("0.1"), D("1000"), D("0.001"), 1700000000000)
        self.ledger.record_trade(trade, source="local-fill-export",
            fee_currency="btc", fee_source_ref="statement-fee-row",
            fee_recorded_at_ms=1700000001000)
        self.ledger.post_movement(transaction_id="audit-t2", currency="btc",
            bucket="available", delta="0.099", kind="net_fill_fee",
            source_ref="statement-btc-row", created_at_ms=1700000001000)
        self.ledger.post_movement(transaction_id="audit-t2", currency="rls",
            bucket="available", delta="-99", kind="fill_settlement",
            source_ref="statement-rls-row", created_at_ms=1700000001000)
        status = self.ledger.fee_reconciliation_status()
        self.assertFalse(status["complete"])
        self.assertEqual(status["unmatched_asset_movement_trade_ids"], ("audit-t2",))

    def test_zero_fee_fill_still_requires_explicit_currency(self):
        trade = TradeSnapshot("audit-t3", "audit-o3", "BTCIRT", "buy",
            D("0.1"), D("1000"), D("0"), 1700000000000)
        self.ledger.record_trade(trade, source="local-fill-export")
        status = self.ledger.fee_reconciliation_status()
        self.assertFalse(status["complete"])
        self.assertEqual(status["zero_fee_missing_currency_trade_ids"], ("audit-t3",))

if __name__ == "__main__":
    unittest.main()
