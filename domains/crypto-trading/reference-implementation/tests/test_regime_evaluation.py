import unittest
from sj_trader.regimes import MarketRegime, RegimePoint
from sj_trader.regime_evaluation import evaluate_by_regime, RegimeEvaluationError


def point(regime, ts):
    return RegimePoint(ts, regime, None, None, 0)


class RegimeEvaluationTests(unittest.TestCase):
    def test_reports_separate_regimes_and_abstention_coverage(self):
        probs = ((0.8, 0.1, 0.1), (0.4, 0.3, 0.3), (0.1, 0.1, 0.8))
        labels = (0, 2, 2)
        regimes = (point(MarketRegime.TREND_UP, 1),
                   point(MarketRegime.RANGE, 2),
                   point(MarketRegime.HIGH_VOLATILITY, 3))
        report = evaluate_by_regime(probs, labels, regimes, confidence_threshold=0.55)
        self.assertEqual(report.samples, 3)
        self.assertEqual(report.total_acted, 2)
        self.assertEqual(report.total_abstained, 1)
        self.assertAlmostEqual(report.overall_coverage, 2/3)
        by_name = {item.regime: item for item in report.slices}
        self.assertEqual(by_name["range"].acted, 0)
        self.assertIsNone(by_name["range"].accuracy_when_acted)
        self.assertEqual(by_name["trend_up"].accuracy_when_acted, 1.0)
        self.assertEqual(by_name["high_volatility"].accuracy_when_acted, 1.0)

    def test_brier_and_log_loss_include_abstained_forecasts(self):
        report = evaluate_by_regime(
            ((0.4, 0.3, 0.3),), (1,), (point(MarketRegime.RANGE, 1),),
            confidence_threshold=0.8)
        row = report.slices[0]
        self.assertEqual(row.acted, 0)
        self.assertGreater(row.brier_score, 0)
        self.assertGreater(row.log_loss, 0)

    def test_rejects_misaligned_inputs(self):
        with self.assertRaises(RegimeEvaluationError):
            evaluate_by_regime(((0.8, 0.1, 0.1),), (0,), ())

    def test_rejects_invalid_probability_and_threshold(self):
        with self.assertRaises(RegimeEvaluationError):
            evaluate_by_regime(((0.8, 0.8, 0.1),), (0,),
                               (point(MarketRegime.RANGE, 1),))
        with self.assertRaises(RegimeEvaluationError):
            evaluate_by_regime(((0.8, 0.1, 0.1),), (0,),
                               (point(MarketRegime.RANGE, 1),),
                               confidence_threshold=0.2)

    def test_empty_acted_slice_is_not_reported_as_zero_accuracy(self):
        report = evaluate_by_regime(
            ((0.34, 0.33, 0.33),), (0,), (point(MarketRegime.UNKNOWN, 1),),
            confidence_threshold=0.9)
        self.assertIsNone(report.slices[0].accuracy_when_acted)


if __name__ == "__main__":
    unittest.main()
