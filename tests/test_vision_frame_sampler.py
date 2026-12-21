"""Tests for the one-pass MJPEG frame sampler parser."""
import unittest
import pipeline


class MjpegFrameSplitTests(unittest.TestCase):
    def test_splits_concatenated_jpeg_frames(self):
                first = b"\xff\xd8first-frame\xff\xd9"
                second = b"\xff\xd8second-frame\xff\xd9"
        self.assertEqual(pipeline._split_mjpeg_frames(first + second),
                         [first, second])

    def test_ignores_incomplete_trailing_frame(self):
                first = b"\xff\xd8complete\xff\xd9"
                incomplete = b"\xff\xd8partial"
        self.assertEqual(pipeline._split_mjpeg_frames(first + incomplete),
                         [first])

    def test_empty_input_returns_no_frames(self):
        self.assertEqual(pipeline._split_mjpeg_frames(b""), [])


if __name__ == "__main__":
    unittest.main()
