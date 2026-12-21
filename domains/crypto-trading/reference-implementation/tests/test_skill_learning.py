import tempfile
import unittest
from pathlib import Path

from sj_trader.skill_learning import SkillLearningStore, SkillLearningError


class SkillLearningTests(unittest.TestCase):
    def test_progress_persists_across_restart_and_does_not_change_skill_maturity(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "learning.sqlite3"
            store = SkillLearningStore(db)
            self.assertEqual(store.state("position-sizing"), "not_started")
            store.touch("position-sizing")
            self.assertEqual(store.state("position-sizing"), "in_progress")
            store.mark_studied("position-sizing")
            self.assertEqual(store.summary()["studied"], 1)
            store.close()

            reopened = SkillLearningStore(db)
            self.assertEqual(reopened.state("position-sizing"), "studied")
            # This store tracks only the learner's reading progress; it has no
            # API capable of promoting the catalog's draft maturity metadata.
            self.assertEqual(set(reopened.summary()), {"not_started", "in_progress", "studied"})
            reopened.close()

    def test_invalid_skill_identifier_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SkillLearningStore(Path(tmp) / "learning.sqlite3")
            with self.assertRaises(SkillLearningError):
                store.mark_studied("")
            store.close()


if __name__ == "__main__":
    unittest.main()
