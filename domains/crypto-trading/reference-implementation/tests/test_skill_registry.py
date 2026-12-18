import tempfile
import unittest
from pathlib import Path

from sj_trader.skill_registry import (
    SkillCatalogError,
    find_skill,
    load_skill_catalog,
)


class SkillRegistryTests(unittest.TestCase):
    def test_repository_catalog_contains_one_hundred_draft_skills(self):
        catalog = load_skill_catalog(expected_count=100)
        self.assertEqual(len(catalog), 100)
        self.assertEqual(len({item.name for item in catalog}), 100)
        self.assertTrue(all(item.status == "draft" for item in catalog))
        self.assertTrue(all(item.grants_order_authority is False for item in catalog))

    def test_find_skill_is_metadata_only(self):
        skill = find_skill("nobitex-order-placement")
        self.assertEqual(skill.name, "nobitex-order-placement")
        self.assertFalse(skill.grants_order_authority)

    def test_invalid_frontmatter_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            broken = root / "broken"
            broken.mkdir(parents=True)
            (broken / "SKILL.md").write_text("not frontmatter", encoding="utf-8")
            with self.assertRaises(SkillCatalogError):
                load_skill_catalog(root)

    def test_empty_catalog_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SkillCatalogError):
                load_skill_catalog(tmp)

    def test_wrong_expected_count_fails(self):
        with self.assertRaises(SkillCatalogError):
            load_skill_catalog(expected_count=99)


if __name__ == "__main__":
    unittest.main()
