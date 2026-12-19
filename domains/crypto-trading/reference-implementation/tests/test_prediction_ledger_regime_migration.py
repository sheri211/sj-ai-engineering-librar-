import sqlite3
import tempfile
import unittest
from pathlib import Path
from sj_trader.prediction_ledger import PredictionLedger

class PredictionLedgerRegimeMigrationTests(unittest.TestCase):
    def test_existing_database_is_migrated_without_losing_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"legacy.sqlite3"
            db=sqlite3.connect(path)
            db.execute("""CREATE TABLE forecasts (
                id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, predicted_at_ms INTEGER NOT NULL,
                label_due_at_ms INTEGER NOT NULL, probabilities_json TEXT NOT NULL, features_json TEXT NOT NULL,
                model_version TEXT NOT NULL, dataset_sha256 TEXT NOT NULL, actual_class INTEGER,
                labelled_at_ms INTEGER, UNIQUE(symbol,predicted_at_ms,model_version))""")
            db.execute("INSERT INTO forecasts VALUES(1,'BTCIRT',1000,2000,'[0.2,0.3,0.5]','[]','old-v1',?,2,2000)",("a"*64,))
            db.commit(); db.close()
            with PredictionLedger(path) as ledger:
                row=ledger._db.execute("SELECT * FROM forecasts WHERE id=1").fetchone()
                self.assertEqual(row["model_version"],"old-v1")
                self.assertIsNone(row["regime"])
                self.assertIsNone(row["regime_config_sha256"])
                self.assertIsNone(row["regime_source"])
                self.assertEqual(len(ledger.labelled_observations(model_version="old-v1")),1)

    def test_regime_metadata_roundtrip_and_validation(self):
        with PredictionLedger(":memory:") as ledger:
            pid=ledger.record(symbol="BTCIRT",predicted_at_ms=1000,horizon_ms=100,
                probabilities=(0.2,0.3,0.5),model_version="v1",dataset_sha256="b"*64,
                regime="trend_up",regime_config_sha256="c"*64,regime_source="causal_regimes_v1")
            ledger.resolve(pid,actual_class=2,observed_at_ms=1100)
            rows=ledger.labelled_regime_observations(model_version="v1")
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0].regime,"trend_up")
            self.assertEqual(rows[0].regime_config_sha256,"c"*64)
            self.assertEqual(rows[0].regime_source,"causal_regimes_v1")
            with self.assertRaises(ValueError):
                ledger.record(symbol="BTCIRT",predicted_at_ms=2000,horizon_ms=100,
                    probabilities=(0.2,0.3,0.5),model_version="v1",dataset_sha256="b"*64,
                    regime="bullish_magic")

    def test_legacy_rows_are_not_fabricated_into_regime_groups(self):
        with PredictionLedger(":memory:") as ledger:
            pid=ledger.record(symbol="BTCIRT",predicted_at_ms=1000,horizon_ms=100,
                probabilities=(0.2,0.3,0.5),model_version="v1",dataset_sha256="d"*64)
            ledger.resolve(pid,actual_class=2,observed_at_ms=1100)
            self.assertEqual(ledger.labelled_regime_observations(model_version="v1"),())

if __name__=="__main__": unittest.main()
