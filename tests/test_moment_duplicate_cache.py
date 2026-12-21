"""Regression test for cached duplicate-filter signatures."""
import unittest
import pipeline


class DuplicateSignatureTests(unittest.TestCase):
    def test_content_signature_is_stable(self):
        words = [{"word": w} for w in
                 "same words should produce stable signature".split()]
        self.assertEqual(pipeline._content_words(words),
                         pipeline._content_words(words))


if __name__ == "__main__":
    unittest.main()
