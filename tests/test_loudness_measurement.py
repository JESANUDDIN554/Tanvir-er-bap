import unittest
from unittest.mock import patch
import pipeline

class LoudnessMeasurementTests(unittest.TestCase):
    def test_failed_measurement_uses_single_pass_loudnorm(self):
        class Result:
            returncode = 1
            stderr = '{"input_i":"-20", "input_tp":"-2", "input_lra":"4", "input_thresh":"-30", "target_offset":"0"}'
        encoded = type('Result', (), {'returncode': 0, 'stderr': ''})()
        with patch.object(pipeline.subprocess, 'run', side_effect=[Result(), encoded]) as run, patch.object(pipeline.os.path, 'exists', return_value=True), patch.object(pipeline.os, 'replace'):
            pipeline._apply_audio_polish('clip.mp4')
        af = run.call_args_list[1].args[0][run.call_args_list[1].args[0].index('-af') + 1]
        self.assertIn('loudnorm=I=-14:TP=-2:LRA=11', af)
        self.assertNotIn('measured_I=', af)
