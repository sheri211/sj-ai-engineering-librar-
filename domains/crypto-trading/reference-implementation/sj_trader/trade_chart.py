"""Pure chart-data helpers, intentionally independent of the Qt desktop runtime."""


def append_new_trade_batch_prices(existing_prices, feed_result, *, limit=500):
    """Append one newly persisted raw trade batch; ignore exact batch replays."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer")
    values = list(existing_prices)
    ingestion = getattr(feed_result, "ingestion", None)
    if ingestion is None or not isinstance(getattr(ingestion, "inserted", None), bool):
        raise ValueError("feed result must expose an ingestion.inserted boolean")
    if ingestion.inserted:
        values.extend(trade.price for trade in feed_result.trades)
    return values[-limit:]
