"""Latency-scenario replay against point-in-time captured order books.

This module shifts an order's observation time from signal decision to an
explicit simulated arrival time. It estimates visible depth only; it does not
simulate exchange acceptance, queue priority, or actual fills.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from .orderbook_replay import (
    OrderBookDecision,
    OrderBookReplayReport,
    replay_orderbook_decisions,
)


@dataclass(frozen=True)
class LatencyScenario:
    name: str
    processing_ms: int
    network_ms: int
    exchange_arrival_ms: int = 0

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("scenario name is required")
        for field in ("processing_ms", "network_ms", "exchange_arrival_ms"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{field} must be a non-negative integer")
        if self.total_latency_ms > 2**63 - 1:
            raise ValueError("total latency exceeds supported timestamp range")

    @property
    def total_latency_ms(self) -> int:
        return self.processing_ms + self.network_ms + self.exchange_arrival_ms


@dataclass(frozen=True)
class DelayedOrderIntent:
    decision_time_ms: int
    side: str
    base_quantity: object

    def __post_init__(self):
        if (isinstance(self.decision_time_ms, bool)
                or not isinstance(self.decision_time_ms, int)
                or self.decision_time_ms <= 0):
            raise ValueError("decision_time_ms must be a positive integer")
        if self.side not in ("buy", "sell"):
            raise ValueError("side must be buy or sell")
        from decimal import Decimal
        if not isinstance(self.base_quantity, Decimal) or not self.base_quantity.is_finite() or self.base_quantity <= 0:
            raise ValueError("base_quantity must be a finite positive Decimal")


@dataclass(frozen=True)
class LatencyScenarioResult:
    scenario: LatencyScenario
    arrival_times_ms: tuple[int, ...]
    replay: OrderBookReplayReport


@dataclass(frozen=True)
class LatencyStressReport:
    symbol: str
    intent_count: int
    scenarios: tuple[LatencyScenarioResult, ...]
    hypothetical_only: bool = True
    actual_fills_verified: bool = False
    execution_acceptance_verified: bool = False


def evaluate_latency_scenarios(
    store,
    *,
    symbol: str,
    intents: Iterable[DelayedOrderIntent],
    scenarios: Sequence[LatencyScenario],
    maximum_capture_age_ms: int = 2_000,
    maximum_exchange_age_ms: int = 2_000,
) -> LatencyStressReport:
    """Replay each intent at decision time + explicit scenario latency.

    A snapshot is selected only if it was locally captured no later than the
    simulated arrival time. The replay freshness checks remain fail-closed.
    """
    if not isinstance(scenarios, Sequence) or isinstance(scenarios, (str, bytes)) or not scenarios:
        raise ValueError("at least one latency scenario is required")
    if len(scenarios) > 100:
        raise ValueError("at most 100 latency scenarios are allowed")
    if any(not isinstance(item, LatencyScenario) for item in scenarios):
        raise ValueError("scenarios must contain LatencyScenario records")
    names = [item.name for item in scenarios]
    if len(names) != len(set(names)):
        raise ValueError("latency scenario names must be unique")

    requested = tuple(intents)
    if any(not isinstance(item, DelayedOrderIntent) for item in requested):
        raise ValueError("intents must contain DelayedOrderIntent records")

    results = []
    for scenario in scenarios:
        arrivals = tuple(item.decision_time_ms + scenario.total_latency_ms for item in requested)
        if any(value > 2**63 - 1 for value in arrivals):
            raise ValueError("simulated arrival timestamp exceeds supported range")
        decisions = tuple(
            OrderBookDecision(
                decision_time_ms=item.decision_time_ms,
                side=item.side,
                base_quantity=item.base_quantity,
                observation_time_ms=arrival,
            )
            for item, arrival in zip(requested, arrivals)
        )
        replay = replay_orderbook_decisions(
            store,
            symbol=symbol,
            decisions=decisions,
            maximum_capture_age_ms=maximum_capture_age_ms,
            maximum_exchange_age_ms=maximum_exchange_age_ms,
        )
        results.append(LatencyScenarioResult(scenario, arrivals, replay))

    return LatencyStressReport(symbol, len(requested), tuple(results))
