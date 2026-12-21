"""Tests for category-aware Vision Brain prompts."""
import unittest
import pipeline


class CategoryVisionPromptTests(unittest.TestCase):
    def test_general_prompt_does_not_assume_bodycam(self):
        prompt = pipeline._vision_prompt_for_category(
            "general", 4, "A family cooking video")
        self.assertIn("General content", prompt)
        self.assertIn("do not infer events", prompt)
        self.assertNotIn("police bodycam video", prompt)

    def test_bodycam_keeps_specialised_rubric(self):
        prompt = pipeline._vision_prompt_for_category(
            "bodycam", 4, "Traffic stop")
        self.assertIn("bodycam video", prompt)
        self.assertIn("police", prompt)

    def test_category_focus_is_included(self):
        prompt = pipeline._vision_prompt_for_category(
            "gaming", 4, "Ranked match")
        self.assertIn("Gaming", prompt)
        self.assertIn("clutch plays", prompt)


if __name__ == "__main__":
    unittest.main()
