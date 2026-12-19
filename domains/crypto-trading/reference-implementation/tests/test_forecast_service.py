import json
import math
import tempfile
import unittest
from pathlib import Path

from sj_trader.indicators import Candle
from sj_trader.ml_forecaster import ChronologicalSoftmaxModel, FEATURE_NAMES
from sj_trader.model_artifacts import ModelArtifactError
from sj_trader.prediction_ledger import PredictionLedger
from sj_trader.forecast_service import (
    ForecastServiceError, load_active_model_snapshot,
    run_forecast_cycle, save_active_model_snapshot,
)


def make_candles(count=36, interval=60000):
    rows = []
    price = 10000.0
    for i in range(count):
        price *= math.exp(0.001 * math.sin(i * 0.7) + 0.0002)
        op = price * (1 - 0.0003 * math.cos(i))
        hi, lo = max(op, price) * 1.002, min(op, price) * 0.998
        rows.append(Candle.from_values(
            (i + 1) * interval,
            *(format(x, ".12f") for x in (op, hi, lo, price, 100 + i))))
    return tuple(rows)


def sample_model():
    n = len(FEATURE_NAMES)
    return ChronologicalSoftmaxModel(
        [0.0] * n, [1.0] * n,
        [[0.01] * n, [-0.02] * n, [0.03] * n],
        [0.1, -0.1, 0.0], 3, 12.0, 500, 200, "a" * 64)


class ForecastServiceTests(unittest.TestCase):
    def test_snapshot_is_content_addressed_and_loadable(self):
        with tempfile.TemporaryDirectory() as folder:
            first = save_active_model_snapshot(sample_model(), folder, interval_ms=60000)
            second = save_active_model_snapshot(sample_model(), folder, interval_ms=60000)
            self.assertEqual(first.digest, second.digest)
            self.assertEqual(first.path, second.path)
            model, loaded = load_active_model_snapshot(folder, interval_ms=60000)
            self.assertEqual(loaded.digest, first.digest)
            self.assertEqual(model.VERSION, sample_model().VERSION)
            self.assertTrue(first.path.exists())

    def test_cycle_is_idempotent_and_resolves_only_matured_labels(self):
        rows = make_candles()
        with tempfile.TemporaryDirectory() as folder, PredictionLedger(":memory:") as ledger:
            snapshot = save_active_model_snapshot(sample_model(), folder, interval_ms=60000)
            first = run_forecast_cycle(ledger, folder, rows[:32], interval_ms=60000,
                                       now_ms=rows[31].timestamp_ms + 60000)
            self.assertTrue(first.recorded)
            self.assertEqual(first.pending, 1)
            stored = ledger._db.execute("SELECT regime,regime_config_sha256,regime_source FROM forecasts").fetchone()
            self.assertEqual(stored["regime"], "unknown")
            self.assertEqual(len(stored["regime_config_sha256"]), 64)
            self.assertEqual(stored["regime_source"], "causal_regimes_v1")
            repeated = run_forecast_cycle(ledger, folder, rows[:32], interval_ms=60000,
                                          now_ms=rows[31].timestamp_ms + 60000)
            self.assertFalse(repeated.recorded)
            self.assertEqual(repeated.total, 1)

            # The target candle is index 34; its close occurs at index 35 start + interval.
            matured = run_forecast_cycle(ledger, folder, rows[:36], interval_ms=60000,
                                         now_ms=rows[35].timestamp_ms + 60000)
            self.assertEqual(matured.resolved, 1)
            self.assertEqual(matured.labelled, 1)
            self.assertEqual(matured.pending, 1)
            self.assertEqual(matured.total, 2)
            self.assertEqual(matured.model_version, snapshot.model_version)

    def test_rejects_unclosed_candle_and_gapped_history(self):
        rows = make_candles()
        with tempfile.TemporaryDirectory() as folder, PredictionLedger(":memory:") as ledger:
            save_active_model_snapshot(sample_model(), folder, interval_ms=60000)
            with self.assertRaises(ForecastServiceError):
                run_forecast_cycle(ledger, folder, rows[:32], interval_ms=60000,
                                   now_ms=rows[31].timestamp_ms)
            broken = rows[:25] + rows[26:32]
            with self.assertRaises(ForecastServiceError):
                run_forecast_cycle(ledger, folder, broken, interval_ms=60000,
                                   now_ms=rows[31].timestamp_ms + 60000)

    def test_rejects_pointer_path_tampering(self):
        with tempfile.TemporaryDirectory() as folder:
            save_active_model_snapshot(sample_model(), folder, interval_ms=60000)
            pointer = Path(folder) / "active-btcirt-60000.json"
            value = json.loads(pointer.read_text(encoding="utf-8"))
            value["artifact"] = "../outside.json"
            pointer.write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaises(ForecastServiceError):
                load_active_model_snapshot(folder, interval_ms=60000)

    def test_artifact_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = save_active_model_snapshot(sample_model(), folder, interval_ms=60000)
            snapshot.path.write_text("{}", encoding="utf-8")
            with self.assertRaises(ModelArtifactError):
                load_active_model_snapshot(folder, interval_ms=60000)


if __name__ == "__main__":
    unittest.main()
