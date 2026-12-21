"""Regression tests for face-tracking trajectory input safety."""
import math
import unittest
from facetrack import smooth_trajectory


class FaceTrajectorySafetyTests(unittest.TestCase):
    def test_non_finite_detections_do_not_poison_trajectory(self):
        trajectory = smooth_trajectory([
            (0.0, float("nan")),
            (0.5, 420.0),
            (1.0, float("inf")),
            (1.5, 430.0),
        ], src_w=1280, crop_w=720)
        self.assertTrue(trajectory)
        self.assertTrue(all(math.isfinite(t) and math.isfinite(x)
                            for t, x in trajectory))

    def test_out_of_frame_centers_are_clamped(self):
        trajectory = smooth_trajectory([
            (0.0, -500.0), (1.0, 5000.0)
        ], src_w=1280, crop_w=720)
        self.assertTrue(all(0.0 <= x <= 560.0 for _, x in trajectory))

    def test_non_chronological_samples_are_ignored(self):
        trajectory = smooth_trajectory([
            (0.0, 400.0), (1.0, 420.0), (0.5, 900.0),
            (2.0, 440.0)
        ], src_w=1280, crop_w=720)
        self.assertEqual([t for t, _ in trajectory], [0.0, 1.0, 2.0])


if __name__ == "__main__":
    unittest.main()
