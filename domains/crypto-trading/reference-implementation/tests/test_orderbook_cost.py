import unittest
from decimal import Decimal as D

from sj_trader.market_data import BookLevel, OrderBook
from sj_trader.orderbook_cost import OrderBookCostError, estimate_depth_cost


class OrderBookCostTests(unittest.TestCase):
    def setUp(self):
        self.book = OrderBook(
            "BTCIRT", 10_000, D("100"),
            bids=(BookLevel(D("99"), D("1")), BookLevel(D("98"), D("2"))),
            asks=(BookLevel(D("101"), D("1")), BookLevel(D("102"), D("2"))),
        )

    def test_buy_sweeps_asks_and_computes_vwap_shortfall(self):
        result = estimate_depth_cost(
            self.book, side="buy", base_quantity=D("2"), now_ms=10_500)
        self.assertTrue(result.fully_filled)
        self.assertEqual(result.filled_base_quantity, D("2"))
        self.assertEqual(result.executed_quote_notional, D("203"))
        self.assertEqual(result.volume_weighted_average_price, D("101.5"))
        self.assertEqual(result.reference_mid_price, D("100"))
        self.assertEqual(result.implementation_shortfall_bps, D("150"))
        self.assertEqual(result.unfilled_base_quantity, D("0"))

    def test_sell_sweeps_bids(self):
        result = estimate_depth_cost(
            self.book, side="sell", base_quantity=D("2"), now_ms=10_500)
        self.assertTrue(result.fully_filled)
        self.assertEqual(result.executed_quote_notional, D("197"))
        self.assertEqual(result.volume_weighted_average_price, D("98.5"))
        self.assertEqual(result.implementation_shortfall_bps, D("150"))

    def test_insufficient_depth_is_not_extrapolated(self):
        result = estimate_depth_cost(
            self.book, side="buy", base_quantity=D("5"), now_ms=10_500)
        self.assertFalse(result.fully_filled)
        self.assertEqual(result.filled_base_quantity, D("3"))
        self.assertEqual(result.unfilled_base_quantity, D("2"))
        self.assertEqual(result.executed_quote_notional, D("305"))

    def test_stale_and_future_snapshots_are_rejected(self):
        with self.assertRaises(OrderBookCostError):
            estimate_depth_cost(
                self.book, side="buy", base_quantity=D("1"),
                now_ms=12_001, maximum_age_ms=2_000)
        with self.assertRaises(OrderBookCostError):
            estimate_depth_cost(
                self.book, side="buy", base_quantity=D("1"), now_ms=9_999)

    def test_invalid_quantity_and_side_are_rejected(self):
        for quantity in (D("0"), D("-1"), D("NaN"), 1.0):
            with self.subTest(quantity=quantity):
                with self.assertRaises(OrderBookCostError):
                    estimate_depth_cost(
                        self.book, side="buy", base_quantity=quantity,
                        now_ms=10_500)
        with self.assertRaises(OrderBookCostError):
            estimate_depth_cost(
                self.book, side="hold", base_quantity=D("1"), now_ms=10_500)


if __name__ == "__main__":
    unittest.main()
