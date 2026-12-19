import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication
    from sj_trader.workbench_app import Workbench
except ImportError:
    QApplication = None
    Workbench = None


@unittest.skipIf(QApplication is None, "PySide6 desktop dependency is not installed")
class WorkbenchSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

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
            self.assertIsNotNone(window.paper_controller)
            self.assertIsNotNone(window.paper_matching)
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


if __name__ == "__main__":
    unittest.main()
