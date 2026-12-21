"""Regression tests for context-aware moment ranking."""
import unittest
import pipeline


class ContextAwareMomentTests(unittest.TestCase):
    def test_complete_sentence_window_beats_dangling_fragment(self):
        complete = [{"word": "Today"}, {"word": "we"},
                    {"word": "found"}, {"word": "the"},
                    {"word": "answer."}]
        dangling = [{"word": "because"}, {"word": "we"},
                    {"word": "found"}, {"word": "the"},
                    {"word": "answer"}]
        self.assertGreater(pipeline._context_quality(complete),
                           pipeline._context_quality(dangling))

    def test_context_is_part_of_ranking_quality(self):
        base = {"hook": 70, "retention": 70, "emotion": 70,
                "story": 70, "context": 20}
        stronger = dict(base, context=95)
        self.assertGreater(pipeline._moment_rank_score(70, stronger),
                           pipeline._moment_rank_score(70, base))

    def test_filler_led_window_has_weaker_context(self):
        clean = [{"word": "Today"}, {"word": "we"},
                 {"word": "begin."}]
        filler = [{"word": "Um,"}, {"word": "you"},
                  {"word": "know"}, {"word": "begin."}]
        self.assertGreater(pipeline._context_quality(clean),
                           pipeline._context_quality(filler))

    def test_context_quality_is_bounded(self):
        self.assertGreaterEqual(pipeline._context_quality([]), 0)
        words = [{"word": "because,"}] * 20
        self.assertLessEqual(pipeline._context_quality(words), 100)


if __name__ == "__main__":
    unittest.main()
