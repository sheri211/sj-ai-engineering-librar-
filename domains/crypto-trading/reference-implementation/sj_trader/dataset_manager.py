"""Resumable, provenance-preserving BTCIRT historical OHLC downloads."""
from __future__ import annotations

import time
from dataclasses import dataclass
from .historical_data import NobitexHistoricalCandleClient, RESOLUTIONS
from .candles import AggregatedCandle


@dataclass(frozen=True)
class DatasetDownloadProgress:
    job_key: str
    next_page: int
    pages_this_run: int
    candles_this_run: int
    completed: bool
    manifest_id: int | None
    completeness: str | None


class HistoricalDatasetManager:
    def __init__(self, store, client=None, clock_ms=lambda: int(time.time()*1000)):
        self.store = store
        self.client = client or NobitexHistoricalCandleClient()
        self.clock_ms = clock_ms

    @staticmethod
    def job_key(resolution: str, from_seconds: int, to_seconds: int) -> str:
        if resolution not in RESOLUTIONS or from_seconds <= 0 or to_seconds <= from_seconds:
            raise ValueError("invalid BTCIRT historical range")
        return f"nobitex:BTCIRT:{resolution}:{from_seconds}:{to_seconds}"

    def download(self, *, resolution: str, from_seconds: int, to_seconds: int,
                 max_pages_this_run: int = 20) -> DatasetDownloadProgress:
        if isinstance(max_pages_this_run, bool) or not 1 <= max_pages_this_run <= 1000:
            raise ValueError("max_pages_this_run must be between 1 and 1000")
        key = self.job_key(resolution, from_seconds, to_seconds)
        state = self.store.load_historical_job(key)
        if state and (state["resolution"] != resolution
                      or state["from_seconds"] != from_seconds
                      or state["to_seconds"] != to_seconds):
            raise RuntimeError("persisted download job parameters do not match")
        page = int(state["next_page"]) if state and state["status"] != "completed" else 1
        self.store.save_historical_job(
            job_key=key, symbol="BTCIRT", resolution=resolution,
            from_seconds=from_seconds, to_seconds=to_seconds,
            next_page=page, status="running", updated_at_ms=self.clock_ms())
        pages = count = 0
        complete = False
        manifest_id = None
        manifest = None
        interval = RESOLUTIONS[resolution]
        try:
            while pages < max_pages_this_run:
                raw, candles = self.client.fetch_page(
                    symbol="BTCIRT", resolution=resolution,
                    from_seconds=from_seconds, to_seconds=to_seconds, page=page)
                received = self.clock_ms()
                batch = self.store.store_raw_market_payload(
                    endpoint="/market/udf/history", symbol="BTCIRT",
                    raw_payload=raw, received_at_ms=received)
                bars = tuple(AggregatedCandle(
                    candle, interval, 0,
                    candle.timestamp_ms + interval <= received
                ) for candle in candles)
                self.store.store_candles("BTCIRT", bars, source_batch_id=batch.batch_id)
                pages += 1
                count += len(candles)
                page += 1
                self.store.save_historical_job(
                    job_key=key, symbol="BTCIRT", resolution=resolution,
                    from_seconds=from_seconds, to_seconds=to_seconds,
                    next_page=page, status="running", updated_at_ms=self.clock_ms())
                if len(candles) < 500:
                    complete = True
                    break
            if complete:
                manifest = self.store.build_dataset_manifest_from_store(
                    symbol="BTCIRT", interval_ms=interval,
                    requested_start_ms=from_seconds*1000,
                    requested_end_ms=to_seconds*1000,
                    generated_at_ms=self.clock_ms(),
                    source_endpoint="/market/udf/history")
                manifest_id = self.store.save_dataset_manifest(manifest)
                self.store.save_historical_job(
                    job_key=key, symbol="BTCIRT", resolution=resolution,
                    from_seconds=from_seconds, to_seconds=to_seconds,
                    next_page=page, status="completed", updated_at_ms=self.clock_ms())
            return DatasetDownloadProgress(
                key, page, pages, count, complete, manifest_id,
                manifest.completeness if manifest else None)
        except Exception as exc:
            self.store.save_historical_job(
                job_key=key, symbol="BTCIRT", resolution=resolution,
                from_seconds=from_seconds, to_seconds=to_seconds,
                next_page=page, status="failed", updated_at_ms=self.clock_ms(),
                error_code=type(exc).__name__)
            raise
