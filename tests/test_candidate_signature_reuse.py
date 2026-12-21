"""Tests for transcript signature reuse in candidate processing."""
import unittest
import pipeline


class CandidateSignatureReuseTests(unittest.TestCase):
    def test_signature_is_content_only_and_stable(self):
        words = [{"word": "The"}, {"word": "same"},
                 {"word": "moment"}, {"word": "returns."}]
        signature = pipeline._content_words(words)
        self.assertEqual(signature, pipeline._content_words(words))
        self.assertIn("moment", signature)
        self.assertNotIn("the", signature)


if __name__ == "__main__":
    unittest.main()
