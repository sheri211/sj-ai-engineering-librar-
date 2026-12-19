"""Frozen-model forecast service for local, closed Nobitex BTCIRT candles.

This module is deliberately research-only: it reads local candle objects and a
local model artifact, writes delayed forecast observations to SQLite, and has
no network, credential, Paper, or exchange-order dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from typing import Sequence

from .forecast_tracking import record_latest_forecast, resolve_matured_forecasts
from .indicators import Candle
from .model_artifacts import load_model, save_model
from .ml_forecaster import ChronologicalSoftmaxModel
from .prediction_ledger import PredictionLedger


class ForecastServiceError(ValueError):
    """Raised when a frozen-model forecast cycle cannot be run safely."""


@dataclass(frozen=True)
class ModelSnapshot:
    path: Path
    digest: str
    model_version: str
    interval_ms: int


@dataclass(frozen=True)
class ForecastCycleReport:
    model_version: str
    artifact_sha256: str
    interval_ms: int
    latest_closed_candle_ms: int
    recorded: bool
    resolved: int
    waiting: int
    total: int
    labelled: int
    pending: int


def _validate_identity(symbol: str, interval_ms: int) -> None:
    if symbol != "BTCIRT":
        raise ForecastServiceError("only the configured BTCIRT research market is supported")
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, int) or interval_ms <= 0:
        raise ForecastServiceError("interval_ms must be a positive integer")


def _version(model: ChronologicalSoftmaxModel, interval_ms: int, digest: str) -> str:
    return f"{model.VERSION}-r{interval_ms}-a{digest[:16]}"


def save_active_model_snapshot(model: ChronologicalSoftmaxModel, directory: str | Path,
                               *, interval_ms: int, symbol: str = "BTCIRT") -> ModelSnapshot:
    """Save an immutable content-addressed artifact and atomically switch its active pointer."""
    _validate_identity(symbol, interval_ms)
    if not isinstance(model, ChronologicalSoftmaxModel):
        raise ForecastServiceError("a ChronologicalSoftmaxModel is required")
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".model-staging-", suffix=".json", dir=str(root))
    os.close(fd)
    staging = Path(temp_name)
    try:
        digest = save_model(model, staging)
        filename = f"{symbol.lower()}-{interval_ms}-{digest}.json"
        target = root / filename
        if target.exists():
            _, existing_digest = load_model(target)
            if existing_digest != digest:
                raise ForecastServiceError("content-addressed model artifact collision")
            staging.unlink(missing_ok=True)
        else:
            os.replace(staging, target)
        pointer = {
            "schema": 1,
            "symbol": symbol,
            "interval_ms": interval_ms,
            "artifact": filename,
            "sha256": digest,
        }
        encoded = json.dumps(pointer, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
        pointer_path = root / f"active-{symbol.lower()}-{interval_ms}.json"
        pfd, pointer_temp_name = tempfile.mkstemp(prefix=".active-model-", suffix=".tmp", dir=str(root))
        try:
            with os.fdopen(pfd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(pointer_temp_name, pointer_path)
        finally:
            if os.path.exists(pointer_temp_name):
                os.unlink(pointer_temp_name)
        return ModelSnapshot(target, digest, _version(model, interval_ms, digest), interval_ms)
    finally:
        if staging.exists():
            staging.unlink()


def load_active_model_snapshot(directory: str | Path, *, interval_ms: int,
                               symbol: str = "BTCIRT") -> tuple[ChronologicalSoftmaxModel, ModelSnapshot]:
    """Load the active pointer with strict path, identity, and artifact-digest checks."""
    _validate_identity(symbol, interval_ms)
    root = Path(directory).resolve()
    pointer_path = root / f"active-{symbol.lower()}-{interval_ms}.json"
    try:
        raw = pointer_path.read_bytes()
        if len(raw) > 4096:
            raise ForecastServiceError("active model pointer exceeds size limit")
        pointer = json.loads(raw.decode("utf-8"))
    except ForecastServiceError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ForecastServiceError("active model pointer is missing or invalid") from exc
    if (not isinstance(pointer, dict) or set(pointer) !=
            {"schema", "symbol", "interval_ms", "artifact", "sha256"}
            or pointer["schema"] != 1 or pointer["symbol"] != symbol
            or pointer["interval_ms"] != interval_ms):
        raise ForecastServiceError("active model pointer identity mismatch")
    digest = pointer["sha256"]
    expected_name = f"{symbol.lower()}-{interval_ms}-{digest}.json"
    if (not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or pointer["artifact"] != expected_name):
        raise ForecastServiceError("active model pointer path or digest is invalid")
    target = (root / expected_name).resolve()
    if target.parent != root:
        raise ForecastServiceError("model artifact path escaped its model directory")
    model, actual_digest = load_model(target)
    if actual_digest != digest:
        raise ForecastServiceError("active model artifact digest mismatch")
    snapshot = ModelSnapshot(target, digest, _version(model, interval_ms, digest), interval_ms)
    return model, snapshot


def run_forecast_cycle(ledger: PredictionLedger, model_directory: str | Path,
                       candles: Sequence[Candle], *, interval_ms: int, now_ms: int,
                       symbol: str = "BTCIRT") -> ForecastCycleReport:
    """Resolve mature labels and record one idempotent forecast from the latest closed candle."""
    _validate_identity(symbol, interval_ms)
    data = tuple(candles)
    if now_ms <= 0 or len(data) < 21:
        raise ForecastServiceError("positive current time and at least 21 closed candles are required")
    if any(not isinstance(candle, Candle) for candle in data):
        raise ForecastServiceError("all candle records must be Candle instances")
    if any(b.timestamp_ms - a.timestamp_ms != interval_ms for a, b in zip(data, data[1:])):
        raise ForecastServiceError("local candle history contains a gap or duplicate")
    if any(c.timestamp_ms % interval_ms for c in data):
        raise ForecastServiceError("candle timestamps are not interval-aligned")
    if data[-1].timestamp_ms + interval_ms > now_ms:
        raise ForecastServiceError("latest candle has not closed yet")

    model, snapshot = load_active_model_snapshot(
        model_directory, interval_ms=interval_ms, symbol=symbol)
    model_version = snapshot.model_version
    resolved, waiting = resolve_matured_forecasts(
        ledger, data, interval_ms=interval_ms, now_ms=now_ms,
        edge_bps=model.edge_bps, symbol=symbol, model_version=model_version)

    recorded = True
    try:
        record_latest_forecast(ledger, model, data, interval_ms=interval_ms,
                               symbol=symbol, model_version=model_version)
    except sqlite3.IntegrityError:
        recorded = False

    counts = ledger.counts(model_version=model_version)
    return ForecastCycleReport(
        model_version=model_version, artifact_sha256=snapshot.digest,
        interval_ms=interval_ms, latest_closed_candle_ms=data[-1].timestamp_ms,
        recorded=recorded, resolved=resolved, waiting=waiting,
        total=counts["total"], labelled=counts["labelled"], pending=counts["pending"])
