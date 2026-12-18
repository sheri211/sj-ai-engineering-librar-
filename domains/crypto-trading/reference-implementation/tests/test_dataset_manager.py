import json
import tempfile
import unittest
from pathlib import Path
from sj_trader.storage import NobitexMarketStore
from sj_trader.historical_data import NobitexHistoricalCandleClient
from sj_trader.dataset_manager import HistoricalDatasetManager


class DatasetManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=NobitexMarketStore(Path(self.tmp.name)/"db.sqlite")
        self.calls=[]
        def transport(url, timeout):
            self.calls.append(url)
            page=int(url.split("page=")[1])
            rows=[] if page==2 else [{"t":1700000040,"o":"100","h":"101","l":"99","c":"100","v":"1"}]
            if page==1:
                return json.dumps({"s":"ok","t":[1700000040],"o":["100"],"h":["101"],"l":["99"],"c":["100"],"v":["1"]}).encode()
            return json.dumps({"s":"no_data"}).encode()
        self.client=NobitexHistoricalCandleClient(transport=transport)
        self.manager=HistoricalDatasetManager(self.store,self.client,
            clock_ms=lambda:1700000200000)
    def tearDown(self):
        self.store.close();self.tmp.cleanup()
    def test_persists_page_and_manifest(self):
        result=self.manager.download(resolution="1",from_seconds=1699999980,
            to_seconds=1700000100,max_pages_this_run=10)
        self.assertTrue(result.completed)
        self.assertIsNotNone(result.manifest_id)
        self.assertEqual(self.store.candle_rows("BTCIRT",60000).__len__(),1)
        self.assertEqual(self.store.load_historical_job(result.job_key)["status"],"completed")


if __name__=="__main__": unittest.main()
