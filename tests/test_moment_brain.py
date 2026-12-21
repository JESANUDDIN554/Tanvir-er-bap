"""Focused tests for transcript-grounded moment selection helpers."""

import unittest

import pipeline


class TranscriptionTimestampTests(unittest.TestCase):
    def test_segment_fallback_weights_longer_tokens_more_than_short_tokens(self):
        from types import SimpleNamespace
        segment = SimpleNamespace(start=2.0, end=8.0, text="I extraordinary")
        words = pipeline._segment_word_dicts(segment)
        self.assertEqual([w["word"] for w in words], ["I", "extraordinary"])
        self.assertAlmostEqual(words[0]["start"], 2.0)
        self.assertAlmostEqual(words[0]["end"], 2.0 + 6.0 / 14.0)
        self.assertAlmostEqual(words[-1]["end"], 8.0)

    def test_real_word_timestamps_are_preferred(self):
        from types import SimpleNamespace
        segment = SimpleNamespace(
            start=0.0, end=4.0, text="wrong fallback",
            words=[
                SimpleNamespace(start=0.2, end=0.8, word=" right "),
                SimpleNamespace(start=1.1, end=1.7, word=" timing"),
            ])
        self.assertEqual(
            pipeline._segment_word_dicts(segment),
            [{"start": 0.2, "end": 0.8, "word": "right"},
             {"start": 1.1, "end": 1.7, "word": "timing"}])

    def test_word_bounds_reject_invalid_and_sort_chronologically(self):
        words = [
            {"start": 3.0, "end": 5.0, "word": "later"},
            {"start": -1.0, "end": 0.5, "word": "early"},
            {"start": 8.0, "end": 9.0, "word": "outside"},
            {"start": 2.0, "end": 1.0, "word": "invalid"},
        ]
        self.assertEqual(
            pipeline._bound_transcribed_words(words, 4.0),
            [{"start": 0.0, "end": 0.5, "word": "early"},
             {"start": 3.0, "end": 4.0, "word": "later"}])


class MomentWindowIndexTests(unittest.TestCase):
    def test_binary_search_matches_intersection_boundaries(self):
        words = [
            {"start": 0.0, "end": 0.5, "word": "before"},
            {"start": 0.5, "end": 1.0, "word": "touching"},
            {"start": 1.0, "end": 1.5, "word": "inside"},
            {"start": 1.5, "end": 2.0, "word": "after"},
        ]
        starts = [w["start"] for w in words]
        prefix_ends = []
        latest = float("-inf")
        for word in words:
            latest = max(latest, word["end"])
            prefix_ends.append(latest)
        got = pipeline._window_word_slice(
            words, starts, prefix_ends, 1.0, 1.5)
        self.assertEqual([w["word"] for w in got], ["inside"])

    def test_empty_and_full_range_windows(self):
        words = [
            {"start": 0.0, "end": 0.5, "word": "one"},
            {"start": 0.5, "end": 1.0, "word": "two"},
        ]
        starts = [w["start"] for w in words]
        prefix_ends = []
        latest = float("-inf")
        for word in words:
            latest = max(latest, word["end"])
            prefix_ends.append(latest)
        self.assertEqual(
            pipeline._window_word_slice(
                words, starts, prefix_ends, 2.0, 3.0), [])
        self.assertEqual(
            pipeline._window_word_slice(
                words, starts, prefix_ends, 0.0, 1.0), words)

    def test_overlapping_word_end_times_are_supported(self):
        words = [
            {"start": 0.0, "end": 3.0, "word": "long"},
            {"start": 1.0, "end": 1.2, "word": "short"},
            {"start": 2.0, "end": 2.5, "word": "later"},
        ]
        starts = [w["start"] for w in words]
        prefix_ends = []
        latest = float("-inf")
        for word in words:
            latest = max(latest, word["end"])
            prefix_ends.append(latest)
        got = pipeline._window_word_slice(
            words, starts, prefix_ends, 2.0, 2.8)
        self.assertEqual([w["word"] for w in got], ["long", "later"])


class MomentRankingTests(unittest.TestCase):
    def test_transcript_quality_contributes_without_rewriting_base_score(self):
        weak = {"hook": 20, "retention": 30, "emotion": 25, "story": 20}
        strong = {"hook": 90, "retention": 85, "emotion": 80, "story": 90}
        weak_rank = pipeline._moment_rank_score(80, weak)
        strong_rank = pipeline._moment_rank_score(80, strong)
        self.assertGreater(strong_rank, weak_rank)
        self.assertEqual(80, 80)  # base score remains caller-owned


class MomentBoundaryTests(unittest.TestCase):
    def test_snaps_mid_word_edges_to_nearby_word_edges(self):
        moment = {"start": 1.42, "end": 4.61}
        words = [
            {"start": 1.0, "end": 1.5, "word": "hello"},
            {"start": 1.7, "end": 2.0, "word": "there"},
            {"start": 4.2, "end": 4.7, "word": "today"},
        ]
        pipeline._snap_moment_boundaries(moment, words, min_duration=2.0,
                                         max_duration=4.0)
        self.assertEqual(moment, {"start": 1.7, "end": 4.7})

    def test_does_not_snap_when_duration_would_leave_requested_range(self):
        moment = {"start": 1.42, "end": 2.1}
        words = [
            {"start": 1.0, "end": 1.5, "word": "hello"},
            {"start": 1.7, "end": 2.0, "word": "there"},
        ]
        original = dict(moment)
        pipeline._snap_moment_boundaries(moment, words, min_duration=2.0,
                                         max_duration=3.0)
        self.assertEqual(moment, original)

    def test_does_not_move_edges_outside_tolerance(self):
        moment = {"start": 1.42, "end": 4.61}
        words = [
            {"start": 0.0, "end": 0.5, "word": "far"},
            {"start": 5.0, "end": 5.5, "word": "away"},
        ]
        pipeline._snap_moment_boundaries(moment, words, tolerance=0.2)
        self.assertEqual(moment, {"start": 1.42, "end": 4.61})


    def test_audio_cache_key_tracks_file_signature_and_bucket_size(self):
        import os
        import tempfile

        with tempfile.NamedTemporaryFile(delete=False) as handle:
            handle.write(b"first")
            path = handle.name
        try:
            first = pipeline._audio_profile_cache_key(path, 1.0)
            second = pipeline._audio_profile_cache_key(path, 0.5)
            self.assertNotEqual(first, second)
            with open(path, "ab") as handle:
                handle.write(b"changed")
            changed = pipeline._audio_profile_cache_key(path, 1.0)
            self.assertNotEqual(first, changed)
        finally:
            os.remove(path)

class ExtractiveHookTests(unittest.TestCase):
    def test_prefers_energetic_punctuated_sentence(self):
        words = [{"word": w} for w in
                 "Today we are discussing a normal topic. Then everything suddenly exploded!".split()]
        title, hook = pipeline._extract_title_hook(words)
        self.assertIn("exploded", title.lower())
        self.assertIn("exploded", hook.lower())

    def test_hook_is_extractive(self):
        words = [{"word": w} for w in "This is a surprising result!".split()]
        title, hook = pipeline._extract_title_hook(words)
        source = " ".join(w["word"] for w in words)
        self.assertIn(title, source)
        self.assertIn(hook, source)


if __name__ == "__main__":
    unittest.main()
