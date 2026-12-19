# Snapshot Order Book Microstructure Metrics

The module calculates base-quantity and quote-notional imbalance across the
first N displayed levels, top-level quote imbalance, spread, size-weighted
microprice, microprice offset from midpoint, and first-level concentration.

Normalized imbalance is (bid depth - ask depth) / (bid depth + ask depth), in
[-1,+1]. Positive means more displayed bid depth; negative means more displayed
ask depth. Quote depth weights each level by price times quantity.

Microprice weights ask price by bid quantity and bid price by ask quantity. It
is descriptive, not a validated next-price predictor.

## Critical distinction

These metrics describe one static displayed order-book snapshot. They do not
measure signed trade flow, cancellations, order additions, queue priority,
spoofing, hidden liquidity or actual fills. The public trade type field is not
interpreted as maker/taker or aggressor side. Output explicitly marks
signed_trade_flow_measured=false.

Persisted-snapshot analysis reparses the retained raw exchange payload and
checks that normalized depth rows and exchange timestamp still match it.
