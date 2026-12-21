"""Tests for adaptive color grading filter construction."""
import unittest
import pipeline


class AdaptiveColorGradeTests(unittest.TestCase):
    def test_dark_footage_gets_midtone_lift(self):
        grade = pipeline._color_grade_filter(luma=55, contrast=12)
        self.assertIn("gamma=1.033", grade)
        self.assertIn("brightness=0.054", grade)
        self.assertIn("contrast=1.12", grade)

    def test_bright_footage_gets_gentle_gamma_pull_down(self):
        grade = pipeline._color_grade_filter(luma=220, contrast=45)
        self.assertIn("gamma=0.942", grade)
        self.assertIn("brightness=-0.030", grade)
        self.assertIn("saturation=", grade)

    def test_saturation_stays_near_neutral_for_natural_skin_tones(self):
        for luma in (25, 55, 115, 180, 240):
            grade = pipeline._color_grade_filter(luma=luma, contrast=35)
            value = float(grade.split("saturation=", 1)[1])
            self.assertGreaterEqual(value, 0.99)
            self.assertLessEqual(value, 1.035)


    def test_invalid_measurements_fall_back_to_neutral_grade(self):
        self.assertEqual(pipeline._color_grade_filter("bad", None),
                         pipeline._color_grade_filter(115, 40))

    def test_grade_values_are_clamped(self):
        grade = pipeline._color_grade_filter(-1000, 1000)
        self.assertIn("gamma=1.063", grade)
        self.assertIn("brightness=0.100", grade)


if __name__ == "__main__":
    unittest.main()
