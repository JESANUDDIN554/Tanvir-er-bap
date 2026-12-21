"""Tests for precise word-by-word karaoke caption timing."""
import unittest
import pipeline


class KaraokeCaptionTimingTests(unittest.TestCase):
    def test_rounds_word_duration_to_nearest_centisecond(self):
        self.assertEqual(pipeline._karaoke_duration_cs(0.0, 0.126), 13)
        self.assertEqual(pipeline._karaoke_duration_cs(0.0, 0.124), 12)

    def test_minimum_tick_for_zero_or_negative_duration(self):
        self.assertEqual(pipeline._karaoke_duration_cs(1.0, 1.0), 1)
        self.assertEqual(pipeline._karaoke_duration_cs(2.0, 1.0), 1)

    def test_invalid_or_non_finite_times_are_safe(self):
        self.assertEqual(pipeline._karaoke_duration_cs("bad", 1.0), 1)
        self.assertEqual(pipeline._karaoke_duration_cs(0.0, float("inf")), 1)


if __name__ == "__main__":
    unittest.main()
