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

    def test_substantial_repeated_content_is_duplicate_without_overlap(self):
        self.assertTrue(pipeline._moment_windows_duplicate(
            0.0, 0.95, content_size=8, prior_content_size=9))

    def test_near_identical_content_with_extra_framing_is_duplicate(self):
        # Jaccard is only 6/10, but almost all of the shorter signature
        # occurs in the longer one.
        self.assertTrue(pipeline._moment_windows_duplicate(
            0.0, 0.60, content_size=6, prior_content_size=10))

    def test_short_matching_signature_needs_overlap(self):
        self.assertFalse(pipeline._moment_windows_duplicate(
            0.0, 1.0, content_size=2, prior_content_size=2))

    def test_small_overlap_and_similarity_is_not_duplicate(self):
        self.assertFalse(pipeline._moment_windows_duplicate(0.05, 0.50))


if __name__ == "__main__":
    unittest.main()
