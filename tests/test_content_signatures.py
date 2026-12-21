"""Tests for efficient transcript content signatures."""
import unittest
import pipeline


class ContentSignatureTests(unittest.TestCase):
    def test_signature_normalizes_punctuation_and_stopwords(self):
        words = [{"word": "The"}, {"word": "AMAZING!"},
                 {"word": "story,"}, {"word": "and"}, {"word": "WOW"}]
        self.assertEqual(pipeline._content_words(words),
                         {"amazing", "story", "wow"})

    def test_signature_handles_empty_words(self):
        self.assertEqual(pipeline._content_words([]), set())


if __name__ == "__main__":
    unittest.main()
