import math
import unittest
from sj_trader.indicators import Candle
from sj_trader.ml_forecaster import train_chronological_model
from sj_trader.prediction_ledger import PredictionLedger
from sj_trader.forecast_tracking import ForecastTrackingError, record_latest_forecast, resolve_matured_forecasts

def make_candles(count=900, interval=60000):
    rows=[]
    price=10000.0
    for i in range(count):
        phase=(i//35)%3
        drift=0.002 if phase==0 else -0.002 if phase==1 else 0.0
        price *= math.exp(drift+0.0015*math.sin(i*1.7))
        op=price*(1-0.0004*math.cos(i))
        rows.append(Candle.from_values((i+1)*interval, *(format(x,".12f") for x in
            (op,max(op,price)*1.002,min(op,price)*0.998,price,100+20*abs(math.sin(i))))))
    return tuple(rows)

class ForecastTrackingTests(unittest.TestCase):
    def test_records_and_resolves_only_after_exact_target_close(self):
        rows=make_candles(910)
        training=rows[:900]
        report=train_chronological_model(training,interval_ms=60000,epochs=20)
        model=report.model
        with PredictionLedger(":memory:") as ledger:
            pid=record_latest_forecast(ledger,model,training,interval_ms=60000)
            due=training[-1].timestamp_ms+(model.horizon+1)*60000
            self.assertEqual(len(ledger.pending_due(now_ms=due)),1)
            result=resolve_matured_forecasts(ledger,rows[:902],interval_ms=60000,
                now_ms=due,edge_bps=model.edge_bps)
            self.assertEqual(result,(0,1))
            result=resolve_matured_forecasts(ledger,rows[:903],interval_ms=60000,
                now_ms=due,edge_bps=model.edge_bps)
            self.assertEqual(result,(1,0))
            labelled=ledger.labelled_observations(model_version=model.VERSION)
            self.assertEqual(len(labelled),1)
            self.assertIn(labelled[0].actual_class,(0,1,2))
            with self.assertRaises(ValueError):
                ledger.resolve(pid,actual_class=labelled[0].actual_class,observed_at_ms=due)

    def test_rejects_gaps_and_nonfinite_threshold(self):
        rows=make_candles()
        model=train_chronological_model(rows,interval_ms=60000,epochs=20).model
        with PredictionLedger(":memory:") as ledger:
            with self.assertRaises(ForecastTrackingError):
                record_latest_forecast(ledger,model,rows[:100]+rows[101:],interval_ms=60000)
            with self.assertRaises(ForecastTrackingError):
                resolve_matured_forecasts(ledger,rows,interval_ms=60000,
                    now_ms=rows[-1].timestamp_ms+60000,edge_bps=float("nan"))

if __name__=="__main__": unittest.main()