import unittest, hashlib
from sj_trader.orderbook_capture_validation import validate_orderbook_capture, CaptureValidationError
class FakeStore:
    def __init__(self,rows): self.rows=rows
    def orderbook_snapshot_rows_by_capture(self,symbol,start_ms,end_ms):
        return tuple(x for x in self.rows if start_ms<=x["captured_at_ms"]<end_ms)
def row(t,digest,exchange=None,duration=8):
    raw=str(digest).encode("utf-8")
    return {"captured_at_ms":t,"exchange_update_ms":exchange if exchange is not None else t-100,
            "payload_sha256":hashlib.sha256(raw).hexdigest(),"raw_payload":raw,
            "request_duration_ms":duration,"request_started_at_ms":t-duration if duration else t}
class CaptureValidationTests(unittest.TestCase):
    def test_valid_capture_passes_quality_gate(self):
        rows=[row(1000+i*100,chr(97+i)) for i in range(10)]
        result=validate_orderbook_capture(FakeStore(rows),symbol="BTCIRT",start_ms=1,end_ms=5000,minimum_snapshots=10,maximum_gap_ms=200)
        self.assertTrue(result.eligible_for_research); self.assertEqual(result.request_timing_measured,10)
        self.assertFalse(result.historical_backfill_available); self.assertFalse(result.actual_execution_verified)
    def test_stale_and_gapped_capture_is_blocked(self):
        rows=[row(1000,"a"),row(50000,"b",exchange=1000)]
        result=validate_orderbook_capture(FakeStore(rows),symbol="BTCIRT",start_ms=1,end_ms=60000,minimum_snapshots=2,maximum_gap_ms=1000)
        self.assertFalse(result.eligible_for_research); self.assertIn("capture_gaps_exceed_limit",result.blockers)
        self.assertIn("stale_or_invalid_exchange_timestamps",result.blockers)
    def test_repeated_payloads_are_reported(self):
        rows=[row(1000+i*100,"a") for i in range(5)]
        result=validate_orderbook_capture(FakeStore(rows),symbol="BTCIRT",start_ms=1,end_ms=5000,minimum_snapshots=5,maximum_duplicate_ratio=0.5)
        self.assertFalse(result.eligible_for_research); self.assertIn("excessive_repeated_payloads",result.blockers)
    def test_raw_payload_hash_mismatch_is_rejected(self):
        item=row(1000,"tamper")
        item["raw_payload"]=b"modified"
        with self.assertRaises(CaptureValidationError):
            validate_orderbook_capture(FakeStore([item]),symbol="BTCIRT",start_ms=1,end_ms=5000,minimum_snapshots=2)
    def test_invalid_range_rejected(self):
        with self.assertRaises(CaptureValidationError):
            validate_orderbook_capture(FakeStore([]),symbol="BTCIRT",start_ms=0,end_ms=10)
if __name__=="__main__": unittest.main()
