"""Comparable buy-and-hold spot benchmark."""
from decimal import Decimal
from .backtest import BacktestConfig,BacktestFill,BacktestResult,EquityPoint,SignalSide,BacktestError
from .indicators import Candle

def run_buy_and_hold(candles,config):
    if not isinstance(config,BacktestConfig):raise BacktestError("BacktestConfig required")
    if len(candles)<2 or any(not isinstance(c,Candle) for c in candles):raise BacktestError("at least two Candle records required")
    if any(b.timestamp_ms-a.timestamp_ms!=config.interval_ms for a,b in zip(candles,candles[1:])):raise BacktestError("gap-free candles required")
    if any(c.timestamp_ms%config.interval_ms for c in candles):raise BacktestError("timestamps must align")
    fee=config.fee_bps/Decimal(10000);slip=config.slippage_bps/Decimal(10000)
    price=candles[1].open*(1+slip);qty=config.initial_quote_balance/(price*(1+fee))
    cost=qty*price;buy_fee=cost*fee;cash=config.initial_quote_balance-cost-buy_fee
    fill=BacktestFill(candles[0].timestamp_ms+config.interval_ms,candles[1].timestamp_ms,SignalSide.BUY,qty,price,buy_fee)
    curve=[];peak=config.initial_quote_balance;dd=Decimal(0)
    for c in candles:
        eq=cash+qty*c.close;curve.append(EquityPoint(c.timestamp_ms+config.interval_ms,cash,qty,c.close,eq))
        peak=max(peak,eq);dd=max(dd,(peak-eq)/peak)
    final=curve[-1].equity
    return BacktestResult((fill,),(),tuple(curve),config.initial_quote_balance,final,(final/config.initial_quote_balance)-1,dd)
