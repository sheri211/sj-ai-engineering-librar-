"""Deterministic BTCIRT order-flow analytics. Advisory only; no order route."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence
from .market_data import OrderBook, PublicTrade

@dataclass(frozen=True)
class OrderFlowReport:
    symbol: str
    observed_at_ms: int
    trade_count: int
    buy_volume: Decimal
    sell_volume: Decimal
    volume_imbalance: Decimal
    trade_vwap: Decimal
    best_level_imbalance: Decimal
    depth_imbalance: Decimal
    microprice: Decimal
    spread_bps: Decimal
    signal: str
    reasons: tuple[str, ...]
    trade_side_semantics_verified: bool = False

class OrderFlowAgent:
    """Summarize aggressor flow and visible depth with strict freshness checks."""
    def __init__(self, *, max_age_ms: int = 15000, depth_levels: int = 5,
                 imbalance_threshold: Decimal | str = "0.20"):
        self.max_age_ms=max_age_ms; self.depth_levels=depth_levels
        self.threshold=Decimal(str(imbalance_threshold))
        self.trade_side_semantics_verified = False
        if max_age_ms <= 0 or not 1 <= depth_levels <= 50 or not 0 < self.threshold < 1:
            raise ValueError("invalid order-flow configuration")

    def analyze(self, book: OrderBook, trades: Sequence[PublicTrade], *, now_ms: int) -> OrderFlowReport:
        if book.symbol != "BTCIRT" or now_ms <= 0:
            raise ValueError("only BTCIRT and a valid observation time are supported")
        if book.last_update_ms > now_ms or now_ms-book.last_update_ms > self.max_age_ms:
            raise ValueError("order book is stale or from the future")
        rows=tuple(trades)
        if not rows or len(rows)>10000:
            raise ValueError("a bounded non-empty recent-trades window is required")
        if any(t.timestamp_ms > now_ms or now_ms-t.timestamp_ms > self.max_age_ms for t in rows):
            raise ValueError("trade window contains stale or future observations")
        if any(t.side not in ("buy","sell") or t.price <= 0 or t.volume < 0 for t in rows):
            raise ValueError("invalid public trade in order-flow window")
        buy=sum((t.volume for t in rows if t.side=="buy"),Decimal(0))
        sell=sum((t.volume for t in rows if t.side=="sell"),Decimal(0))
        total=buy+sell
        imbalance=(buy-sell)/total if total else Decimal(0)
        traded=sum((t.price*t.volume for t in rows),Decimal(0))
        vwap=traded/total if total else Decimal(0)
        n=min(self.depth_levels,len(book.bids),len(book.asks))
        bid_depth=sum((x.quantity for x in book.bids[:n]),Decimal(0))
        ask_depth=sum((x.quantity for x in book.asks[:n]),Decimal(0))
        depth_total=bid_depth+ask_depth
        depth_imbalance=(bid_depth-ask_depth)/depth_total if depth_total else Decimal(0)
        bq,aq=book.bids[0].quantity,book.asks[0].quantity
        best_imbalance=(bq-aq)/(bq+aq) if bq+aq else Decimal(0)
        micro=(book.best_ask*bq+book.best_bid*aq)/(bq+aq) if bq+aq else (book.best_bid+book.best_ask)/2
        reasons=[]
        # Nobitex public trade "type" is retained as a raw exchange category,
        # but its aggressor/maker interpretation is not independently verified.
        # Therefore it must not drive directional pressure or Meta-Agent votes.
        if not self.trade_side_semantics_verified:
            signal="NEUTRAL"
            reasons.append("trade_type_side_semantics_unverified")
        elif imbalance >= self.threshold and depth_imbalance > 0:
            signal="BUY_PRESSURE"; reasons.append("buy_side_trade_flow_and_bid_depth")
        elif imbalance <= -self.threshold and depth_imbalance < 0:
            signal="SELL_PRESSURE"; reasons.append("sell_side_trade_flow_and_ask_depth")
        else:
            signal="NEUTRAL"; reasons.append("flow_and_depth_not_aligned")
        if best_imbalance*imbalance < 0: reasons.append("top_level_depth_conflicts_with_trade_flow")
        return OrderFlowReport("BTCIRT",max([book.last_update_ms]+[t.timestamp_ms for t in rows]),
            len(rows),buy,sell,imbalance,vwap,best_imbalance,depth_imbalance,micro,
            book.spread_bps,signal,tuple(reasons))