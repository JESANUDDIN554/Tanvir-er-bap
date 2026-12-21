"""Tests for robust weighted moment ranking."""
import unittest
import pipeline


class MomentScoreRobustnessTests(unittest.TestCase):
    def test_scores_are_bounded_for_out_of_range_inputs(self):
        score = pipeline._moment_rank_score(
            140, {"hook": 140, "retention": -10, "emotion": 50,
                  "story": 50, "context": 50, "ending": 50})
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)

    def test_invalid_optional_subscores_use_neutral_default(self):
        baseline = pipeline._moment_rank_score(60, {})
        invalid = pipeline._moment_rank_score(
            60, {"hook": None, "retention": "bad", "emotion": float("nan")})
        self.assertEqual(baseline, invalid)

    def test_ending_and_context_change_ranking(self):
        weak = {"hook": 70, "retention": 70, "emotion": 70,
                "story": 70, "context": 20, "ending": 20}
        strong = dict(weak, context=90, ending=95)
        self.assertGreater(pipeline._moment_rank_score(70, strong),
                           pipeline._moment_rank_score(70, weak))

    def test_requested_editorial_signals_outweigh_retention_and_ending(self):
        base = {"hook": 50, "retention": 50, "emotion": 50,
                "story": 50, "context": 50, "ending": 50}
        editorial = dict(base, hook=90, emotion=90, story=90, context=90)
        supporting = dict(base, retention=100, ending=100)
        neutral_rank = pipeline._moment_rank_score(60, base)
        self.assertGreater(
            pipeline._moment_rank_score(60, editorial) - neutral_rank,
            pipeline._moment_rank_score(60, supporting) - neutral_rank)


if __name__ == "__main__":
    unittest.main()
