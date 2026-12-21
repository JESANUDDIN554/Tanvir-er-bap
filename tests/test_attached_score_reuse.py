"""Tests that attached moment scores reuse computed context metrics."""
import unittest
from unittest.mock import patch
import pipeline


class AttachedMomentScoreReuseTests(unittest.TestCase):
    def test_context_and_ending_are_computed_once(self):
        words = [
            {"word": "Today", "start": 0.0, "end": 0.2},
            {"word": "we", "start": 0.2, "end": 0.4},
            {"word": "finished.", "start": 0.4, "end": 0.8},
        ]
        moment = {"virality": 70}
        with patch.object(pipeline, "_context_quality",
                          wraps=pipeline._context_quality) as context, \
             patch.object(pipeline, "_ending_quality",
                          wraps=pipeline._ending_quality) as ending:
            pipeline._attach_subscores(moment, words, set(), 1.0)
        self.assertEqual(context.call_count, 1)
        self.assertEqual(ending.call_count, 1)


if __name__ == "__main__":
    unittest.main()
