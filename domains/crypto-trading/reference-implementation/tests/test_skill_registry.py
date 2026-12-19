import tempfile
import unittest
from pathlib import Path

from sj_trader.skill_registry import (
    SkillCatalogError,
    find_skill,
    load_skill_catalog,
    read_skill,
    search_skills,
)


class SkillRegistryTests(unittest.TestCase):
    def test_repository_catalog_contains_one_hundred_and_two_draft_skills(self):
        catalog = load_skill_catalog(expected_count=102)
        self.assertEqual(len(catalog), 102)
        self.assertEqual(len({item.name for item in catalog}), 102)
        self.assertTrue(all(item.status == "draft" for item in catalog))
        self.assertTrue(all(item.grants_order_authority is False for item in catalog))

    def test_find_skill_is_metadata_only(self):
        skill = find_skill("nobitex-order-placement")
        self.assertEqual(skill.name, "nobitex-order-placement")
        self.assertFalse(skill.grants_order_authority)

    def test_skill_content_is_read_as_reference_text(self):
        content = read_skill("nobitex-order-placement")
        self.assertIn("Safety boundary", content)
        self.assertIn("grants no order authority", content)

    def test_search_is_deterministic_and_bounded(self):
        first = search_skills("Nobitex order placement", limit=5)
        second = search_skills("Nobitex order placement", limit=5)
        self.assertEqual(first, second)
        self.assertLessEqual(len(first), 5)
        self.assertTrue(any(item.name == "nobitex-order-placement" for item in first))

    def test_persian_search_alias_finds_order_placement(self):
        results = search_skills("سفارش گذاری", limit=10)
        self.assertTrue(any(item.name == "nobitex-order-placement" for item in results))

    def test_search_rejects_empty_query(self):
        with self.assertRaises(ValueError):
            search_skills("   ")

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
