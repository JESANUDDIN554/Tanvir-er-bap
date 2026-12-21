"""Tests for malformed ASR timestamp conversion."""
import unittest
import pipeline


class MalformedAsrTimestampTests(unittest.TestCase):
    def test_overflowing_word_timestamps_are_skipped(self):
        class Overflow:
            def __float__(self):
                raise OverflowError("timestamp overflow")

        class Word:
            word = "bad"
            start = Overflow()
            end = 1.0

        class Segment:
            words = [Word()]

        self.assertEqual(pipeline._segment_word_dicts(Segment()), [])

    def test_overflowing_segment_fallback_returns_empty(self):
        class Overflow:
            def __float__(self):
                raise OverflowError("timestamp overflow")

        class Segment:
            words = None
            text = "one two"
            start = Overflow()
            end = 2.0

        self.assertEqual(pipeline._segment_word_dicts(Segment()), [])


if __name__ == "__main__":
    unittest.main()
