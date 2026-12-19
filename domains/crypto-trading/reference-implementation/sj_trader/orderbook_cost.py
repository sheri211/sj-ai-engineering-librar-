"""Depth-aware execution-cost estimates from timestamped Nobitex book snapshots.

This is a snapshot sweep simulator, not a historical order-book replay. It never
claims that displayed liquidity would remain available for a live order.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from .market_data import BookLevel, OrderBook, parse_order_book


class OrderBookCostError(ValueError):
    """Invalid side, quantity, or snapshot timing."""


@dataclass(frozen=True)
class DepthCostEstimate:
    symbol: str
    side: Literal["buy", "sell"]
    requested_base_quantity: Decimal
    filled_base_quantity: Decimal
    unfilled_base_quantity: Decimal
    reference_mid_price: Decimal
    best_executable_price: Decimal
    volume_weighted_average_price: Decimal | None
    executed_quote_notional: Decimal
    implementation_shortfall_bps: Decimal | None
    snapshot_age_ms: int
    fully_filled: bool


def estimate_depth_cost(
    book: OrderBook,
    *,
    side: Literal["buy", "sell"],
    base_quantity: Decimal,
    now_ms: int,
    maximum_age_ms: int = 2_000,
) -> DepthCostEstimate:
    """Sweep visible asks for buys or bids for sells and report VWAP vs midpoint.

    A partially filled request is explicitly marked and its unfilled quantity is
    never priced at an invented level. For sells, shortfall is positive when the
    achieved VWAP is below midpoint; for buys, positive when above midpoint.
    """
    if side not in ("buy", "sell"):
        raise OrderBookCostError("side must be buy or sell")
    if not isinstance(base_quantity, Decimal) or not base_quantity.is_finite() or base_quantity <= 0:
        raise OrderBookCostError("base_quantity must be a finite positive Decimal")
    if isinstance(now_ms, bool) or not isinstance(now_ms, int) or now_ms <= 0:
        raise OrderBookCostError("now_ms must be a positive integer")
    if isinstance(maximum_age_ms, bool) or not isinstance(maximum_age_ms, int) or maximum_age_ms < 0:
        raise OrderBookCostError("maximum_age_ms must be a non-negative integer")
    age = now_ms - book.last_update_ms
    if age < 0:
        raise OrderBookCostError("order-book snapshot timestamp is in the future")
    if age > maximum_age_ms:
        raise OrderBookCostError("order-book snapshot is stale")

    levels = book.asks if side == "buy" else book.bids
    remaining = base_quantity
    filled = Decimal(0)
    quote = Decimal(0)
    for level in levels:
        take = min(remaining, level.quantity)
        if take > 0:
            filled += take
            quote += take * level.price
            remaining -= take
        if remaining == 0:
            break

    vwap = quote / filled if filled > 0 else None
    midpoint = (book.best_bid + book.best_ask) / Decimal(2)
    if vwap is None:
        shortfall = None
    elif side == "buy":
        shortfall = (vwap - midpoint) / midpoint * Decimal(10_000)
    else:
        shortfall = (midpoint - vwap) / midpoint * Decimal(10_000)

    return DepthCostEstimate(
        symbol=book.symbol,
        side=side,
        requested_base_quantity=base_quantity,
        filled_base_quantity=filled,
        unfilled_base_quantity=remaining,
        reference_mid_price=midpoint,
        best_executable_price=levels[0].price,
        volume_weighted_average_price=vwap,
        executed_quote_notional=quote,
        implementation_shortfall_bps=shortfall,
        snapshot_age_ms=age,
        fully_filled=remaining == 0,
    )



def estimate_stored_snapshot_cost(
    store,
    snapshot_id: int,
    *,
    side: Literal["buy", "sell"],
    base_quantity: Decimal,
    now_ms: int,
    maximum_age_ms: int = 2_000,
) -> DepthCostEstimate:
    """Estimate cost from a persisted snapshot after checking raw/normalized integrity."""
    record = store.orderbook_snapshot(snapshot_id)
    if record is None:
        raise OrderBookCostError("stored order-book snapshot does not exist")
    metadata = record["metadata"]
    raw_book = parse_order_book(metadata["symbol"], metadata["raw_payload"])
    bid_rows = [row for row in record["levels"] if row["side"] == "bid"]
    ask_rows = [row for row in record["levels"] if row["side"] == "ask"]
    bids = tuple(BookLevel(Decimal(row["price"]), Decimal(row["quantity"]))
                 for row in bid_rows)
    asks = tuple(BookLevel(Decimal(row["price"]), Decimal(row["quantity"]))
                 for row in ask_rows)
    if bids != raw_book.bids or asks != raw_book.asks:
        raise OrderBookCostError("stored depth levels do not match the retained raw payload")
    if int(metadata["exchange_update_ms"]) != raw_book.last_update_ms:
        raise OrderBookCostError("stored exchange timestamp does not match raw payload")
    book = OrderBook(
        raw_book.symbol, raw_book.last_update_ms, raw_book.last_trade_price,
        bids, asks,
    )
    return estimate_depth_cost(
        book, side=side, base_quantity=base_quantity,
        now_ms=now_ms, maximum_age_ms=maximum_age_ms,
    )
