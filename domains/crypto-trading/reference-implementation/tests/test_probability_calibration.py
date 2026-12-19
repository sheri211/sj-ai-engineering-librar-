import unittest

from sj_trader.probability_calibration import (
    CalibrationError, apply_temperature, fit_temperature,
)


class ProbabilityCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.probabilities = [(0.90, 0.05, 0.05)] * 100
        self.labels = [0] * 70 + [1] * 20 + [2] * 10

    def test_temperature_scaling_improves_overconfident_calibration_log_loss(self):
        report = fit_temperature(self.probabilities, self.labels, min_samples=50)
        self.assertGreater(report.temperature, 1.0)
        self.assertLess(report.log_loss_after, report.log_loss_before)
        self.assertEqual(report.samples, 100)
        self.assertTrue(0.0 <= report.ece_after <= 1.0)
        self.assertTrue(0.0 <= report.max_error_after <= 1.0)
        self.assertTrue(report.bins_before)
        self.assertTrue(report.bins_after)

    def test_apply_temperature_preserves_probability_simplex(self):
        rows = apply_temperature([(0.8, 0.1, 0.1), (0.2, 0.3, 0.5)], 2.0)
        for row in rows:
            self.assertAlmostEqual(sum(row), 1.0, places=12)
            self.assertTrue(all(0.0 <= value <= 1.0 for value in row))

    def test_rejects_small_or_mismatched_calibration_data(self):
        with self.assertRaises(CalibrationError):
            fit_temperature(self.probabilities[:20], self.labels[:20])
        with self.assertRaises(CalibrationError):
            fit_temperature(self.probabilities, self.labels[:-1])

    def test_rejects_invalid_probabilities_and_labels(self):
        bad_rows = [(0.8, 0.3, 0.1)] * 50
        with self.assertRaises(CalibrationError):
            fit_temperature(bad_rows, [0] * 50)
        with self.assertRaises(CalibrationError):
            fit_temperature(self.probabilities, [3] * 100)

    def test_rejects_invalid_temperature(self):
        with self.assertRaises(CalibrationError):
            apply_temperature([(0.5, 0.3, 0.2)], float("nan"))


if __name__ == "__main__":
    unittest.main()
