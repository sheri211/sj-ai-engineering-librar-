"""Comparable buy-and-hold spot benchmark."""
from dataclasses import dataclass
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

@dataclass(frozen=True)
class BenchmarkComparison:
    strategy_return:Decimal
    buy_and_hold_return:Decimal
    excess_return:Decimal
    strategy_max_drawdown:Decimal
    buy_and_hold_max_drawdown:Decimal
    drawdown_improvement:Decimal
    strategy_final_equity:Decimal
    buy_and_hold_final_equity:Decimal

def compare_to_buy_and_hold(candles,strategy_result,config):
    """Compare same-span equity outcomes; positive excess_return means strategy beat hold."""
    if not isinstance(strategy_result,BacktestResult):raise BacktestError("strategy_result must be BacktestResult")
    baseline=run_buy_and_hold(candles,config)
    if strategy_result.initial_equity!=baseline.initial_equity:raise BacktestError("initial equity mismatch")
    if len(strategy_result.equity_curve)!=len(baseline.equity_curve):raise BacktestError("equity curve span mismatch")
    return BenchmarkComparison(strategy_result.total_return,baseline.total_return,
        strategy_result.total_return-baseline.total_return,strategy_result.max_drawdown,
        baseline.max_drawdown,baseline.max_drawdown-strategy_result.max_drawdown,
        strategy_result.final_equity,baseline.final_equity)
