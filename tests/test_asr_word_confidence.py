"""Tests for preserving and using ASR word confidence."""
import unittest
import pipeline


class AsrWordConfidenceTests(unittest.TestCase):
    def test_real_word_probability_is_preserved(self):
        class Word:
            word = "hello"
            start = 0.0
            end = 0.4
            probability = 0.72

        class Segment:
            words = [Word()]

        result = pipeline._segment_word_dicts(Segment())
        self.assertEqual(result[0]["probability"], 0.72)

    def test_probability_is_clamped_and_non_finite_is_ignored(self):
        words = [
            {"start": 0, "end": 1, "word": "high", "probability": 1.5},
            {"start": 1, "end": 2, "word": "bad", "probability": float("nan")},
        ]
        result = pipeline._bound_transcribed_words(words, 3)
        self.assertEqual(result[0]["probability"], 1.0)
        self.assertNotIn("probability", result[1])

    def test_low_confidence_reduces_retention_only_when_available(self):
        words = [{"word": "Today", "start": 0.0, "end": 0.2,
                  "probability": 0.3},
                 {"word": "we", "start": 0.2, "end": 0.4,
                  "probability": 0.3},
                 {"word": "begin.", "start": 0.4, "end": 0.8,
                  "probability": 0.3}]
        low = pipeline._subscores(words, set(), 1.0)
        legacy = pipeline._subscores(
            [{"word": w["word"], "start": w["start"], "end": w["end"]}
             for w in words], set(), 1.0)
        self.assertLess(low["retention"], legacy["retention"])

    def test_legacy_transcripts_keep_neutral_confidence(self):
        words = [{"word": "Today", "start": 0.0, "end": 0.2},
                 {"word": "we", "start": 0.2, "end": 0.4},
                 {"word": "begin.", "start": 0.4, "end": 0.8}]
        components = pipeline._window_components(words, set(), 1.0)
        self.assertEqual(components["confidence_score"], 100.0)
        bounded = pipeline._bound_transcribed_words(
            [{"start": 0, "end": 1, "word": "legacy"}], 2)
        self.assertNotIn("probability", bounded[0])


if __name__ == "__main__":
    unittest.main()
