"""Regression tests for safe two-pass loudness measurement parsing."""
import unittest
import pipeline


class MeasuredLoudnormTests(unittest.TestCase):
    def test_valid_measurement_builds_two_pass_filter(self):
        stderr = 'noise\n{"input_i":"-20.0","input_tp":"-2.0",' \
                 '"input_lra":"5.0","input_thresh":"-30.0",' \
                 '"target_offset":"1.0"}\n'
        result = pipeline._measured_loudnorm_filter(stderr)
        self.assertIn("measured_I=-20.0", result)
        self.assertIn("measured_TP=-2.0", result)
        self.assertIn("linear=true", result)

    def test_default_target_leaves_aac_true_peak_headroom(self):
        stderr = '{"input_i":"-20.0","input_tp":"-3.0",' \
                 '"input_lra":"5.0","input_thresh":"-30.0",' \
                 '"target_offset":"1.0"}'
        result = pipeline._measured_loudnorm_filter(stderr)
        self.assertTrue(result.startswith("loudnorm=I=-14:TP=-2:LRA=11"))


    def test_silent_measurements_fall_back_to_single_pass(self):
        stderr = '{"input_i":"-inf","input_tp":"-inf",' \
                 '"input_lra":"0.0","input_thresh":"-inf",' \
                 '"target_offset":"0.0"}'
        self.assertIsNone(pipeline._measured_loudnorm_filter(stderr))

    def test_missing_or_malformed_measurements_are_rejected(self):
        self.assertIsNone(pipeline._measured_loudnorm_filter("not json"))
        self.assertIsNone(pipeline._measured_loudnorm_filter('{"input_i": -20}'))


if __name__ == "__main__":
    unittest.main()
