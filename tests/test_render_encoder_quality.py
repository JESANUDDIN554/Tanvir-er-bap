"""Tests for GPU-first encoding and reliable CPU fallback."""
import subprocess
import unittest
from unittest.mock import patch
import pipeline


class EncoderFallbackQualityTests(unittest.TestCase):
    def setUp(self):
        pipeline.reset_encoder_tracking()
        self.old_mode = pipeline._PERF["gpu_mode"]
        pipeline._PERF["gpu_mode"] = "auto"

    def tearDown(self):
        pipeline._PERF["gpu_mode"] = self.old_mode
        pipeline._NVENC_PROBE["done"] = False
        pipeline.reset_encoder_tracking()

    def test_nvenc_is_preferred_when_probe_passes(self):
        with patch.object(pipeline, "_probe_nvenc",
                          return_value=(True, "test available")):
            args = pipeline.encode_args_for("slow", "16")
        self.assertIn("h264_nvenc", args)
        self.assertNotIn("libx264", args)
        self.assertIn("-spatial_aq", args)
        self.assertIn("-temporal_aq", args)
        self.assertIn("-rc-lookahead", args)
        self.assertIn("-bf", args)

    def test_force_cpu_preserves_cpu_quality_path(self):
        with patch.object(pipeline, "_probe_nvenc",
                          return_value=(True, "test available")):
            args = pipeline.encode_args_for("slow", "16", force_cpu=True)
        self.assertIn("libx264", args)
        self.assertIn("slow", args)
        self.assertIn("16", args)
        self.assertIn("-aq-mode", args)
        self.assertIn("-psy-rd", args)
        self.assertIn("-rc-lookahead", args)

    def test_failed_nvenc_restarts_same_encode_on_cpu(self):
        gpu_cmd = ["ffmpeg", "-i", "input.mp4", "-c:v", "h264_nvenc",
                   "-preset", "p7", "-rc", "vbr", "-cq", "18",
                   "-b:v", "0", "-threads", "4", "-pix_fmt", "yuv420p",
                   "output.mp4"]
        failed = subprocess.CompletedProcess(gpu_cmd, 1, "", "NVENC error")
        passed = subprocess.CompletedProcess(gpu_cmd, 0, "", "")
        with patch.object(pipeline.subprocess, "run",
                          side_effect=[failed, passed]) as run:
            result = pipeline._run_encode(gpu_cmd)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(run.call_count, 2)
        cpu_cmd = run.call_args_list[1].args[0]
        self.assertIn("libx264", cpu_cmd)
        self.assertIn("-aq-mode", cpu_cmd)
        self.assertIn("-psy-rd", cpu_cmd)
        self.assertNotIn("h264_nvenc", cpu_cmd)
        self.assertIn("-aq-mode", cpu_cmd)
        self.assertIn("-rc-lookahead", cpu_cmd)
        self.assertIn("-bf", cpu_cmd)
        self.assertTrue(pipeline.last_render_encoder()["fell_back"])

    def test_cpu_rewrite_preserves_filter_and_output(self):
        gpu_cmd = ["ffmpeg", "-i", "input.mp4", "-vf", "eq=contrast=1.05",
                   "-c:v", "h264_nvenc", "-preset", "p7", "-rc", "vbr",
                   "-cq", "18", "-b:v", "0", "-threads", "4",
                   "-pix_fmt", "yuv420p", "-an", "output.mp4"]
        cpu_cmd = pipeline.cpu_version_of(gpu_cmd)
        self.assertIn("eq=contrast=1.05", cpu_cmd)
        self.assertIn("output.mp4", cpu_cmd)
        self.assertIn("libx264", cpu_cmd)


if __name__ == "__main__":
    unittest.main()
