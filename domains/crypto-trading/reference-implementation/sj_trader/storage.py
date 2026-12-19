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
from .market_data import PublicTrade, OrderBook
from .candles import AggregatedCandle
from .indicators import Candle
from .dataset import HistoricalDatasetManifest, DatasetGap, build_dataset_manifest

SCHEMA_VERSION = 6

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
            # executescript owns transaction boundaries; include the version bump
            # inside the same explicit SQL transaction as the DDL.
            self._conn.executescript("""
            BEGIN IMMEDIATE;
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
            CREATE INDEX trades_batch_idx ON trades(batch_id);
            CREATE INDEX raw_batches_symbol_idx ON raw_batches(symbol);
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
            UPDATE schema_meta SET version=1 WHERE id=1;
            COMMIT;
            """)
        if version < 2:
            self._conn.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS dataset_manifests (
                id INTEGER PRIMARY KEY,
                venue TEXT NOT NULL CHECK(venue='nobitex'),
                symbol TEXT NOT NULL,
                interval_ms INTEGER NOT NULL CHECK(interval_ms > 0),
                requested_start_ms INTEGER NOT NULL,
                requested_end_ms INTEGER NOT NULL,
                generated_at_ms INTEGER NOT NULL,
                dataset_sha256 TEXT NOT NULL,
                manifest_json TEXT NOT NULL,
                UNIQUE(venue,symbol,interval_ms,requested_start_ms,requested_end_ms,dataset_sha256)
            );
            CREATE INDEX IF NOT EXISTS dataset_manifest_range_idx
                ON dataset_manifests(symbol,interval_ms,requested_start_ms,requested_end_ms);
            UPDATE schema_meta SET version=2 WHERE id=1;
            COMMIT;
            """)
        if version < 3:
            self._conn.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS historical_jobs (
                job_key TEXT PRIMARY KEY,
                symbol TEXT NOT NULL,
                resolution TEXT NOT NULL,
                from_seconds INTEGER NOT NULL,
                to_seconds INTEGER NOT NULL,
                next_page INTEGER NOT NULL CHECK(next_page >= 1),
                status TEXT NOT NULL CHECK(status IN ('running','completed','failed')),
                updated_at_ms INTEGER NOT NULL,
                error_code TEXT
            );
            UPDATE schema_meta SET version=3 WHERE id=1;
            COMMIT;
            """)

        if version < 4:
            self._conn.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS orderbook_snapshots (
                id INTEGER PRIMARY KEY,
                raw_batch_id INTEGER NOT NULL REFERENCES raw_batches(id),
                symbol TEXT NOT NULL,
                exchange_update_ms INTEGER NOT NULL,
                captured_at_ms INTEGER NOT NULL,
                UNIQUE(raw_batch_id,captured_at_ms)
            );
            CREATE INDEX IF NOT EXISTS orderbook_snapshot_symbol_time_idx
                ON orderbook_snapshots(symbol,exchange_update_ms,captured_at_ms);
            CREATE TABLE IF NOT EXISTS orderbook_levels (
                snapshot_id INTEGER NOT NULL REFERENCES orderbook_snapshots(id) ON DELETE CASCADE,
                side TEXT NOT NULL CHECK(side IN ('bid','ask')),
                level_index INTEGER NOT NULL CHECK(level_index >= 0),
                price TEXT NOT NULL,
                quantity TEXT NOT NULL,
                PRIMARY KEY(snapshot_id,side,level_index)
            );
            UPDATE schema_meta SET version=4 WHERE id=1;
            COMMIT;
            """)

        if version < 5:
            self._conn.executescript("""
            BEGIN IMMEDIATE;
            CREATE INDEX IF NOT EXISTS orderbook_snapshot_capture_idx
                ON orderbook_snapshots(symbol,captured_at_ms DESC,id DESC);
            UPDATE schema_meta SET version=5 WHERE id=1;
            COMMIT;
            """)

        if version < 6:
            self._conn.executescript("""
            BEGIN IMMEDIATE;
            ALTER TABLE orderbook_snapshots ADD COLUMN request_started_at_ms INTEGER;
            ALTER TABLE orderbook_snapshots ADD COLUMN request_duration_ms INTEGER;
            UPDATE orderbook_snapshots
               SET request_started_at_ms=captured_at_ms, request_duration_ms=0;
            UPDATE schema_meta SET version=6 WHERE id=1;
            COMMIT;
            """)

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
        if request_started_at_ms is None:
            request_started_at_ms = captured_at_ms
        if (isinstance(request_started_at_ms, bool)
                or not isinstance(request_started_at_ms, int)
                or request_started_at_ms <= 0
                or request_started_at_ms > captured_at_ms):
            raise StoreError("request_started_at_ms must be positive and no later than captured_at_ms")
        request_duration_ms = captured_at_ms - request_started_at_ms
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

    def store_raw_market_payload(self, *, endpoint: str, symbol: str, raw_payload: bytes,
                                 received_at_ms: int) -> IngestResult:
        """Persist an auditable public market-data response without inventing trade rows."""
        if not endpoint.startswith("/") or not raw_payload or received_at_ms <= 0:
            raise StoreError("endpoint, raw payload and positive receive timestamp are required")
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
                (endpoint,symbol,received_at_ms,None,digest,sqlite3.Binary(raw_payload)))
            batch_id=int(cur.lastrowid)
            self._conn.execute("COMMIT")
            return IngestResult(batch_id,True,0,digest)
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def store_orderbook_snapshot(self, *, book: OrderBook, raw_payload: bytes,
                                  captured_at_ms: int,
                                  request_started_at_ms: int | None = None) -> int:
        """Persist a timestamped public order-book snapshot and its visible levels.

        Identical payload bytes may be referenced by multiple capture timestamps;
        this preserves repeated observations even when the book did not change.
        """
        if not isinstance(book, OrderBook) or not raw_payload:
            raise StoreError("parsed OrderBook and raw payload are required")
        if isinstance(captured_at_ms, bool) or not isinstance(captured_at_ms, int) or captured_at_ms <= 0:
            raise StoreError("captured_at_ms must be a positive integer")
        digest=hashlib.sha256(raw_payload).hexdigest()
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            existing=self._conn.execute(
                "SELECT id FROM raw_batches WHERE venue='nobitex' AND endpoint=? AND symbol=? AND payload_sha256=?",
                ("/v3/orderbook/"+book.symbol,book.symbol,digest)).fetchone()
            if existing:
                batch_id=int(existing["id"])
            else:
                cur=self._conn.execute(
                    "INSERT INTO raw_batches(venue,endpoint,symbol,received_at_ms,exchange_watermark_ms,payload_sha256,raw_payload) VALUES('nobitex',?,?,?,?,?,?)",
                    ("/v3/orderbook/"+book.symbol,book.symbol,captured_at_ms,
                     book.last_update_ms,digest,sqlite3.Binary(raw_payload)))
                batch_id=int(cur.lastrowid)
            prior=self._conn.execute(
                "SELECT id,request_started_at_ms,request_duration_ms FROM orderbook_snapshots WHERE raw_batch_id=? AND captured_at_ms=?",
                (batch_id,captured_at_ms)).fetchone()
            if prior:
                if (prior["request_started_at_ms"] != request_started_at_ms
                        or prior["request_duration_ms"] != request_duration_ms):
                    raise StoreError("duplicate snapshot timestamp has conflicting request timing")
                self._conn.execute("COMMIT")
                return int(prior["id"])
            cur=self._conn.execute(
                "INSERT INTO orderbook_snapshots(raw_batch_id,symbol,exchange_update_ms,captured_at_ms,request_started_at_ms,request_duration_ms) VALUES(?,?,?,?,?,?)",
                (batch_id,book.symbol,book.last_update_ms,captured_at_ms,
                 request_started_at_ms,request_duration_ms))
            snapshot_id=int(cur.lastrowid)
            self._conn.executemany(
                "INSERT INTO orderbook_levels(snapshot_id,side,level_index,price,quantity) VALUES(?,?,?,?,?)",
                [(snapshot_id,"bid",i,str(level.price),str(level.quantity))
                 for i,level in enumerate(book.bids)] +
                [(snapshot_id,"ask",i,str(level.price),str(level.quantity))
                 for i,level in enumerate(book.asks)])
            self._conn.execute("COMMIT")
            return snapshot_id
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def orderbook_snapshot_rows(self, symbol: str, start_ms: int, end_ms: int):
        """Return stored snapshot metadata; caller may fetch level rows by id."""
        if end_ms <= start_ms:
            raise StoreError("invalid order-book snapshot time range")
        return tuple(self._conn.execute(
            """SELECT s.*,b.payload_sha256,b.raw_payload
               FROM orderbook_snapshots s JOIN raw_batches b ON b.id=s.raw_batch_id
               WHERE s.symbol=? AND s.exchange_update_ms>=? AND s.exchange_update_ms<?
               ORDER BY s.exchange_update_ms,s.captured_at_ms""",
            (symbol,start_ms,end_ms)).fetchall())


    def latest_orderbook_snapshot_before_capture(self, symbol: str, decision_time_ms: int):
        """Fetch only the latest locally observed snapshot available at a decision time."""
        if (not isinstance(symbol, str) or not symbol
                or isinstance(decision_time_ms, bool)
                or not isinstance(decision_time_ms, int) or decision_time_ms <= 0):
            raise StoreError("invalid symbol or decision timestamp")
        return self._conn.execute(
            """SELECT s.*,b.payload_sha256,b.raw_payload
               FROM orderbook_snapshots s JOIN raw_batches b ON b.id=s.raw_batch_id
               WHERE s.symbol=? AND s.captured_at_ms<=?
               ORDER BY s.captured_at_ms DESC,s.id DESC LIMIT 1""",
            (symbol, decision_time_ms),
        ).fetchone()

    def orderbook_snapshot_rows_by_capture(self, symbol: str, start_ms: int, end_ms: int):
        """Return snapshots ordered by local capture time, not exchange event time.

        This query is intended for point-in-time replay: captured_at_ms is the
        earliest time the local research process could have observed a snapshot.
        """
        if not isinstance(symbol, str) or not symbol or end_ms <= start_ms or start_ms <= 0:
            raise StoreError("invalid order-book capture time range")
        return tuple(self._conn.execute(
            """SELECT s.*,b.payload_sha256,b.raw_payload
               FROM orderbook_snapshots s JOIN raw_batches b ON b.id=s.raw_batch_id
               WHERE s.symbol=? AND s.captured_at_ms>=? AND s.captured_at_ms<?
               ORDER BY s.captured_at_ms,s.id""",
            (symbol,start_ms,end_ms)).fetchall())

    def orderbook_snapshot(self, snapshot_id: int):
        """Return one snapshot's metadata and ordered levels, or None if absent."""
        if isinstance(snapshot_id,bool) or not isinstance(snapshot_id,int) or snapshot_id < 1:
            raise StoreError("snapshot_id must be a positive integer")
        row=self._conn.execute(
            """SELECT s.*,b.payload_sha256,b.raw_payload
               FROM orderbook_snapshots s JOIN raw_batches b ON b.id=s.raw_batch_id
               WHERE s.id=?""",(snapshot_id,)).fetchone()
        if row is None:
            return None
        return {"metadata":row,"levels":self.orderbook_snapshot_levels(snapshot_id)}

    def orderbook_snapshot_levels(self, snapshot_id: int):
        if isinstance(snapshot_id,bool) or not isinstance(snapshot_id,int) or snapshot_id < 1:
            raise StoreError("snapshot_id must be a positive integer")
        return tuple(self._conn.execute(
            "SELECT side,level_index,price,quantity FROM orderbook_levels WHERE snapshot_id=? ORDER BY side,level_index",
            (snapshot_id,)).fetchall())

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

    def build_dataset_manifest_from_store(
        self, *, symbol: str, interval_ms: int, requested_start_ms: int,
        requested_end_ms: int, generated_at_ms: int, source_endpoint: str,
    ) -> HistoricalDatasetManifest:
        """Build a reproducible manifest from stored, closed Nobitex candles."""
        rows = self._conn.execute(
            """SELECT start_ms,open,high,low,close,volume,trade_count,is_closed
               FROM candles WHERE venue='nobitex' AND symbol=? AND interval_ms=?
               AND start_ms>=? AND start_ms<? ORDER BY start_ms""",
            (symbol, interval_ms, requested_start_ms, requested_end_ms),
        ).fetchall()
        aggregated = tuple(
            AggregatedCandle(
                Candle.from_values(
                    int(row["start_ms"]), row["open"], row["high"], row["low"],
                    row["close"], row["volume"],
                ),
                interval_ms,
                int(row["trade_count"]),
                bool(row["is_closed"]),
            )
            for row in rows
        )
        batch_count = int(self._conn.execute(
            "SELECT COUNT(*) FROM raw_batches WHERE venue='nobitex' AND symbol=? AND endpoint=?",
            (symbol, source_endpoint),
        ).fetchone()[0])
        return build_dataset_manifest(
            aggregated, symbol=symbol, interval_ms=interval_ms,
            requested_start_ms=requested_start_ms, requested_end_ms=requested_end_ms,
            generated_at_ms=generated_at_ms, source_endpoint=source_endpoint,
            collection_batch_count=batch_count,
        )

    def save_dataset_manifest(self, manifest: HistoricalDatasetManifest) -> int:
        """Persist a manifest atomically; identical dataset fingerprints are idempotent."""
        if not isinstance(manifest, HistoricalDatasetManifest) or manifest.venue != "nobitex":
            raise StoreError("a Nobitex HistoricalDatasetManifest is required")
        payload = {
            "venue": manifest.venue, "symbol": manifest.symbol,
            "interval_ms": manifest.interval_ms,
            "requested_start_ms": manifest.requested_start_ms,
            "requested_end_ms": manifest.requested_end_ms,
            "generated_at_ms": manifest.generated_at_ms,
            "source_endpoint": manifest.source_endpoint,
            "collection_batch_count": manifest.collection_batch_count,
            "observed_closed_candles": manifest.observed_closed_candles,
            "expected_slots": manifest.expected_slots,
            "coverage_ratio": str(manifest.coverage_ratio),
            "gaps": [{"start_ms": g.start_ms, "end_ms": g.end_ms} for g in manifest.gaps],
            "dataset_sha256": manifest.dataset_sha256,
            "completeness": manifest.completeness,
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            self._conn.execute(
                """INSERT OR IGNORE INTO dataset_manifests
                   (venue,symbol,interval_ms,requested_start_ms,requested_end_ms,
                    generated_at_ms,dataset_sha256,manifest_json)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (manifest.venue, manifest.symbol, manifest.interval_ms,
                 manifest.requested_start_ms, manifest.requested_end_ms,
                 manifest.generated_at_ms, manifest.dataset_sha256, encoded),
            )
            row = self._conn.execute(
                """SELECT id FROM dataset_manifests WHERE venue=? AND symbol=?
                   AND interval_ms=? AND requested_start_ms=? AND requested_end_ms=?
                   AND dataset_sha256=?""",
                (manifest.venue, manifest.symbol, manifest.interval_ms,
                 manifest.requested_start_ms, manifest.requested_end_ms,
                 manifest.dataset_sha256),
            ).fetchone()
            if row is None:
                raise StoreError("manifest persistence failed")
            self._conn.execute("COMMIT")
            return int(row["id"])
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def load_dataset_manifest(self, manifest_id: int) -> HistoricalDatasetManifest:
        if isinstance(manifest_id, bool) or not isinstance(manifest_id, int) or manifest_id <= 0:
            raise StoreError("manifest_id must be a positive integer")
        row = self._conn.execute(
            "SELECT manifest_json FROM dataset_manifests WHERE id=?", (manifest_id,)
        ).fetchone()
        if row is None:
            raise StoreError("dataset manifest does not exist")
        value = json.loads(row["manifest_json"])
        return HistoricalDatasetManifest(
            venue=value["venue"], symbol=value["symbol"],
            interval_ms=value["interval_ms"],
            requested_start_ms=value["requested_start_ms"],
            requested_end_ms=value["requested_end_ms"],
            generated_at_ms=value["generated_at_ms"],
            source_endpoint=value["source_endpoint"],
            collection_batch_count=value["collection_batch_count"],
            observed_closed_candles=value["observed_closed_candles"],
            expected_slots=value["expected_slots"],
            coverage_ratio=Decimal(value["coverage_ratio"]),
            gaps=tuple(DatasetGap(g["start_ms"], g["end_ms"]) for g in value["gaps"]),
            dataset_sha256=value["dataset_sha256"],
            completeness=value["completeness"],
        )


    def load_historical_job(self, job_key: str):
        if not job_key or len(job_key) > 200:
            raise StoreError("invalid historical job key")
        row = self._conn.execute(
            "SELECT * FROM historical_jobs WHERE job_key=?", (job_key,)
        ).fetchone()
        return dict(row) if row is not None else None

    def save_historical_job(self, *, job_key: str, symbol: str, resolution: str,
                            from_seconds: int, to_seconds: int, next_page: int,
                            status: str, updated_at_ms: int, error_code: str | None = None):
        if (not job_key or len(job_key) > 200 or symbol != "BTCIRT"
                or not resolution or from_seconds <= 0 or to_seconds <= from_seconds
                or next_page < 1 or status not in {"running", "completed", "failed"}
                or updated_at_ms <= 0):
            raise StoreError("invalid historical job state")
        self._conn.execute("""
            INSERT INTO historical_jobs
              (job_key,symbol,resolution,from_seconds,to_seconds,next_page,status,updated_at_ms,error_code)
            VALUES(?,?,?,?,?,?,?,?,?)
            ON CONFLICT(job_key) DO UPDATE SET
              next_page=excluded.next_page,status=excluded.status,
              updated_at_ms=excluded.updated_at_ms,error_code=excluded.error_code
        """, (job_key,symbol,resolution,from_seconds,to_seconds,next_page,status,updated_at_ms,error_code))

    def raw_batch_count(self) -> int:
        return int(self._conn.execute("SELECT COUNT(*) FROM raw_batches").fetchone()[0])
