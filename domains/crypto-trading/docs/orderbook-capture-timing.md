# Order-book capture request timing

The local snapshot schema now records three separate timing values:

- `request_started_at_ms`: local wall-clock timestamp immediately before the
  public HTTP request begins;
- `captured_at_ms`: local wall-clock timestamp immediately after the response
  bytes are received;
- `request_duration_ms`: their difference, representing observed end-to-end
  request duration at the collector.

The capture script writes these values for each read-only BTCIRT request.
Older schema-v5 snapshots are migrated with `request_started_at_ms =
captured_at_ms` and `request_duration_ms = 0`; these are explicitly legacy
unknown-duration records, not evidence of zero network latency.

Point-in-time replay continues to use `captured_at_ms` as the availability
boundary, never the request start. A response cannot be treated as available
before its bytes were received. The request duration is diagnostic metadata and
does not by itself establish server-side processing time, clock synchronization,
one-way network latency, or order-arrival latency.

The capture script uses local wall-clock timestamps; machine clock drift can
affect comparisons with exchange timestamps. No clock-offset correction is
claimed. The collector remains public read-only and does not access account
credentials or place orders.
