"""Regression checks for optional export metadata on rendered clip cards."""
import pathlib
import unittest


class ClipExportMetadataUiTests(unittest.TestCase):
    def test_render_cards_show_quality_and_actual_encoder_when_available(self):
        source = (pathlib.Path(__file__).resolve().parents[1]
                  / "ui" / "app.js").read_text(encoding="utf-8")
        self.assertIn('r.quality || r.encoder', source)
        self.assertIn('escapeHtml(r.quality)', source)
        self.assertIn('r.encoder', source)
        self.assertIn('nvenc/i.test(String(r.encoder))', source)

    def test_legacy_cards_without_metadata_remain_valid(self):
        source = (pathlib.Path(__file__).resolve().parents[1]
                  / "ui" / "app.js").read_text(encoding="utf-8")
        self.assertIn('(r.quality || r.encoder) ?', source)

