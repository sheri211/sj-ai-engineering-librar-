import os
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication
    from sj_trader.workbench_app import Workbench
except ImportError:
    QApplication = None
    Workbench = None

from sj_trader.trade_chart import append_new_trade_batch_prices


@unittest.skipIf(QApplication is None, "PySide6 desktop dependency is not installed")
class WorkbenchSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])


    def test_workbench_window_size_focus_styles_and_visual_evidence(self):
        window = Workbench(auto_start_market=False)
        try:
            self.assertGreaterEqual(window.minimumWidth(), 1100)
            self.assertGreaterEqual(window.minimumHeight(), 720)
            self.assertIn("QPushButton:focus", window.styleSheet())
            self.assertIn("QLineEdit:focus", window.styleSheet())
            self.assertIn("QLabel#marketState", window.styleSheet())
            self.assertNotIn("QFrame {", window.styleSheet())
            window.resize(1380, 900)
            window.show()
            self.app.processEvents()
            self.assertTrue(window.tabs.isVisible())
            self.assertEqual(window.tabs.count(), 9)

            evidence_dir = os.environ.get("UI_EVIDENCE_DIR")
            if evidence_dir:
                output = Path(evidence_dir)
                output.mkdir(parents=True, exist_ok=True)
                self.assertTrue(window.grab().save(str(output / "sj-trader-workbench.png")))

            window.resize(1600, 900)
            self.app.processEvents()
            self.assertEqual(window.tabs.count(), 9)
        finally:
            window.close()

    def test_workbench_has_market_dataset_research_paper_and_security_tabs(self):
        window = Workbench(auto_start_market=False)
        try:
            self.assertEqual(window.tabs.count(), 9)
            self.assertTrue(hasattr(window, "quality_button"))
            self.assertTrue(hasattr(window, "quality_details"))
            self.assertTrue(hasattr(window, "ml_train_button"))
            self.assertTrue(hasattr(window, "ml_state"))
            self.assertTrue(window.ml_train_button.isEnabled())
            self.assertTrue(hasattr(window, "ai_analyze_button"))
            self.assertFalse(window.ai_execute_button.isEnabled())
            self.assertIsNone(window.ai_last_decision)
            self.assertEqual(window.skill_list.count(), 102)
            self.assertTrue(hasattr(window, "skill_learning"))
            self.assertTrue(hasattr(window, "skill_studied_button"))
            self.assertTrue(hasattr(window, "skill_progress"))
            self.assertIn("۱۰۲ مهارت", window.skill_progress.text())
            self.assertIsNotNone(window.paper_controller)
            self.assertIsNotNone(window.paper_matching)
            self.assertTrue(hasattr(window, "sizing_stop"))
            self.assertTrue(hasattr(window, "sizing_risk_fraction"))
            self.assertTrue(hasattr(window, "sizing_quantity_step"))
            self.assertTrue(hasattr(window, "sizing_min_quantity"))
            self.assertTrue(hasattr(window, "sizing_min_notional"))
            self.assertTrue(hasattr(window, "sizing_round_trip_bps"))
            self.assertTrue(hasattr(window, "sized_paper_buy"))
            self.assertTrue(window.risk.halted)
            self.assertTrue(hasattr(window, "matching_submit"))
            self.assertTrue(hasattr(window, "matching_process"))
            self.assertTrue(hasattr(window, "agent_bridge_button"))
            self.assertFalse(window.agent_bridge_submit.isEnabled())
            self.assertTrue(hasattr(window, "agent_price_action_state"))
            self.assertIn("رأی مستقل", window.agent_price_action_state.text())
            self.assertTrue(hasattr(window, "account_ledger"))
            self.assertTrue(hasattr(window, "baseline_save"))
            self.assertTrue(hasattr(window, "ledger_import_button"))
            self.assertTrue(hasattr(window, "reconciliation_reset"))
            self.assertTrue(window.risk.halted)
            self.assertEqual(window.windowTitle(), "SJ Trader — Research Workbench")
            self.assertTrue(hasattr(window, "api_public"))
            self.assertTrue(hasattr(window, "api_private"))
            self.assertTrue(hasattr(window, "api_test"))
            self.assertTrue(window.api_private.echoMode() != 0)
        finally:
            window.close()



class WorkbenchChartBatchTests(unittest.TestCase):
    def test_exact_replayed_payload_does_not_duplicate_chart_prices(self):
        from decimal import Decimal
        from types import SimpleNamespace
        first = SimpleNamespace(
            ingestion=SimpleNamespace(inserted=True),
            trades=(SimpleNamespace(price=Decimal("100")), SimpleNamespace(price=Decimal("101"))),
        )
        replay = SimpleNamespace(
            ingestion=SimpleNamespace(inserted=False),
            trades=(SimpleNamespace(price=Decimal("100")), SimpleNamespace(price=Decimal("101"))),
        )
        initial = append_new_trade_batch_prices([], first)
        result = append_new_trade_batch_prices(initial, replay)
        self.assertEqual(initial, [Decimal("100"), Decimal("101")])
        self.assertEqual(result, initial)

    def test_chart_batch_is_bounded_to_latest_500_prices(self):
        from decimal import Decimal
        from types import SimpleNamespace
        batch = SimpleNamespace(
            ingestion=SimpleNamespace(inserted=True),
            trades=tuple(SimpleNamespace(price=Decimal(str(i))) for i in range(600)),
        )
        result = append_new_trade_batch_prices([], batch)
        self.assertEqual(len(result), 500)
        self.assertEqual(result[0], Decimal("100"))
        self.assertEqual(result[-1], Decimal("599"))



if __name__ == "__main__":
    unittest.main()
