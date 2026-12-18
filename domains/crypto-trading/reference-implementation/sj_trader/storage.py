"""Local SQLite persistence for Nobitex market-data research (no credentials/orders)."""
from __future__ import annotations
import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Iterable
from .market_data import PublicTrade
from .candles import AggregatedCandle

SCHEMA_VERSION = 1

class StoreError(RuntimeError):
    pass

@dataclass(frozen=True)
class IngestResult:
    batch_id: int
    inserted: bool
    trade_rows: int
    payload_sha256: str

class NobitexMarketStore:
    """SQLite store. Decimal values are TEXT; raw payloads are retained verbatim.

    Exact payload replay is idempotent by (venue, endpoint, symbol, SHA-256).
    Overlapping-but-not-identical trade windows are deliberately NOT deduplicated:
    the current public trade model has no stable trade identifier.
    """
    def __init__(self, path: str | Path):
        self.path=str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn=sqlite3.connect(self.path, isolation_level=None, timeout=10)
        self._conn.row_factory=sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA busy_timeout=10000")
        self._migrate()

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def _migrate(self):
        self._conn.execute("CREATE TABLE IF NOT EXISTS schema_meta (id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL)")
        row=self._conn.execute("SELECT version FROM schema_meta WHERE id=1").fetchone()
        if row is None:
            self._conn.execute("INSERT INTO schema_meta(id,version) VALUES(1,0)")
            version=0
        else:
            version=row["version"]
        if version > SCHEMA_VERSION:
            raise StoreError("database schema is newer than this application")
        if version < 1:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._conn.executescript("""
                CREATE TABLE raw_batches (
                    id INTEGER PRIMARY KEY,
                    venue TEXT NOT NULL CHECK(venue='nobitex'),
                    endpoint TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    received_at_ms INTEGER NOT NULL,
                    exchange_watermark_ms INTEGER,
                    payload_sha256 TEXT NOT NULL,
                    raw_payload BLOB NOT NULL,
                    UNIQUE(venue, endpoint, symbol, payload_sha256)
                );
                CREATE TABLE trades (
                    id INTEGER PRIMARY KEY,
                    batch_id INTEGER NOT NULL REFERENCES raw_batches(id) ON DELETE CASCADE,
                    row_index INTEGER NOT NULL,
                    event_time_ms INTEGER NOT NULL,
                    price TEXT NOT NULL,
                    volume TEXT NOT NULL,
                    side TEXT NOT NULL CHECK(side IN ('buy','sell')),
                    UNIQUE(batch_id, row_index)
                );
                CREATE INDEX trades_symbol_time_idx ON raw_batches(symbol);
                CREATE TABLE candles (
                    venue TEXT NOT NULL CHECK(venue='nobitex'),
                    symbol TEXT NOT NULL,
                    interval_ms INTEGER NOT NULL CHECK(interval_ms > 0),
                    start_ms INTEGER NOT NULL,
                    open TEXT NOT NULL,
                    high TEXT NOT NULL,
                    low TEXT NOT NULL,
                    close TEXT NOT NULL,
                    volume TEXT NOT NULL,
                    trade_count INTEGER NOT NULL CHECK(trade_count >= 0),
                    is_closed INTEGER NOT NULL CHECK(is_closed IN (0,1)),
                    source_batch_id INTEGER REFERENCES raw_batches(id),
                    PRIMARY KEY(venue,symbol,interval_ms,start_ms)
                );
                CREATE TABLE ingestion_runs (
                    id INTEGER PRIMARY KEY,
                    venue TEXT NOT NULL CHECK(venue='nobitex'),
                    endpoint TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    started_at_ms INTEGER NOT NULL,
                    completed_at_ms INTEGER,
                    status TEXT NOT NULL CHECK(status IN ('started','success','failed')),
                    error_code TEXT
                );
                CREATE TABLE data_gaps (
                    id INTEGER PRIMARY KEY,
                    venue TEXT NOT NULL CHECK(venue='nobitex'),
                    symbol TEXT NOT NULL,
                    interval_ms INTEGER NOT NULL,
                    gap_start_ms INTEGER NOT NULL,
                    gap_end_ms INTEGER NOT NULL,
                    detected_at_ms INTEGER NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('open','resolved','unrecoverable')),
                    UNIQUE(venue,symbol,interval_ms,gap_start_ms,gap_end_ms)
                );
                """)
                self._conn.execute("UPDATE schema_meta SET version=1 WHERE id=1")
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    def schema_version(self) -> int:
        return int(self._conn.execute("SELECT version FROM schema_meta WHERE id=1").fetchone()[0])

    def record_ingestion_start(self, endpoint: str, symbol: str, started_at_ms: int | None=None) -> int:
        ts=started_at_ms or int(time.time()*1000)
        cur=self._conn.execute(
            "INSERT INTO ingestion_runs(venue,endpoint,symbol,started_at_ms,status) VALUES('nobitex',?,?,?,'started')",
            (endpoint,symbol,ts))
        return int(cur.lastrowid)

    def finish_ingestion(self, run_id: int, *, success: bool, error_code: str | None=None,
                         completed_at_ms: int | None=None):
        self._conn.execute(
            "UPDATE ingestion_runs SET completed_at_ms=?,status=?,error_code=? WHERE id=? AND status='started'",
            (completed_at_ms or int(time.time()*1000),"success" if success else "failed",error_code,run_id))

    def store_trade_batch(self, *, endpoint: str, symbol: str, raw_payload: bytes,
                          trades: Iterable[PublicTrade], received_at_ms: int,
                          exchange_watermark_ms: int | None=None) -> IngestResult:
        if not raw_payload or received_at_ms <= 0:
            raise StoreError("raw payload and positive receive timestamp are required")
        rows=tuple(trades)
        if any(not isinstance(x,PublicTrade) for x in rows):
            raise StoreError("trades must contain PublicTrade records")
        digest=hashlib.sha256(raw_payload).hexdigest()
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            existing=self._conn.execute(
                "SELECT id FROM raw_batches WHERE venue='nobitex' AND endpoint=? AND symbol=? AND payload_sha256=?",
                (endpoint,symbol,digest)).fetchone()
            if existing:
                self._conn.execute("COMMIT")
                return IngestResult(int(existing["id"]),False,0,digest)
            cur=self._conn.execute(
                "INSERT INTO raw_batches(venue,endpoint,symbol,received_at_ms,exchange_watermark_ms,payload_sha256,raw_payload) VALUES('nobitex',?,?,?,?,?,?)",
                (endpoint,symbol,received_at_ms,exchange_watermark_ms,digest,sqlite3.Binary(raw_payload)))
            batch_id=int(cur.lastrowid)
            self._conn.executemany(
                "INSERT INTO trades(batch_id,row_index,event_time_ms,price,volume,side) VALUES(?,?,?,?,?,?)",
                [(batch_id,i,x.timestamp_ms,str(x.price),str(x.volume),x.side) for i,x in enumerate(rows)])
            self._conn.execute("COMMIT")
            return IngestResult(batch_id,True,len(rows),digest)
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def store_candles(self, symbol: str, candles: Iterable[AggregatedCandle],
                      source_batch_id: int | None=None):
        rows=tuple(candles)
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            for item in rows:
                c=item.candle
                self._conn.execute("""
                INSERT INTO candles(venue,symbol,interval_ms,start_ms,open,high,low,close,volume,trade_count,is_closed,source_batch_id)
                VALUES('nobitex',?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(venue,symbol,interval_ms,start_ms) DO UPDATE SET
                    open=excluded.open,high=excluded.high,low=excluded.low,close=excluded.close,
                    volume=excluded.volume,trade_count=excluded.trade_count,is_closed=excluded.is_closed,
                    source_batch_id=excluded.source_batch_id
                """,(symbol,item.interval_ms,c.timestamp_ms,str(c.open),str(c.high),str(c.low),str(c.close),
                     str(c.volume),item.trade_count,1 if item.is_closed else 0,source_batch_id))
            self._conn.execute("COMMIT")
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def candle_rows(self, symbol: str, interval_ms: int):
        return tuple(self._conn.execute(
            "SELECT * FROM candles WHERE venue='nobitex' AND symbol=? AND interval_ms=? ORDER BY start_ms",
            (symbol,interval_ms)).fetchall())

    def record_gap(self, symbol: str, interval_ms: int, start_ms: int, end_ms: int,
                   detected_at_ms: int, status: str="open"):
        if end_ms <= start_ms or interval_ms <= 0 or status not in {"open","resolved","unrecoverable"}:
            raise StoreError("invalid gap record")
        self._conn.execute("""
        INSERT INTO data_gaps(venue,symbol,interval_ms,gap_start_ms,gap_end_ms,detected_at_ms,status)
        VALUES('nobitex',?,?,?,?,?,?)
        ON CONFLICT(venue,symbol,interval_ms,gap_start_ms,gap_end_ms)
        DO UPDATE SET detected_at_ms=excluded.detected_at_ms,status=excluded.status
        """,(symbol,interval_ms,start_ms,end_ms,detected_at_ms,status))

    def raw_batch_count(self) -> int:
        return int(self._conn.execute("SELECT COUNT(*) FROM raw_batches").fetchone()[0])
