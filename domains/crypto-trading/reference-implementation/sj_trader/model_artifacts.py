"""Safe, versioned JSON persistence for research ML models.

Artifacts are data-only (never pickle), integrity checked, bounded on read,
and replaced atomically. Loading an artifact never executes code.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import tempfile

from .ml_forecaster import CLASSES, FEATURE_NAMES, ChronologicalSoftmaxModel

ARTIFACT_SCHEMA = 1
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024


class ModelArtifactError(ValueError):
    """Raised when a model artifact is malformed, unsafe, or incompatible."""


def _canonical_json(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def _artifact_payload(model: ChronologicalSoftmaxModel) -> dict:
    if not isinstance(model, ChronologicalSoftmaxModel):
        raise ModelArtifactError("only ChronologicalSoftmaxModel can be saved")
    return {
        "schema": ARTIFACT_SCHEMA,
        "model_version": model.VERSION,
        "classes": list(CLASSES),
        "feature_names": list(FEATURE_NAMES),
        "horizon": model.horizon,
        "edge_bps": model.edge_bps,
        "trained_samples": model.trained_samples,
        "test_samples": model.test_samples,
        "dataset_sha256": model.dataset_sha256,
        "means": list(model.means),
        "scales": list(model.scales),
        "weights": [list(row) for row in model.weights],
        "bias": list(model.bias),
    }


def save_model(model: ChronologicalSoftmaxModel, path: str | Path) -> str:
    """Atomically save a canonical JSON artifact; return its SHA-256 digest."""
    payload = _artifact_payload(model)
    _validate_payload(payload)
    digest = hashlib.sha256(_canonical_json(payload)).hexdigest()
    encoded = _canonical_json({"payload": payload, "artifact_sha256": digest}) + b"\\n"
    if len(encoded) > MAX_ARTIFACT_BYTES:
        raise ModelArtifactError("model artifact exceeds size limit")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile("wb", dir=str(target.parent),
                prefix=target.name + ".", suffix=".tmp", delete=False) as handle:
            temp_name = handle.name
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
        temp_name = None
    except OSError as exc:
        raise ModelArtifactError("could not atomically write model artifact") from exc
    finally:
        if temp_name is not None:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
    return digest


def _reject_constant(_value):
    raise ModelArtifactError("non-standard JSON numeric constant rejected")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ModelArtifactError("duplicate JSON key rejected")
        result[key] = value
    return result


def _validate_payload(payload: dict) -> None:
    required = {
        "schema", "model_version", "classes", "feature_names", "horizon",
        "edge_bps", "trained_samples", "test_samples", "dataset_sha256",
        "means", "scales", "weights", "bias",
    }
    if not isinstance(payload, dict) or set(payload) != required:
        raise ModelArtifactError("artifact payload fields do not match schema")
    if payload["schema"] != ARTIFACT_SCHEMA:
        raise ModelArtifactError("unsupported artifact schema")
    if payload["model_version"] != ChronologicalSoftmaxModel.VERSION:
        raise ModelArtifactError("unsupported model version")
    if payload["classes"] != list(CLASSES) or payload["feature_names"] != list(FEATURE_NAMES):
        raise ModelArtifactError("model class or feature schema mismatch")
    if isinstance(payload["horizon"], bool) or not isinstance(payload["horizon"], int) or not 1 <= payload["horizon"] <= 12:
        raise ModelArtifactError("invalid horizon")
    if isinstance(payload["trained_samples"], bool) or not isinstance(payload["trained_samples"], int) or payload["trained_samples"] < 100:
        raise ModelArtifactError("invalid training sample count")
    if isinstance(payload["test_samples"], bool) or not isinstance(payload["test_samples"], int) or payload["test_samples"] < 30:
        raise ModelArtifactError("invalid test sample count")
    edge = payload["edge_bps"]
    if isinstance(edge, bool) or not isinstance(edge, (int, float)) or not math.isfinite(edge) or not 0 < edge <= 500:
        raise ModelArtifactError("invalid edge threshold")
    digest = payload["dataset_sha256"]
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ModelArtifactError("invalid dataset digest")

    dimensions = len(FEATURE_NAMES)
    for name, length in (("means", dimensions), ("scales", dimensions), ("bias", 3)):
        values = payload[name]
        if not isinstance(values, list) or len(values) != length:
            raise ModelArtifactError(f"invalid {name} dimensions")
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in values):
            raise ModelArtifactError(f"non-finite or non-numeric {name}")
    if any(x <= 0 for x in payload["scales"]):
        raise ModelArtifactError("feature scales must be positive")
    weights = payload["weights"]
    if not isinstance(weights, list) or len(weights) != 3:
        raise ModelArtifactError("invalid weights dimensions")
    for row in weights:
        if not isinstance(row, list) or len(row) != dimensions:
            raise ModelArtifactError("invalid weight row dimensions")
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in row):
            raise ModelArtifactError("non-finite or non-numeric weights")


def load_model(path: str | Path) -> tuple[ChronologicalSoftmaxModel, str]:
    """Load and verify a bounded data-only JSON artifact; returns model and digest."""
    target = Path(path)
    try:
        size = target.stat().st_size
        if size <= 0 or size > MAX_ARTIFACT_BYTES:
            raise ModelArtifactError("artifact size is invalid")
        raw = target.read_bytes()
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                              parse_constant=_reject_constant)
    except ModelArtifactError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ModelArtifactError("could not read valid JSON model artifact") from exc

    if not isinstance(document, dict) or set(document) != {"payload", "artifact_sha256"}:
        raise ModelArtifactError("artifact envelope is invalid")
    payload = document["payload"]
    _validate_payload(payload)
    digest = hashlib.sha256(_canonical_json(payload)).hexdigest()
    supplied = document["artifact_sha256"]
    if not isinstance(supplied, str) or not hmac.compare_digest(digest, supplied):
        raise ModelArtifactError("artifact integrity check failed")

    model = ChronologicalSoftmaxModel(
        payload["means"], payload["scales"], payload["weights"], payload["bias"],
        payload["horizon"], payload["edge_bps"], payload["trained_samples"],
        payload["test_samples"], payload["dataset_sha256"])
    return model, digest
