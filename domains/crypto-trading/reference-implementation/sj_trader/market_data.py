"""Read-only Nobitex public market-data adapter; never submits orders."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Callable, Any


BASE_URL = "https://apiv2.nobitex.ir"
_SYMBOL = re.compile(r"^[A-Z0-9]{2,20}$")


class MarketDataError(RuntimeError):
    """Raised when transport or exchange payload validation fails."""


class MarketDataRateLimitError(MarketDataError):
    """HTTP 429 from Nobitex, including its documented backOff when valid."""

    def __init__(self, message: str, *, backoff_seconds: float | None,
                 response_body: bytes, http_status: int = 429) -> None:
        super().__init__(message)
        self.http_status = http_status
        self.backoff_seconds = backoff_seconds
        self.response_body = response_body


def _parse_backoff(body: bytes) -> float | None:
    try:
        data = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    value = data.get("backOff")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        seconds = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if seconds <= 0 or seconds != seconds or seconds == float("inf"):
        return None
    return seconds


def _decimal(value: Any, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise MarketDataError(f"{field} must be a decimal string or integer")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise MarketDataError(f"{field} is not a valid decimal") from exc
    if not result.is_finite() or result <= 0:
        raise MarketDataError(f"{field} must be finite and positive")
    return result


@dataclass(frozen=True)
class BookLevel:
    price: Decimal
    quantity: Decimal


@dataclass(frozen=True)
class OrderBook:
    symbol: str
    last_update_ms: int
    last_trade_price: Decimal
    bids: tuple[BookLevel, ...]
    asks: tuple[BookLevel, ...]

    @property
    def best_bid(self) -> Decimal:
        return self.bids[0].price

    @property
    def best_ask(self) -> Decimal:
        return self.asks[0].price

    @property
    def spread_bps(self) -> Decimal:
        midpoint = (self.best_bid + self.best_ask) / Decimal("2")
        return (self.best_ask - self.best_bid) / midpoint * Decimal("10000")


@dataclass(frozen=True)
class PublicTrade:
    timestamp_ms: int
    price: Decimal
    volume: Decimal
    side: str


Transport = Callable[[str, float], bytes]


def _http_get(url: str, timeout: float) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "SJTrader/0.1 read-only"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise MarketDataError(f"unexpected HTTP status: {response.status}")
            return response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read()
        if exc.code == 429:
            raise MarketDataRateLimitError(
                "Nobitex rate limit reached (HTTP 429)",
                backoff_seconds=_parse_backoff(body),
                response_body=body,
                http_status=exc.code,
            ) from exc
        raise MarketDataError(f"Nobitex returned HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise MarketDataError("Nobitex public market-data request failed") from exc


def _levels(value: Any, field: str) -> tuple[BookLevel, ...]:
    if not isinstance(value, list) or not value:
        raise MarketDataError(f"{field} must be a non-empty array")
    result: list[BookLevel] = []
    for index, row in enumerate(value):
        if not isinstance(row, list) or len(row) != 2:
            raise MarketDataError(f"{field}[{index}] must contain price and quantity")
        result.append(BookLevel(_decimal(row[0], f"{field}[{index}].price"),
                                _decimal(row[1], f"{field}[{index}].quantity")))
    return tuple(result)


def parse_order_book(symbol: str, payload: bytes | str | dict[str, Any]) -> OrderBook:
    if not _SYMBOL.fullmatch(symbol):
        raise MarketDataError("invalid market symbol")
    try:
        data = payload if isinstance(payload, dict) else json.loads(payload)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
        raise MarketDataError("invalid JSON order-book response") from exc
    if not isinstance(data, dict) or data.get("status") != "ok":
        raise MarketDataError("exchange did not return status=ok")
    update = data.get("lastUpdate")
    if isinstance(update, bool) or not isinstance(update, int) or update <= 0:
        raise MarketDataError("lastUpdate must be a positive Unix-millisecond integer")
    bids = _levels(data.get("bids"), "bids")
    asks = _levels(data.get("asks"), "asks")
    if any(bids[i].price < bids[i + 1].price for i in range(len(bids) - 1)):
        raise MarketDataError("bids are not sorted from highest to lowest")
    if any(asks[i].price > asks[i + 1].price for i in range(len(asks) - 1)):
        raise MarketDataError("asks are not sorted from lowest to highest")
    if bids[0].price >= asks[0].price:
        raise MarketDataError("order book is crossed or locked")
    return OrderBook(symbol, update, _decimal(data.get("lastTradePrice"), "lastTradePrice"), bids, asks)


def parse_trades(payload: bytes | str | dict[str, Any]) -> tuple[PublicTrade, ...]:
    try:
        data = payload if isinstance(payload, dict) else json.loads(payload)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
        raise MarketDataError("invalid JSON trades response") from exc
    if not isinstance(data, dict) or data.get("status") != "ok":
        raise MarketDataError("exchange did not return status=ok")
    rows = data.get("trades")
    if not isinstance(rows, list):
        raise MarketDataError("trades must be an array")
    parsed: list[PublicTrade] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise MarketDataError(f"trades[{index}] must be an object")
        timestamp = row.get("time")
        if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp <= 0:
            raise MarketDataError(f"trades[{index}].time must be a positive integer")
        side = row.get("type")
        if side not in {"buy", "sell"}:
            raise MarketDataError(f"trades[{index}].type must be buy or sell")
        volume_value = row.get("volume")
        if isinstance(volume_value, bool) or not isinstance(volume_value, (str, int)):
            raise MarketDataError(f"trades[{index}].volume must be a decimal string or integer")
        try:
            volume = Decimal(str(volume_value))
        except (InvalidOperation, ValueError) as exc:
            raise MarketDataError(f"trades[{index}].volume is invalid") from exc
        if not volume.is_finite() or volume < 0:
            raise MarketDataError(f"trades[{index}].volume must be finite and non-negative")
        parsed.append(PublicTrade(timestamp, _decimal(row.get("price"), f"trades[{index}].price"), volume, side))
    return tuple(parsed)


class NobitexPublicMarketData:
    """Small read-only client. Inject transport in tests; no auth or trading methods."""

    def __init__(self, base_url: str = BASE_URL, timeout: float = 8.0,
                 transport: Transport = _http_get) -> None:
        if not base_url.startswith("https://"):
            raise ValueError("base_url must use HTTPS")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._transport = transport

    def order_book_payload(self, symbol: str) -> bytes:
        """Return the exact raw documented public order-book response."""
        if not _SYMBOL.fullmatch(symbol):
            raise MarketDataError("invalid market symbol")
        return self._transport(f"{self._base_url}/v3/orderbook/{symbol}", self._timeout)

    def order_book(self, symbol: str) -> OrderBook:
        return parse_order_book(symbol, self.order_book_payload(symbol))

    def recent_trades_payload(self, symbol: str) -> bytes:
        """Return the raw documented public trades response for audit/storage."""
        if not _SYMBOL.fullmatch(symbol):
            raise MarketDataError("invalid market symbol")
        return self._transport(f"{self._base_url}/v2/trades/{symbol}", self._timeout)

    def recent_trades(self, symbol: str) -> tuple[PublicTrade, ...]:
        return parse_trades(self.recent_trades_payload(symbol))
