import unittest

from sj_trader.news_agent import NewsItem
from sj_trader.news_lineage import build_story_lineages


class NewsLineageTests(unittest.TestCase):
    def item(self, source, title, text, published, url="https://news.example/story"):
        return NewsItem(url, title, published, "2026-12-19T12:05:00+00:00",
                        source, text)

    def test_detects_correction_and_opposing_explicit_claims(self):
        items = [
            self.item("publisher-a", "Bitcoin ETF approved by regulator",
                      "The regulator approved the ETF.", "2026-12-19T10:00:00+00:00"),
            self.item("publisher-b", "Correction: Bitcoin ETF rejected by regulator",
                      "The regulator rejected the ETF.", "2026-12-19T11:00:00+00:00"),
        ]
        lineages = build_story_lineages(items)
        self.assertEqual(len(lineages), 1)
        story = lineages[0]
        self.assertEqual(story.observation_count, 2)
        self.assertEqual(story.source_ids, ("publisher-a", "publisher-b"))
        self.assertIn("correction", story.revision_types)
        self.assertTrue(story.polarity_conflict)
        self.assertIsNotNone(story.conflict_note)

    def test_standalone_correction_is_retained_for_fail_closed_review(self):
        item = self.item("publisher-a", "Correction: Bitcoin ETF approval report",
                         "Correction: earlier headline was inaccurate.",
                         "2026-12-19T10:00:00+00:00")
        lineages = build_story_lineages([item])
        self.assertEqual(len(lineages), 1)
        self.assertEqual(lineages[0].observation_count, 1)
        self.assertIn("correction", lineages[0].revision_types)

    def test_detects_retraction_marker(self):
        items = [
            self.item("a", "Exchange announces reserve audit", "Audit details released.",
                      "2026-12-19T10:00:00+00:00"),
            self.item("b", "Retraction: Exchange announces reserve audit",
                      "The earlier report is withdrawn.", "2026-12-19T11:00:00+00:00"),
        ]
        story = build_story_lineages(items)[0]
        self.assertIn("retraction", story.revision_types)

    def test_does_not_group_unrelated_stories(self):
        items = [
            self.item("a", "Bitcoin ETF regulator approval", "ETF approval details.",
                      "2026-12-19T10:00:00+00:00", "https://news.example/a"),
            self.item("b", "Ethereum developer client release", "New client release.",
                      "2026-12-19T10:30:00+00:00", "https://other.example/b"),
        ]
        self.assertEqual(build_story_lineages(items), ())

    def test_rejects_invalid_time_window(self):
        with self.assertRaises(ValueError):
            build_story_lineages([], max_age_hours=0)


if __name__ == "__main__":
    unittest.main()
