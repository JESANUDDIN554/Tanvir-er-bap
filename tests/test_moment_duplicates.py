"""Tests for transcript-aware duplicate suppression."""
import unittest
import pipeline


class MomentDuplicateTests(unittest.TestCase):
    def test_content_similarity_detects_repeated_material(self):
        first = [{"word": w} for w in
                 "the same story repeats with nearly identical words".split()]
        second = [{"word": w} for w in
                  "the same story repeats with nearly identical words".split()]
        a = pipeline._content_words(first)
        b = pipeline._content_words(second)
        self.assertEqual(len(a & b) / len(a | b), 1.0)

    def test_different_content_is_not_identical(self):
        first = pipeline._content_words(
            [{"word": w} for w in "a dog runs through the park".split()])
        second = pipeline._content_words(
            [{"word": w} for w in "the weather forecast discusses rain".split()])
        similarity = len(first & second) / len(first | second)
        self.assertLess(similarity, 0.78)


if __name__ == "__main__":
    unittest.main()
