import unittest
from sj_trader.prediction_ledger import PredictionLedger
from sj_trader.drift_service import evaluate_persisted_drift

class PredictionLedgerTests(unittest.TestCase):
    def test_delayed_label_cannot_be_attached_before_horizon(self):
        with PredictionLedger(":memory:") as ledger:
            pid=ledger.record(symbol="BTCIRT",predicted_at_ms=1000,horizon_ms=300000,
                probabilities=(0.1,0.2,0.7),features=(1.2,0.4),model_version="v1",dataset_sha256="a"*64)
            self.assertEqual(len(ledger.pending_due(now_ms=300000)),0)
            due=ledger.pending_due(now_ms=301000)
            self.assertEqual(len(due),1)
            with self.assertRaises(ValueError): ledger.resolve(pid,actual_class=2,observed_at_ms=300999)
            obs=ledger.resolve(pid,actual_class=2,observed_at_ms=301000)
            self.assertEqual(obs.actual_class,2)
            self.assertEqual(len(ledger.labelled_observations(model_version="v1")),1)
            with self.assertRaises(ValueError): ledger.resolve(pid,actual_class=2,observed_at_ms=302000)

    def test_persisted_drift_uses_only_delayed_labelled_rows(self):
        with PredictionLedger(":memory:") as ledger:
            for i in range(40):
                ts=1000+i*1000
                pid=ledger.record(symbol="BTCIRT",predicted_at_ms=ts,horizon_ms=100,
                    probabilities=(0.9,0.05,0.05),features=(float(i if i<20 else i+100),),
                    model_version="v1",dataset_sha256="c"*64)
                ledger.resolve(pid,actual_class=0 if i<20 else 1,observed_at_ms=ts+100)
            report=evaluate_persisted_drift(ledger,model_version="v1",baseline_size=20,current_size=20)
            self.assertEqual(report.status,"drift_detected")
            self.assertIn("out_of_sample_accuracy_drop",report.alerts)

    def test_persisted_drift_compares_frozen_baseline_with_latest_window(self):
        with PredictionLedger(":memory:") as ledger:
            for i in range(60):
                ts=1000+i*1000
                actual=i%3
                predicted=actual if i<40 else (actual+1)%3
                probabilities=tuple(0.8 if k==predicted else 0.1 for k in range(3))
                pid=ledger.record(symbol="BTCIRT",predicted_at_ms=ts,horizon_ms=100,
                    probabilities=probabilities,features=(0.0,),model_version="recent-v1",
                    dataset_sha256="e"*64)
                ledger.resolve(pid,actual_class=actual,observed_at_ms=ts+100)
            report=evaluate_persisted_drift(ledger,model_version="recent-v1",
                baseline_size=20,current_size=20)
            self.assertEqual(report.status,"drift_detected")
            self.assertIn("out_of_sample_accuracy_drop",report.alerts)

    def test_counts_report_only_requested_model(self):
        with PredictionLedger(":memory:") as ledger:
            pid=ledger.record(symbol="BTCIRT",predicted_at_ms=1000,horizon_ms=100,
                probabilities=(0.2,0.3,0.5),model_version="v1",dataset_sha256="d"*64)
            ledger.record(symbol="BTCIRT",predicted_at_ms=2000,horizon_ms=100,
                probabilities=(0.2,0.3,0.5),model_version="v2",dataset_sha256="e"*64)
            ledger.resolve(pid,actual_class=2,observed_at_ms=1100)
            self.assertEqual(ledger.counts(model_version="v1"),
                {"total":1,"labelled":1,"pending":0})
            self.assertEqual(ledger.counts(model_version="v2"),
                {"total":1,"labelled":0,"pending":1})

    def test_pending_queries_can_be_scoped_by_model_and_symbol(self):
        with PredictionLedger(":memory:") as ledger:
            for symbol, version, ts in (("BTCIRT","v1",1000),("BTCIRT","v2",2000),("ETHIRT","v1",3000)):
                ledger.record(symbol=symbol,predicted_at_ms=ts,horizon_ms=100,
                    probabilities=(0.2,0.3,0.5),model_version=version,dataset_sha256="f"*64)
            self.assertEqual(len(ledger.pending_due(now_ms=5000,model_version="v1",symbol="BTCIRT")),1)
            self.assertEqual(len(ledger.pending_due(now_ms=5000,model_version="v2",symbol="BTCIRT")),1)
            self.assertEqual(len(ledger.pending_due(now_ms=5000,symbol="ETHIRT")),1)

    def test_duplicate_forecast_and_invalid_probabilities_rejected(self):
        with PredictionLedger(":memory:") as ledger:
            args=dict(symbol="BTCIRT",predicted_at_ms=1000,horizon_ms=1000,probabilities=(0.2,0.3,0.5),
                model_version="v1",dataset_sha256="b"*64)
            ledger.record(**args)
            with self.assertRaises(Exception): ledger.record(**args)
            with self.assertRaises(ValueError): ledger.record(**{**args,"predicted_at_ms":2000,"probabilities":(0.2,0.2,0.2)})

if __name__=="__main__": unittest.main()