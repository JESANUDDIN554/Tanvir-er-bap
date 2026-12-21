"""Tests that context and ending affect first-stage candidate scoring."""
import unittest
import pipeline


class CandidateContextEndingTests(unittest.TestCase):
    def test_subscores_include_context_and_ending(self):
        complete = [{"word": "Today", "start": 0.0, "end": 0.3},
                    {"word": "we", "start": 0.3, "end": 0.5},
                    {"word": "finished.", "start": 0.5, "end": 1.0}]
        sub = pipeline._subscores(complete, set(), 1.0)
        self.assertIn("context", sub)
        self.assertIn("ending", sub)
        self.assertIn("context", sub["reasons"])
        self.assertIn("ending", sub["reasons"])

    def test_ending_changes_first_stage_rank(self):
        base = {"hook": 60, "retention": 60, "emotion": 60,
                "story": 60, "context": 60, "ending": 15}
        complete = dict(base, ending=95)
        self.assertGreater(pipeline._moment_rank_score(60, complete),
                           pipeline._moment_rank_score(60, base))


if __name__ == "__main__":
    unittest.main()
