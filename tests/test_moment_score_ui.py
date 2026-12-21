"""Static regression checks for moment score UI."""
import pathlib
import unittest


class MomentScoreUiTests(unittest.TestCase):
    def test_context_and_ending_scores_are_visible(self):
        source = (pathlib.Path(__file__).resolve().parents[1]
                  / "ui" / "app.js").read_text(encoding="utf-8")
        self.assertIn('sbar("Context", s.context, rs.context)', source)
        self.assertIn('sbar("Ending", s.ending, rs.ending)', source)
        self.assertIn('sbar("ASR confidence", s.confidence, rs.confidence)', source)


if __name__ == "__main__":
    unittest.main()
