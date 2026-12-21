"""Hardware-free tests for local inference sizing and safety."""

import unittest

import local_ai


class InferenceSizingTests(unittest.TestCase):
    def test_thread_count_is_bounded(self):
        self.assertEqual(local_ai._inference_threads(2), 2)
        self.assertEqual(local_ai._inference_threads(32), 8)
        self.assertEqual(local_ai._inference_threads(0), 4)

    def test_16_gib_cpu_host_starts_with_smaller_context(self):
        attempts = local_ai._launch_attempts(
            False, ram_bytes=16 * 1024 ** 3)
        self.assertEqual([ctx for ctx, _ in attempts], [8192, 4096])
        self.assertIn("--flash-attn", attempts[0][1])

    def test_large_cpu_host_keeps_quality_first_ladder(self):
        attempts = local_ai._launch_attempts(
            False, ram_bytes=32 * 1024 ** 3)
        self.assertEqual([ctx for ctx, _ in attempts], [16384, 8192, 4096])

    def test_gpu_ladder_keeps_fit_and_partial_offload_fallbacks(self):
        attempts = local_ai._launch_attempts(
            True, ram_bytes=8 * 1024 ** 3)
        self.assertEqual(attempts[0], (16384, ["--fit", "on"]))
        self.assertEqual(len(attempts), 3)


if __name__ == "__main__":
    unittest.main()
