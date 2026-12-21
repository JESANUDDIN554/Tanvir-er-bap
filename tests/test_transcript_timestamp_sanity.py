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

    def test_missing_fields_and_reversed_intervals_are_discarded(self):
        words = [None, {"word": "missing start", "end": 1},
                 {"word": "reversed", "start": 2, "end": 1},
                 {"word": "valid", "start": 1, "end": 2}]
        got = pipeline._bound_transcribed_words(words, 5)
        self.assertEqual([w["word"] for w in got], ["valid"])

    def test_overlaps_are_trimmed_and_fully_covered_words_dropped(self):
        words = [{"word": "first", "start": 0, "end": 2},
                 {"word": "covered", "start": 0.5, "end": 1.5},
                 {"word": "next", "start": 1.5, "end": 3}]
        got = pipeline._bound_transcribed_words(words, 5)
        self.assertEqual(got, [
            {"word": "first", "start": 0.0, "end": 2.0},
            {"word": "next", "start": 2.0, "end": 3.0}])

    def test_equal_start_prefers_longer_word_interval(self):
        words = [{"word": "short", "start": 1, "end": 1.1},
                 {"word": "complete", "start": 1, "end": 2}]
        self.assertEqual(pipeline._bound_transcribed_words(words, 5), [
            {"word": "complete", "start": 1.0, "end": 2.0}])


if __name__ == "__main__":
    unittest.main()
