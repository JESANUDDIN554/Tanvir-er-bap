"""Tests for sentence-aware transcript formatting."""
import unittest
import pipeline


class SentenceAwareTranscriptTests(unittest.TestCase):
    def test_sentence_boundaries_start_new_context_lines(self):
        words = [
            {"start": 0.0, "word": "Hello."},
            {"start": 0.5, "word": "How"},
            {"start": 0.8, "word": "are"},
            {"start": 1.0, "word": "you?"},
        ]
        lines = pipeline.transcript_text(words).splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("Hello.", lines[0])
        self.assertIn("How are you?", lines[1])

    def test_long_sentence_still_wraps_at_twelve_words(self):
        words = [{"start": float(i), "word": f"word{i}"}
                 for i in range(13)]
        self.assertEqual(len(pipeline.transcript_text(words).splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
