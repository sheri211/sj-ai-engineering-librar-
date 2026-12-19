# Trade-side semantics and Meta-Agent safety gate

The public trades parser preserves the exchange's documented buy/sell type
category. The available evidence in this repository does not establish that
this category is the aggressor side or maker/taker side. Therefore OrderFlowAgent
now defaults to trade_side_semantics_verified=false, produces a neutral signal,
and records trade_type_side_semantics_unverified. The order-flow adapter emits
zero reliability and status unverified_trade_side_semantics, preventing the
Meta-Agent from treating the category-derived volume imbalance as directional
evidence.

Static bid/ask depth imbalance remains available as a descriptive snapshot
metric. It is not signed trade flow and cannot independently establish intent.
The gate must remain closed until the semantics are supported by authoritative
Nobitex documentation and a documented verification test. No manual caller
flag is exposed to override the default.
