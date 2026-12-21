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
        self.assertIn('momentQualitySummary(m)', source)
        self.assertIn('aria-label="${label} quality ${value === null ? "not rated"', source)
        self.assertIn('.moment-quality-summary', (pathlib.Path(__file__).resolve().parents[1]
                      / "ui" / "style.css").read_text(encoding="utf-8"))

    def test_summary_handles_missing_and_out_of_range_scores(self):
        source = (pathlib.Path(__file__).resolve().parents[1]
                  / "ui" / "app.js").read_text(encoding="utf-8")
        self.assertIn('Math.max(0, Math.min(100, numeric))', source)
        self.assertIn('value === null ? "—" : value', source)


if __name__ == "__main__":
    unittest.main()
