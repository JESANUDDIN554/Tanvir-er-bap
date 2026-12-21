"""Regression tests for moment ending quality."""
import unittest
import pipeline


class EndingQualityTests(unittest.TestCase):
    def test_complete_punctuated_ending_beats_dangling_connector(self):
        complete = [{"word": "we"}, {"word": "did"},
                    {"word": "it!"}]
        dangling = [{"word": "we"}, {"word": "did"},
                    {"word": "it"}, {"word": "because"}]
        self.assertGreater(pipeline._ending_quality(complete),
                           pipeline._ending_quality(dangling))

    def test_trailing_filler_or_article_is_penalized(self):
        clean = [{"word": "we"}, {"word": "finished."}]
        filler = [{"word": "we"}, {"word": "finished"}, {"word": "um"}]
        dangling = [{"word": "we"}, {"word": "finished"}, {"word": "the"}]
        self.assertGreater(pipeline._ending_quality(clean),
                           pipeline._ending_quality(filler))
        self.assertGreater(pipeline._ending_quality(clean),
                           pipeline._ending_quality(dangling))

    def test_empty_ending_is_zero(self):
        self.assertEqual(pipeline._ending_quality([]), 0)

    def test_ending_score_is_bounded(self):
        score = pipeline._ending_quality([{"word": "wow!"}] * 30)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)

    def test_resolved_payoff_beats_open_clause_after_sentence(self):
        resolved = [{"word": "We"}, {"word": "made"},
                    {"word": "it"}, {"word": "home."}]
        unresolved = [{"word": "We"}, {"word": "made"},
                      {"word": "it."}, {"word": "because"}]
        self.assertGreater(pipeline._ending_quality(resolved),
                           pipeline._ending_quality(unresolved))

    def test_resolved_ending_scores_higher_than_plain_completion(self):
        resolved = [{"word": "We"}, {"word": "finally"},
                    {"word": "finished."}]
        plain = [{"word": "We"}, {"word": "finally"},
                 {"word": "arrived."}]
        self.assertGreater(pipeline._ending_quality(resolved),
                           pipeline._ending_quality(plain))


if __name__ == "__main__":
    unittest.main()
