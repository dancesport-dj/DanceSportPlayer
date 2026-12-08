#!/usr/bin/env python3
"""Clearing a whole list while one of its titles plays: the question says so.

Run:  py -m unittest tests.gui.table.test_clear_playing_warning -v

Emptying a deck or wishlist stops the title that plays from it, by design.
The confirm asked only whether to remove the list, so the music stopping came
as a surprise mid-evening. When the list holds the playing title, the
question now names that too; when nothing plays from it, it reads as before.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_clear_warn_"))

from PySide6.QtWidgets import QApplication

from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry, RoundConfig
from tests.qt_test_support import reap_widget

STOPS = "The title playing now stops."


def _entry(name: str, dance: str) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\{name}.mp3"), title=name, dance=dance, bpm=29)


class ClearPlayingWarningTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.table = PlaylistTable()
        self.addCleanup(reap_widget, self.table)

    def deck(self):
        self.table.load({"Final": [[_entry("A", "LW"), _entry("B", "TG")]]}, ["LW", "TG"],
                        [RoundConfig(name="Final", heats=1, tier="final")], "S",
                        play_cb=lambda *_: None, suggester=None,
                        use_timbre=False, style="Standard")

    def wishlist(self):
        self.table.flat_mode = True
        self.table.play_cb = lambda *_: None
        self.table.render_flat_entries([_entry("A", "LW"), _entry("B", "TG")])

    def question(self) -> str:
        with mock.patch("gui.table.table_remove.ask.confirm", return_value=False) as confirm:
            self.assertTrue(self.table.clear_entire())
        return confirm.call_args.args[2]

    # ===== Acceptance criteria =====
    def test_clearing_the_playing_deck_says_the_music_stops(self):
        self.deck()
        self.table.current_play_row = next(
            r for r, m in enumerate(self.table.row_meta) if m and m.entry)
        self.assertIn(STOPS, self.question())

    def test_clearing_the_playing_wishlist_says_the_music_stops(self):
        self.wishlist()
        self.table.current_play_row = 0
        self.assertIn(STOPS, self.question())

    # ===== Core behavior =====
    def test_a_deck_nothing_plays_from_asks_as_before(self):
        self.deck()
        self.table.current_play_row = -1
        self.assertNotIn(STOPS, self.question())

    def test_a_wishlist_nothing_plays_from_asks_as_before(self):
        self.wishlist()
        self.table.current_play_row = -1
        self.assertNotIn(STOPS, self.question())


if __name__ == "__main__":
    unittest.main()
