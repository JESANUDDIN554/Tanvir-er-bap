"""Regression tests for the Dec 23 Windows render failure:
"Render failed: [Errno 22] Invalid argument" (Generate selected).

Root cause chain: the NVENC probe only tested a bare preset, so a
GPU/driver rejecting the production AQ/lookahead options passed the
probe and the real ffmpeg died at startup; the tracked render's
frame-pipe write then raised OSError Errno 22 on Windows (not
BrokenPipeError), escaping before the CPU fallback. Output filename
sanitization/long-path handling is pinned here too.
"""
import os
import subprocess
import unittest
from unittest.mock import patch

import pipeline


class SafeClipStemTests(unittest.TestCase):
    def test_windows_forbidden_chars_stripped(self):
        stem = pipeline.safe_clip_stem(
            'Cop: "STOP?" <now> | a/b\\c *d*')
        for ch in '<>:"/\\|?*':
            self.assertNotIn(ch, stem)
        self.assertTrue(stem)

    def test_trailing_dots_and_spaces_removed(self):
        self.assertEqual(pipeline.safe_clip_stem("Title...   "),
                         "Title")

    def test_empty_and_symbol_only_titles(self):
        self.assertEqual(pipeline.safe_clip_stem(""), "clip")
        self.assertEqual(pipeline.safe_clip_stem("???***"), "clip")
        self.assertEqual(pipeline.safe_clip_stem(None), "clip")

    def test_reserved_device_name_guarded(self):
        self.assertNotEqual(pipeline.safe_clip_stem("CON").upper(),
                            "CON")

    def test_length_capped(self):
        self.assertLessEqual(len(pipeline.safe_clip_stem("x" * 500)),
                             40)


class ClipOutputPathTests(unittest.TestCase):
    def test_name_shape(self):
        p = pipeline.clip_output_path("C:\\work\\clips", 0,
                                      "He said: STOP?", ratio="9:16")
        self.assertTrue(p.endswith("_9x16.mp4"))
        self.assertIn("01_", os.path.basename(p))
        self.assertNotIn(":", os.path.basename(p))
        self.assertNotIn("?", os.path.basename(p))

    def test_long_path_guard(self):
        deep = "C:\\" + "\\".join(["verylongfoldername"] * 10)
        p = pipeline.clip_output_path(deep, 3, "A " * 100,
                                      tag="_reels-safe_sz",
                                      ratio="16:9")
        # full path + .part sibling stays under MAX_PATH 260
        self.assertLessEqual(len(p) + len(".part"), 260)


class PipeWriteTests(unittest.TestCase):
    def test_errno22_write_is_dead_pipe_not_exception(self):
        class DeadPipe:
            def write(self, data):
                raise OSError(22, "Invalid argument")
        self.assertFalse(pipeline._pipe_write(DeadPipe(), b"frame"))

    def test_broken_pipe_write_is_dead_pipe(self):
        class BrokenPipe:
            def write(self, data):
                raise BrokenPipeError(32, "Broken pipe")
        self.assertFalse(pipeline._pipe_write(BrokenPipe(), b"frame"))

    def test_live_pipe_write(self):
        got = []
        class LivePipe:
            def write(self, data):
                got.append(data)
        self.assertTrue(pipeline._pipe_write(LivePipe(), b"frame"))
        self.assertEqual(got, [b"frame"])


class NvencProbeTests(unittest.TestCase):
    def tearDown(self):
        pipeline._NVENC_PROBE["done"] = False

    def test_probe_uses_production_nvenc_options(self):
        pipeline._NVENC_PROBE["done"] = False
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            out = "h264_nvenc" if "-encoders" in cmd else ""
            return subprocess.CompletedProcess(cmd, 0, out, "")

        with patch.object(pipeline.subprocess, "run",
                          side_effect=fake_run):
            avail, _reason = pipeline._probe_nvenc()
        self.assertTrue(avail)
        probe_cmd = calls[1]
        for opt in ("-temporal_aq", "-spatial_aq", "-rc-lookahead",
                    "-aq-strength", "-bf"):
            self.assertIn(opt, probe_cmd)


if __name__ == "__main__":
    unittest.main()
