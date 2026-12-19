import unittest
from decimal import Decimal as D

from sj_trader.fill_accounting import (
    AssetDelta, FeeAwareFill, FillAccountingError,
    expected_fill_deltas, verify_fill_movements,
)


def fill(side="buy", fee_currency="btc", fee="0.001"):
    return FeeAwareFill("t-1", "o-1", side, D("0.2"), D("1000000000"),
                        D(fee), fee_currency, 1700000000000, "independent-fill-export")


class FeeAwareFillTests(unittest.TestCase):
    def test_buy_fee_in_base_asset_is_net_debited(self):
        rows = expected_fill_deltas(fill("buy", "btc", "0.001"))
        self.assertEqual({x.currency: x.delta for x in rows},
                         {"btc": D("0.199"), "rls": D("-200000000.0")})

    def test_sell_fee_in_quote_asset_is_net_debited(self):
        rows = expected_fill_deltas(fill("sell", "rls", "1000"))
        self.assertEqual({x.currency: x.delta for x in rows},
                         {"btc": D("-0.2"), "rls": D("199999000.0")})

    def test_third_asset_fee_is_separate_debit(self):
        rows = expected_fill_deltas(fill("buy", "usdt", "0.25"))
        self.assertEqual({x.currency: x.delta for x in rows},
                         {"btc": D("0.2"), "rls": D("-200000000.0"), "usdt": D("-0.25")})

    def test_missing_fee_currency_is_rejected_not_guessed(self):
        with self.assertRaises(FillAccountingError):
            FeeAwareFill("t", "o", "buy", D("1"), D("10"), D("0.1"),
                         "", 1700000000000, "source")

    def test_missing_fee_movement_detected(self):
        f = fill("buy", "btc", "0.001")
        observed = (AssetDelta("btc", D("0.2"), "trade_credit"),
                    AssetDelta("rls", D("-200000000"), "trade_debit"))
        result = verify_fill_movements(f, observed)
        self.assertFalse(result.matched)
        self.assertTrue(any("btc" in item for item in result.discrepancies))

    def test_exact_asset_movements_match_and_tolerance_is_explicit(self):
        f = fill("buy", "usdt", "0.25")
        result = verify_fill_movements(f, expected_fill_deltas(f))
        self.assertTrue(result.matched)
        with self.assertRaises(FillAccountingError):
            verify_fill_movements(f, (), tolerance=D("-0.01"))


if __name__ == "__main__":
    unittest.main()
