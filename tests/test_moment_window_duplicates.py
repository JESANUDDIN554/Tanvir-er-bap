"""Regression tests for duplicate suppression across AI moment paths."""
import unittest
import pipeline


class MomentWindowDuplicateTests(unittest.TestCase):
    def test_heavy_time_overlap_is_duplicate(self):
        self.assertTrue(pipeline._moment_windows_duplicate(0.31, 0.1))

    def test_near_identical_transcript_is_duplicate(self):
        self.assertTrue(pipeline._moment_windows_duplicate(0.10, 0.80))

    def test_distinct_windows_are_kept(self):
        self.assertFalse(pipeline._moment_windows_duplicate(0.10, 0.50))

    def test_small_overlap_and_similarity_is_not_duplicate(self):
        self.assertFalse(pipeline._moment_windows_duplicate(0.05, 0.99))


if __name__ == "__main__":
    unittest.main()
