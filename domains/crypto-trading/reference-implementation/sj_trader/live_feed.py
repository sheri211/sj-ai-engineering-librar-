"""Read-only BTCIRT recent-trade poller with durable raw provenance.

This module only calls Nobitex public market-data endpoints. It never authenticates
and has no order/account methods.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from .market_data import NobitexPublicMarketData, PublicTrade
from .storage import NobitexMarketStore, IngestResult


@dataclass(frozen=True)
class LivePollResult:
    trades: tuple[PublicTrade, ...]
    ingestion: IngestResult
    received_at_ms: int


class NobitexLiveTradeFeed:
    def __init__(
        self,
        store: NobitexMarketStore,
        *,
        client: NobitexPublicMarketData | None = None,
        clock_ms: Callable[[], int] = lambda: int(time.time() * 1000),
        min_interval_seconds: float = 2.0,
    ) -> None:
        if min_interval_seconds < 1.0:
            raise ValueError("poll interval must be at least one second")
        self.store = store
        self.client = client or NobitexPublicMarketData(timeout=8.0)
        self.clock_ms = clock_ms
        self.min_interval_seconds = min_interval_seconds
        self._last_poll_monotonic: float | None = None

    def poll_once(self) -> LivePollResult:
        now_mono = time.monotonic()
        if self._last_poll_monotonic is not None:
            elapsed = now_mono - self._last_poll_monotonic
            if elapsed < self.min_interval_seconds:
                raise RuntimeError("live feed rate guard: poll interval has not elapsed")
        # Record the attempt time before network I/O, including failed attempts.
        self._last_poll_monotonic = now_mono
        raw = self.client.recent_trades_payload("BTCIRT")
        trades = self.client.recent_trades("BTCIRT")
        received = self.clock_ms()
        if received <= 0:
            raise RuntimeError("local receive clock is invalid")
        ingestion = self.store.store_trade_batch(
            endpoint="/v2/trades/BTCIRT",
            symbol="BTCIRT",
            raw_payload=raw,
            trades=trades,
            received_at_ms=received,
            exchange_watermark_ms=max((x.timestamp_ms for x in trades), default=None),
        )
        return LivePollResult(trades, ingestion, received)
