import json
import tempfile
import unittest
from pathlib import Path

from sj_trader.ml_forecaster import ChronologicalSoftmaxModel, FEATURE_NAMES
from sj_trader.model_artifacts import ModelArtifactError, load_model, save_model


def sample_model():
    n = len(FEATURE_NAMES)
    return ChronologicalSoftmaxModel(
        [0.0] * n, [1.0] * n, [[0.01] * n, [-0.02] * n, [0.03] * n],
        [0.1, -0.1, 0.0], 3, 12.0, 500, 200, "a" * 64)


class ModelArtifactTests(unittest.TestCase):
    def test_round_trip_preserves_predictions_and_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.json"
            original = sample_model()
            digest = save_model(original, path)
            restored, loaded_digest = load_model(path)
            self.assertEqual(digest, loaded_digest)
            features = [0.2] * len(FEATURE_NAMES)
            self.assertEqual(original.probabilities_for_features(features),
                             restored.probabilities_for_features(features))
            self.assertNotIn("pickle", path.read_text(encoding="utf-8").lower())

    def test_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.json"
            save_model(sample_model(), path)
            document = json.loads(path.read_text(encoding="utf-8"))
            document["payload"]["bias"][0] += 1
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ModelArtifactError):
                load_model(path)

    def test_duplicate_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.json"
            path.write_text('{"payload":{},"payload":{},"artifact_sha256":"x"}', encoding="utf-8")
            with self.assertRaises(ModelArtifactError):
                load_model(path)

    def test_non_finite_model_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.json"
            n = len(FEATURE_NAMES)
            bad = ChronologicalSoftmaxModel(
                [float("nan")] + [0.0] * (n - 1), [1.0] * n,
                [[0.0] * n for _ in range(3)], [0.0] * 3,
                3, 12.0, 500, 200, "a" * 64)
            with self.assertRaises(ModelArtifactError):
                save_model(bad, path)

    def test_oversized_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.json"
            path.write_bytes(b" " * (2 * 1024 * 1024 + 1))
            with self.assertRaises(ModelArtifactError):
                load_model(path)


if __name__ == "__main__":
    unittest.main()
