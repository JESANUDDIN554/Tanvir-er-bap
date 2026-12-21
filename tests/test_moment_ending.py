"""Regression tests for moment ending quality."""
import unittest
import pipeline


class EndingQualityTests(unittest.TestCase):
    def test_complete_punctuated_ending_beats_dangling_connector(self):
        complete = [{"word": "we"}, {"word": "did"},
                    {"word": "it!"}]
        dangling = [{"word": "we"}, {"word": "did"},
                    {"word": "it"}, {"word": "because"}]
        self.assertGreater(pipeline._ending_quality(complete),
                           pipeline._ending_quality(dangling))

    def test_empty_ending_is_zero(self):
        self.assertEqual(pipeline._ending_quality([]), 0)

    def test_ending_score_is_bounded(self):
        score = pipeline._ending_quality([{"word": "wow!"}] * 30)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)


if __name__ == "__main__":
    unittest.main()
