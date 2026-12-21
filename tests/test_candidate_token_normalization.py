"""Tests for normalized-token reuse in candidate signal scoring."""
import unittest
import pipeline


class CandidateTokenNormalizationTests(unittest.TestCase):
    def test_novelty_uses_same_content_signature(self):
        words = [
            {"word": "The", "start": 0.0, "end": 0.2},
            {"word": "AMAZING!", "start": 0.2, "end": 0.5},
            {"word": "story", "start": 0.5, "end": 0.8},
        ]
        signature = pipeline._content_words(words)
        components = pipeline._window_components(words, signature, 1.0)
        self.assertEqual(components["novelty_score"], 0.0)

    def test_energy_and_emotion_hits_keep_original_display_tokens(self):
        words = [
            {"word": "WOW!", "start": 0.0, "end": 0.2},
            {"word": "amazing!", "start": 0.2, "end": 0.5},
        ]
        components = pipeline._window_components(words, set(), 1.0)
        self.assertTrue(all(isinstance(x, str)
                            for x in components["energy_hits"]))
        self.assertTrue(all(isinstance(x, str)
                            for x in components["emo_hits"]))


if __name__ == "__main__":
    unittest.main()
