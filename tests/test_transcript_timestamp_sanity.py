"""Regression tests for transcript timestamp sanitation."""
import math
import unittest
import pipeline


class TranscriptTimestampSanityTests(unittest.TestCase):
    def test_non_finite_timestamps_are_discarded(self):
        words = [
            {"start": float("nan"), "end": 1.0, "word": "nan"},
            {"start": 1.0, "end": float("inf"), "word": "inf"},
            {"start": 1.0, "end": 2.0, "word": "valid"},
        ]
        got = pipeline._bound_transcribed_words(words, 5.0)
        self.assertEqual([w["word"] for w in got], ["valid"])

    def test_out_of_range_words_are_clipped_or_discarded(self):
        words = [
            {"start": -1.0, "end": 1.0, "word": "clipped"},
            {"start": 5.0, "end": 6.0, "word": "outside"},
        ]
        got = pipeline._bound_transcribed_words(words, 5.0)
        self.assertEqual(got, [
            {"start": 0.0, "end": 1.0, "word": "clipped"}])

    def test_bad_duration_returns_empty(self):
        self.assertEqual(pipeline._bound_transcribed_words([], math.nan), [])


if __name__ == "__main__":
    unittest.main()
