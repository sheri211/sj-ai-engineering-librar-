import math
import unittest

from sj_trader.indicators import Candle
from sj_trader.ml_forecaster import ForecastError
from sj_trader.ml_model_selection import evaluate_nested_model_selection, _block_bootstrap_lower_bound


def candles(count=800, interval=60000):
    result = []
    close = 10000.0
    for i in range(count):
        regime = (i // 35) % 3
        drift = 0.002 if regime == 0 else -0.002 if regime == 1 else 0.0
        close *= math.exp(drift + 0.0015 * math.sin(i * 1.7))
        op = close * (1 - 0.0004 * math.cos(i))
        hi, lo = max(op, close) * 1.002, min(op, close) * 0.998
        result.append(Candle.from_values((i + 1) * interval,
            *(format(x, ".12f") for x in (op, hi, lo, close, 100 + 20 * abs(math.sin(i))))))
    return tuple(result)


class NestedModelSelectionTests(unittest.TestCase):
    def test_tuning_is_inner_train_only_and_outer_test_is_chronological(self):
        rows = candles()
        report = evaluate_nested_model_selection(rows, interval_ms=60000,
            min_train_candles=500, test_block_candles=30, max_folds=3)
        self.assertEqual(len(report.folds), 3)
        for fold in report.folds:
            self.assertEqual(len(fold.candidate_scores), 15)
            self.assertTrue(any(score.name.startswith("gaussian_nb_")
                                for score in fold.candidate_scores))
            self.assertTrue(any(score.name.startswith("decision_tree_")
                                for score in fold.candidate_scores))
            self.assertEqual(sum(score.name.startswith("decision_tree_")
                                 for score in fold.candidate_scores), 6)
            self.assertTrue(any(score.name.startswith("softmax_")
                                for score in fold.candidate_scores))
            self.assertTrue(all(score.epochs == 160 for score in fold.candidate_scores
                                if score.name.startswith("softmax_")))
            self.assertTrue(all(score.epochs == 0 for score in fold.candidate_scores
                                if score.name.startswith("gaussian_nb_")))
            self.assertIn(fold.selected_model, {score.name for score in fold.candidate_scores})
            self.assertEqual(fold.predictions, 30)
            self.assertTrue(0 <= fold.selected_accuracy <= 1)
            self.assertTrue(0 <= fold.majority_accuracy <= 1)
        for left, right in zip(report.folds, report.folds[1:]):
            self.assertLess(left.test_end_ms, right.test_start_ms)
            self.assertLess(left.train_end_ms, right.test_start_ms)
        self.assertTrue(0 <= report.selected_log_loss)
        self.assertTrue(0 <= report.selected_brier <= 2)


    def test_block_bootstrap_detects_only_robust_paired_accuracy_edges(self):
        positive = [1] * 120 + [0] * 120
        negative = [-1] * 120 + [0] * 120
        positive_lower = _block_bootstrap_lower_bound(
            positive, block_size=24, samples=500)
        negative_lower = _block_bootstrap_lower_bound(
            negative, block_size=24, samples=500)
        self.assertGreater(positive_lower, 0)
        self.assertLessEqual(negative_lower, 0)

    def test_block_bootstrap_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            _block_bootstrap_lower_bound([], block_size=24)
        with self.assertRaises(ValueError):
            _block_bootstrap_lower_bound([1, 0], block_size=0)

    def test_rejects_gapped_history(self):
        rows = list(candles())
        c = rows[300]
        rows[300] = Candle.from_values(c.timestamp_ms + 1,
            c.open, c.high, c.low, c.close, c.volume)
        with self.assertRaises(ForecastError):
            evaluate_nested_model_selection(rows, interval_ms=60000,
                min_train_candles=500, test_block_candles=30, max_folds=3)


if __name__ == "__main__":
    unittest.main()
