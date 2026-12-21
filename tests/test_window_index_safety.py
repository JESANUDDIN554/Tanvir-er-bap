import unittest
import pipeline

class WindowIndexSafetyTests(unittest.TestCase):
    def test_unsorted_starts_falls_back_to_exact_scan(self):
        words = [
            {"start": 5.0, "end": 6.0, "word": "later"},
            {"start": 1.0, "end": 2.0, "word": "earlier"},
            {"start": 2.0, "end": 5.5, "word": "overlap"},
        ]
        starts, prefix = pipeline._build_word_window_index(words)
        self.assertEqual(
            pipeline._window_word_slice(words, starts, prefix, 5.25, 5.75),
            [w for w in words if w["end"] > 5.25 and w["start"] < 5.75])

    def test_indexed_slices_are_independent_per_call(self):
        words = [{"start": 0.0, "end": 2.0, "word": "first"}]
        starts, prefix = pipeline._build_word_window_index(words)
        cached = pipeline._window_word_slice(words, starts, prefix, 0, 1)
        words[0]["word"] = "changed"
        self.assertEqual(cached[0]["word"], "changed")
        self.assertEqual(pipeline._window_word_slice(words, starts, prefix, 0, 1)[0]["word"], "changed")

if __name__ == "__main__":
    unittest.main()
