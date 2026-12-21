"""Tests for early-sentence preference in extractive hooks."""
import unittest
import pipeline


class ExtractiveOpeningTests(unittest.TestCase):
    def test_hook_score_prefers_a_quick_delivery(self):
        words = [{"word": "Why?", "start": 0, "end": 2}]
        quick = {"text": "Why?", "words": words, "start": 0, "end": 2}
        drawn_out = dict(quick, end=11)
        self.assertGreater(pipeline._score_hook_sentence(quick),
                           pipeline._score_hook_sentence(drawn_out))

    def test_early_sentence_wins_when_later_line_is_only_slightly_stronger(self):
        words = [
            {"word": "Today"}, {"word": "we"}, {"word": "begin."},
            {"word": "The"}, {"word": "story"}, {"word": "continues."},
        ]
        title, hook = pipeline._extract_title_hook(words)
        self.assertTrue(title.startswith("Today"))
        self.assertTrue(hook.startswith("Today"))

    def test_strong_later_payoff_can_still_win(self):
        words = [
            {"word": "Today"}, {"word": "we"}, {"word": "begin."},
            {"word": "This"}, {"word": "is"}, {"word": "amazing!"},
            {"word": "Incredible!"}
        ]
        title, _hook = pipeline._extract_title_hook(words)
        self.assertIn(title.split()[0], {"This", "Incredible!"})


if __name__ == "__main__":
    unittest.main()
