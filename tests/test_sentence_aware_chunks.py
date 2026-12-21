"""Tests for sentence-aware AI transcript chunking."""
import unittest
import pipeline


class SentenceAwareChunkTests(unittest.TestCase):
    def test_chunks_break_at_sentence_boundaries(self):
        words = [
            {"start": 0.0, "word": "First."},
            {"start": 0.5, "word": "Second"},
            {"start": 0.8, "word": "sentence."},
            {"start": 1.2, "word": "Third."},
        ]
        chunks = pipeline._local_transcript_chunks(words, max_chars=200)
        self.assertEqual(len(chunks), 1)
        rendered = pipeline.transcript_text(chunks[0])
        self.assertIn("First.\n", rendered)
        self.assertIn("Second sentence.\n", rendered)
        self.assertIn("Third.", rendered)

    def test_chunks_respect_character_budget_across_sentence_lines(self):
        words = []
        for i in range(18):
            words.append({"start": float(i), "word": f"sentence{i}."})
        chunks = pipeline._local_transcript_chunks(words, max_chars=65)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(pipeline.transcript_text(c)) <= 65
                            for c in chunks))


if __name__ == "__main__":
    unittest.main()
