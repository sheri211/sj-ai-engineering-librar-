import unittest
from decimal import Decimal as D
from types import SimpleNamespace

from sj_trader.account_sync import (
    AccountSyncError, parse_remote_balances, parse_remote_orders,
    parse_remote_trades, reconcile_account_snapshot,
)
from sj_trader.reconciliation import BalanceSnapshot


class AccountSyncTests(unittest.TestCase):
    def test_normalizes_only_btc_and_irt_wallets(self):
        rows = (
            {"currency":"btc","balance":"0.6","activeBalance":"0.5","blockedBalance":"0.1"},
            {"currency":"rls","balance":"1000","activeBalance":"1000","blockedBalance":"0"},
            {"currency":"eth","balance":"2","activeBalance":"2","blockedBalance":"0"},
        )
        balances = parse_remote_balances(rows)
        self.assertEqual([x.currency for x in balances], ["btc", "rls"])
        self.assertEqual(balances[0].available, D("0.5"))
        self.assertEqual(balances[0].locked, D("0.1"))

    def test_order_and_trade_records_require_stable_ids_and_fees(self):
        orders = parse_remote_orders(({
            "id":123,"type":"buy","status":"Done","amount":"0.1",
            "matchedAmount":"0.1","fee":"0.0001"
        },))
        self.assertEqual(orders[0].order_id, "123")
        trades = parse_remote_trades(({
            "id":456,"orderId":123,"type":"buy","amount":"0.1",
            "price":"100","fee":"0.0001","timestamp":"2023-11-14T22:13:20.000000+00:00"
        },))
        self.assertEqual(trades[0].order_id, "123")

    def test_rejects_missing_fee_instead_of_assuming_zero(self):
        with self.assertRaises(AccountSyncError):
            parse_remote_orders(({
                "id":1,"type":"buy","status":"Done","amount":"1",
                "matchedAmount":"1"
            },))

    def test_empty_local_order_and_trade_journals_are_marked_unverified(self):
        snapshot = SimpleNamespace(
            observed_at_ms=1700000000000,
            wallets=({"currency":"btc","activeBalance":"0.5","blockedBalance":"0"},),
            orders=({"id":1,"type":"buy","status":"Done","amount":"0.1",
                     "matchedAmount":"0.1","fee":"0.001"},),
            recent_trades=({"id":2,"orderId":1,"type":"buy","amount":"0.1",
                            "price":"100","fee":"0.001","timestamp":"2023-11-14T22:13:20+00:00"},),
        )
        report = reconcile_account_snapshot(snapshot,
            local_balances=[BalanceSnapshot("btc",D("0.5"),D("0"))],
            local_orders=(), local_trades=())
        self.assertTrue(report.consistent)
        self.assertEqual(report.checked_balances,1)
        self.assertEqual(report.checked_orders,0)
        self.assertEqual(report.checked_trades,0)

    def test_old_local_trades_outside_exchange_three_day_window_are_not_compared(self):
        snapshot = SimpleNamespace(
            observed_at_ms=1700000000000,
            wallets=({"currency":"btc","activeBalance":"0.5","blockedBalance":"0"},),
            orders=(),
            recent_trades=({"id":2,"orderId":1,"type":"buy","amount":"0.1",
                            "price":"100","fee":"0.001","timestamp":"2023-11-14T22:13:20+00:00"},),
        )
        old_trade = parse_remote_trades(({
            "id":9,"orderId":8,"type":"buy","amount":"0.1","price":"100",
            "fee":"0.001","timestamp":"2020-01-01T00:00:00+00:00"
        },))
        report = reconcile_account_snapshot(snapshot,
            local_balances=[BalanceSnapshot("btc",D("0.5"),D("0"))],
            local_orders=(), local_trades=old_trade)
        self.assertTrue(report.consistent)
        self.assertEqual(report.checked_trades,0)

    def test_reconcile_account_snapshot_uses_all_three_ledgers(self):
        snapshot = SimpleNamespace(
            observed_at_ms=1700000000000,
            wallets=({"currency":"btc","balance":"0.5","activeBalance":"0.5","blockedBalance":"0"},),
            orders=({"id":1,"type":"buy","status":"Done","amount":"0.1",
                     "matchedAmount":"0.1","fee":"0.001"},),
            recent_trades=({"id":2,"orderId":1,"type":"buy","amount":"0.1",
                            "price":"100","fee":"0.001","timestamp":"2023-11-14T22:13:20.000000+00:00"},),
        )
        report = reconcile_account_snapshot(
            snapshot,
            local_balances=[BalanceSnapshot("btc",D("0.5"),D("0"))],
            local_orders=parse_remote_orders(snapshot.orders),
            local_trades=parse_remote_trades(snapshot.recent_trades),
        )
        self.assertTrue(report.consistent)
        self.assertEqual(report.checked_trades,1)


if __name__ == "__main__":
    unittest.main()
