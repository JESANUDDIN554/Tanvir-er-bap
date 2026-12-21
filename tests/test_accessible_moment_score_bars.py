"""Static regression tests for accessible moment score bars."""
import pathlib
import unittest


class AccessibleMomentScoreBarsTests(unittest.TestCase):
    def test_score_bars_are_numeric_and_accessible(self):
        source = (pathlib.Path(__file__).resolve().parents[1]
                  / "ui" / "app.js").read_text(encoding="utf-8")
        self.assertIn('role="meter"', source)
        self.assertIn('aria-valuemin="0"', source)
        self.assertIn('aria-valuemax="100"', source)
        self.assertIn('Number.isFinite(numeric)', source)
        self.assertIn('sbar("Retention"', source)
        self.assertIn('sbar("Emotion"', source)


if __name__ == "__main__":
    unittest.main()
