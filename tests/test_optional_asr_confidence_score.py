"""Tests for optional ASR confidence score visibility."""
import unittest
import pipeline


class OptionalAsrConfidenceScoreTests(unittest.TestCase):
    def test_confidence_is_returned_when_word_probabilities_exist(self):
        words = [
            {"word": "Today", "start": 0.0, "end": 0.2,
             "probability": 0.8},
            {"word": "we", "start": 0.2, "end": 0.4,
             "probability": 0.9},
            {"word": "begin.", "start": 0.4, "end": 0.8,
             "probability": 0.7},
        ]
        result = pipeline._subscores(words, set(), 1.0)
        self.assertEqual(result["confidence"], 80)

    def test_confidence_is_omitted_for_legacy_transcripts(self):
        result = pipeline._subscores(
            [{"word": "Today", "start": 0.0, "end": 0.2},
             {"word": "we", "start": 0.2, "end": 0.4}], set(), 1.0)
        self.assertNotIn("confidence", result)


if __name__ == "__main__":
    unittest.main()
