import ast
import unittest
from pathlib import Path

class ExperimentScriptTests(unittest.TestCase):
    def test_long_experiment_runner_parses(self):
        script=Path(__file__).resolve().parents[1]/"scripts"/"run_ml_btcirt_experiment.py"
        ast.parse(script.read_text(encoding="utf-8"),filename=str(script))

if __name__=="__main__": unittest.main()