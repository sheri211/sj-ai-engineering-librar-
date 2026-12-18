import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ACTION = re.compile(r"^\\s*uses:\\s*([^@\\s]+)@([^\\s#]+)", re.M)

class SecurityControlTests(unittest.TestCase):
    def test_external_workflow_actions_are_pinned_to_full_sha(self):
        workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
        self.assertGreaterEqual(len(workflows), 2)
        for workflow in workflows:
            content = workflow.read_text(encoding="utf-8")
            for action, reference in ACTION.findall(content):
                if action.startswith("./"):
                    continue
                self.assertRegex(reference, r"^[0-9a-f]{40}$", f"{workflow}: {action} must use a full commit SHA")

    def test_no_third_party_python_runtime_dependencies_are_declared(self):
        dependency_manifests = [
            ROOT / "requirements.txt",
            ROOT / "pyproject.toml",
            ROOT / "Pipfile",
        ]
        # This library's Python tooling intentionally uses the standard library only.
        self.assertFalse(any(path.exists() for path in dependency_manifests))

if __name__ == "__main__":
    unittest.main()
