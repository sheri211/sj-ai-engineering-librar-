import math
import unittest
from sj_trader.indicators import Candle
from sj_trader.ml_forecaster import ForecastError
from sj_trader.ml_walk_forward import evaluate_expanding_walk_forward

def make_candles(count=900, interval=60000):
    rows=[]; close=10000.0
    for i in range(count):
        phase=(i//35)%3
        drift=0.002 if phase==0 else -0.002 if phase==1 else 0.0
        close *= math.exp(drift + 0.0015*math.sin(i*1.7))
        op=close*(1-0.0004*math.cos(i)); hi=max(op,close)*1.002; lo=min(op,close)*0.998
        rows.append(Candle.from_values((i+1)*interval,*(format(x,".12f") for x in (op,hi,lo,close,100+20*abs(math.sin(i))))))
    return tuple(rows)

class WalkForwardTests(unittest.TestCase):
    def test_expanding_folds_are_chronological_and_out_of_sample(self):
        rows=make_candles()
        result=evaluate_expanding_walk_forward(rows,interval_ms=60000,min_train_candles=350,
            test_block_candles=100,max_folds=3,epochs=40)
        self.assertEqual(len(result.folds),3)
        self.assertEqual(result.predictions,300)
        for left,right in zip(result.folds,result.folds[1:]):
            self.assertLess(left.test_end_ms,right.test_start_ms)
            self.assertLess(left.train_end_ms,right.test_start_ms)
        for fold in result.folds:
            self.assertGreaterEqual(fold.calibration_samples, 30)
            self.assertTrue(0.25 <= fold.calibration_temperature <= 4.0)
        self.assertTrue(0 <= result.accuracy <= 1)
        self.assertTrue(0 <= result.always_flat_accuracy <= 1)
        self.assertTrue(0 <= result.majority_class_accuracy <= 1)
        self.assertGreaterEqual(result.majority_class_accuracy, result.always_flat_accuracy)
        self.assertTrue(0 <= result.brier_score <= 2)
        for fold in result.folds:
            self.assertGreaterEqual(fold.majority_class_accuracy, fold.always_flat_accuracy)

    def test_rejects_gapped_data(self):
        rows=list(make_candles())
        x=rows[200]
        rows[200]=Candle.from_values(x.timestamp_ms+1,x.open,x.high,x.low,x.close,x.volume)
        with self.assertRaises(ForecastError):
            evaluate_expanding_walk_forward(rows,interval_ms=60000)

if __name__=="__main__": unittest.main()