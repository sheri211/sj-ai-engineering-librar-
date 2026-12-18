import json
import unittest
from decimal import Decimal

from sj_trader.market_data import (
    MarketDataError, NobitexPublicMarketData, parse_order_book, parse_trades,
)


BOOK = {
    "status": "ok",
    "lastUpdate": 1766000000000,
    "lastTradePrice": "100",
    "bids": [["99", "2"], ["98", "3"]],
    "asks": [["101", "1"], ["102", "4"]],
}


class OrderBookParsingTests(unittest.TestCase):
    def test_parses_decimal_strings_without_float(self):
        book = parse_order_book("BTCIRT", BOOK)
        self.assertEqual(book.best_bid, Decimal("99"))
        self.assertEqual(book.best_ask, Decimal("101"))
        self.assertEqual(book.spread_bps, Decimal("20000") / Decimal("100"))

    def test_rejects_bad_status(self):
        with self.assertRaises(MarketDataError):
            parse_order_book("BTCIRT", {"status": "error"})

    def test_rejects_invalid_symbol(self):
        with self.assertRaises(MarketDataError):
            parse_order_book("../BTC", BOOK)

    def test_rejects_unsorted_bids(self):
        bad = dict(BOOK, bids=[["98", "1"], ["99", "1"]])
        with self.assertRaises(MarketDataError):
            parse_order_book("BTCIRT", bad)

    def test_rejects_zero_or_nonfinite_price(self):
        bad = dict(BOOK, lastTradePrice="NaN")
        with self.assertRaises(MarketDataError):
            parse_order_book("BTCIRT", bad)

    def test_rejects_empty_sides(self):
        bad = dict(BOOK, asks=[])
        with self.assertRaises(MarketDataError):
            parse_order_book("BTCIRT", bad)


class TradesParsingTests(unittest.TestCase):
    def test_parses_trade_rows(self):
        trades = parse_trades({
            "status": "ok",
            "trades": [{"time": 1766000000000, "price": "100.25", "volume": "0.01", "type": "buy"}],
        })
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].price, Decimal("100.25"))
        self.assertEqual(trades[0].side, "buy")

    def test_rejects_unknown_side(self):
        with self.assertRaises(MarketDataError):
            parse_trades({"status": "ok", "trades": [
                {"time": 1766000000000, "price": "100", "volume": "1", "type": "hold"}]})

    def test_rejects_negative_volume(self):
        with self.assertRaises(MarketDataError):
            parse_trades({"status": "ok", "trades": [
                {"time": 1766000000000, "price": "100", "volume": "-1", "type": "buy"}]})


class ReadOnlyClientTests(unittest.TestCase):
    def test_requests_only_documented_public_get_paths(self):
        calls = []
        def transport(url, timeout):
            calls.append((url, timeout))
            return json.dumps(BOOK).encode()
        client = NobitexPublicMarketData(transport=transport)
        client.order_book("BTCIRT")
        self.assertEqual(calls[0][0], "https://apiv2.nobitex.ir/v3/orderbook/BTCIRT")
        self.assertEqual(calls[0][1], 8.0)

    def test_requires_https(self):
        with self.assertRaises(ValueError):
            NobitexPublicMarketData(base_url="http://localhost")


if __name__ == "__main__":
    unittest.main()
