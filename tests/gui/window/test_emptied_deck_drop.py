#!/usr/bin/env python3
"""🎯 A title dropped onto a deck that was just emptied is alone on it.

Run:  py -m unittest tests.gui.window.test_emptied_deck_drop -v

A theme without a match and a past competition without saved work empty the
deck. Only the rows went: the grid behind them stayed, and the next drop
brought the whole old list back.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_emptied_"))

from gui.table.table_load import DeckCarry, HeatGrid
from gui.window import main_generate
from planner.models import MusicEntry, RoundConfig
from planner.music.library import MusicLibrary
from tests.qt_test_support import qapp, reap_widget, route_boxes, stub_window_startup


def _entry(name: str) -> MusicEntry:
    return MusicEntry(path=Path(f"C:/music/CC/{name}.mp3"), title=name, dance="CC")


class EmptiedDeckDropTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        route_boxes(self, mock.MagicMock())
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.win.library.lib = MusicLibrary()
        self.table = self.win._deckset.table

    def _fill(self, dynamic: bool):
        playlist = {"Final": [[_entry("Old")]]}
        self.win.playlist = playlist
        self.table.load(playlist, ["CC"], [RoundConfig(name="Final", heats=1, tier="final")],
                        "S", play_cb=None, suggester=None, use_timbre=False, style="Latin",
                        carry=DeckCarry(marked={"m"}, pinned={"p"}, m3u_path=Path("old.m3u")),
                        grid=HeatGrid(dynamic, [1], {("Final", 0, 0): [_entry("Old spare")]}))

    def _theme_without_a_match(self):
        with mock.patch.object(self.win.cfg, "get_theme_config",
                               return_value=("2010s", "2010er", 20)), \
             mock.patch.object(main_generate.PlaylistSuggester, "suggest_theme",
                               return_value=[]):
            self.win._generate_theme()

    def _drop(self, name: str) -> list:
        with mock.patch.object(self.table, "_collect_drop_entries",
                               return_value=[_entry(name)]):
            self.table._dynamic_drop(mock.Mock(), -1)
        return [m.entry.title for m in self.table.row_meta if m and m.entry]

    # ===== Acceptance criteria =====

    def test_a_drop_after_a_theme_without_a_match(self):
        for dynamic in (False, True):
            with self.subTest(dynamic=dynamic):
                self._fill(dynamic)
                self._theme_without_a_match()
                self.assertEqual(self._drop("New"), ["New"])

    def test_a_drop_after_leaving_for_a_competition_without_work(self):
        for dynamic in (False, True):
            with self.subTest(dynamic=dynamic):
                self._fill(dynamic)
                self.win._clear_replay_grid()
                self.assertEqual(self._drop("New"), ["New"])

    # ===== Core behavior =====

    def test_marks_pins_and_the_file_go_with_the_list(self):
        self._fill(False)
        self._theme_without_a_match()
        self.assertEqual((self.table.marked_paths, self.table.pinned_paths), (set(), set()))
        self.assertIsNone(self.table.m3u_path)
        self.assertIsNone(self.win.playlist)

    def test_a_cleared_deck_has_no_style_of_its_own(self):
        """The first drop defines it, so the cross-style question stays away."""
        self._fill(True)
        self.win._blank_deck(self.table)
        self.assertEqual((self.table.dynamic, self.table._style), (False, ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
