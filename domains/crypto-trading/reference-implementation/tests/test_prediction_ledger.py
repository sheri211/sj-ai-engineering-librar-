import unittest
from sj_trader.prediction_ledger import PredictionLedger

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

    def test_duplicate_forecast_and_invalid_probabilities_rejected(self):
        with PredictionLedger(":memory:") as ledger:
            args=dict(symbol="BTCIRT",predicted_at_ms=1000,horizon_ms=1000,probabilities=(0.2,0.3,0.5),
                model_version="v1",dataset_sha256="b"*64)
            ledger.record(**args)
            with self.assertRaises(Exception): ledger.record(**args)
            with self.assertRaises(ValueError): ledger.record(**{**args,"predicted_at_ms":2000,"probabilities":(0.2,0.2,0.2)})

if __name__=="__main__": unittest.main()