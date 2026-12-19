"""Durable, delayed-label forecast ledger for honest online drift monitoring."""
from __future__ import annotations
import json
import math
import sqlite3
from pathlib import Path
from dataclasses import dataclass
from .model_drift import DriftObservation

@dataclass(frozen=True)
class PendingForecast:
    prediction_id: int
    symbol: str
    predicted_at_ms: int
    label_due_at_ms: int
    probabilities: tuple[float,float,float]
    features: tuple[float,...]
    model_version: str

class PredictionLedger:
    """Stores forecasts first; labels can only be attached after their horizon matures."""
    def __init__(self,path: str | Path):
        self.path=str(path)
        if self.path != ":memory:": Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        self._db=sqlite3.connect(self.path,timeout=10,isolation_level=None)
        self._db.row_factory=sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA busy_timeout=10000")
        self._db.execute("""CREATE TABLE IF NOT EXISTS forecasts (
            id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, predicted_at_ms INTEGER NOT NULL,
            label_due_at_ms INTEGER NOT NULL, probabilities_json TEXT NOT NULL, features_json TEXT NOT NULL,
            model_version TEXT NOT NULL, dataset_sha256 TEXT NOT NULL, actual_class INTEGER,
            labelled_at_ms INTEGER, UNIQUE(symbol,predicted_at_ms,model_version))""")
        self._db.execute("CREATE INDEX IF NOT EXISTS forecasts_pending_idx ON forecasts(actual_class,label_due_at_ms)")

    def close(self): self._db.close()
    def __enter__(self): return self
    def __exit__(self,*_): self.close()

    @staticmethod
    def _validate_probabilities(probabilities):
        p=tuple(float(x) for x in probabilities)
        if len(p)!=3 or any(not math.isfinite(x) or x<0 or x>1 for x in p) or abs(sum(p)-1)>1e-6:
            raise ValueError("probabilities must be three finite values summing to one")
        return p

    def record(self, *, symbol: str, predicted_at_ms: int, horizon_ms: int,
               probabilities, features=(), model_version: str, dataset_sha256: str) -> int:
        p=self._validate_probabilities(probabilities)
        f=tuple(float(x) for x in features)
        if not symbol or predicted_at_ms<=0 or horizon_ms<=0 or not model_version:
            raise ValueError("symbol, timestamps, horizon and model version are required")
        if any(not math.isfinite(x) for x in f): raise ValueError("features must be finite")
        if len(dataset_sha256)!=64 or any(c not in "0123456789abcdef" for c in dataset_sha256.lower()):
            raise ValueError("dataset_sha256 must be a SHA-256 hex digest")
        self._db.execute("INSERT INTO forecasts(symbol,predicted_at_ms,label_due_at_ms,probabilities_json,features_json,model_version,dataset_sha256) VALUES(?,?,?,?,?,?,?)",
            (symbol,predicted_at_ms,predicted_at_ms+horizon_ms,json.dumps(p),json.dumps(f),model_version,dataset_sha256.lower()))
        return int(self._db.execute("SELECT id FROM forecasts WHERE symbol=? AND predicted_at_ms=? AND model_version=?",
            (symbol,predicted_at_ms,model_version)).fetchone()["id"])

    def pending_due(self, *, now_ms: int, limit: int=1000,
                    model_version: str | None=None, symbol: str | None=None) -> tuple[PendingForecast,...]:
        if now_ms<=0 or not 1<=limit<=10000: raise ValueError("invalid query bounds")
        query="SELECT * FROM forecasts WHERE actual_class IS NULL AND label_due_at_ms<=?"
        args=[now_ms]
        if model_version is not None:
            query += " AND model_version=?"
            args.append(model_version)
        if symbol is not None:
            query += " AND symbol=?"
            args.append(symbol)
        query += " ORDER BY label_due_at_ms,id LIMIT ?"
        args.append(limit)
        rows=self._db.execute(query,tuple(args)).fetchall()
        return tuple(PendingForecast(int(r["id"]),r["symbol"],int(r["predicted_at_ms"]),int(r["label_due_at_ms"]),
            tuple(json.loads(r["probabilities_json"])),tuple(json.loads(r["features_json"])),r["model_version"]) for r in rows)

    def resolve(self, prediction_id: int, *, actual_class: int, observed_at_ms: int) -> DriftObservation:
        if actual_class not in (0,1,2) or observed_at_ms<=0: raise ValueError("invalid realised label")
        self._db.execute("BEGIN IMMEDIATE")
        try:
            row=self._db.execute("SELECT * FROM forecasts WHERE id=?",(prediction_id,)).fetchone()
            if row is None: raise KeyError("forecast not found")
            if row["actual_class"] is not None: raise ValueError("forecast already labelled")
            if observed_at_ms<int(row["label_due_at_ms"]): raise ValueError("forecast horizon has not matured")
            self._db.execute("UPDATE forecasts SET actual_class=?,labelled_at_ms=? WHERE id=? AND actual_class IS NULL",
                (actual_class,observed_at_ms,prediction_id))
            self._db.execute("COMMIT")
        except Exception:
            self._db.execute("ROLLBACK"); raise
        return DriftObservation(int(row["predicted_at_ms"]),tuple(json.loads(row["probabilities_json"])),
            actual_class,tuple(json.loads(row["features_json"])))

    def counts(self, *, model_version: str) -> dict[str, int]:
        if not model_version:
            raise ValueError("model_version is required")
        row=self._db.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN actual_class IS NOT NULL THEN 1 ELSE 0 END) AS labelled "
            "FROM forecasts WHERE model_version=?", (model_version,)).fetchone()
        total=int(row["total"] or 0)
        labelled=int(row["labelled"] or 0)
        return {"total": total, "labelled": labelled, "pending": total-labelled}

    def labelled_observations(self, *, model_version: str, limit: int=10000,
                               symbol: str | None=None) -> tuple[DriftObservation,...]:
        if not model_version or not 1<=limit<=100000: raise ValueError("invalid model_version or limit")
        query="SELECT * FROM forecasts WHERE model_version=? AND actual_class IS NOT NULL"
        args=[model_version]
        if symbol is not None:
            if not symbol: raise ValueError("symbol cannot be empty")
            query += " AND symbol=?"
            args.append(symbol)
        query += " ORDER BY predicted_at_ms,id LIMIT ?"
        args.append(limit)
        rows=self._db.execute(query,tuple(args)).fetchall()
        return tuple(DriftObservation(int(r["predicted_at_ms"]),tuple(json.loads(r["probabilities_json"])),
            int(r["actual_class"]),tuple(json.loads(r["features_json"]))) for r in rows)