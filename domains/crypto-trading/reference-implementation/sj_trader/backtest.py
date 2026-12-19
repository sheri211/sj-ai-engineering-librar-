"""Deterministic long-only spot backtesting with next-bar-open execution."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Sequence

from .indicators import Candle


class BacktestError(ValueError):
    pass


class SignalSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True)
class BacktestConfig:
    initial_quote_balance: Decimal
    interval_ms: int
    fee_bps: Decimal = Decimal("10")
    slippage_bps: Decimal = Decimal("5")
    spread_bps: Decimal = Decimal("0")

    def __post_init__(self):
        for name in ("initial_quote_balance", "fee_bps", "slippage_bps", "spread_bps"):
            value = getattr(self, name)
            if isinstance(value, (float, bool)):
                raise BacktestError(f"{name} must use Decimal or string values")
            try:
                parsed = value if isinstance(value, Decimal) else Decimal(str(value))
            except (InvalidOperation, ValueError) as exc:
                raise BacktestError(f"{name} is invalid") from exc
            if not parsed.is_finite():
                raise BacktestError(f"{name} must be finite")
            object.__setattr__(self, name, parsed)
        if self.initial_quote_balance <= 0:
            raise BacktestError("initial_quote_balance must be positive")
        if self.fee_bps < 0 or self.fee_bps > 10000:
            raise BacktestError("fee_bps must be between 0 and 10000")
        if self.slippage_bps < 0 or self.slippage_bps >= 10000:
            raise BacktestError("slippage_bps must be in [0, 10000)")
        if self.spread_bps < 0 or self.spread_bps >= 20000:
            raise BacktestError("spread_bps must be in [0, 20000)")
        if self.slippage_bps + self.spread_bps / Decimal(2) >= 10000:
            raise BacktestError("combined spread and slippage must keep sell prices positive")
        if isinstance(self.interval_ms, bool) or not isinstance(self.interval_ms, int) or self.interval_ms <= 0:
            raise BacktestError("interval_ms must be a positive integer")


@dataclass(frozen=True)
class BacktestSignal:
    decision_time_ms: int
    side: SignalSide
    quantity: Decimal

    def __post_init__(self):
        if isinstance(self.decision_time_ms, bool) or not isinstance(self.decision_time_ms, int) or self.decision_time_ms <= 0:
            raise BacktestError("decision_time_ms must be a positive integer")
        if not isinstance(self.side, SignalSide):
            raise BacktestError("side must be SignalSide")
        if isinstance(self.quantity, (float, bool)):
            raise BacktestError("quantity must use Decimal or string values")
        try:
            value = self.quantity if isinstance(self.quantity, Decimal) else Decimal(str(self.quantity))
        except (InvalidOperation, ValueError) as exc:
            raise BacktestError("quantity is invalid") from exc
        if not value.is_finite() or value <= 0:
            raise BacktestError("quantity must be finite and positive")
        object.__setattr__(self, "quantity", value)


@dataclass(frozen=True)
class BacktestFill:
    decision_time_ms: int
    execution_time_ms: int
    side: SignalSide
    quantity: Decimal
    execution_price: Decimal
    fee_quote: Decimal


@dataclass(frozen=True)
class RejectedSignal:
    decision_time_ms: int
    reason: str
    side: SignalSide
    quantity: Decimal
    execution_time_ms: int | None
    stage: str

    def __post_init__(self):
        if (isinstance(self.decision_time_ms, bool)
                or not isinstance(self.decision_time_ms, int)
                or self.decision_time_ms <= 0):
            raise BacktestError("rejected decision_time_ms must be a positive integer")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise BacktestError("rejection reason is required")
        if not isinstance(self.side, SignalSide):
            raise BacktestError("rejected side must be SignalSide")
        if isinstance(self.quantity, (float, bool)):
            raise BacktestError("rejected quantity must use Decimal or string values")
        try:
            quantity = self.quantity if isinstance(self.quantity, Decimal) else Decimal(str(self.quantity))
        except (InvalidOperation, ValueError) as exc:
            raise BacktestError("rejected quantity is invalid") from exc
        if not quantity.is_finite() or quantity <= 0:
            raise BacktestError("rejected quantity must be finite and positive")
        object.__setattr__(self, "quantity", quantity)
        if self.stage not in ("scheduling", "execution"):
            raise BacktestError("rejection stage must be scheduling or execution")
        if self.stage == "scheduling" and self.execution_time_ms is not None:
            raise BacktestError("scheduling rejection cannot have an execution timestamp")
        if self.stage == "execution":
            if (isinstance(self.execution_time_ms, bool)
                    or not isinstance(self.execution_time_ms, int)
                    or self.execution_time_ms < self.decision_time_ms):
                raise BacktestError("execution rejection requires a valid timestamp no earlier than decision")


@dataclass(frozen=True)
class EquityPoint:
    timestamp_ms: int
    quote_balance: Decimal
    base_quantity: Decimal
    mark_price: Decimal
    equity: Decimal


@dataclass(frozen=True)
class BacktestResult:
    fills: tuple[BacktestFill, ...]
    rejections: tuple[RejectedSignal, ...]
    equity_curve: tuple[EquityPoint, ...]
    initial_equity: Decimal
    final_equity: Decimal
    total_return: Decimal
    max_drawdown: Decimal


def run_backtest(
    candles: Sequence[Candle],
    signals: Sequence[BacktestSignal],
    config: BacktestConfig,
) -> BacktestResult:
    """Execute close-time decisions at the immediately following candle open.

    Signals use candle-end timestamps. A missing next interval causes a
    rejection instead of silently filling at a later bar. This module models
    spot buys/sells only; it has no exchange connectivity or order side effects.
    """
    if not isinstance(config, BacktestConfig):
        raise BacktestError("config must be BacktestConfig")
    if not candles:
        raise BacktestError("candles must not be empty")
    if any(not isinstance(item, Candle) for item in candles):
        raise BacktestError("all candles must be Candle instances")
    if any(b.timestamp_ms <= a.timestamp_ms for a, b in zip(candles, candles[1:])):
        raise BacktestError("candle timestamps must be strictly increasing")
    if any(item.timestamp_ms % config.interval_ms for item in candles):
        raise BacktestError("candle timestamps must align to the configured interval")
    if any(not isinstance(item, BacktestSignal) for item in signals):
        raise BacktestError("all signals must be BacktestSignal instances")
    by_decision = {}
    for signal in signals:
        if signal.decision_time_ms in by_decision:
            raise BacktestError("only one signal per candle decision time is allowed")
        by_decision[signal.decision_time_ms] = signal
    candle_ends = {item.timestamp_ms + config.interval_ms: index for index, item in enumerate(candles)}
    unknown = set(by_decision) - set(candle_ends)
    if unknown:
        raise BacktestError("every signal must reference the end of an input candle")
    scheduled = {}
    rejected = []
    for decision_time, signal in sorted(by_decision.items()):
        index = candle_ends[decision_time]
        if index + 1 >= len(candles):
            rejected.append(RejectedSignal(decision_time, "no_next_candle", signal.side, signal.quantity, None, "scheduling"))
        elif candles[index + 1].timestamp_ms != decision_time:
            rejected.append(RejectedSignal(decision_time, "next_candle_gap", signal.side, signal.quantity, None, "scheduling"))
        else:
            scheduled[decision_time] = signal

    cash = config.initial_quote_balance
    base = Decimal(0)
    fee_rate = config.fee_bps / Decimal(10000)
    slip_rate = config.slippage_bps / Decimal(10000)
    half_spread_rate = config.spread_bps / Decimal(20000)
    fills = []
    curve = []
    peak = config.initial_quote_balance
    max_drawdown = Decimal(0)

    for candle in candles:
        signal = scheduled.get(candle.timestamp_ms)
        if signal is not None:
            adverse_cost = slip_rate + half_spread_rate
            direction = Decimal(1) + adverse_cost if signal.side is SignalSide.BUY else Decimal(1) - adverse_cost
            execution_price = candle.open * direction
            notional = signal.quantity * execution_price
            fee = notional * fee_rate
            if signal.side is SignalSide.BUY:
                required = notional + fee
                if required > cash:
                    rejected.append(RejectedSignal(signal.decision_time_ms, "insufficient_quote_balance", signal.side, signal.quantity, candle.timestamp_ms, "execution"))
                else:
                    cash -= required
                    base += signal.quantity
                    fills.append(BacktestFill(signal.decision_time_ms, candle.timestamp_ms,
                                               signal.side, signal.quantity, execution_price, fee))
            else:
                if signal.quantity > base:
                    rejected.append(RejectedSignal(signal.decision_time_ms, "insufficient_base_quantity", signal.side, signal.quantity, candle.timestamp_ms, "execution"))
                else:
                    cash += notional - fee
                    base -= signal.quantity
                    fills.append(BacktestFill(signal.decision_time_ms, candle.timestamp_ms,
                                               signal.side, signal.quantity, execution_price, fee))
        equity = cash + base * candle.close
        curve.append(EquityPoint(candle.timestamp_ms + config.interval_ms, cash, base, candle.close, equity))
        peak = max(peak, equity)
        drawdown = (peak - equity) / peak if peak > 0 else Decimal(0)
        max_drawdown = max(max_drawdown, drawdown)

    final_equity = curve[-1].equity
    total_return = (final_equity - config.initial_quote_balance) / config.initial_quote_balance
    return BacktestResult(tuple(fills), tuple(rejected), tuple(curve),
                          config.initial_quote_balance, final_equity,
                          total_return, max_drawdown)
