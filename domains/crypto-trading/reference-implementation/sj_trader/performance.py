"""FIFO trade accounting and performance metrics for spot backtests."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from .backtest import BacktestError, BacktestFill, BacktestResult, SignalSide

@dataclass(frozen=True)
class ClosedTrade:
    sell_execution_time_ms: int
    quantity: Decimal
    proceeds_net: Decimal
    cost_basis: Decimal
    realized_pnl: Decimal

@dataclass(frozen=True)
class PerformanceReport:
    initial_equity: Decimal
    final_equity: Decimal
    total_return: Decimal
    max_drawdown: Decimal
    fees_total: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    gross_profit: Decimal
    gross_loss: Decimal
    profit_factor: Decimal | None
    closed_sell_events: int
    winning_sell_events: int
    losing_sell_events: int
    win_rate: Decimal | None
    expectancy_per_sell: Decimal | None
    remaining_base_quantity: Decimal
    remaining_cost_basis: Decimal
    closed_trades: tuple[ClosedTrade, ...]

def _decimal(value, name):
    if isinstance(value, (float, bool)):
        raise BacktestError(f"{name} must be Decimal")
    try:
        out = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise BacktestError(f"{name} is invalid") from exc
    if not out.is_finite():
        raise BacktestError(f"{name} must be finite")
    return out

def calculate_performance(result: BacktestResult) -> PerformanceReport:
    """FIFO P&L with fee-inclusive buy lots and net sell proceeds."""
    if not isinstance(result, BacktestResult) or not result.equity_curve:
        raise BacktestError("a BacktestResult with an equity curve is required")
    lots = []  # mutable [remaining quantity, remaining total quote cost]
    fees = Decimal(0)
    closed = []
    previous_time = 0
    for fill in result.fills:
        if not isinstance(fill, BacktestFill):
            raise BacktestError("all fills must be BacktestFill instances")
        qty = _decimal(fill.quantity, "fill quantity")
        price = _decimal(fill.execution_price, "execution price")
        fee = _decimal(fill.fee_quote, "fill fee")
        if qty <= 0 or price <= 0 or fee < 0:
            raise BacktestError("invalid fill quantity, price or fee")
        if fill.execution_time_ms < previous_time:
            raise BacktestError("fills must be ordered by execution time")
        previous_time = fill.execution_time_ms
        fees += fee
        notional = qty * price
        if fill.side is SignalSide.BUY:
            lots.append([qty, notional + fee])
        elif fill.side is SignalSide.SELL:
            available = sum((lot[0] for lot in lots), Decimal(0))
            if qty > available:
                raise BacktestError("sell fills exceed FIFO inventory")
            left, allocated_cost = qty, Decimal(0)
            while left > 0:
                lot_qty, lot_cost = lots[0]
                take = min(left, lot_qty)
                allocated = lot_cost * take / lot_qty
                allocated_cost += allocated
                lot_qty -= take
                lot_cost -= allocated
                left -= take
                if lot_qty == 0:
                    lots.pop(0)
                else:
                    lots[0] = [lot_qty, lot_cost]
            net = notional - fee
            closed.append(ClosedTrade(fill.execution_time_ms, qty, net,
                                      allocated_cost, net - allocated_cost))
        else:
            raise BacktestError("unknown fill side")

    remaining_qty = sum((x[0] for x in lots), Decimal(0))
    remaining_cost = sum((x[1] for x in lots), Decimal(0))
    mark = _decimal(result.equity_curve[-1].mark_price, "mark price")
    unrealized = remaining_qty * mark - remaining_cost
    realized = sum((x.realized_pnl for x in closed), Decimal(0))
    gross_profit = sum((x.realized_pnl for x in closed if x.realized_pnl > 0), Decimal(0))
    gross_loss = -sum((x.realized_pnl for x in closed if x.realized_pnl < 0), Decimal(0))
    winners = sum(x.realized_pnl > 0 for x in closed)
    losers = sum(x.realized_pnl < 0 for x in closed)
    count = len(closed)
    initial = _decimal(result.initial_equity, "initial equity")
    final = _decimal(result.final_equity, "final equity")
    drawdown = _decimal(result.max_drawdown, "max drawdown")
    if initial <= 0 or final < 0 or not (Decimal(0) <= drawdown <= Decimal(1)):
        raise BacktestError("invalid equity or drawdown")
    if initial + realized + unrealized != final:
        raise BacktestError("FIFO P&L does not reconcile with final marked equity")
    return PerformanceReport(
        initial, final, _decimal(result.total_return, "total return"), drawdown,
        fees, realized, unrealized, gross_profit, gross_loss,
        gross_profit / gross_loss if gross_loss > 0 else None,
        count, winners, losers,
        Decimal(winners) / Decimal(count) if count else None,
        realized / Decimal(count) if count else None,
        remaining_qty, remaining_cost, tuple(closed))
