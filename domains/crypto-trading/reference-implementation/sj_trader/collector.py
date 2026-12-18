"""Conservative read-only polling collector for Nobitex BTCIRT recent trades."""
from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from typing import Callable

from .market_data import (
    MarketDataError, MarketDataRateLimitError,
    NobitexPublicMarketData, parse_trades,
)
from .data_quality import TradeQualityReport, inspect_trades
from .storage import NobitexMarketStore, IngestResult

MIN_POLL_INTERVAL_SECONDS = 2.0  # 30/min, below the documented 60/min ceiling.


class CollectorError(RuntimeError):
    pass


@dataclass(frozen=True)
class CollectionOutcome:
    symbol: str
    received_at_ms: int
    trade_count: int
    ingestion: IngestResult
    quality: TradeQualityReport


class NobitexTradeCollector:
    """Persist raw + parsed public trades; does not merge overlapping batches.

    The official endpoint is GET /v2/trades/{SYMBOL}. The documented ceiling
    is 60 calls/minute; this collector enforces >=2s between calls in one
    process. This is not a distributed/global rate limiter.
    """
    def __init__(
        self,
        client: NobitexPublicMarketData,
        store: NobitexMarketStore,
        *,
        symbol: str = "BTCIRT",
        poll_interval_seconds: float = 2.5,
        clock: Callable[[], float] = time.time,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        max_trade_age_ms: int = 120_000,
        future_tolerance_ms: int = 5_000,
    ) -> None:
        if symbol != "BTCIRT":
            raise ValueError("initial SJ Trader collector scope is BTCIRT only")
        if poll_interval_seconds < MIN_POLL_INTERVAL_SECONDS:
            raise ValueError("poll interval must be at least 2 seconds")
        if max_trade_age_ms < 0 or future_tolerance_ms < 0:
            raise ValueError("trade freshness thresholds must be non-negative")
        self.client=client
        self.store=store
        self.symbol=symbol
        self.poll_interval_seconds=poll_interval_seconds
        self.max_trade_age_ms=max_trade_age_ms
        self.future_tolerance_ms=future_tolerance_ms
        self._clock=clock
        self._monotonic=monotonic
        self._sleep=sleep
        self._last_request_monotonic: float | None=None
        self._stop=threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def collect_once(self) -> CollectionOutcome:
        now=self._monotonic()
        if self._last_request_monotonic is not None:
            wait=self.poll_interval_seconds-(now-self._last_request_monotonic)
            if wait > 0:
                self._sleep(wait)
        # Set before the request so failed requests are rate-limited too.
        self._last_request_monotonic=self._monotonic()
        started_ms=int(self._clock()*1000)
        run_id=self.store.record_ingestion_start(
            "/v2/trades/BTCIRT",self.symbol,started_at_ms=started_ms
        )
        try:
            raw=self.client.recent_trades_payload(self.symbol)
            trades=parse_trades(raw)
            received_ms=int(self._clock()*1000)
            quality=inspect_trades(
                trades,
                received_at_ms=received_ms,
                max_age_ms=self.max_trade_age_ms,
                future_tolerance_ms=self.future_tolerance_ms,
            )
            if not quality.is_acceptable:
                codes=", ".join(issue.code for issue in quality.issues
                                if issue.severity == "error")
                raise CollectorError(
                    f"trade batch rejected by data-quality gate: {codes}"
                )
            result=self.store.store_trade_batch(
                endpoint="/v2/trades/BTCIRT",
                symbol=self.symbol,
                raw_payload=raw,
                trades=trades,
                received_at_ms=received_ms,
            )
            self.store.finish_ingestion(
                run_id,success=True,completed_at_ms=received_ms
            )
            return CollectionOutcome(
                self.symbol,received_ms,len(trades),result,quality
            )
        except Exception as exc:
            self.store.finish_ingestion(
                run_id,success=False,error_code=type(exc).__name__,
                completed_at_ms=int(self._clock()*1000)
            )
            if isinstance(exc, (MarketDataError, CollectorError)):
                raise
            raise CollectorError("Nobitex market-data collection failed") from exc

    def run_forever(self) -> None:
        """Run until stop() is called; failures back off and never spin."""
        consecutive_failures=0
        while not self._stop.is_set():
            try:
                self.collect_once()
                consecutive_failures=0
            except MarketDataRateLimitError as exc:
                # Nobitex explicitly requires waiting for backOff before retrying.
                # If its body is malformed/missing, use a conservative 30s pause.
                cooldown = max(1.0, exc.backoff_seconds or 30.0)
                self._stop.wait(cooldown)
                consecutive_failures = 0
                # Do not apply a second poll-interval wait after server backOff.
                continue
            except MarketDataError:
                consecutive_failures=min(consecutive_failures+1,6)
            except CollectorError:
                consecutive_failures=min(consecutive_failures+1,6)
            if consecutive_failures:
                # Conservative exponential cooldown, capped at 60 seconds.
                cooldown=min(2 ** consecutive_failures,60)
                self._stop.wait(cooldown)
            else:
                self._stop.wait(self.poll_interval_seconds)
