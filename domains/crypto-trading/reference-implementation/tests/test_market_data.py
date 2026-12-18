import json
import io
import unittest
import urllib.error
from decimal import Decimal
from unittest.mock import patch

from sj_trader.market_data import (
    MarketDataError, MarketDataRateLimitError, NobitexPublicMarketData,
    _http_get, parse_order_book, parse_trades,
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

    def test_rejects_crossed_or_locked_book(self):
        bad = dict(BOOK, bids=[["101", "1"], ["99", "1"]])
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


class HttpRateLimitTests(unittest.TestCase):
    def test_http_429_extracts_documented_backoff(self):
        error = urllib.error.HTTPError(
            "https://apiv2.nobitex.ir/v2/trades/BTCIRT", 429,
            "Too Many Requests", {}, io.BytesIO(
                b'{"status":"failed","code":"TooManyRequests","backOff":12,"limit":60}'
            )
        )
        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(MarketDataRateLimitError) as caught:
                _http_get("https://apiv2.nobitex.ir/v2/trades/BTCIRT", 8.0)
        self.assertEqual(caught.exception.http_status, 429)
        self.assertEqual(caught.exception.backoff_seconds, 12.0)
        self.assertIn(b'"backOff":12', caught.exception.response_body)

    def test_http_429_malformed_body_keeps_error_and_no_backoff(self):
        error = urllib.error.HTTPError(
            "https://apiv2.nobitex.ir/v2/trades/BTCIRT", 429,
            "Too Many Requests", {}, io.BytesIO(b"not-json")
        )
        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(MarketDataRateLimitError) as caught:
                _http_get("https://apiv2.nobitex.ir/v2/trades/BTCIRT", 8.0)
        self.assertIsNone(caught.exception.backoff_seconds)
        self.assertEqual(caught.exception.response_body, b"not-json")

    def test_invalid_backoff_values_are_not_trusted(self):
        for value in (0, -1, True, "12", None):
            error = urllib.error.HTTPError(
                "https://apiv2.nobitex.ir/v2/trades/BTCIRT", 429,
                "Too Many Requests", {}, io.BytesIO(
                    json.dumps({"backOff": value}).encode()
                )
            )
            with patch("urllib.request.urlopen", side_effect=error):
                with self.assertRaises(MarketDataRateLimitError) as caught:
                    _http_get("https://apiv2.nobitex.ir/v2/trades/BTCIRT", 8.0)
            self.assertIsNone(caught.exception.backoff_seconds)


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

    def test_order_book_payload_returns_exact_response_bytes(self):
        raw = json.dumps(BOOK, separators=(",", ":")).encode()
        calls = []
        def transport(url, timeout):
            calls.append(url)
            return raw
        client = NobitexPublicMarketData(transport=transport)
        self.assertEqual(client.order_book_payload("BTCIRT"), raw)
        self.assertEqual(calls, ["https://apiv2.nobitex.ir/v3/orderbook/BTCIRT"])

    def test_requires_https(self):
        with self.assertRaises(ValueError):
            NobitexPublicMarketData(base_url="http://localhost")


if __name__ == "__main__":
    unittest.main()
