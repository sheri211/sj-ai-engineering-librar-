import unittest
from decimal import Decimal as D
from sj_trader.indicators import Candle
from sj_trader.candles import AggregatedCandle
from sj_trader.dataset import DatasetError, build_dataset_manifest


def bar(ts, close="10", closed=True):
    c = Candle(ts, D(close), D(close), D(close), D(close), D("1"))
    return AggregatedCandle(c, 1000, 1, closed)


class HistoricalDatasetTests(unittest.TestCase):
    def build(self, rows):
        return build_dataset_manifest(
            rows, symbol="BTCIRT", interval_ms=1000,
            requested_start_ms=1000, requested_end_ms=5000,
            generated_at_ms=6000, source_endpoint="/v2/trades/BTCIRT",
            collection_batch_count=4,
        )

    def test_manifest_reports_missing_slots_without_fabricating_candles(self):
        manifest = self.build([bar(1000), bar(3000), bar(4000, closed=False)])
        self.assertEqual(manifest.observed_closed_candles, 2)
        self.assertEqual(manifest.expected_slots, 4)
        self.assertEqual(manifest.coverage_ratio, D("0.5"))
        self.assertEqual(manifest.gaps, (
            # slot 2000 is missing; slot 4000 is excluded because not closed
            type(manifest.gaps[0])(2000, 3000),
            type(manifest.gaps[0])(4000, 5000),
        ))
        self.assertEqual(manifest.completeness, "observed_partial_stream")
        self.assertEqual(len(manifest.dataset_sha256), 64)

    def test_manifest_supports_exchange_local_hourly_phase(self):
        interval = 3_600_000
        rows = [
            AggregatedCandle(Candle(1_800_000,D("10"),D("10"),D("10"),D("10"),D("1")),interval,1,True),
            AggregatedCandle(Candle(5_400_000,D("11"),D("11"),D("11"),D("11"),D("1")),interval,1,True),
        ]
        manifest = build_dataset_manifest(rows, symbol="BTCIRT", interval_ms=interval,
            requested_start_ms=1_800_000, requested_end_ms=9_000_000,
            generated_at_ms=10_000_000, source_endpoint="/market/udf/history",
            collection_batch_count=1)
        self.assertEqual(manifest.expected_slots,2)
        self.assertEqual(manifest.observed_closed_candles,2)
        self.assertEqual(manifest.coverage_ratio,D("1"))

    def test_hash_is_deterministic_for_same_dataset(self):
        a = self.build([bar(3000), bar(1000)])
        b = self.build([bar(1000), bar(3000)])
        self.assertEqual(a.dataset_sha256, b.dataset_sha256)

    def test_rejects_non_nobitex_symbol(self):
        with self.assertRaises(DatasetError):
            build_dataset_manifest(
                [], symbol="ETHIRT", interval_ms=1000,
                requested_start_ms=1000, requested_end_ms=2000,
                generated_at_ms=3000, source_endpoint="/v2/trades/ETHIRT",
                collection_batch_count=1,
            )

    def test_rejects_unaligned_range(self):
        with self.assertRaises(DatasetError):
            build_dataset_manifest(
                [], symbol="BTCIRT", interval_ms=1000,
                requested_start_ms=1001, requested_end_ms=2000,
                generated_at_ms=3000, source_endpoint="/v2/trades/BTCIRT",
                collection_batch_count=1,
            )


if __name__ == "__main__":
    unittest.main()
