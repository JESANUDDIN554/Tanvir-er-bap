"""Tests for visual analysis scoring helpers."""
import unittest
import pipeline


class VisualAnalysisTests(unittest.TestCase):
    def test_near_black_frames_are_strongly_demoted(self):
        profile = {
            "motion": [0.1, 0.1],
            "motion_p95": 0.1,
            "black": [1.0, 1.0],
            "audio": None,
            "face": None,
        }
        score, components = pipeline.visual_window_score(profile, 0, 2)
        self.assertEqual(components["picture"], 0)
        self.assertEqual(score, 15)

    def test_dim_but_not_black_footage_is_not_blank(self):
        profile = {
            "motion": [0.1, 0.1],
            "motion_p95": 0.1,
            "black": [0.05, 0.05],
            "audio": None,
            "face": None,
        }
        score, components = pipeline.visual_window_score(profile, 0, 2)
        self.assertEqual(components["picture"], 95)
        self.assertGreater(score, 80)

    def test_black_signal_is_optional_for_old_cached_profiles(self):
        profile = {"motion": [0.1], "motion_p95": 0.1,
                   "audio": None, "face": None}
        score, components = pipeline.visual_window_score(profile, 0, 1)
        self.assertEqual(components["motion"], 100)
        self.assertEqual(score, 100)


if __name__ == "__main__":
    unittest.main()
