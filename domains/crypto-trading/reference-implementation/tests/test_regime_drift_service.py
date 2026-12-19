import unittest
from sj_trader.prediction_ledger import PredictionLedger
from sj_trader.drift_service import evaluate_persisted_regime_drift
from sj_trader.regimes import MarketRegime, RegimePoint


class PersistedRegimeDriftTests(unittest.TestCase):
    def test_drift_is_detected_separately_for_mature_regime_windows(self):
        with PredictionLedger(":memory:") as ledger:
            regime_map = {}
            for i in range(80):
                ts = 10000 + i * 1000
                regime = MarketRegime.TREND_UP if i % 2 == 0 else MarketRegime.RANGE
                regime_map[ts] = RegimePoint(ts, regime, None, None, 1)
                local_index = i // 2
                pid = ledger.record(symbol="BTCIRT", predicted_at_ms=ts,
                    horizon_ms=100, probabilities=(0.9, 0.05, 0.05),
                    features=(float(local_index if local_index < 20 else local_index + 100),),
                    model_version="frozen-v1", dataset_sha256="a" * 64)
                ledger.resolve(pid, actual_class=0 if local_index < 20 else 1, observed_at_ms=ts + 100)
            report = evaluate_persisted_regime_drift(ledger, model_version="frozen-v1",
                regime_by_timestamp=regime_map, baseline_size=20, current_size=20)
            by_regime = {item.regime: item for item in report.slices}
            self.assertEqual(report.total_labelled, 80)
            self.assertEqual(by_regime["trend_up"].status, "drift_detected")
            self.assertEqual(by_regime["range"].status, "drift_detected")
            self.assertIn("out_of_sample_accuracy_drop", by_regime["range"].report.alerts)

    def test_missing_regime_annotations_are_not_invented(self):
        with PredictionLedger(":memory:") as ledger:
            for i in range(30):
                ts = 1000 + i * 1000
                pid = ledger.record(symbol="BTCIRT", predicted_at_ms=ts, horizon_ms=100,
                    probabilities=(0.2, 0.3, 0.5), model_version="v1", dataset_sha256="b" * 64)
                ledger.resolve(pid, actual_class=2, observed_at_ms=ts + 100)
            report = evaluate_persisted_regime_drift(ledger, model_version="v1",
                regime_by_timestamp={}, baseline_size=20, current_size=20)
            self.assertEqual(report.total_labelled, 30)
            self.assertEqual(report.slices, ())

    def test_incomplete_regime_window_is_warming_up(self):
        with PredictionLedger(":memory:") as ledger:
            mapping = {}
            for i in range(25):
                ts = 1000 + i * 1000
                mapping[ts] = RegimePoint(ts, MarketRegime.RANGE, None, None, 0)
                pid = ledger.record(symbol="BTCIRT", predicted_at_ms=ts, horizon_ms=100,
                    probabilities=(0.2, 0.3, 0.5), model_version="v1", dataset_sha256="c" * 64)
                ledger.resolve(pid, actual_class=2, observed_at_ms=ts + 100)
            report = evaluate_persisted_regime_drift(ledger, model_version="v1",
                regime_by_timestamp=mapping, baseline_size=20, current_size=20)
            self.assertEqual(report.slices[0].status, "warming_up")
            self.assertEqual(report.slices[0].current_samples, 5)

    def test_rejects_mismatched_regime_map_key(self):
        with PredictionLedger(":memory:") as ledger:
            with self.assertRaises(ValueError):
                evaluate_persisted_regime_drift(ledger, model_version="v1",
                    regime_by_timestamp={1: RegimePoint(2, MarketRegime.RANGE, None, None, 0)},
                    baseline_size=20, current_size=20)


if __name__ == "__main__":
    unittest.main()
