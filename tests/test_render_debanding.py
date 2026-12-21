"""Tests for gentle post-grade debanding in the enhancement pipeline."""
import unittest
from unittest.mock import patch
import pipeline


class RenderDebandingTests(unittest.TestCase):
    def _filter_chain(self, colour):
        plan = {"stabilize": False, "denoise": "off", "target": None,
                "colour": colour, "sharpen": "off"}
        with patch.object(pipeline, "_encode_args", return_value=[
                "-c:v", "libx264", "-crf", "16"]):
            passes = pipeline.build_enhance_passes(
                "in.mp4", "out.mp4", plan,
                {"w": 1920, "h": 1080, "luma": 70, "contrast": 30})
        cmd = passes[-1]["cmd"]
        return cmd[cmd.index("-vf") + 1] if "-vf" in cmd else ""

    def test_debanding_follows_adaptive_grade(self):
        chain = self._filter_chain(True)
        self.assertIn("eq=contrast=", chain)
        self.assertIn("gradfun=strength=0.8:radius=16", chain)
        self.assertLess(chain.index("eq=contrast="), chain.index("gradfun="))

    def test_ungraded_footage_is_not_softened(self):
        chain = self._filter_chain(False)
        self.assertNotIn("gradfun=", chain)


if __name__ == "__main__":
    unittest.main()
