"""Snapshot-based order-book microstructure metrics (not signed trade flow)."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from .market_data import OrderBook, parse_order_book, BookLevel


class MicrostructureError(ValueError):
    pass


@dataclass(frozen=True)
class OrderBookMetrics:
    symbol: str
    levels_used: int
    bid_base_depth: Decimal
    ask_base_depth: Decimal
    bid_quote_depth: Decimal
    ask_quote_depth: Decimal
    quote_depth_imbalance: Decimal
    base_depth_imbalance: Decimal
    top_level_quote_imbalance: Decimal
    spread_bps: Decimal
    microprice: Decimal
    microprice_offset_bps: Decimal
    bid_depth_concentration: Decimal
    ask_depth_concentration: Decimal
    source: str = "single_public_orderbook_snapshot"
    signed_trade_flow_measured: bool = False


def _imbalance(bid: Decimal, ask: Decimal) -> Decimal:
    total = bid + ask
    if total <= 0:
        raise MicrostructureError("depth total must be positive")
    return (bid - ask) / total


def analyze_order_book(book: OrderBook, *, top_n: int = 5) -> OrderBookMetrics:
    """Calculate quote/base depth imbalance and microprice for first N levels."""
    if not isinstance(book, OrderBook):
        raise MicrostructureError("book must be a validated OrderBook")
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n < 1 or top_n > 100:
        raise MicrostructureError("top_n must be an integer from 1 to 100")
    bids, asks = book.bids[:top_n], book.asks[:top_n]
    if not bids or not asks:
        raise MicrostructureError("both sides need at least one level")
    bid_base = sum((x.quantity for x in bids), Decimal(0))
    ask_base = sum((x.quantity for x in asks), Decimal(0))
    bid_quote = sum((x.price * x.quantity for x in bids), Decimal(0))
    ask_quote = sum((x.price * x.quantity for x in asks), Decimal(0))
    top_bid_quote, top_ask_quote = bids[0].price * bids[0].quantity, asks[0].price * asks[0].quantity
    best_bid, best_ask = bids[0], asks[0]
    microprice = (best_ask.price * best_bid.quantity + best_bid.price * best_ask.quantity) / (best_bid.quantity + best_ask.quantity)
    midpoint = (best_bid.price + best_ask.price) / Decimal(2)
    spread = (best_ask.price - best_bid.price) / midpoint * Decimal(10000)
    micro_offset = (microprice - midpoint) / midpoint * Decimal(10000)
    return OrderBookMetrics(
        symbol=book.symbol, levels_used=min(top_n, len(bids), len(asks)),
        bid_base_depth=bid_base, ask_base_depth=ask_base,
        bid_quote_depth=bid_quote, ask_quote_depth=ask_quote,
        quote_depth_imbalance=_imbalance(bid_quote, ask_quote),
        base_depth_imbalance=_imbalance(bid_base, ask_base),
        top_level_quote_imbalance=_imbalance(top_bid_quote, top_ask_quote),
        spread_bps=spread, microprice=microprice,
        microprice_offset_bps=micro_offset,
        bid_depth_concentration=top_bid_quote / bid_quote,
        ask_depth_concentration=top_ask_quote / ask_quote,
    )


def analyze_stored_order_book(store: Any, snapshot_id: int, *, top_n: int = 5) -> OrderBookMetrics:
    """Load a persisted snapshot only after raw payload/normalized rows agree."""
    record = store.orderbook_snapshot(snapshot_id)
    if record is None:
        raise MicrostructureError("stored snapshot does not exist")
    metadata = record["metadata"]
    raw = parse_order_book(metadata["symbol"], metadata["raw_payload"])
    levels = record["levels"]
    bids = tuple(BookLevel(Decimal(x["price"]), Decimal(x["quantity"])) for x in levels if x["side"] == "bid")
    asks = tuple(BookLevel(Decimal(x["price"]), Decimal(x["quantity"])) for x in levels if x["side"] == "ask")
    if bids != raw.bids or asks != raw.asks:
        raise MicrostructureError("normalized depth differs from retained raw payload")
    if int(metadata["exchange_update_ms"]) != raw.last_update_ms:
        raise MicrostructureError("stored exchange timestamp differs from raw payload")
    return analyze_order_book(OrderBook(raw.symbol, raw.last_update_ms, raw.last_trade_price, bids, asks), top_n=top_n)
