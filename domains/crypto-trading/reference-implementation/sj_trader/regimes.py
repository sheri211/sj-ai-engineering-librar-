"""Causal rule-based market regime labels."""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from .indicators import Candle,atr,adx,ema
class RegimeError(ValueError):pass
class MarketRegime(str,Enum):
    UNKNOWN="unknown";TREND_UP="trend_up";TREND_DOWN="trend_down";RANGE="range";HIGH_VOLATILITY="high_volatility"
@dataclass(frozen=True)
class RegimeConfig:
    adx_period:int=14
    ema_period:int=50
    atr_period:int=14
    trend_adx_min:Decimal=Decimal("25")
    high_volatility_atr_pct:Decimal=Decimal("5")
    def __post_init__(self):
        for n in ("adx_period","ema_period","atr_period"):
            v=getattr(self,n)
            if isinstance(v,bool) or not isinstance(v,int) or v<2:raise RegimeError(f"{n} must be >= 2")
        for n in ("trend_adx_min","high_volatility_atr_pct"):
            v=Decimal(str(getattr(self,n)))
            if not v.is_finite() or v<=0:raise RegimeError(f"{n} must be positive")
            object.__setattr__(self,n,v)
@dataclass(frozen=True)
class RegimePoint:
    timestamp_ms:int
    regime:MarketRegime
    adx_value:Decimal|None
    atr_pct:Decimal|None
    trend_direction:int
def classify_regimes(candles,config=RegimeConfig()):
    if not candles or any(not isinstance(c,Candle) for c in candles):raise RegimeError("non-empty Candle sequence required")
    if any(b.timestamp_ms<=a.timestamp_ms for a,b in zip(candles,candles[1:])):raise RegimeError("timestamps must increase")
    av=adx(candles,config.adx_period);tv=atr(candles,config.atr_period);ev=ema(tuple(c.close for c in candles),config.ema_period);out=[]
    for i,c in enumerate(candles):
        ap=None if tv[i] is None else tv[i]/c.close*100
        direction=0 if ev[i] is None else (1 if c.close>ev[i] else (-1 if c.close<ev[i] else 0))
        if av[i] is None or ap is None or ev[i] is None:label=MarketRegime.UNKNOWN
        elif ap>=config.high_volatility_atr_pct:label=MarketRegime.HIGH_VOLATILITY
        elif av[i]>=config.trend_adx_min and direction>0:label=MarketRegime.TREND_UP
        elif av[i]>=config.trend_adx_min and direction<0:label=MarketRegime.TREND_DOWN
        else:label=MarketRegime.RANGE
        out.append(RegimePoint(c.timestamp_ms,label,av[i],ap,direction))
    return tuple(out)
