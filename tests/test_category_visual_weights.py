"""Tests for category-aware visual scoring weights."""
import unittest
import pipeline


class CategoryVisualWeightsTests(unittest.TestCase):
    def test_gaming_prioritises_motion_over_faces(self):
        profile = {
            "motion": [1.0], "motion_p95": 1.0,
            "face": {"t": [0.5], "present": [0], "area": [0.0]},
            "cuts": [0.0], "black": [0],
        }
        gaming, _ = pipeline.visual_window_score(
            profile, 0.0, 1.0, category="gaming")
        interview, _ = pipeline.visual_window_score(
            profile, 0.0, 1.0, category="interview")
        self.assertGreater(gaming, interview)

    def test_unknown_category_matches_general(self):
        profile = {
            "motion": [0.5], "motion_p95": 1.0,
            "face": {"t": [0.5], "present": [1], "area": [0.1]},
            "cuts": [0.1], "black": [0],
        }
        general = pipeline.visual_window_score(profile, 0.0, 1.0)
        unknown = pipeline.visual_window_score(
            profile, 0.0, 1.0, category="unknown")
        self.assertEqual(general, unknown)


if __name__ == "__main__":
    unittest.main()
