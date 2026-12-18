# Nobitex BTCIRT historical dataset manifest

The reference implementation now builds a deterministic manifest from observed, closed candles for BTCIRT. It records the requested interval/range, source endpoint, collection batch count, observed closed-candle count, expected time slots, coverage ratio, contiguous missing-slot ranges and SHA-256 hash of canonical candle values.

Important interpretation:

- This is an **observed partial stream**, not an exchange-certified complete historical dataset.
- The collector polls Nobitex recent trades; polling may miss trades between requests, and a quiet market can legitimately have no trade in a candle slot.
- Missing slots are reported as absent observations, not synthesized as zero-volume candles.
- Open/incomplete candles are excluded from the dataset hash and observed closed-candle count.
- Coverage ratio is a structural slot ratio only. It must not be interpreted as probability of completeness or data accuracy.
- Backtests must disclose the manifest and reject datasets below an explicitly configured coverage threshold. A high ratio alone does not establish historical completeness.
- The manifest is limited to Nobitex BTCIRT in this initial implementation. No API credentials or order execution are involved.
