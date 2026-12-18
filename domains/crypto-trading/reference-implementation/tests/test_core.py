import unittest
from decimal import Decimal

from sj_trader.core import (
    MarketRules, OrderIntent, RiskLimits, RiskContext, OrderLifecycle,
    OrderState, ValidationError, dec, evaluate_order,
)


class DecimalSafetyTests(unittest.TestCase):
    def test_float_is_rejected(self):
        with self.assertRaises(ValidationError):
            dec(0.1)

    def test_non_finite_is_rejected(self):
        with self.assertRaises(ValidationError):
            dec("NaN")


class RiskGateTests(unittest.TestCase):
    def setUp(self):
        self.rules = MarketRules("BTCIRT", "BTC", "IRT", Decimal("1"), Decimal("0.000001"), Decimal("0.00001"), Decimal("100000"), Decimal("0.001"))
        self.limits = RiskLimits(frozenset({"BTCIRT"}), Decimal("500000"), Decimal("800000"), Decimal("100000"), 3, Decimal("50000"), Decimal("30"), 5)
        self.intent = OrderIntent("intent-001", "BTCIRT", "buy", Decimal("0.0004"), Decimal("1000000000"))
        self.ctx = RiskContext("PAPER", False, False, 1, Decimal("5"), Decimal("2000000"), Decimal("0"), Decimal("0"), 0, "active")

    def test_valid_paper_order_approved(self):
        self.assertTrue(evaluate_order(self.intent, self.rules, self.limits, self.ctx).approved)

    def test_live_requires_explicit_authorization(self):
        ctx = RiskContext("LIVE_SPOT", False, False, 1, Decimal("5"), Decimal("2000000"), Decimal("0"), Decimal("0"), 0, "active")
        result = evaluate_order(self.intent, self.rules, self.limits, ctx)
        self.assertIn("live_not_authorized", result.reasons)
        self.assertFalse(result.approved)

    def test_kill_switch_blocks_order(self):
        ctx = RiskContext("PAPER", False, True, 1, Decimal("5"), Decimal("2000000"), Decimal("0"), Decimal("0"), 0, "active")
        self.assertIn("kill_switch_active", evaluate_order(self.intent, self.rules, self.limits, ctx).reasons)

    def test_stale_data_blocks_order(self):
        ctx = RiskContext("PAPER", False, False, 6, Decimal("5"), Decimal("2000000"), Decimal("0"), Decimal("0"), 0, "active")
        self.assertIn("market_data_stale_or_invalid", evaluate_order(self.intent, self.rules, self.limits, ctx).reasons)

    def test_exposure_limit_blocks_order(self):
        ctx = RiskContext("PAPER", False, False, 1, Decimal("5"), Decimal("2000000"), Decimal("400000"), Decimal("0"), 0, "active")
        self.assertIn("total_exposure_limit", evaluate_order(self.intent, self.rules, self.limits, ctx).reasons)

    def test_daily_loss_limit_blocks_order(self):
        ctx = RiskContext("PAPER", False, False, 1, Decimal("5"), Decimal("2000000"), Decimal("0"), Decimal("-100000"), 0, "active")
        self.assertIn("daily_loss_limit", evaluate_order(self.intent, self.rules, self.limits, ctx).reasons)


class OrderLifecycleTests(unittest.TestCase):
    def test_timeout_goes_to_reconciliation_not_retry(self):
        order = OrderLifecycle("intent-1")
        order.transition(OrderState.RISK_APPROVED)
        order.transition(OrderState.SUBMITTING)
        order.mark_submission_ambiguous()
        self.assertEqual(order.state, OrderState.UNKNOWN_REQUIRES_RECONCILIATION)

    def test_terminal_state_cannot_be_reopened(self):
        order = OrderLifecycle("intent-2")
        order.transition(OrderState.REJECTED)
        with self.assertRaises(ValidationError):
            order.transition(OrderState.SUBMITTING)

    def test_partial_fill_can_complete(self):
        order = OrderLifecycle("intent-3")
        order.transition(OrderState.RISK_APPROVED)
        order.transition(OrderState.SUBMITTING)
        order.transition(OrderState.ACKNOWLEDGED)
        order.transition(OrderState.PARTIALLY_FILLED)
        order.transition(OrderState.FILLED)
        self.assertEqual(order.state, OrderState.FILLED)


if __name__ == "__main__":
    unittest.main()
