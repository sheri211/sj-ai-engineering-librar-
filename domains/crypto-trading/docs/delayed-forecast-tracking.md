# Delayed Forecast Tracking

The research model can be evaluated after its forecast horizon using a durable SQLite ledger.
This service is isolated from Paper and Live execution.

## Timestamp contract

Nobitex candle timestamps are treated as interval start times. For a forecast made
from candle i and horizon H, the target close is candle i + H. It is not observable
until that target interval ends, so maturity delay is (H + 1) * interval_ms.
The resolver labels only when the exact target candle is present and closed by now_ms.

## API

- record_latest_forecast: stores probabilities, causal features, model version and dataset hash.
- resolve_matured_forecasts: labels DOWN/FLAT/UP using the configured edge threshold.
- Return value is (resolved, waiting).

## Safety and limitations

- Local-only; no HTTP, API key, exchange order endpoint, Paper route or Live route.
- Caller must pass closed candles only; target close time is checked independently.
- Missing target candles are never interpolated.
- Probabilities are not calibrated and labels do not establish profitability.
- UI training does not yet schedule this service; it is a tested integration building block.