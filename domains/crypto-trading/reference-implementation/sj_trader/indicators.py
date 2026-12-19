"""Deterministic Decimal-based technical indicators; no network or order access."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from typing import Iterable, Sequence

D = Decimal

class IndicatorError(ValueError):
    pass

def _d(value: str | int | Decimal, field: str = "value") -> Decimal:
    if isinstance(value, float) or isinstance(value, bool):
        raise IndicatorError(f"{field} must not be float/bool; use str or Decimal")
    try:
        out = value if isinstance(value, Decimal) else D(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise IndicatorError(f"invalid {field}") from exc
    if not out.is_finite():
        raise IndicatorError(f"{field} must be finite")
    return out

def _period(period: int) -> None:
    if isinstance(period, bool) or not isinstance(period, int) or period < 1:
        raise IndicatorError("period must be a positive integer")

def _series(values: Iterable[str | int | Decimal]) -> tuple[Decimal, ...]:
    out = tuple(_d(v, "series value") for v in values)
    if not out:
        raise IndicatorError("series must not be empty")
    return out

@dataclass(frozen=True)
class Candle:
    """OHLCV bar; timestamp_ms is the inclusive interval start in Unix ms.

    Callers that need a close/availability time must add the known bar interval.
    """
    timestamp_ms: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal

    def __post_init__(self):
        if isinstance(self.timestamp_ms, bool) or not isinstance(self.timestamp_ms, int) or self.timestamp_ms <= 0:
            raise IndicatorError("timestamp_ms must be a positive integer")
        for name in ("open", "high", "low", "close", "volume"):
            value = _d(getattr(self, name), name)
            if name != "volume" and value <= 0:
                raise IndicatorError(f"{name} must be positive")
            if name == "volume" and value < 0:
                raise IndicatorError("volume must be non-negative")
        if self.high < max(self.open, self.close, self.low):
            raise IndicatorError("high is inconsistent with OHLC")
        if self.low > min(self.open, self.close, self.high):
            raise IndicatorError("low is inconsistent with OHLC")

    @classmethod
    def from_values(cls, timestamp_ms: int, open: str|int|Decimal, high: str|int|Decimal,
                    low: str|int|Decimal, close: str|int|Decimal, volume: str|int|Decimal):
        return cls(timestamp_ms, _d(open,"open"), _d(high,"high"), _d(low,"low"),
                   _d(close,"close"), _d(volume,"volume"))

def sma(values: Iterable[str|int|Decimal], period: int) -> tuple[Decimal|None, ...]:
    _period(period); xs = _series(values); out=[]; running=D(0)
    for i,x in enumerate(xs):
        running += x
        if i >= period: running -= xs[i-period]
        out.append(running/D(period) if i+1 >= period else None)
    return tuple(out)

def ema(values: Iterable[str|int|Decimal], period: int) -> tuple[Decimal|None, ...]:
    _period(period); xs = _series(values); out=[None]*(period-1)
    if len(xs) < period: return tuple([None] * len(xs))
    seed=sum(xs[:period],D(0))/D(period); out.append(seed)
    alpha=D(2)/D(period+1); prev=seed
    for x in xs[period:]:
        prev = (x-prev)*alpha+prev; out.append(prev)
    return tuple(out)

def rsi(values: Iterable[str|int|Decimal], period: int=14) -> tuple[Decimal|None, ...]:
    _period(period); xs=_series(values)
    out=[None]*len(xs)
    if len(xs) <= period: return tuple(out)
    gains=[]; losses=[]
    for a,b in zip(xs,xs[1:]):
        change=b-a; gains.append(max(change,D(0))); losses.append(max(-change,D(0)))
    avg_gain=sum(gains[:period],D(0))/D(period); avg_loss=sum(losses[:period],D(0))/D(period)
    def calc(g,l):
        if l == 0: return D(100) if g > 0 else D(50)
        if g == 0: return D(0)
        return D(100)-(D(100)/(D(1)+g/l))
    out[period]=calc(avg_gain,avg_loss)
    for i in range(period,len(gains)):
        avg_gain=(avg_gain*D(period-1)+gains[i])/D(period)
        avg_loss=(avg_loss*D(period-1)+losses[i])/D(period)
        out[i+1]=calc(avg_gain,avg_loss)
    return tuple(out)

def true_range(candles: Sequence[Candle]) -> tuple[Decimal, ...]:
    if not candles: raise IndicatorError("candles must not be empty")
    out=[]; prev=None
    for c in candles:
        out.append(c.high-c.low if prev is None else max(c.high-c.low,abs(c.high-prev),abs(c.low-prev)))
        prev=c.close
    return tuple(out)

def atr(candles: Sequence[Candle], period: int=14) -> tuple[Decimal|None, ...]:
    _period(period); trs=true_range(candles); out=[None]*len(trs)
    if len(trs)<period: return tuple(out)
    current=sum(trs[:period],D(0))/D(period); out[period-1]=current
    for i in range(period,len(trs)):
        current=(current*D(period-1)+trs[i])/D(period); out[i]=current
    return tuple(out)

def adx(candles: Sequence[Candle], period: int=14) -> tuple[Decimal|None, ...]:
    """Average Directional Index using Wilder smoothing; values are 0..100."""
    _period(period)
    if not candles:
        raise IndicatorError("candles must not be empty")
    if any(not isinstance(item, Candle) for item in candles):
        raise IndicatorError("all items must be Candle instances")
    if any(b.timestamp_ms <= a.timestamp_ms for a,b in zip(candles,candles[1:])):
        raise IndicatorError("candle timestamps must be strictly increasing")
    trs=true_range(candles)
    plus_dm=[D(0)]
    minus_dm=[D(0)]
    for previous,current in zip(candles,candles[1:]):
        up=current.high-previous.high
        down=previous.low-current.low
        plus_dm.append(up if up > down and up > 0 else D(0))
        minus_dm.append(down if down > up and down > 0 else D(0))
    out=[None]*len(candles)
    if len(candles) < 2*period-1:
        return tuple(out)
    smooth_tr=sum(trs[:period],D(0))
    smooth_plus=sum(plus_dm[:period],D(0))
    smooth_minus=sum(minus_dm[:period],D(0))
    dx_values=[]
    adx_value=None
    for i in range(period-1,len(candles)):
        if i >= period:
            smooth_tr=smooth_tr-smooth_tr/D(period)+trs[i]
            smooth_plus=smooth_plus-smooth_plus/D(period)+plus_dm[i]
            smooth_minus=smooth_minus-smooth_minus/D(period)+minus_dm[i]
        if smooth_tr == 0:
            plus_di=minus_di=D(0)
        else:
            plus_di=D(100)*smooth_plus/smooth_tr
            minus_di=D(100)*smooth_minus/smooth_tr
        denominator=plus_di+minus_di
        dx=D(0) if denominator == 0 else D(100)*abs(plus_di-minus_di)/denominator
        dx_values.append(dx)
        if len(dx_values) == period:
            adx_value=sum(dx_values,D(0))/D(period)
            out[i]=adx_value
        elif len(dx_values) > period:
            adx_value=(adx_value*D(period-1)+dx)/D(period)
            out[i]=adx_value
    return tuple(out)
def bollinger_bands(values: Iterable[str|int|Decimal], period: int=20, deviations: str|int|Decimal="2"):
    _period(period); xs=_series(values); mult=_d(deviations,"deviations")
    if mult <= 0: raise IndicatorError("deviations must be positive")
    mid=sma(xs,period); lower=[]; upper=[]
    for i,m in enumerate(mid):
        if m is None: lower.append(None); upper.append(None); continue
        window=xs[i-period+1:i+1]
        variance=sum(((x-m)**2 for x in window),D(0))/D(period)
        with localcontext() as ctx:
            ctx.prec=28; sd=variance.sqrt()
        lower.append(m-mult*sd); upper.append(m+mult*sd)
    return tuple(lower),mid,tuple(upper)

def macd(values: Iterable[str|int|Decimal], fast: int=12, slow: int=26, signal: int=9):
    _period(fast); _period(slow); _period(signal)
    if fast >= slow: raise IndicatorError("fast period must be smaller than slow period")
    xs=_series(values); ef=ema(xs,fast); es=ema(xs,slow)
    line=tuple(None if a is None or b is None else a-b for a,b in zip(ef,es))
    valid=[x for x in line if x is not None]
    sig_valid=ema(valid,signal) if valid else ()
    sig=[None]*len(line); j=0
    for i,x in enumerate(line):
        if x is not None: sig[i]=sig_valid[j]; j+=1
    hist=tuple(None if a is None or b is None else a-b for a,b in zip(line,sig))
    return line,tuple(sig),hist
