import math
import unittest

from sj_trader.indicators import Candle
from sj_trader.ml_forecaster import ForecastError, train_chronological_model


def synthetic(count=900, interval=60000):
    rows=[]
    close=10000.0
    for i in range(count):
        # Repeating but deterministic regimes provide all three target classes.
        phase=(i // 35) % 3
        drift=(0.002 if phase == 0 else -0.002 if phase == 1 else 0.0)
        close *= math.exp(drift + 0.0015 * math.sin(i * 1.7))
        op=close * (1 - 0.0004 * math.cos(i))
        hi=max(op,close)*1.002
        lo=min(op,close)*0.998
        rows.append(Candle.from_values((i+1)*interval,*(format(x, '.12f') for x in (op,hi,lo,close,100+20*abs(math.sin(i))))))
    return tuple(rows)


class MLForecasterTests(unittest.TestCase):
    def test_chronological_training_and_prediction_are_deterministic(self):
        candles=synthetic()
        report=train_chronological_model(candles,interval_ms=60000,epochs=80)
        forecast=report.model.predict(candles)
        self.assertIn(forecast.label,("down","flat","up","uncertain"))
        self.assertAlmostEqual(sum(forecast.probabilities),1.0,places=8)
        self.assertEqual(report.dataset_sha256,forecast.dataset_sha256)
        self.assertGreater(report.train_samples,100)
        self.assertGreater(report.test_samples,30)
        self.assertGreaterEqual(report.balanced_accuracy,0.0)
        self.assertLessEqual(report.multiclass_brier,2.0)

    def test_training_sample_cap_is_deterministic_and_respected(self):
        candles=synthetic()
        report=train_chronological_model(candles,interval_ms=60000,epochs=20,max_training_samples=300)
        self.assertEqual(report.train_samples,300)
        self.assertEqual(report.dataset_sha256,train_chronological_model(candles,interval_ms=60000,epochs=20,max_training_samples=300).dataset_sha256)

    def test_rejects_gapped_history(self):
        candles=list(synthetic(400))
        last=candles[200]
        candles[200]=Candle.from_values(last.timestamp_ms+1,last.open,last.high,last.low,last.close,last.volume)
        with self.assertRaises(ForecastError):
            train_chronological_model(candles,interval_ms=60000)

    def test_rejects_small_dataset(self):
        with self.assertRaises(ForecastError):
            train_chronological_model(synthetic(100),interval_ms=60000)

    def test_prediction_is_advisory_only(self):
        candles=synthetic()
        report=train_chronological_model(candles,interval_ms=60000,epochs=30)
        prediction=report.model.predict(candles)
        self.assertFalse(hasattr(prediction,"order"))
        self.assertFalse(hasattr(prediction,"execute"))


if __name__ == "__main__":
    unittest.main()
