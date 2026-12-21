"""Tests for dynamic context and ending score explanations."""
import unittest
import pipeline


class ContextEndingReasonTests(unittest.TestCase):
    def test_ending_reason_distinguishes_clean_and_dangling_clips(self):
        clean = pipeline._subscores(
            [{"word": "Today"}, {"word": "we"}, {"word": "finished."}],
            set(), 1.0)
        dangling = pipeline._subscores(
            [{"word": "Today"}, {"word": "we"}, {"word": "because"}],
            set(), 1.0)
        self.assertIn("Clear final", clean["reasons"]["ending"])
        self.assertIn("trail off", dangling["reasons"]["ending"])

    def test_attached_reasons_preserve_dynamic_explanation(self):
        words = [{"word": "Today"}, {"word": "we"}, {"word": "finished."}]
        moment = {"virality": 60}
        pipeline._attach_subscores(moment, words, set(), 1.0)
        self.assertIn("ending", moment["score_reasons"])
        self.assertIn("Clear final", moment["score_reasons"]["ending"])


if __name__ == "__main__":
    unittest.main()
