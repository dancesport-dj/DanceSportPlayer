#!/usr/bin/env python3
"""📊 ⚙ Settings → Analysis in the player build: what is built, beside 🧱.

Run:  .venv/Scripts/python.exe -m pytest tests/gui/test_player_index_stats.py -n 0

Marcel 2026-12-12: "for the player only build i would like to have these
information under settings under analysis where the buidl all caches button
is. so the user can see what of the relevant things is build. since player
ships not everything a smaller statistic is enough". The player build has no
librosa, MERT or Chroma, so its table counts only what it can build.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_player_stats_"))

from PySide6.QtWidgets import QApplication, QLabel

from gui.dialogs.settings_dialog import SettingsDialog
from planner import i18n
from tests.qt_test_support import reap_widget

SUMMARY = {
    "audiofp": "Favorites 40/40 · Repository 90/120",
    "librosa": "Favorites 1/40",
    "mert": "Favorites 2/40",
    "chroma": "Favorites 3/40",
    "loudness": "Favorites 38/40 · Repository 120/120",
    "silences": "Favorites 40/40 · Repository 7/120",
    "pd": "Favorites 4/5 · Repository 9/9",
    "lyrics": "Favorites 12/40 · Repository 0/120",
}


class _Case(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def tearDown(self):
        i18n._restore_text_hook()
        i18n.set_active(i18n.DEFAULT_LANGUAGE)

    def build(self, player: bool, language: str = "en"):
        i18n.set_active(language)
        if language != "en":
            i18n.install_text_hook()
        with mock.patch("planner.config.build_flavor",
                        return_value="player" if player else "dev"), \
             mock.patch("planner.config.player_build", return_value=player):
            dlg = SettingsDialog({}, index_summary=dict(SUMMARY))
        self.addCleanup(reap_widget, dlg)
        return dlg

    @staticmethod
    def shown_labels(dlg) -> list[str]:
        return [w.text() for w in dlg.findChildren(QLabel) if not w.isHidden()]


# ===== Acceptance criteria =====

class PlayerBuildTest(_Case):

    def test_the_stats_sit_right_below_build_all(self):
        dlg = self.build(player=True)
        layout = dlg.all_btn.parentWidget().layout()
        self.assertEqual(layout.indexOf(dlg.index_stats_lbl),
                         layout.indexOf(dlg.all_btn) + 1)
        self.assertFalse(dlg.index_stats_lbl.isHidden())

    def test_they_count_what_the_player_can_build(self):
        text = self.build(player=True).index_stats_lbl.text()
        for name in ("Fingerprints", "Loudness", "Silences", "PD highlights", "Lyrics"):
            self.assertIn(name, text)
        self.assertIn(">Favorites</th>", text)
        self.assertIn(">Repository</th>", text)

    def test_they_leave_out_what_the_player_does_not_ship(self):
        text = self.build(player=True).index_stats_lbl.text()
        for name in ("librosa", "MERT", "Chroma"):
            self.assertNotIn(name, text)

    def test_the_loose_coverage_lines_give_way_to_the_table(self):
        said = self.shown_labels(self.build(player=True))
        self.assertFalse([t for t in said if "Loudness measured" in t], said)


# ===== Core behavior =====

class OtherBuildsTest(_Case):

    def test_the_planner_build_keeps_its_coverage_lines(self):
        dlg = self.build(player=False)
        self.assertTrue(dlg.index_stats_lbl.isHidden())
        said = self.shown_labels(dlg)
        self.assertTrue([t for t in said if "Loudness measured" in t], said)

    def test_its_short_counts_are_amber_too(self):
        """Marcel, 2026-12-12: "currently in the full build i dont have the
        orange markins"."""
        said = self.shown_labels(self.build(player=False))
        loud = next(t for t in said if "Loudness measured" in t)
        self.assertIn('<span style="color:#c77700">38</span>/40', loud)
        self.assertIn("120/120", loud)
        self.assertNotIn('#c77700">120', loud)


class GermanTest(_Case):

    def test_the_table_speaks_german(self):
        text = self.build(player=True, language="de").index_stats_lbl.text()
        self.assertIn("Indizes (analysiert / gesamt)", text)
        self.assertIn("Lautheit", text)


if __name__ == "__main__":
    unittest.main()
