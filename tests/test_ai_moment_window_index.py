"""Tests for indexed transcript slicing in the AI moment path."""
import unittest
import pipeline


class AiMomentWindowIndexTests(unittest.TestCase):
    def test_indexed_slice_matches_full_intersection_filter(self):
        words = [
            {"start": 0.0, "end": 2.0, "word": "first"},
            {"start": 1.0, "end": 1.5, "word": "overlap"},
            {"start": 2.0, "end": 3.0, "word": "next"},
            {"start": 4.0, "end": 5.0, "word": "last"},
        ]
        starts, prefix = pipeline._build_word_window_index(words)
        actual = pipeline._window_word_slice(words, starts, prefix, 1.5, 4.5)
        expected = [w for w in words
                    if w["end"] > 1.5 and w["start"] < 4.5]
        self.assertEqual(actual, expected)

    def test_empty_index_is_supported(self):
        starts, prefix = pipeline._build_word_window_index([])
        self.assertEqual(starts, [])
        self.assertEqual(prefix, [])
        self.assertEqual(pipeline._window_word_slice([], starts, prefix,
                                                     0.0, 1.0), [])


if __name__ == "__main__":
    unittest.main()
