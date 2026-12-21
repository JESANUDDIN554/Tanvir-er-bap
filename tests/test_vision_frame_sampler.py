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

    def test_sampler_uses_one_ffmpeg_process_for_all_frames(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        payload = b"".join(
            b"\\xff\\xd8frame" + bytes([i]) + b"\\xff\\xd9"
            for i in range(4))
        with patch("pipeline.subprocess.run",
                   return_value=SimpleNamespace(
                       returncode=0, stdout=payload)) as run:
            frames = pipeline.sample_frame_jpegs(
                "sample.mp4", 10.0, 20.0, count=4)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(len(frames), 4)
        self.assertAlmostEqual(frames[0][0], 11.25)
        self.assertAlmostEqual(frames[-1][0], 18.75)


if __name__ == "__main__":
    unittest.main()
