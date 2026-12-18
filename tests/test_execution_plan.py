import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_execution_plan.py"

class ExecutionPlanTests(unittest.TestCase):
    def run_plan(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=ROOT, text=True, capture_output=True)

    def test_read_only_default(self):
        result = self.run_plan("--task", "Create a React form with validation", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["permissions"]["requested"], ["read"])
        self.assertEqual(payload["permissions"]["granted"], [])
        self.assertEqual(payload["permissions"]["baseline"], ["read"])
        self.assertEqual(payload["permissions"]["approval_required"], [])

    def test_write_is_proposed_not_granted(self):
        result = self.run_plan("--task", "Update SJ Building tenant invoice workflow", "--project", "sj-building", "--actions", "read,write", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("write", payload["permissions"]["approval_required"])
        self.assertFalse(payload["execution"]["performed"])

    def test_destructive_requires_separate_confirmation(self):
        result = self.run_plan("--task", "Delete obsolete warehouse inventory records", "--project", "sj-factory", "--actions", "read,destructive", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["permissions"]["separate_destructive_confirmation"])

    def test_unknown_action_rejected(self):
        result = self.run_plan("--task", "Create a React form with validation", "--actions", "read,root", "--json")
        self.assertNotEqual(result.returncode, 0)

    def test_ambiguous_task_stops(self):
        result = self.run_plan("--task", "Make it better", "--json")
        self.assertEqual(result.returncode, 2)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "clarification_required")
        self.assertIsNone(payload["execution_plan"])

if __name__ == "__main__":
    unittest.main()
