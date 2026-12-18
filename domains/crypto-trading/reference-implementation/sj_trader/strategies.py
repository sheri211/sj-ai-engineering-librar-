"""Deterministic, causal long-only spot strategy signals; no network/order access."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from .indicators import Candle, ema, rsi, macd, bollinger_bands
from .backtest import SignalSide
from .walk_forward import StrategyDecision

class StrategyError(ValueError): pass

def _quantity(value):
    if isinstance(value,(float,bool)): raise StrategyError("quantity must not be float/bool")
    try: q=value if isinstance(value,Decimal) else Decimal(str(value))
    except (InvalidOperation,ValueError) as exc: raise StrategyError("quantity is invalid") from exc
    if not q.is_finite() or q<=0: raise StrategyError("quantity must be finite and positive")
    return q

def _history(history):
    if any(not isinstance(x,Candle) for x in history): raise StrategyError("history must contain Candle instances")
    if any(b.timestamp_ms<=a.timestamp_ms for a,b in zip(history,history[1:])): raise StrategyError("timestamps must strictly increase")
    return tuple(x.close for x in history)

@dataclass(frozen=True)
class EmaCrossoverStrategy:
    fast_period:int=12
    slow_period:int=26
    quantity:Decimal=Decimal("0.001")
    def __post_init__(self):
        if isinstance(self.fast_period,bool) or not isinstance(self.fast_period,int) or self.fast_period<1: raise StrategyError("fast_period must be positive")
        if isinstance(self.slow_period,bool) or not isinstance(self.slow_period,int) or self.slow_period<2 or self.fast_period>=self.slow_period: raise StrategyError("slow_period must exceed fast_period")
        object.__setattr__(self,"quantity",_quantity(self.quantity))
    def __call__(self,history):
        if len(history)<self.slow_period+1:return None
        f=ema(_history(history),self.fast_period);s=ema(tuple(x.close for x in history),self.slow_period)
        if None in (f[-2],f[-1],s[-2],s[-1]):return None
        if f[-2]<=s[-2] and f[-1]>s[-1]:return StrategyDecision(SignalSide.BUY,str(self.quantity))
        if f[-2]>=s[-2] and f[-1]<s[-1]:return StrategyDecision(SignalSide.SELL,str(self.quantity))
        return None

@dataclass(frozen=True)
class RsiStrategy:
    period:int=14
    oversold:Decimal=Decimal("30")
    overbought:Decimal=Decimal("70")
    quantity:Decimal=Decimal("0.001")
    def __post_init__(self):
        if isinstance(self.period,bool) or not isinstance(self.period,int) or self.period<2:raise StrategyError("RSI period must be >= 2")
        lo,hi=Decimal(str(self.oversold)),Decimal(str(self.overbought))
        if not lo.is_finite() or not hi.is_finite() or not (0<lo<hi<100):raise StrategyError("require 0 < oversold < overbought < 100")
        object.__setattr__(self,"oversold",lo);object.__setattr__(self,"overbought",hi);object.__setattr__(self,"quantity",_quantity(self.quantity))
    def __call__(self,history):
        if len(history)<self.period+2:return None
        v=rsi(_history(history),self.period);a,b=v[-2:]
        if a is None or b is None:return None
        if a<=self.oversold and b>self.oversold:return StrategyDecision(SignalSide.BUY,str(self.quantity))
        if a>=self.overbought and b<self.overbought:return StrategyDecision(SignalSide.SELL,str(self.quantity))
        return None

@dataclass(frozen=True)
class MacdStrategy:
    fast_period:int=12
    slow_period:int=26
    signal_period:int=9
    quantity:Decimal=Decimal("0.001")
    def __post_init__(self):
        if any(isinstance(x,bool) or not isinstance(x,int) or x<1 for x in (self.fast_period,self.slow_period,self.signal_period)) or self.fast_period>=self.slow_period:raise StrategyError("MACD periods must be positive and fast < slow")
        object.__setattr__(self,"quantity",_quantity(self.quantity))
    def __call__(self,history):
        if len(history)<self.slow_period+self.signal_period+1:return None
        line,sig,_=macd(_history(history),self.fast_period,self.slow_period,self.signal_period)
        if None in (line[-2],line[-1],sig[-2],sig[-1]):return None
        if line[-2]<=sig[-2] and line[-1]>sig[-1]:return StrategyDecision(SignalSide.BUY,str(self.quantity))
        if line[-2]>=sig[-2] and line[-1]<sig[-1]:return StrategyDecision(SignalSide.SELL,str(self.quantity))
        return None

@dataclass(frozen=True)
class BollingerStrategy:
    period:int=20
    deviations:Decimal=Decimal("2")
    quantity:Decimal=Decimal("0.001")
    def __post_init__(self):
        if isinstance(self.period,bool) or not isinstance(self.period,int) or self.period<2:raise StrategyError("period must be >= 2")
        d=Decimal(str(self.deviations))
        if not d.is_finite() or d<=0:raise StrategyError("deviations must be positive")
        object.__setattr__(self,"deviations",d);object.__setattr__(self,"quantity",_quantity(self.quantity))
    def __call__(self,history):
        if len(history)<self.period+1:return None
        closes=_history(history);lower,mid,_=bollinger_bands(closes,self.period,self.deviations)
        if lower[-2] is None or lower[-1] is None:return None
        p,n=closes[-2],closes[-1]
        if p<lower[-2] and n>=lower[-1]:return StrategyDecision(SignalSide.BUY,str(self.quantity))
        if p>mid[-2] and n<=mid[-1]:return StrategyDecision(SignalSide.SELL,str(self.quantity))
        return None

@dataclass(frozen=True)
class BreakoutStrategy:
    lookback:int=20
    quantity:Decimal=Decimal("0.001")
    def __post_init__(self):
        if isinstance(self.lookback,bool) or not isinstance(self.lookback,int) or self.lookback<2:raise StrategyError("lookback must be >= 2")
        object.__setattr__(self,"quantity",_quantity(self.quantity))
    def __call__(self,history):
        if len(history)<self.lookback+1:return None
        _history(history);prior=history[-self.lookback-1:-1]
        high=max(x.high for x in prior);low=min(x.low for x in prior)
        if history[-2].close<=high and history[-1].close>high:return StrategyDecision(SignalSide.BUY,str(self.quantity))
        if history[-2].close>=low and history[-1].close<low:return StrategyDecision(SignalSide.SELL,str(self.quantity))
        return None
