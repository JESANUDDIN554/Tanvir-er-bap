"""Regression tests for first-seconds opening detection."""
import unittest
import pipeline


class OpeningQualityTests(unittest.TestCase):
    def test_energetic_punctuated_opening_scores_higher(self):
        plain = [{"word": "Today", "start": 0.0},
                 {"word": "we", "start": 0.3},
                 {"word": "begin", "start": 0.6}]
        strong = [{"word": "Stop!", "start": 0.0},
                  {"word": "This", "start": 0.3},
                  {"word": "is", "start": 0.5},
                  {"word": "amazing!", "start": 0.8}]
        self.assertGreater(pipeline._opening_quality(strong),
                           pipeline._opening_quality(plain))

    def test_late_energy_does_not_change_opening_score(self):
        early = [{"word": "Today", "start": 0.0},
                 {"word": "we", "start": 0.5},
                 {"word": "talk", "start": 1.0}]
        late = early + [{"word": "incredible!", "start": 8.0}]
        self.assertEqual(pipeline._opening_quality(early),
                         pipeline._opening_quality(late))

    def test_empty_opening_is_zero(self):
        self.assertEqual(pipeline._opening_quality([]), 0)


if __name__ == "__main__":
    unittest.main()
