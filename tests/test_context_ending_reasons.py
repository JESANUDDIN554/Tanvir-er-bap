"""Tests for dynamic context and ending score explanations."""
import unittest
import pipeline


class ContextEndingReasonTests(unittest.TestCase):
    def test_ending_reason_distinguishes_clean_and_dangling_clips(self):
        clean = pipeline._subscores(
            [{"word": "Today", "start": 0.0, "end": 0.2},
             {"word": "we", "start": 0.2, "end": 0.4},
             {"word": "finished.", "start": 0.4, "end": 0.8}],
            set(), 1.0)
        dangling = pipeline._subscores(
            [{"word": "Today", "start": 0.0, "end": 0.2},
             {"word": "we", "start": 0.2, "end": 0.4},
             {"word": "because", "start": 0.4, "end": 0.8}],
            set(), 1.0)
        self.assertIn("Clear final", clean["reasons"]["ending"])
        self.assertIn("trail off", dangling["reasons"]["ending"])

    def test_attached_reasons_preserve_dynamic_explanation(self):
        words = [{"word": "Today", "start": 0.0, "end": 0.2},
                 {"word": "we", "start": 0.2, "end": 0.4},
                 {"word": "finished.", "start": 0.4, "end": 0.8}]
        moment = {"virality": 60}
        pipeline._attach_subscores(moment, words, set(), 1.0)
        self.assertIn("ending", moment["score_reasons"])
        self.assertIn("Clear final", moment["score_reasons"]["ending"])


if __name__ == "__main__":
    unittest.main()
