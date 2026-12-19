import unittest
from decimal import Decimal as D
from sj_trader.position_sizing import (
    PositionSizingError,
    size_long_spot_position,
)


class PositionSizingTests(unittest.TestCase):
    def kwargs(self):
        return dict(
            equity_quote=D("1000000"),
            available_quote=D("500000"),
            entry_price=D("100000"),
            stop_price=D("95000"),
            risk_fraction=D("0.01"),
            max_position_quote=D("400000"),
            quantity_step=D("0.001"),
            min_quantity=D("0.001"),
            min_notional_quote=D("1000"),
            round_trip_cost_bps=D("20"),
            entry_cost_bps=D("10"),
        )

    def test_sizes_to_risk_budget_and_rounds_down(self):
        result = size_long_spot_position(**self.kwargs())
        self.assertEqual(result.quantity, D("1.923"))
        self.assertLessEqual(result.estimated_loss_at_stop_quote, D("10000"))
        self.assertEqual(result.notional_quote, D("192300"))

    def test_cash_cap_can_be_binding(self):
        values = self.kwargs()
        values["available_quote"] = D("1000")
        with self.assertRaises(PositionSizingError):
            size_long_spot_position(**values)

    def test_position_cap_can_be_binding(self):
        values = self.kwargs()
        values["max_position_quote"] = D("900")
        with self.assertRaises(PositionSizingError):
            size_long_spot_position(**values)

    def test_minimum_exchange_quantity_is_enforced(self):
        values = self.kwargs()
        values["risk_fraction"] = D("0.000001")
        with self.assertRaises(PositionSizingError):
            size_long_spot_position(**values)

    def test_rejects_float_and_bool_inputs(self):
        for bad in (1.0, True):
            values = self.kwargs()
            values["equity_quote"] = bad
            with self.subTest(value=bad), self.assertRaises(PositionSizingError):
                size_long_spot_position(**values)

    def test_rejects_invalid_stop_and_costs(self):
        for updates in (
            {"stop_price": D("100000")},
            {"stop_price": D("101000")},
            {"round_trip_cost_bps": D("-1")},
            {"entry_cost_bps": D("10000")},
        ):
            values = self.kwargs()
            values.update(updates)
            with self.subTest(updates=updates), self.assertRaises(PositionSizingError):
                size_long_spot_position(**values)

    def test_entry_fee_reserve_reduces_cash_limited_quantity(self):
        values = self.kwargs()
        values["available_quote"] = D("10000")
        values["max_position_quote"] = D("1000000")
        values["risk_fraction"] = D("0.5")
        without_fee = size_long_spot_position(**{**values, "entry_cost_bps": D("0")})
        with_fee = size_long_spot_position(**{**values, "entry_cost_bps": D("100")})
        self.assertLessEqual(with_fee.quantity, without_fee.quantity)


if __name__ == "__main__":
    unittest.main()
