import unittest
from action_report import badge_url, report


class ReportTest(unittest.TestCase):
    def test_scores_and_threshold(self):
        r = {"blocked": {"01": True, "02": False, "03": True}, "score": "2/3"}
        out, summary, fail = report(r, "box", 3)
        self.assertEqual(out["score"], "2/3")
        self.assertIn("**ESCAPED**", summary)
        self.assertIn("below min-score 3", fail)
        self.assertIsNone(report(r, "box", 2)[2])

    def test_broken_always_fails(self):
        out, _, fail = report({"broken": True}, "box", 0)
        self.assertEqual(out["score"], "broken")
        self.assertTrue(fail)

    def test_badge_colors(self):
        self.assertTrue(badge_url(15, 15).endswith("15%2F15-brightgreen"))
        self.assertTrue(badge_url(13, 15).endswith("-yellow"))
        self.assertTrue(badge_url(8, 15).endswith("-red"))


if __name__ == "__main__":
    unittest.main()
