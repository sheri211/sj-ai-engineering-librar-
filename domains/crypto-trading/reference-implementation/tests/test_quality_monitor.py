import unittest
from sj_trader.prediction_ledger import PredictionLedger
from sj_trader.quality_monitor import evaluate_model_quality, promotion_quality_blockers

def add_observations(ledger, count=300):
    for i in range(count):
        ts=1_000_000+i*1000
        actual=i%3
        predicted=actual if i<count-100 else (actual+1)%3
        probs=tuple(0.8 if k==predicted else 0.1 for k in range(3))
        pid=ledger.record(symbol="BTCIRT",predicted_at_ms=ts,horizon_ms=100,
            probabilities=probs,features=(0.0,),model_version="frozen-v1",
            dataset_sha256="a"*64,regime="trend_up",regime_config_sha256="b"*64,
            regime_source="causal_regimes_v1")
        ledger.resolve(pid,actual_class=actual,observed_at_ms=ts+100)

class ModelQualityMonitorTests(unittest.TestCase):
    def test_comparison_detects_recent_accuracy_and_probability_degradation(self):
        with PredictionLedger(":memory:") as ledger:
            add_observations(ledger,400)
            report=evaluate_model_quality(ledger,model_version="frozen-v1",
                window_size=100,windows=3)
            self.assertEqual([w.samples for w in report.windows],[100,100,100])
            self.assertEqual(report.windows[0].accuracy,1.0)
            self.assertEqual(report.windows[-1].accuracy,0.0)
            codes={a.code for a in report.alerts}
            self.assertIn("accuracy_degradation",codes)
            self.assertIn("brier_degradation",codes)
            self.assertTrue(report.promotion_blocked)

    def test_promotion_guard_requires_clear_overall_and_regime_windows(self):
        with PredictionLedger(":memory:") as ledger:
            add_observations(ledger)
            report=evaluate_model_quality(ledger,model_version="frozen-v1",window_size=100)
            blockers=promotion_quality_blockers(report)
            self.assertIn("model_quality_guard_blocked",blockers)

    def test_one_regime_cannot_clear_promotion_coverage(self):
        with PredictionLedger(":memory:") as ledger:
            for i in range(400):
                ts=2_000_000+i*1000
                actual=i%3
                pid=ledger.record(symbol="BTCIRT",predicted_at_ms=ts,horizon_ms=100,
                    probabilities=tuple(0.8 if k==actual else 0.1 for k in range(3)),
                    features=(0.0,),model_version="single-regime-v1",
                    dataset_sha256="f"*64,regime="trend_up",
                    regime_config_sha256="b"*64,regime_source="causal_regimes_v1")
                ledger.resolve(pid,actual_class=actual,observed_at_ms=ts+100)
            report=evaluate_model_quality(ledger,model_version="single-regime-v1",
                window_size=100,windows=3)
            self.assertTrue(report.promotion_blocked)
            self.assertIn("insufficient_regime_coverage",{a.code for a in report.alerts})
            self.assertIn("insufficient_matured_regime_coverage",
                promotion_quality_blockers(report))

    def test_insufficient_evidence_is_not_reported_as_healthy(self):
        with PredictionLedger(":memory:") as ledger:
            add_observations(ledger,40)
            report=evaluate_model_quality(ledger,model_version="frozen-v1",
                window_size=100,windows=3)
            self.assertTrue(report.promotion_blocked)
            self.assertIn("insufficient_matured_evidence",{a.code for a in report.alerts})

if __name__=="__main__": unittest.main()
