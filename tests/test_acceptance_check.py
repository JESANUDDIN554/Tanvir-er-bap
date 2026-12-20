"""Hardware-free tests for the local acceptance runner."""
import importlib.util
import os
import tempfile
import unittest


SPEC = importlib.util.spec_from_file_location(
    "acceptance_check",
    os.path.join(os.path.dirname(__file__), "..", "tools", "acceptance_check.py"))
acceptance = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(acceptance)


class AcceptanceRunnerTests(unittest.TestCase):
    def test_temporal_match_uses_iou(self):
        before = [{"start": 10, "end": 30}]
        after = [{"start": 12, "end": 32}]
        result = acceptance._compare_moments(before, after)
        self.assertEqual(result["matched_at_iou_0_5"], 1)
        self.assertEqual(result["baseline_match_rate"], 1.0)

    def test_unmatched_moment_is_not_counted(self):
        result = acceptance._compare_moments(
            [{"start": 0, "end": 10}], [{"start": 40, "end": 50}])
        self.assertEqual(result["matched_at_iou_0_5"], 0)
        self.assertIsNone(result["mean_matched_iou"])

    def test_loads_wrapped_baseline_json(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         suffix=".json", delete=False) as f:
            f.write('{"moments":[{"start":1,"end":5},{"start":3,"end":2}]}')
            path = f.name
        try:
            result = acceptance._load_baseline(path)
            self.assertEqual(len(result), 1)
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
